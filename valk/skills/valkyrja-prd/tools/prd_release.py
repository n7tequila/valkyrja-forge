#!/usr/bin/env python3
"""Freeze a confirmed PRD, optionally applying an approved preview. See references/actions/release.md."""

import argparse
import hashlib
import json
import os
import re
import secrets
import stat
import subprocess
import sys
from contextlib import ExitStack, suppress
from datetime import date
from pathlib import Path
from typing import Callable, Dict, Optional, Tuple

_LINT_FOLDERS = ('requirements', 'discussions', 'decisions', 'tech-memos', 'prd/releases')

# Chinese titles can touch the version directly. Keep the v in Dev1.0
# part of the name, and require parentheses to enclose just the marker.
_DRAFT_SUFFIX = r'(?:-draft|\s*(?:草稿|\(草稿\)|（草稿）))'
_VERSION_MARK = rf'(?:(?<![a-z0-9_])v\d+\.\d+|v?\d+\.\d+{_DRAFT_SUFFIX}|-draft)'
_TITLE_VERSION = re.compile(
    rf'(?:{_VERSION_MARK}|\(\s*{_VERSION_MARK}\s*\)|（\s*{_VERSION_MARK}\s*）)\s*$', re.I)


def split_prd(data: bytes) -> Tuple[bytes, bytes]:
    """Keep every byte after the closing YAML line, including the first blank line."""
    opening = re.match(rb'(?:\xef\xbb\xbf)?---[ \t]*\r?\n', data)
    if not opening:
        raise ValueError('缺少 PRD 文件头')
    closing = re.compile(rb'^---[ \t]*\r?\n', re.M).search(data, opening.end())
    if not closing or re.search(rb'^#{1,2} (?:PRD|REQ-|BR-|SEC-|NFR-)', data[:closing.start()], re.M):
        raise ValueError('PRD 文件头未闭合')
    if not data[closing.end():].strip():
        raise ValueError('PRD 正文为空')
    return data[:closing.end()], data[closing.end():]


def draft_parts(data: bytes) -> Tuple[bytes, bytes]:
    header, body = split_prd(data)
    for key in (b'version', b'date', b'round'):
        if len(re.findall(rb'^' + key + rb':', header, re.M)) != 1:
            raise ValueError(f'文件头需有唯一的 {key.decode()} 字段')
    title = re.search(r'^ {0,3}#[ \t]+[^\r\n]*', body.decode('utf-8'), re.M)
    # Ignore optional ATX closing hashes only for the check, never in the copy.
    if title and _TITLE_VERSION.search(re.sub(r'[ \t]#+[ \t]*$', '', title[0])):
        raise ValueError('标题含版本标记，请按模板回显标题修订，确认后再重新预检')
    return header, body


def release_plan(draft: bytes, args: argparse.Namespace, inputs: bytes) -> Tuple[str, bytes]:
    """Use the same validated inputs for the confirmation and the frozen copy."""
    header, body = draft_parts(draft)
    if not re.fullmatch(r'[0-9]+\.[0-9]+', args.version):
        raise ValueError('版本应为 X.Y')
    day = date.fromisoformat(args.day).isoformat()
    if day != args.day or args.round < 1:
        raise ValueError('日期应为 YYYY-MM-DD，轮次应为正整数')
    round_line = re.search(rb'^round:[ \t]*([0-9]+)[ \t]*(?:#[^\n]*)?\r?$', header, re.M)
    if not round_line or int(round_line[1]) != args.round:
        raise ValueError('轮次与草稿不符，请核对确认稿')
    # Only replace the template's top-level scalar lines. Never search the body.
    values = {b'version': args.version, b'date': day, b'round': str(args.round)}
    # Values are validated ASCII scalars. Keep the entire original draft, even
    # header fields that will be replaced, inside the confirmation boundary.
    prefix = b'\0'.join(value.encode('ascii') for value in values.values())
    digest = hashlib.sha256(inputs + prefix + b'\0' + draft).hexdigest()
    for key, value in values.items():
        header = re.sub(rb'^' + key + rb':[^\r\n]*', key + b': ' + value.encode(), header, flags=re.M)
    return digest, header + body


def open_directory(stack: ExitStack, name: str, parent: Optional[int] = None) -> int:
    fd = os.open(name, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=parent)
    stack.callback(os.close, fd)
    return fd


def workspace_parts(path: Path) -> Tuple[str, ...]:
    if not hasattr(os, 'O_NOFOLLOW') or os.open not in os.supports_dir_fd:
        raise ValueError('此平台不支持安全打开发布目录，请在 macOS 或 Linux 上执行')
    if '..' in path.parts:
        raise ValueError('路径不得含 ..')
    return path.absolute().relative_to(Path.cwd()).parts


def open_workspace(stack: ExitStack, current: Path) -> Tuple[int, Optional[int]]:
    """Walk from the workspace root without following or reopening ancestors."""
    parts = workspace_parts(current)[:-1]
    if current.name != 'current.md' or current.absolute().parent.name != 'prd':
        raise ValueError('请指定消费仓内实际的 prd/current.md')
    directory = open_directory(stack, '.')
    for part in parts[:-1]:
        directory = open_directory(stack, part, directory)
    if not parts:
        return open_directory(stack, '..', directory), directory
    try:
        return directory, open_directory(stack, 'prd', directory)
    except FileNotFoundError:
        return directory, None


def read_file(directory: int, name: str) -> bytes:
    fd = os.open(name, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK, dir_fd=directory)
    with os.fdopen(fd, 'rb') as stream:
        if not stat.S_ISREG(os.fstat(fd).st_mode):
            raise ValueError(f'{name} 必须是普通文件')
        return stream.read()


def read_optional(directory: Optional[int], name: str) -> Optional[bytes]:
    if directory is None:
        return None
    try:
        return read_file(directory, name)
    except FileNotFoundError:
        return None


def base_state(original: Optional[bytes]) -> str:
    return 'absent' if original is None else hashlib.sha256(original).hexdigest()


def check_base(directory: int, name: str, base: str) -> None:
    if base_state(read_optional(directory, name)) != base:
        raise ValueError(f'{name} 已变化，请保留现场，重新核对')


def apply_edits(original: bytes, changes: bytes) -> bytes:
    """Match all edits against one original. Never replace unrelated bytes."""
    edits = json.loads(changes.decode('utf-8'))
    if not isinstance(edits, list) or not edits:
        raise ValueError('已有草稿时须传入非空的 before/after 修改列表')
    spans = []
    for edit in edits:
        if (not isinstance(edit, dict) or set(edit) != {'before', 'after'} or
                not all(isinstance(value, str) for value in edit.values())):
            raise ValueError('每项修改只含 before 和 after 两个字符串')
        before = edit['before'].encode()
        start = original.find(before)
        if not before or start < 0 or original.find(before, start + 1) >= 0:
            raise ValueError('before 必须在原稿中唯一匹配，请重新核对原文')
        spans.append((start, start + len(before), edit['after'].encode()))
    parts = []
    cursor = 0
    for start, end, after in sorted(spans):
        if start < cursor:
            raise ValueError('修改范围重叠，请合并后重新预演')
        parts.extend((original[cursor:start], after))
        cursor = end
    return b''.join(parts) + original[cursor:]


def indexed_sources(root: Path, target: str) -> Dict[str, str]:
    """Paths are relative to the initiative, even in a nested workspace."""
    entries = git_output(root, 'ls-files', '--stage', '-z', '--', *_LINT_FOLDERS)
    sources = {}
    for entry in entries.split(b'\0'):
        if not entry:
            continue
        metadata, raw_path = entry.split(b'\t', 1)
        path = os.fsdecode(raw_path)
        if path == 'prd/releases/' + target:
            continue
        mode, oid, stage = metadata.split()
        if stage != b'0' or mode not in (b'100644', b'100755'):
            raise ValueError(f'Git 中的 Lint 来源有冲突或不是普通文件：{path}')
        sources[path] = oid.decode('ascii')
    return sources


def lint_inputs(initiative: int, prd: Optional[int], target: str, root: Path,
                preview: bool = False) -> bytes:
    """Bind source names and contents, excluding the derived STATUS and this release."""
    digest = hashlib.sha256()
    index = indexed_sources(root, target) if not preview and in_git(root) else None

    def scan(directory: int, prefix: str) -> None:
        for name in sorted(os.listdir(directory)):
            path = prefix + '/' + name
            if path == 'prd/releases/' + target:
                continue
            mode = os.stat(name, dir_fd=directory, follow_symlinks=False).st_mode
            if stat.S_ISDIR(mode):
                with ExitStack() as stack:
                    scan(open_directory(stack, name, directory), path)
            elif stat.S_ISREG(mode):
                # A crash after link() may leave a private sibling of the frozen copy.
                if prefix == 'prd/releases' and re.fullmatch(r'\.prd-[0-9a-f]{24}', name):
                    continue
                data = read_file(directory, name)
                if index is not None:
                    oid = index.pop(path, None)
                    if oid is None or git_output(root, 'cat-file', 'blob', oid) != data:
                        raise ValueError(f'Git 暂存区缺少 Lint 来源或内容不符：{path}，请先核对，停止发布')
                digest.update(os.fsencode(path) + b'\0')
                digest.update(hashlib.sha256(data).digest())
            else:
                raise ValueError(f'Lint 输入不能是链接或特殊文件：{path}')

    for folder in _LINT_FOLDERS:
        parent = prd if folder == 'prd/releases' else initiative
        if parent is None:
            continue
        with ExitStack() as stack:
            try:
                directory = open_directory(stack, folder.split('/')[-1], parent)
            except FileNotFoundError:
                continue
            scan(directory, folder)
    if index:
        raise ValueError(f'Git 暂存区的 Lint 来源缺少磁盘文件：{min(index)}，停止发布')
    return digest.digest()


def install_file(directory: int, name: str, data: bytes, base: Optional[str] = None,
                 *, before_install: Optional[Callable[[], None]] = None) -> None:
    """Only replace a regular file after rechecking its original contents."""
    tmp = '.prd-' + secrets.token_hex(12)
    replacing = base not in (None, 'absent')
    mode = 0o600 if replacing else 0o666
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL, mode, dir_fd=directory)
    try:
        with os.fdopen(fd, 'wb') as stream:
            stream.write(data)
            if replacing:
                original = os.stat(name, dir_fd=directory, follow_symlinks=False)
                os.fchmod(fd, original.st_mode & 0o777)
        if read_file(directory, tmp) != data:
            raise ValueError('候选文件写入校验失败')
        if base is not None and replacing:
            check_base(directory, name, base)
        if before_install is not None:
            before_install()
        if replacing:
            os.replace(tmp, name, src_dir_fd=directory, dst_dir_fd=directory)
        else:
            os.link(tmp, name, src_dir_fd=directory, dst_dir_fd=directory)
    finally:
        with suppress(FileNotFoundError):
            os.unlink(tmp, dir_fd=directory)


def in_git(directory: Path) -> bool:
    return bool(os.environ.get('GIT_DIR') or os.environ.get('GIT_WORK_TREE') or
                any(os.path.lexists(p / '.git') for p in (directory, *directory.parents)))


def git_output(directory: Path, *args: str) -> bytes:
    result = subprocess.run(['git', '--no-optional-locks', '--no-replace-objects', '--literal-pathspecs', *args],
                            cwd=directory, capture_output=True)
    if result.returncode:
        raise ValueError(f'Git {args[0]} 检查失败，停止发布：{result.stderr.decode(errors="replace").strip()}')
    return result.stdout


def check_stage(directory: Path, *paths: str, before_write: bool = False) -> None:
    """A whole-file add must not discard staged choices or resolve conflicts."""
    entries = git_output(directory, 'status', '--porcelain=v1', '-z', '--no-renames',
                         '--untracked-files=no', '--', *paths)
    for entry in entries.split(b'\0'):
        if not entry:
            continue
        staged, unstaged = entry[:1], entry[1:2]
        if before_write and staged != b' ':
            raise ValueError(f'{os.fsdecode(entry[3:])} 已有暂存改动，停止写入')
        if staged in (b'D', b'U') or (staged != b' ' and unstaged != b' '):
            raise ValueError(f'{os.fsdecode(entry[3:])} 存在部分暂存、暂存删除或冲突，保留现场，停止发布')


def check_regular(directory: int, name: str) -> None:
    with suppress(FileNotFoundError):
        if not stat.S_ISREG(os.stat(name, dir_fd=directory, follow_symlinks=False).st_mode):
            raise ValueError(f'{name} 不是普通文件，禁止经链接或特殊文件写入')


def write_parent(stack: ExitStack, path: Path) -> int:
    parts = workspace_parts(path)
    if not parts:
        raise ValueError('请指定仓内文件')
    directory = open_directory(stack, '.')
    for part in parts[:-1]:
        directory = open_directory(stack, part, directory)
    check_regular(directory, parts[-1])
    return directory


def write_status(path: Path, data: bytes) -> None:
    """Anchor the write itself, even if a link appeared after preflight."""
    if path.name != 'STATUS.md' or not data.strip():
        raise ValueError('请指定 STATUS.md 并传入完整非空内容')
    with ExitStack() as stack:
        directory = write_parent(stack, path)
        original = read_optional(directory, path.name)
        parent = path.absolute().parent
        if in_git(parent):
            check_stage(parent, path.name, before_write=True)
        install_file(directory, path.name, data, base_state(original))


def check_new_release(directory: Path, name: str, merged: bool) -> None:
    if not in_git(directory):
        return
    check_stage(directory, 'current.md', before_write=merged)
    if in_git(directory.parent):
        check_stage(directory, '../STATUS.md', before_write=True)
    path = 'releases/' + name
    if git_output(directory, 'ls-files', '--stage', '--', path):
        raise ValueError(f'{name} 已在 Git 索引中，禁止重新冻结')
    # An unborn branch has no HEAD tree. Other Git failures must stop publication.
    head = subprocess.run(['git', 'rev-parse', '--verify', '--quiet', 'HEAD'],
                          cwd=directory, capture_output=True)
    if head.returncode == 1:
        git_output(directory, 'symbolic-ref', 'HEAD')
        return
    if head.returncode or git_output(directory, 'ls-tree', 'HEAD', '--', path):
        raise ValueError(f'{name} 已在 HEAD 中或历史不可读，禁止重新冻结')
    if git_output(directory, 'log', '-1', '--full-history', '--format=%H', 'HEAD', '--', path):
        raise ValueError(f'{name} 曾在当前分支历史中发布，禁止复用版本号')


def lock_prd(prd: int) -> None:
    import fcntl

    # Serialize cooperating authors without creating a persistent lock file.
    fcntl.flock(prd, fcntl.LOCK_EX | fcntl.LOCK_NB)


def write_draft(stack: ExitStack, initiative: int, prd: Optional[int], root: Path,
                draft: bytes, base: str) -> None:
    def check_target(expected: Optional[bytes] = None) -> None:
        # A directory descriptor still works after a rename. Rewalk the requested path.
        with ExitStack() as check:
            parent, directory = open_workspace(check, root / 'prd/current.md')
            if not os.path.sameopenfile(initiative, parent):
                raise ValueError('主题目录已变化')
            if prd is None:
                if directory is not None:
                    raise ValueError('prd 目录已出现')
                return
            if directory is None or not os.path.sameopenfile(prd, directory):
                raise ValueError('prd 目录已变化')
            if expected is not None and read_file(directory, 'current.md') != expected:
                raise ValueError('current.md 内容已变化')

    draft_parts(draft)
    if prd is None:
        if in_git(root):
            check_stage(root, 'prd/current.md', 'STATUS.md', before_write=True)
        check_target()
        os.mkdir('prd', dir_fd=initiative)
        prd = open_directory(stack, 'prd', initiative)
    lock_prd(prd)
    if in_git(root):
        check_stage(root, 'prd/current.md', 'STATUS.md', before_write=True)
    check_regular(initiative, 'STATUS.md')
    install_file(prd, 'current.md', draft, base, before_install=check_target)
    try:
        check_target(draft)
    except (ValueError, OSError) as error:
        raise ValueError(f'草稿已写入原先打开的 prd 目录，但原路径复核失败：{error}。'
                         '请保留现场，停止更新 STATUS.md') from error


def freeze(stack: ExitStack, initiative: int, prd: int, target: Path, draft: bytes,
           expected: bytes, base: Optional[str], inputs: bytes) -> int:
    lock_prd(prd)
    name = target.name
    check_new_release(target.absolute().parent.parent, name, base is not None)
    check_regular(initiative, 'STATUS.md')
    if inputs != lint_inputs(initiative, prd, name, target.absolute().parents[2]):
        raise ValueError('冻结前 Lint 来源已变化，需重新检查和确认')
    if base is not None:
        check_base(prd, 'current.md', base)
    with suppress(FileExistsError):
        os.mkdir('releases', dir_fd=prd)
    releases = open_directory(stack, 'releases', prd)
    if base is not None:
        with suppress(FileNotFoundError):
            os.stat(name, dir_fd=releases, follow_symlinks=False)
            raise ValueError(f'{name} 已存在，停止写入草稿')
        install_file(prd, 'current.md', draft, base)
    if read_file(prd, 'current.md') != draft:
        raise ValueError('冻结前草稿已变化，停止发布')
    install_file(releases, name, expected)
    return releases


def verify_index(current: Path, draft: bytes, target: Path, expected: bytes) -> str:
    """Read the actual index blobs without applying checkout filters or staging anything."""
    directory = current.absolute().parent
    if not in_git(directory):
        return '非 Git 仓，仅复核磁盘文件'
    for path, data in ((current, draft), (target, expected)):
        relative = path.relative_to(current.parent).as_posix()
        if git_output(directory, 'cat-file', 'blob', ':0:./' + relative) != data:
            raise ValueError(f'Git 暂存区的 {path} 与确认内容不符，请检查换行、过滤器或部分暂存，停止提交')
    return '草稿与冻结版的 Git 暂存内容均已核对'


def snapshot_output(data: Optional[bytes], token: str, show: bool) -> str:
    if show and data is not None:
        sys.stdout.buffer.write(data + b'\n' + token.encode('ascii') + b'\n')
        return ''
    return token


def run(args: argparse.Namespace) -> str:
    if args.action == 'write-status':
        write_status(args.path, sys.stdin.buffer.read())
        return f'OK 已更新 {args.path}'
    if args.action == 'check-stage':
        if args.before_write:
            for path in map(Path, args.paths):
                with ExitStack() as stack:
                    if path.name == 'current.md' and path.absolute().parent.name == 'prd':
                        _, prd = open_workspace(stack, path)
                        if prd is not None:
                            check_regular(prd, path.name)
                    else:
                        write_parent(stack, path)
            if not in_git(Path.cwd()):
                return 'OK 已检查写入路径，非 Git 仓跳过暂存检查'
        check_stage(Path.cwd(), *args.paths, before_write=args.before_write)
        return 'OK 未发现部分暂存、暂存删除或冲突'
    if args.action == 'compare':
        current = split_prd(args.current.read_bytes())[1]
        frozen = split_prd(args.release.read_bytes())[1]
        return 'release' if current == frozen else 'current'

    base = getattr(args, 'base', None)
    changes = sys.stdin.buffer.read() if base is not None else b''
    root = args.current.absolute().parent.parent
    with ExitStack() as stack:
        initiative, prd = open_workspace(stack, args.current)
        original = read_optional(prd, 'current.md')
        if args.action == 'base':
            return snapshot_output(original, base_state(original), args.show)
        check_regular(initiative, 'STATUS.md')
        if base is not None:
            if base != base_state(original):
                raise ValueError('预演后原草稿已变化，请保留现场，重新预演和确认')
            draft = changes if original is None else apply_edits(original, changes)
        elif original is None:
            raise ValueError('缺少草稿，首次合并发布需确认 absent')
        else:
            draft = original
        if args.action == 'write-draft':
            write_draft(stack, initiative, prd, root, draft, base)
            return f'OK 已更新 {args.current}'
        name = f'v{args.version}.md'
        preview = args.action == 'snapshot' and args.show
        inputs = lint_inputs(initiative, prd, name, root, preview)
        digest, expected = release_plan(draft, args, inputs)
        if args.action == 'snapshot':
            return snapshot_output(draft, digest, args.show)
        if digest != args.digest:
            raise ValueError('草稿、发布参数或 Lint 来源与确认前快照不符，需重新检查和确认')
        if prd is None:
            os.mkdir('prd', dir_fd=initiative)
            prd = open_directory(stack, 'prd', initiative)
        target = args.current.parent / 'releases' / name
        if args.action == 'freeze':
            releases = freeze(stack, initiative, prd, target, draft, expected, base, inputs)
        else:
            releases = open_directory(stack, 'releases', prd)
        if read_file(prd, 'current.md') != draft:
            raise ValueError('校验期间草稿变化，请核对冻结文件并停止提交')
        if read_file(releases, name) != expected:
            raise ValueError(f'{target} 与确认稿或发布头不符，停止提交')
        if inputs != lint_inputs(initiative, prd, name, root):
            raise ValueError('复核期间 Lint 来源已变化，保留现场并停止提交')
        result = f'OK {target} 发布头正确，正文与确认稿逐字节一致'
        if args.action == 'verify':
            return result + '，' + verify_index(args.current, draft, target, expected)
        return result


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest='action', required=True)
    status = commands.add_parser('write-status', help='从标准输入安全更新已确认动作的 STATUS.md')
    status.add_argument('path', type=Path)
    stage = commands.add_parser('check-stage', help='Git 暂存前检查指定路径，保留用户的暂存选择')
    stage.add_argument('--before-write', action='store_true', help='改写文件前，连完整暂存的改动也必须保留')
    stage.add_argument('paths', nargs='+')
    write = commands.add_parser('write-draft', help='从标准输入应用已确认的修改或写入首稿')
    write.add_argument('current', type=Path)
    write.add_argument('--base', required=True, help='原稿指纹或 absent')
    base = commands.add_parser('base', help='合成或合并预演前只读记录原草稿指纹或 absent')
    base.add_argument('current', type=Path)
    base.add_argument('--show', action='store_true', help='同一次读取输出原稿及其指纹，无稿时仅输出 absent')
    compare = commands.add_parser('compare', help='只读，输出阅读稿底稿 current 或 release')
    compare.add_argument('current', type=Path)
    compare.add_argument('release', type=Path)
    for name, help_text in [('snapshot', '确认前为完整草稿和发布参数取指纹'),
                            ('freeze', '确认后新建冻结版'), ('verify', '只读，复核磁盘及 Git 暂存内容')]:
        command = commands.add_parser(name, help=help_text)
        command.add_argument('current', type=Path, help='消费仓内的 prd/current.md 路径')
        command.add_argument('version', metavar='X.Y')
        command.add_argument('day', metavar='YYYY-MM-DD')
        command.add_argument('round', type=int)
        if name == 'snapshot':
            command.add_argument('--show', action='store_true', help='预览磁盘稿及指纹，确认前须去掉此选项核对 Git 来源')
        else:
            command.add_argument('digest', help='确认前 snapshot 的输出')
        if name in ('snapshot', 'freeze'):
            command.add_argument('--base', help='合并确认时传原稿指纹，标准输入传 JSON 修改列表，absent 时传完整首稿')
    try:
        result = run(parser.parse_args())
        if result:
            print(result)
    except (ValueError, OSError) as error:
        print(f'PRD: {error}', file=sys.stderr)
        return 1
    return 0


if __name__ == '__main__':
    sys.exit(main())
