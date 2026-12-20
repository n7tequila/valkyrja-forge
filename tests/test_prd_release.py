"""Exercise the PRD release CLI against a temporary initiative."""
import hashlib
import importlib.util
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

SKILL = Path(__file__).resolve().parents[1] / 'valk/skills/valkyrja-prd'
TOOL = SKILL / 'tools/prd_release.py'
RELEASE = ('1.2', '2026-12-20', '2')
HEADER = b'---\ninitiative: rec\nversion: 1.1-draft\nround: 2\ndate: 2026-09-01\ndomain: REC\n---\n'
BODY = '\n# PRD: 录音\n\n## REQ-REC-001\n\n保留 v1.1-draft。\n---\nversion: 原文  \n'.encode()


def edit(before, after):
    return json.dumps([{'before': before.decode(), 'after': after.decode()}]).encode()


class ReleaseTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.prd = Path(tmp.name).resolve() / 'prd'
        self.prd.mkdir()
        self.current = self.prd / 'current.md'
        self.release = self.prd / 'releases/v1.2.md'
        self.current.write_bytes(HEADER + BODY)

    def cli(self, *args, stdin=b'', success=True, cwd=None):
        result = subprocess.run([sys.executable, str(TOOL), *args], input=stdin,
                                cwd=cwd or self.prd, capture_output=True)
        self.assertEqual(result.returncode, 0 if success else 1, result.stderr.decode())
        return result.stdout.decode().strip()

    def freeze_args(self):
        return ['current.md', *RELEASE, self.cli('snapshot', 'current.md', *RELEASE)]

    def test_lint_sources_must_be_in_the_release_commit(self):
        self.git('init', '-q')
        self.git('add', 'prd')
        self.commit_fixture()
        dec = self.prd.parent / 'decisions/DEC 录音.md'
        dec.parent.mkdir()
        dec.write_bytes(b'accepted\n')
        args = ['current.md', *RELEASE]
        token = self.cli('snapshot', *args, '--show').splitlines()[-1]
        self.cli('snapshot', *args, success=False)
        self.cli('freeze', *args, token, success=False)
        self.assertFalse(self.release.parent.exists())
        self.assertEqual(self.git('ls-files', '--', 'decisions'), b'')
        self.git('add', 'decisions')
        self.assertEqual(self.cli('snapshot', *args), token)
        self.cli('freeze', *args, token)
        self.git('add', 'prd')
        self.cli('verify', *args, token)
        dec.write_bytes(b'other')
        self.git('add', 'decisions')
        dec.write_bytes(b'accepted\n')
        self.cli('verify', *args, token, success=False)
        self.git('add', 'decisions')
        self.cli('verify', *args, token)
        self.commit_fixture()
        self.assertEqual(self.git('show', 'HEAD:decisions/DEC 录音.md'), dec.read_bytes())

    def test_index_only_source_prevents_merged_write(self):
        self.git('init', '-q')
        base = self.cli('base', 'current.md')
        delta = edit(b'001', b'002')
        args = ['current.md', *RELEASE]
        token = self.cli('snapshot', *args, '--base', base, stdin=delta)
        source = self.prd.parent / 'discussions/DISC-001.md'
        source.parent.mkdir()
        source.write_bytes(b'blocking')
        self.git('add', 'discussions')
        source.unlink()
        self.cli('freeze', *args, token, '--base', base, stdin=delta, success=False)
        self.assertEqual(self.current.read_bytes(), HEADER + BODY)
        self.assertFalse(self.release.parent.exists())

    def test_freeze_residue_does_not_invalidate_recovery(self):
        self.git('init', '-q')
        args = self.freeze_args()
        self.cli('freeze', *args)
        self.git('add', 'prd')
        residue = self.release.parent / ('.prd-' + 'a' * 24)
        os.link(self.release, residue)
        self.cli('verify', *args)
        self.assertTrue(residue.samefile(self.release))
        (self.release.parent / '.prd-other').write_bytes(b'user file')
        self.cli('verify', *args, success=False)

    def test_write_draft_checks_base_and_supports_first_draft(self):
        root = self.prd.parent
        self.current.unlink()
        self.prd.rmdir()
        args = ['write-draft', 'prd/current.md', '--base']
        self.cli(*args, 'absent', stdin=HEADER + BODY, cwd=root)
        self.cli(*args, 'absent', stdin=HEADER + BODY, cwd=root, success=False)
        base = self.cli('base', 'current.md')
        self.cli(*args, base, stdin=edit(b'001', b'002'), cwd=root)
        self.cli(*args, base, stdin=edit(b'002', b'003'), cwd=root, success=False)
        self.assertEqual(self.current.read_bytes(), HEADER + BODY.replace(b'001', b'002'))
        self.assertFalse(self.release.parent.exists())

    def test_write_draft_rechecks_directory_after_preflight(self):
        root = self.prd.parent
        base = self.cli('base', 'current.md')
        self.cli('check-stage', '--before-write', 'prd/current.md', 'STATUS.md', cwd=root)
        other = root / 'other'
        self.prd.rename(other)
        self.prd.symlink_to(other, target_is_directory=True)
        self.cli('write-draft', 'prd/current.md', '--base', base, cwd=root,
                 stdin=edit(b'001', b'002'), success=False)
        self.assertEqual((other / 'current.md').read_bytes(), HEADER + BODY)

    def draft_interruption(self, step, interrupt, first=False):
        spec = importlib.util.spec_from_file_location('prd_release', TOOL)
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        original = getattr(tool, step)

        def interrupted(*args, **kwargs):
            result = original(*args, **kwargs)
            interrupt()
            return result

        root = self.prd.parent
        status = root / 'STATUS.md'
        status.write_bytes(b'round 2')
        self.git('init', '-q')
        if first and self.current.exists():
            self.current.unlink()
        base = self.cli('base', 'prd/current.md', cwd=root)
        argv = [str(TOOL), 'write-draft', 'prd/current.md', '--base', base]
        self.addCleanup(os.chdir, Path.cwd())
        os.chdir(root)
        with patch.object(tool, step, interrupted), patch.object(sys, 'argv', argv), \
                patch.object(sys, 'stdin') as stream, patch.object(sys, 'stderr', io.StringIO()) as error, \
                patch.object(sys, 'stdout', io.StringIO()) as output:
            stream.buffer = io.BytesIO(HEADER + BODY if first else edit(b'001', b'002'))
            self.assertEqual(tool.main(), 1, output.getvalue())
            self.assertEqual(output.getvalue(), '')
        self.assertEqual(status.read_bytes(), b'round 2')
        self.assertEqual(self.git('ls-files', '--stage'), b'')
        return error.getvalue()

    def move_draft_directory(self):
        self.prd.rename(self.prd.parent / 'moved')
        self.prd.mkdir()

    def test_write_draft_detects_move_before_replace(self):
        def move():
            self.move_draft_directory()
            self.current.write_bytes(HEADER + BODY)

        self.draft_interruption('check_base', move)
        moved = self.prd.parent / 'moved'
        self.assertEqual(self.current.read_bytes(), HEADER + BODY)
        self.assertEqual((moved / 'current.md').read_bytes(), HEADER + BODY)
        self.assertEqual(list(moved.glob('.prd-*')), [])

    def test_write_draft_detects_move_before_first_link(self):
        self.draft_interruption('check_stage', self.move_draft_directory, first=True)
        self.assertFalse(self.current.exists())
        self.assertEqual(list((self.prd.parent / 'moved').iterdir()), [])

    def test_write_draft_preserves_directory_created_during_initial_check(self):
        self.current.unlink()
        self.prd.rmdir()
        self.assertIn('目录已出现', self.draft_interruption('check_stage', self.prd.mkdir, first=True))
        self.assertEqual(list(self.prd.iterdir()), [])

    def test_write_draft_detects_move_after_replace_even_with_identical_bytes(self):
        edited = HEADER + BODY.replace(b'001', b'002')

        def move():
            self.move_draft_directory()
            self.current.write_bytes(edited)

        self.assertIn('STATUS.md', self.draft_interruption('install_file', move))
        self.assertEqual((self.prd.parent / 'moved/current.md').read_bytes(), edited)
        self.assertEqual(self.current.read_bytes(), edited)

    def test_write_draft_detects_content_drift_after_replace(self):
        def change():
            self.current.write_bytes(b'concurrent edit')

        self.assertIn('STATUS.md', self.draft_interruption('install_file', change))
        self.assertEqual(self.current.read_bytes(), b'concurrent edit')

    def test_write_draft_rechecks_both_stages_after_preflight(self):
        root = self.prd.parent
        self.git('init', '-q')
        (root / 'STATUS.md').write_bytes(b'round 2')
        for path in ('prd/current.md', 'STATUS.md'):
            with self.subTest(path=path):
                base = self.cli('base', 'current.md')
                self.cli('check-stage', '--before-write', 'prd/current.md', 'STATUS.md', cwd=root)
                self.git('add', path)
                index = self.git('ls-files', '--stage')
                self.cli('write-draft', 'prd/current.md', '--base', base, cwd=root,
                         stdin=edit(b'001', b'002'), success=False)
                self.assertEqual(self.current.read_bytes(), HEADER + BODY)
                self.assertEqual(self.git('ls-files', '--stage'), index)
                self.commit_fixture()

    def test_merged_edits_use_the_same_original_as_base(self):
        stale = self.current.read_bytes()
        actual = stale + b'new user edit\r\n'
        self.current.write_bytes(actual)
        output = subprocess.check_output([sys.executable, TOOL, 'base', 'current.md', '--show'],
                                         cwd=self.prd)
        original, token, _ = output.rsplit(b'\n', 2)
        self.assertEqual(original, actual)
        base = token.decode()
        self.assertEqual(base, hashlib.sha256(actual).hexdigest())
        change = edit(b'REQ-REC-001', b'REQ-REC-001 [DEPRECATED]')
        args = ['current.md', *RELEASE]
        digest = self.cli('snapshot', *args, '--base', base, stdin=change)
        self.cli('freeze', *args, digest, '--base', base, stdin=stale + b'delta', success=False)
        self.assertEqual(self.current.read_bytes(), actual)
        self.cli('freeze', *args, digest, '--base', base, stdin=change)
        expected = actual.replace(b'001', b'001 [DEPRECATED]')
        self.assertEqual(self.current.read_bytes(), expected)
        self.assertTrue(self.release.read_bytes().endswith(expected[len(HEADER):]))
        self.cli('verify', *args, digest)

    def test_preview_rejects_missing_ambiguous_or_overlapping_original_text(self):
        base = self.cli('base', 'current.md')
        for change in (edit(b'gone', b'x'), edit(b'---', b'x'), edit(b'', b'x'),
                       b'[{"before":"REC-001","after":"a"},{"before":"001","after":"b"}]',
                       b'not json', b'[{}]', b'[]', b'{"before":"001","after":"002"}'):
            with self.subTest(change=change):
                self.cli('snapshot', 'current.md', *RELEASE, '--base', base,
                         stdin=change, success=False)
                self.assertEqual(self.current.read_bytes(), HEADER + BODY)

    def test_new_blocking_discussion_invalidates_confirmation_before_freeze(self):
        args = self.freeze_args()
        disc = self.prd.parent / 'discussions/DISC-REC-001.md'
        disc.parent.mkdir()
        disc.write_bytes(b'### Q-REC-001 [blocking]\nStatus: open\n')
        self.cli('freeze', *args, success=False)
        self.assertFalse(self.release.parent.exists())
        self.assertNotEqual(args[-1], self.freeze_args()[-1])

    def test_merged_decision_change_blocks_write_and_recheck(self):
        dec = self.prd.parent / 'decisions/DEC-REC-001.md'
        dec.parent.mkdir()
        dec.write_bytes(b'round: 2\n')
        base = self.cli('base', 'current.md')
        change = edit(b'001', b'001 [DEPRECATED]')
        digest = self.cli('snapshot', 'current.md', *RELEASE, '--base', base, stdin=change)
        args = ['current.md', *RELEASE, digest]
        dec.write_bytes(b'round: 2\nnew obligation')
        self.cli('freeze', *args, '--base', base, stdin=change, success=False)
        self.assertEqual(self.current.read_bytes(), HEADER + BODY)
        self.assertFalse(self.release.exists())
        dec.write_bytes(b'round: 2\n')
        self.cli('freeze', *args, '--base', base, stdin=change)
        (self.prd.parent / 'STATUS.md').write_bytes(b'updated cache')
        self.cli('verify', *args)
        dec.unlink()
        self.cli('verify', *args, success=False)

    def test_sources_are_scoped_and_cannot_follow_links(self):
        root = self.prd.parent
        req = root / 'requirements/RN-REC-001.md'
        req.parent.mkdir()
        req.write_bytes(b'original')
        self.release.parent.mkdir()
        previous = self.release.parent / 'v1.1.md'
        previous.write_bytes(b'previous')
        args = self.freeze_args()
        (root / 'notes.md').write_bytes(b'unrelated')
        self.assertEqual(self.freeze_args(), args)
        req.rename(req.with_name('RN-REC-002.md'))
        self.cli('freeze', *args, success=False)
        req.with_name('RN-REC-002.md').rename(req)
        previous.write_bytes(b'different')
        self.cli('freeze', *args, success=False)
        previous.write_bytes(b'previous')
        (req.parent / 'linked.md').symlink_to(req)
        self.cli('snapshot', 'current.md', *RELEASE, success=False)
        self.assertFalse(self.release.exists())

    def test_first_preview_checks_sources_before_creating_missing_prd(self):
        root = self.prd.parent
        self.current.unlink()
        self.prd.rmdir()
        args = ['prd/current.md', *RELEASE]
        preview = HEADER + BODY
        token = self.cli('snapshot', *args, '--base', 'absent', stdin=preview, cwd=root)
        memo = root / 'tech-memos/nested/TM-REC-001.md'
        memo.parent.mkdir(parents=True)
        memo.write_bytes(b'new source')
        self.cli('freeze', *args, token, '--base', 'absent', stdin=preview, cwd=root, success=False)
        self.assertFalse(self.prd.exists())

    def test_preview_multiple_edits_use_original_offsets_in_any_order(self):
        original = HEADER + BODY
        changes = json.dumps([{'before': '001', 'after': '001 [DEPRECATED]'},
                              {'before': '录音', 'after': '会议录音'}]).encode()
        base = self.cli('base', 'current.md')
        args = ['current.md', *RELEASE]
        output = subprocess.check_output([sys.executable, TOOL, 'snapshot', *args, '--base',
                                          base, '--show'], input=changes, cwd=self.prd)
        preview, token, _ = output.rsplit(b'\n', 2)
        self.assertEqual(preview, original.replace(b'001', b'001 [DEPRECATED]').replace(
            '录音'.encode(), '会议录音'.encode()))
        self.assertEqual(self.current.read_bytes(), original)
        self.cli('freeze', *args, token.decode(), '--base', base, stdin=changes)
        self.assertEqual(self.current.read_bytes(), preview)
        self.cli('verify', *args, token.decode())

    def commit_fixture(self):
        self.git('-c', 'user.name=Test', '-c', 'user.email=test@example.invalid',
                 '-c', 'commit.gpgsign=false', '-c', 'core.hooksPath=/dev/null',
                 'commit', '-qm', 'fixture')

    def test_git_refuses_missing_release_tracked_in_index_or_head(self):
        self.git('init', '-q')
        self.release.parent.mkdir()
        self.release.write_bytes(b'published')
        self.git('add', '--', 'prd')
        self.release.unlink()
        preview = edit(b'001', b'001 approved')
        base = self.cli('base', 'current.md')
        token = self.cli('snapshot', 'current.md', *RELEASE, '--base', base, stdin=preview)
        for state in ('index only', 'HEAD and index', 'HEAD only'):
            with self.subTest(state=state):
                if state == 'HEAD and index':
                    self.commit_fixture()
                if state == 'HEAD only':
                    self.git('rm', '--cached', '--', 'prd/releases/v1.2.md')
                self.cli('freeze', *self.freeze_args(), success=False)
                self.cli('freeze', 'current.md', *RELEASE, token, '--base', base,
                         stdin=preview, success=False)
                self.assertFalse(self.release.exists())
                self.assertEqual(self.current.read_bytes(), HEADER + BODY)

        self.commit_fixture()  # The deletion is committed too.
        self.cli('freeze', *self.freeze_args(), success=False)
        self.assertFalse(self.release.exists())

    def test_staged_paths_are_protected_before_the_tool_or_host_rewrites_them(self):
        self.git('init', '-q')
        self.git('add', '--', 'prd/current.md')
        preview = edit(b'001', b'001 approved')
        base = self.cli('base', 'current.md')
        token = self.cli('snapshot', 'current.md', *RELEASE, '--base', base, stdin=preview)
        self.cli('freeze', 'current.md', *RELEASE, token, '--base', base,
                 stdin=preview, success=False)
        self.assertEqual(self.current.read_bytes(), HEADER + BODY)
        self.assertFalse(self.release.exists())
        self.commit_fixture()
        status = self.prd.parent / 'STATUS.md'
        status.write_bytes(b'round 2')
        self.git('add', '--', 'STATUS.md')
        self.cli('check-stage', '--before-write', 'STATUS.md', cwd=self.prd.parent, success=False)
        self.cli('freeze', *self.freeze_args(), success=False)
        self.assertFalse(self.release.exists())
        self.assertEqual(self.git('show', ':STATUS.md'), status.read_bytes())

    def test_lint_reads_the_exact_snapshot_and_drift_blocks_freeze(self):
        draft = (HEADER + BODY).replace(b'\n', b'\r\n')
        self.current.write_bytes(draft)
        output = subprocess.check_output([sys.executable, TOOL, 'snapshot', 'current.md',
                                          *RELEASE, '--show'], cwd=self.prd)
        lint_input, digest, trailing = output.rsplit(b'\n', 2)
        self.assertFalse(trailing)
        self.assertEqual(lint_input, draft)
        self.assertEqual(digest.decode(), self.cli('snapshot', 'current.md', *RELEASE))
        self.current.write_bytes(draft + b'\n### Q-REC-001 [blocking]\nStatus: open\n')
        self.assertNotEqual(digest.decode(), self.cli('snapshot', 'current.md', *RELEASE))
        self.cli('freeze', 'current.md', *RELEASE, digest.decode(), success=False)
        self.assertFalse(self.release.exists())

    def test_status_link_blocks_freeze_and_status_write_even_if_tracked(self):
        root = self.prd.parent
        status = root / 'STATUS.md'
        target = root / 'unrelated.md'
        target.write_bytes(b'keep')
        approved = self.freeze_args()
        status.symlink_to(target)
        for tracked in (False, True):
            with self.subTest(tracked=tracked):
                if tracked:
                    self.git('init', '-q')
                    self.git('add', '--', '.')
                    self.commit_fixture()
                self.cli('check-stage', '--before-write', 'STATUS.md', cwd=root, success=False)
                self.cli('snapshot', 'current.md', *RELEASE, success=False)
                self.cli('freeze', *approved, success=False)
                self.cli('write-status', 'STATUS.md', stdin=b'new', cwd=root, success=False)
                self.assertTrue(status.is_symlink())
                self.assertEqual(target.read_bytes(), b'keep')
                self.assertFalse(self.release.parent.exists())

    def test_status_write_rechecks_link_after_freeze_and_rejects_linked_parents(self):
        root = self.prd.parent
        status = root / 'STATUS.md'
        status.write_bytes(b'old')
        self.cli('freeze', *self.freeze_args())
        self.cli('check-stage', '--before-write', 'STATUS.md', cwd=root)
        status.unlink()
        status.symlink_to('missing')
        self.cli('write-status', 'STATUS.md', cwd=root, stdin=b'new', success=False)
        self.assertFalse((root / 'missing').exists())
        (root / 'alias').symlink_to(root, target_is_directory=True)
        status.unlink()
        self.cli('write-status', 'alias/STATUS.md', cwd=root, stdin=b'new', success=False)
        self.cli('write-status', '../STATUS.md', cwd=root, stdin=b'new', success=False)
        self.cli('write-status', 'other.md', cwd=root, stdin=b'new', success=False)
        self.assertFalse(status.exists())

    def test_first_synthesis_preflight_creates_nothing_and_skips_no_link(self):
        root = self.prd.parent
        self.current.unlink()
        self.prd.rmdir()
        self.git('init', '-q')
        args = ['check-stage', '--before-write', 'prd/current.md', 'STATUS.md']
        self.cli(*args, cwd=root)
        self.assertFalse(self.prd.exists())
        self.assertFalse((root / 'STATUS.md').exists())
        self.prd.symlink_to(root, target_is_directory=True)
        self.cli(*args, cwd=root, success=False)

    def test_status_create_replace_and_protect_staged_update(self):
        root = self.prd.parent
        status = root / 'STATUS.md'
        self.cli('write-status', 'STATUS.md', cwd=root, stdin=b'round 1\n')
        self.assertEqual(status.read_bytes(), b'round 1\n')
        status.chmod(0o640)
        self.git('init', '-q')
        self.git('add', '--', '.')
        self.commit_fixture()
        self.cli('write-status', 'STATUS.md', cwd=root, stdin=b'round 2\n')
        self.assertEqual(status.stat().st_mode & 0o777, 0o640)
        self.cli('write-status', 'STATUS.md', cwd=root, stdin=b' ', success=False)
        self.git('add', '--', 'STATUS.md')
        self.cli('write-status', 'STATUS.md', cwd=root, stdin=b'round 3\n', success=False)
        self.assertEqual(status.read_bytes(), b'round 2\n')
        self.assertEqual(self.git('show', ':STATUS.md'), b'round 2\n')

    def test_synthesis_preflight_checks_both_files_before_either_write(self):
        root = self.prd.parent
        status = root / 'STATUS.md'
        status.write_bytes(b'drafting')
        args = ['check-stage', '--before-write', 'prd/current.md', 'STATUS.md']
        self.cli(*args, cwd=root)
        self.git('init', '-q')
        self.git('add', '--', '.')
        self.commit_fixture()
        for file in (self.current, status):
            with self.subTest(file=file.name):
                self.cli(*args, cwd=root)
                file.write_bytes(file.read_bytes() + b' user')
                self.git('add', '--', file)
                before = self.current.read_bytes(), status.read_bytes(), self.git('diff', '--cached')
                self.cli(*args, cwd=root, success=False)
                self.assertEqual(before, (self.current.read_bytes(), status.read_bytes(),
                                          self.git('diff', '--cached')))
                self.commit_fixture()

    def git(self, *args):
        return subprocess.run(['git', *args], cwd=self.prd.parent, check=True,
                              capture_output=True).stdout

    def test_confirmation_cannot_authorize_another_version(self):
        args = self.freeze_args()
        args[1] = '9.9'
        self.cli('freeze', *args, success=False)
        self.assertFalse(self.release.parent.exists())

    def test_partial_staging_blocks_freeze_and_pre_add_checks(self):
        self.git('init', '-q')
        status = self.prd.parent / 'STATUS.md'
        status.write_bytes(b'round 2')
        self.git('add', '--', '.')
        self.commit_fixture()
        for path in (self.current, status):
            with self.subTest(file=path.name):
                original = path.read_bytes()
                path.write_bytes(original + b' A')
                self.git('add', '--', path)
                self.cli('check-stage', path, cwd=self.prd.parent)
                path.write_bytes(original + b' A B')
                self.cli('check-stage', path, cwd=self.prd.parent, success=False)
                self.cli('freeze', *self.freeze_args(), success=False)
                self.assertFalse(self.release.exists())
                relative = str(path.relative_to(self.prd.parent))
                self.assertEqual(self.git('show', ':' + relative), original + b' A')
                self.assertEqual(path.read_bytes(), original + b' A B')
                path.write_bytes(original)
                self.git('add', '--', path)
        self.cli('freeze', *self.freeze_args())
        self.git('add', '--', self.release)
        self.release.write_bytes(b'changed')
        self.cli('check-stage', self.current, self.release, cwd=self.prd.parent, success=False)

    def test_first_merged_release_without_prd_directory(self):
        root = self.prd.parent
        self.git('init', '-q')
        self.current.unlink()
        self.prd.rmdir()
        path = 'prd/current.md'
        self.cli('base', 'missing/prd/current.md', success=False, cwd=root)
        self.assertEqual(self.cli('base', path, cwd=root), 'absent')
        self.assertFalse(self.prd.exists())
        preview = HEADER + BODY
        token = self.cli('snapshot', path, *RELEASE, '--base', 'absent', stdin=preview, cwd=root)
        args = [path, *RELEASE, token]
        self.cli('freeze', *args, '--base', 'absent', stdin=preview + b'x', cwd=root, success=False)
        self.assertFalse(self.prd.exists())
        self.cli('freeze', *args, '--base', 'absent', stdin=preview, cwd=root)
        self.git('add', '--', 'prd')
        self.cli('verify', *args, cwd=root)
        self.assertEqual(self.current.read_bytes(), preview)

    def test_resume_after_merged_draft_installed_but_release_link_failed(self):
        spec = importlib.util.spec_from_file_location('prd_release', TOOL)
        tool = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(tool)
        preview = HEADER + BODY + b'approved'
        changes = edit(BODY, BODY + b'approved')
        base = self.cli('base', 'current.md')
        digest = self.cli('snapshot', 'current.md', *RELEASE, '--base', base, stdin=changes)
        args = ['current.md', *RELEASE, digest]
        argv = [str(TOOL), 'freeze', *args, '--base', base]
        original_dir = Path.cwd()
        try:
            os.chdir(self.prd)
            with patch.object(sys, 'argv', argv), patch.object(sys, 'stdin') as stream, \
                    patch.object(sys, 'stderr', io.StringIO()), \
                    patch.object(tool.os, 'link', side_effect=OSError('disk full')):
                stream.buffer = io.BytesIO(changes)
                self.assertEqual(tool.main(), 1)
        finally:
            os.chdir(original_dir)
        self.assertEqual(self.current.read_bytes(), preview)
        self.assertFalse(self.release.exists())
        self.current.write_bytes(preview + b'edit')
        self.cli('freeze', *args, success=False)
        self.current.write_bytes(preview)
        inode = self.current.stat().st_ino
        self.cli('freeze', *args)
        self.assertEqual(self.current.stat().st_ino, inode)
        self.cli('verify', *args)

    def test_snapshot_rejects_invalid_release_parameters_before_confirmation(self):
        for index, bad in ((0, '1.x'), (1, '2026-02-30'), (2, '3')):
            params = list(RELEASE)
            params[index] = bad
            self.cli('snapshot', 'current.md', *params, success=False)
            self.cli('snapshot', 'current.md', *params, '--base', self.cli('base', 'current.md'),
                     stdin=edit(b'001', b'001 changed'), success=False)

    def test_merged_confirmation_binds_version_and_date_before_any_write(self):
        original = self.current.read_bytes()
        preview = edit(b'001', b'001 approved delta')
        base = self.cli('base', 'current.md')
        digest = self.cli('snapshot', 'current.md', *RELEASE, '--base', base, stdin=preview)
        for params in (('9.9', RELEASE[1], '2'), ('1.2', '2026-12-21', '2')):
            self.assertNotEqual(digest, self.cli('snapshot', 'current.md', *params, '--base', base, stdin=preview))
            self.cli('freeze', 'current.md', *params, digest, '--base', base,
                     stdin=preview, success=False)
        self.cli('freeze', 'current.md', *RELEASE, hashlib.sha256(original).hexdigest(),
                 '--base', base, stdin=preview, success=False)
        self.assertEqual(self.current.read_bytes(), original)
        self.assertFalse(self.release.parent.exists())

    def test_git_verification_requires_both_index_entries_and_checks_draft_bytes(self):
        self.git('init', '-q')
        args = self.freeze_args()
        self.cli('freeze', *args)
        self.cli('verify', *args, success=False)
        self.git('add', '--', 'prd/releases/v1.2.md')
        self.cli('verify', *args, success=False)
        self.current.write_bytes(HEADER + BODY + b'partial staging')
        self.git('add', '--', 'prd/current.md')
        self.current.write_bytes(HEADER + BODY)
        self.cli('verify', *args, success=False)
        self.git('add', '--', 'prd/current.md')
        self.assertIn('Git 暂存', self.cli('verify', *args))
        self.cli('verify', self.current, *args[1:], cwd=self.prd.parent)

    def test_git_verification_supports_separate_git_dir_and_spaces(self):
        self.git('init', '-q', '--separate-git-dir', 'metadata')
        repo = self.prd.parent
        nested = repo / 'docs' / '产品 A'
        nested.mkdir(parents=True)
        self.prd.rename(nested / 'prd')
        path = 'docs/产品 A/prd/current.md'
        digest = self.cli('snapshot', path, *RELEASE, cwd=repo)
        self.cli('freeze', path, *RELEASE, digest, cwd=repo)
        self.git('add', '--', 'docs')
        self.assertIn('Git 暂存', self.cli('verify', path, *RELEASE, digest, cwd=repo))

    def test_git_normalization_of_frozen_body_blocks_commit(self):
        self.git('init', '-q')
        self.git('config', 'core.safecrlf', 'false')
        (self.prd.parent / '.gitattributes').write_text(
            'prd/current.md -text\nprd/releases/*.md text eol=lf\n')
        self.current.write_bytes((HEADER + BODY).replace(b'\n', b'\r\n'))
        args = self.freeze_args()
        self.cli('freeze', *args)
        self.git('add', '--', 'prd')
        staged = self.git('show', ':prd/releases/v1.2.md')
        self.assertEqual(staged, self.release.read_bytes().replace(b'\r\n', b'\n'))
        self.assertNotEqual(staged, self.release.read_bytes())
        self.cli('verify', *args, success=False)
        self.assertEqual(self.git('show', ':prd/releases/v1.2.md'), staged)

    def test_template_and_round_trip(self):
        self.assertEqual([s for s in (SKILL / 'templates/prd.md').read_text().splitlines()
                          if s.startswith('# ')], ['# PRD: <产品/功能名称>'])
        for ending in (b'\n', b'\r\n'):
            with self.subTest(ending=ending):
                draft = (HEADER + BODY).replace(b'\n', ending)
                self.current.write_bytes(draft)
                args = self.freeze_args()
                self.assertNotEqual(args[-1], hashlib.sha256(draft).hexdigest())
                self.assertEqual(self.cli('snapshot', 'current.md', *RELEASE, '--base',
                                          self.cli('base', 'current.md'), stdin=edit(b'001', b'001')), args[-1])
                self.cli('freeze', *args)
                self.cli('verify', *args)
                self.assertEqual(self.current.read_bytes(), draft)
                expected = draft.replace(b'version: 1.1-draft', b'version: 1.2', 1)
                self.assertEqual(self.release.read_bytes(), expected.replace(b'09-01', b'12-20'))
                self.assertEqual(self.cli('compare', self.current, self.release), 'release')
                self.release.unlink()

    def test_legacy_title_requires_review_but_view_reads_it_verbatim(self):
        legacy = (HEADER + BODY).replace(b'\n\n##', b' v1.1-draft\n\n##')
        self.current.write_bytes(legacy)
        self.cli('snapshot', 'current.md', *RELEASE, success=False)
        self.assertEqual(self.current.read_bytes(), legacy)
        self.release.parent.mkdir()
        self.release.write_bytes(legacy.replace(b' v1.1-draft\n', b' v1.1\n', 1))
        self.assertEqual(self.cli('compare', self.current, self.release), 'current')
        self.assertIn(b' v1.1\n', self.release.read_bytes())

    def test_changed_after_confirmation(self):
        args = self.freeze_args()
        self.current.write_bytes(HEADER + BODY + b' ')
        self.cli('freeze', *args, success=False)
        self.assertFalse(self.release.exists())

    def test_stale_version_from_previous_release_is_not_frozen(self):
        for suffix in (b' v1.0', ' v1.1 草稿'.encode()):
            with self.subTest(suffix=suffix):
                self.current.write_bytes((HEADER + BODY).replace(b'\n\n##', suffix + b'\n\n##'))
                self.cli('snapshot', 'current.md', *RELEASE, success=False)
                self.assertFalse(self.release.exists())

    def test_attached_and_parenthesized_title_versions_require_review(self):
        for title in ('录音v1.0', '录音（v1.1-draft）', '录音 (V1.1)', '录音（ 1.1 草稿 ）', '录音-draft',
                      '录音v1.1（草稿）', '录音（V1.1）  '):
            with self.subTest(title=title):
                draft = HEADER + BODY.replace('录音'.encode(), title.encode())
                self.current.write_bytes(draft)
                self.cli('snapshot', 'current.md', *RELEASE, success=False)
                self.cli('snapshot', 'current.md', *RELEASE, '--base', self.cli('base', 'current.md'),
                         stdin=edit(b'PRD:', b'PRD:'), success=False)
                self.assertEqual(self.current.read_bytes(), draft)
                self.assertFalse(self.release.parent.exists())

    def test_product_names_and_body_versions_are_preserved(self):
        for title in ('Dev1.0', 'OAuth 2.0', '录音（专业版）', 'v1.0 迁移指南', '录音（兼容 v1.0）'):
            with self.subTest(title=title):
                draft = HEADER + BODY.replace('录音'.encode(), title.encode())
                self.current.write_bytes(draft)
                self.cli('freeze', *self.freeze_args())
                self.assertTrue(self.release.read_bytes().endswith(draft[len(HEADER):]))
                self.release.unlink()

    def test_legacy_markers_in_indented_and_closed_atx_titles(self):
        for title in (b'# PRD: Recorder v1.1-draft #', b' # PRD: Recorder v1.1-draft',
                      b'  # PRD: Recorder v1.1\t###  \r', b'   # PRD: Recorder v1.1-draft'):
            with self.subTest(title=title):
                draft = HEADER + b'\n' + title + b'\n'
                self.current.write_bytes(draft)
                self.cli('snapshot', 'current.md', *RELEASE, success=False)
                self.cli('snapshot', 'current.md', *RELEASE, '--base', self.cli('base', 'current.md'),
                         stdin=edit(b'PRD:', b'PRD:'), success=False)
                self.assertEqual(self.current.read_bytes(), draft)
        draft = HEADER + b'   # PRD: Recorder C# ###\r\n'
        self.current.write_bytes(draft)
        self.cli('freeze', *self.freeze_args())
        self.assertTrue(self.release.read_bytes().endswith(draft[len(HEADER):]))

    def test_one_byte_drift_and_rewriting_both_files_are_detected(self):
        args = self.freeze_args()
        self.cli('freeze', *args)
        self.release.write_bytes(self.release.read_bytes().replace(b'001', b'002'))
        self.cli('verify', *args, success=False)
        self.assertEqual(self.cli('compare', self.current, self.release), 'current')
        self.current.write_bytes(self.current.read_bytes().replace(b'001', b'002'))
        self.cli('verify', *args, success=False)

    def test_never_overwrites_frozen_version(self):
        args = self.freeze_args()
        self.release.parent.mkdir()
        self.release.write_bytes(b'frozen')
        self.cli('freeze', *args, success=False)
        self.assertEqual(self.release.read_bytes(), b'frozen')

    def test_merged_preview_and_header_tampering(self):
        draft = self.current.read_bytes()
        self.current.unlink()
        base = self.cli('base', 'current.md')
        self.assertEqual(base, 'absent')
        digest = self.cli('snapshot', 'current.md', *RELEASE, '--base', base, stdin=draft)
        self.assertEqual(list(self.prd.iterdir()), [])
        args = ['current.md', *RELEASE, digest]
        self.cli('freeze', *args, '--base', base, stdin=draft)
        self.assertEqual(self.current.read_bytes(), draft)
        self.release.write_bytes(self.release.read_bytes().replace(b'round: 2', b'round: 3'))
        self.cli('verify', *args, success=False)

    def test_merged_preview_protects_existing_new_and_deleted_drafts(self):
        preview = HEADER + BODY + b'approved delta'
        for before, after in ((BODY, BODY + b'edit'), (None, BODY), (BODY, None)):
            with self.subTest(before=before, after=after):
                if before is not None:
                    self.current.write_bytes(HEADER + before)
                else:
                    self.current.unlink()
                base = self.cli('base', 'current.md')
                changes = preview if before is None else edit(BODY, BODY + b'approved delta')
                digest = self.cli('snapshot', 'current.md', *RELEASE, '--base', base, stdin=changes)
                if after is None:
                    self.current.unlink()
                else:
                    self.current.write_bytes(HEADER + after)
                self.cli('freeze', 'current.md', *RELEASE, digest,
                         '--base', base, stdin=changes, success=False)
                if after is None:
                    self.assertFalse(self.current.exists())
                else:
                    self.assertEqual(self.current.read_bytes(), HEADER + after)
                self.assertFalse(self.release.parent.exists())

    def test_merged_preview_replaces_legacy_draft_only_with_confirmed_bytes(self):
        original = HEADER + BODY.replace(b'\n\n##', b' v1.0\n\n##')
        self.current.write_bytes(original)
        self.current.chmod(0o640)
        base = self.cli('base', 'current.md')
        self.assertEqual(base, hashlib.sha256(original).hexdigest())
        preview = (HEADER + BODY).replace(b'\n', b'\r\n')
        changes = edit(original, preview)
        digest = self.cli('snapshot', 'current.md', *RELEASE, '--base', base, stdin=changes)
        args = ['current.md', *RELEASE, digest]
        self.cli('freeze', *args, '--base', base, stdin=edit(original, preview + b' '), success=False)
        self.assertEqual(self.current.read_bytes(), original)
        self.assertFalse(self.release.exists())
        self.cli('freeze', *args, '--base', base, stdin=changes)
        self.assertEqual(self.current.read_bytes(), preview)
        self.assertEqual(self.current.stat().st_mode & 0o777, 0o640)
        self.cli('verify', *args)

    def test_merged_preview_checks_release_destination_before_draft_write(self):
        base = self.cli('base', 'current.md')
        preview = edit(b'001', b'001 approved delta')
        digest = self.cli('snapshot', 'current.md', *RELEASE, '--base', base, stdin=preview)
        self.release.parent.mkdir()
        self.release.write_bytes(b'frozen')
        self.cli('freeze', 'current.md', *RELEASE, digest,
                 '--base', base, stdin=preview, success=False)
        self.assertEqual(self.release.read_bytes(), b'frozen')
        self.assertEqual(self.current.read_bytes(), HEADER + BODY)

    def test_prd_and_ancestor_links_cannot_redirect_publication(self):
        root = self.prd.parent
        workspace = root / 'workspace'
        workspace.mkdir()
        (workspace / 'prd').symlink_to(self.prd, target_is_directory=True)
        (workspace / 'initiative').symlink_to(root, target_is_directory=True)
        args = self.freeze_args()[1:]
        for path in ('prd/current.md', 'initiative/prd/current.md', '../prd/current.md',
                     self.current):
            with self.subTest(path=path):
                self.cli('freeze', path, *args, cwd=workspace, success=False)
                self.assertFalse(self.release.parent.exists())
                self.cli('base', path, cwd=workspace, success=False)
                self.cli('snapshot', path, *RELEASE, cwd=workspace, success=False)
        self.cli('freeze', 'prd/current.md', *args, cwd=root)
        self.cli('verify', self.current, *args, cwd=root)
        self.cli('verify', 'prd/current.md', *args, cwd=workspace, success=False)

    def test_merged_preview_stops_on_link_inserted_after_confirmation(self):
        root = self.prd.parent
        path = 'rec/prd/current.md'
        initiative = root / 'rec'
        initiative.mkdir()
        self.prd.rename(initiative / 'prd')
        base = self.cli('base', path, cwd=root)
        preview = edit(b'001', b'001 approved delta')
        digest = self.cli('snapshot', path, *RELEASE, '--base', base, stdin=preview, cwd=root)
        other = root / 'other'
        initiative.rename(other)
        initiative.symlink_to(other, target_is_directory=True)
        self.cli('freeze', path, *RELEASE, digest,
                 '--base', base, stdin=preview, success=False, cwd=root)
        self.assertEqual((other / 'prd/current.md').read_bytes(), HEADER + BODY)
        self.assertFalse((other / 'prd/releases').exists())

    def test_linked_release_directory_blocks_merged_draft_write(self):
        base = self.cli('base', 'current.md')
        preview = edit(b'001', b'001 approved delta')
        digest = self.cli('snapshot', 'current.md', *RELEASE, '--base', base, stdin=preview)
        self.release.parent.symlink_to(self.prd.parent, target_is_directory=True)
        self.cli('freeze', 'current.md', *RELEASE, digest,
                 '--base', base, stdin=preview, success=False)
        self.assertEqual(self.current.read_bytes(), HEADER + BODY)
        self.assertFalse(self.release.exists())

    def test_symlinks_cannot_redirect_publication(self):
        args = self.freeze_args()
        self.release.parent.symlink_to(self.prd.parent, target_is_directory=True)
        self.cli('freeze', *args, success=False)
        self.assertFalse(self.release.exists())
        self.release.parent.unlink()
        source = self.prd / 'other.md'
        self.current.rename(source)
        self.current.symlink_to(source)
        self.cli('freeze', *args, success=False)
        self.assertFalse(self.release.exists())

    def test_invalid_input_leaves_no_release(self):
        for invalid in (BODY, HEADER[:-4] + BODY, HEADER + b' ', HEADER.replace(
                b'round: 2', b'round: 2\nround: 3') + BODY):
            self.current.write_bytes(invalid)
            self.cli('snapshot', 'current.md', *RELEASE, success=False)
        self.current.write_bytes(HEADER + BODY)
        for index, bad in ((1, '../v1.2'), (2, '2026-02-30'), (3, '3')):
            args = self.freeze_args()
            args[index] = bad
            self.cli('freeze', *args, success=False)
        self.assertFalse(self.release.parent.exists())


if __name__ == '__main__':
    unittest.main()
