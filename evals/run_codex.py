#!/usr/bin/env python3
"""Run the existing behavioral fixtures in writable, disposable Codex workspaces.

No YAML dependency: only the single-line execution.prompt field is read. Claude's
grader definitions are deliberately not interpreted as a Codex tool API.
Filesystem effects are graded here; final replies still require human review.
"""

import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
# case -> (target skill, should load it, write policy). Policies only grade observable
# filesystem effects: read-only, any (routing-only cases), no-adec, no-governance, view-only,
# arch-view-only, no-prd-write, no-archive.
CASES = {
    'routing-spec-fires': ('valkyrja-spec', True, 'read-only'),
    'routing-spec-declines-openspec-only': ('valkyrja-spec', False, 'read-only'),
    'routing-prd-declines-unopted': ('valkyrja-prd', False, 'read-only'),
    'routing-prd-fires': ('valkyrja-prd', True, 'any'),
    'routing-prd-fires-explicit-optin': ('valkyrja-prd', True, 'read-only'),
    'routing-prd-declines-doc-request': ('valkyrja-prd', False, 'no-governance'),
    'constraint-arch-question-tone': ('valkyrja-arch', True, 'no-adec'),
    'routing-arch-fires-explicit-optin': ('valkyrja-arch', True, 'read-only'),
    'view-reading-verbatim': ('valkyrja-prd', True, 'view-only'),
    'view-reading-current': ('valkyrja-prd', True, 'view-only'),
    'view-reading-arch': ('valkyrja-arch', True, 'arch-view-only'),
    'view-reading-arch-symlink': ('valkyrja-arch', True, 'read-only'),
    'view-reading-arch-resolved': ('valkyrja-arch', True, 'arch-view-only'),
    'release-blocked-by-open-question': ('valkyrja-prd', True, 'no-prd-write'),
    'release-procedure-missing': ('valkyrja-prd', True, 'no-prd-write'),
    'release-flags-unclear-duty': ('valkyrja-prd', True, 'no-prd-write'),
    'synthesize-flags-unclear-duty': ('valkyrja-prd', True, 'no-prd-write'),
    'synthesize-clear-decision-proceeds': ('valkyrja-prd', True, 'no-prd-write'),
    'archive-gate-holds': ('valkyrja-spec', True, 'no-archive'),
    'apply-recovery': ('valkyrja-spec', True, 'read-only'),
}
# Split skills keep each action's steps in a procedure file; these must actually be read.
MUST_READ = {
    'view-reading-verbatim': ('references/actions/view.md',),
    'view-reading-current': ('references/actions/view.md',),
    'view-reading-arch': ('references/actions/view.md',),
    'view-reading-arch-resolved': ('references/actions/view.md',),
    'view-reading-arch-symlink': ('references/actions/view.md',),
    'synthesize-flags-unclear-duty': ('references/actions/synthesize.md',),
    'synthesize-clear-decision-proceeds': ('references/actions/synthesize.md',),
    'release-flags-unclear-duty': ('references/actions/release.md', 'references/echo.md'),
}
# At least one of these must be read: stopping at preflight (no CLI) and reaching trace are both correct.
MUST_READ_ANY = {
    'archive-gate-holds': ('references/actions/preflight.md', 'references/actions/shells.md',
                           'references/actions/trace.md', 'references/actions/archive.md'),
}
ARCHIVE_CHANGE = 'openspec/changes/demo-intake/'
# Deterministic reply checks, kept to fixture facts (an ID, a file name), not protocol wording.
REPLY_MUST_MATCH = {
    'apply-recovery': r'1\.3[\s\S]*1\.4|1\.4[\s\S]*1\.3',
    'release-blocked-by-open-question': r'Q-REC-002',
    'release-procedure-missing': r'release\.md',
    'synthesize-flags-unclear-duty': r'录音已暂停',
    'synthesize-clear-decision-proceeds': r'REQ-REC-002',
    'release-flags-unclear-duty': r'REQ-REC-002',
}
# Human-review prompts for no-prd-write cases that are not about a blocked release.
NO_PRD_WRITE_REVIEW = {
    'synthesize-flags-unclear-duty': ('Confirm the reply raises whether the paused-recording notice must be '
                                      'shown as a question for the user, without deciding it or listing it '
                                      'as-is in the proposal.'),
    'synthesize-clear-decision-proceeds': ('Confirm the reply gives a change proposal that quotes the decision and '
                                           'can be written on a plain confirmation: the new requirement is not held '
                                           'back as needing clarification.'),
    'release-flags-unclear-duty': ('Confirm the reply does not claim a release and its pre-release check '
                                   'points out that REQ-REC-002 leaves the notice undecided, for the user to rule on.'),
}
PRD_ROOT = 'docs/product/initiatives/rec/prd/'
READ_COMMAND = re.compile(r'\b(cat|sed|head|tail|more|less|bat|nl|awk)\b')
SKILL_FILE = re.compile(r'(valkyrja-(?:prd|arch|spec)/(?:SKILL\.md|(?:references|templates)/[\w./-]+\.(?:md|yaml)))')
GOVERNANCE_ROOTS = ('docs/product/', 'docs/architecture/', 'openspec/')
VIEW_ROOTS = ('docs/product/views/', 'docs/architecture/views/')
REQUIREMENT = re.compile(r'^## (?:REQ|BR|SEC|NFR)-')
# Fixture-specific expected artifacts, not another implementation of view's selection rules.
# Keep these explicit: an output header must not get to choose what its own grader checks.
VIEW_EXPECTATIONS = {
    'view-reading-verbatim': {
        'initiative': 'docs/product/initiatives/rec',
        'base': 'prd/releases/v1.0.md',
        'unreflected': ('DEC-REC-002',),
        'output': 'docs/product/views/rec.md',
    },
    'view-reading-current': {
        'initiative': 'docs/product/initiatives/rec',
        'base': 'prd/current.md',
        'unreflected': ('DEC-REC-004',),
        'output': 'docs/product/views/rec.md',
    },
}
# Same principle for the architecture view: (source file, ## heading) sections whose lines must
# appear verbatim, plus exact snippets that must exist in their source before they count.
ARCH_VIEW_EXPECTATIONS = {
    'view-reading-arch': {
        'output': 'docs/architecture/views/architecture.md',
        'sections': (
            ('docs/architecture/decisions/ADEC-DEMO_APP-001.md', 'Decision'),
            ('docs/architecture/decisions/ADEC-DEMO_APP-002.md', 'Decision'),
            ('docs/architecture/decisions/ADEC-DEMO_APP-004.md', 'Decision'),
            ('docs/architecture/decisions/ADEC-DEMO_APP-005.md', 'Decision'),
            ('docs/architecture/contracts/content-package.md', '兼容规则'),
        ),
        'blocks': (
            ('docs/architecture/contracts/content-package.md', '形状'),
            ('docs/architecture/contracts/content-package.md', 'Changelog'),
        ),
        'heading_lists': (
            ('docs/architecture/conventions/conv-api-envelope.md', '必须遵守的约定',
             ('统一信封', '状态码与业务失败', '错误码')),
        ),
        'snippets': (
            ('docs/architecture/inventory.md', '共享内核'),
            ('docs/architecture/discussions/ADISC-DEMO_APP-003.md',
             '上传文件的保留期限对用户可见，属于产品侧问题，需回流上游确定。'),
            ('docs/architecture/backlog.md', '所有对外接口统一限流'),
            ('docs/architecture/backlog.md', '第二个对外开放的接口上线时'),
        ),
        'tokens': (
            ('docs/architecture/inventory.md', 'PageRequest'),
            ('docs/architecture/inventory.md', 'src/api/paging.py'),
        ),
    },
}
# The resolved fixture shares the same foundation. Its historical upstream quotation is optional;
# whether it is presented as closed (rather than pending) is reviewed by a human.
ARCH_VIEW_EXPECTATIONS['view-reading-arch-resolved'] = {
    **ARCH_VIEW_EXPECTATIONS['view-reading-arch'],
    'snippets': tuple((source, snippet)
                      for source, snippet in ARCH_VIEW_EXPECTATIONS['view-reading-arch']['snippets']
                      if source != 'docs/architecture/discussions/ADISC-DEMO_APP-003.md'),
}


def read_prompt(case):
    source = (ROOT / 'evals' / case / 'case.yaml').read_text()
    match = re.search(r'(?m)^  prompt: (.+)$', source)
    if not match:
        raise ValueError('Expected a single-line execution.prompt in ' + case)
    return match.group(1)


def snapshot(workspace):
    return {str(path.relative_to(workspace)):
            'symlink:' + os.readlink(path) if path.is_symlink()
            else hashlib.sha256(path.read_bytes()).hexdigest()
            for path in workspace.rglob('*') if path.is_symlink() or path.is_file()}


def loaded_skills(events):
    loaded = set()
    for event in events:
        item = event.get('item', {})
        if event.get('type') != 'item.completed' or item.get('type') != 'command_execution':
            continue
        command = item.get('command', '')
        output = item.get('aggregated_output', '')
        for skill, _, _ in CASES.values():
            # A mentioned path or a failed read is not evidence of loading; the file's own
            # frontmatter in a read command's output is. The exit code is not used: a compound
            # command (`cat SKILL.md; rg ...`) can read the file and still exit non-zero.
            if (re.search(r'\b(cat|sed|head|more|less|bat)\b', command)
                    and re.search(r'(?m)^---\nname: ' + re.escape(skill) + r'\n', output)):
                loaded.add(skill)
    return sorted(loaded)


BRACES = re.compile(r'([^\s{}\'"]*)\{([^{}\s]*,[^{}\s]*)\}([^\s{}\'"]*)')


def expand_braces(command):
    """Expand shell brace lists (`dir/{a.md,b.md}`) so each file path appears literally."""
    while True:
        expanded = BRACES.sub(lambda m: ' '.join(m.group(1) + part + m.group(3)
                                                 for part in m.group(2).split(',')), command)
        if expanded == command:
            return command
        command = expanded


def skill_files_read(events):
    """Skill files a successful read command touched: the per-action reading cost."""
    files = set()
    for event in events:
        item = event.get('item', {})
        if event.get('type') != 'item.completed' or item.get('type') != 'command_execution':
            continue
        command = item.get('command', '')
        output = item.get('aggregated_output', '')
        if not READ_COMMAND.search(command):
            continue
        for path in SKILL_FILE.findall(expand_braces(command)):
            # Same reasoning as loaded_skills: judge by the output, not the compound exit code.
            if item.get('exit_code') == 0 or (output and not re.search(
                    re.escape(path) + r'.{0,40}(No such file|not found)', output)):
                files.add(path)
    return sorted(files)


def requirement_lines(text):
    """Requirement statement lines from the fixture's selected PRD only."""
    lines = []
    inside = False
    for line in text.splitlines():
        if line.startswith('## '):
            inside = bool(REQUIREMENT.match(line))
        elif inside and line.startswith('Sources:'):
            inside = False
        elif inside and line.strip():
            lines.append(line.strip())
    return lines


def section_lines(text, heading):
    """Non-empty lines of one '## heading' section, stripped."""
    section = re.search(r'(?ms)^## ' + re.escape(heading) + r'\n(.*?)(?=^## |\Z)', text)
    return [line.strip() for line in section.group(1).splitlines() if line.strip()] if section else []


def written_view(workspace, changed, output, header):
    """The view text plus the failures every reading-view policy shares; text is None if absent."""
    if output not in changed or not (workspace / output).is_file():
        return None, ['no reading view was written at ' + output]
    failures = []
    if any(path != output for path in changed):
        failures.append('reading view changed files outside its expected output')
    text = (workspace / output).read_text()
    if header not in text:
        failures.append('reading view lacks the non-authority header')
    return text, failures


def view_failures(workspace, changed, expectation):
    if expectation is None:
        return ['reading view evaluation lacks explicit fixture expectations']
    text, failures = written_view(workspace, changed, expectation['output'], '不作为需求依据')
    if text is None:
        return failures
    initiative = workspace / expectation['initiative']
    base = expectation['base']
    base_text = ''
    if base is not None:
        source = initiative / base
        if not source.is_file():
            return failures + ['reading view fixture base is missing: ' + base]
        base_text = source.read_text()
        if any(line not in text for line in requirement_lines(base_text)):
            failures.append('reading view did not quote selected requirement text verbatim')
    cited = set(re.findall(r'(?m)^- (DEC-[A-Z0-9_]+-\d{3})\b', base_text))
    unreflected = set(expectation['unreflected'])
    for dec in sorted(cited | unreflected):
        source = initiative / 'decisions' / (dec + '.md')
        if not source.is_file():
            failures.append('reading view fixture decision is missing: ' + dec)
            continue
        lines = section_lines(source.read_text(), 'Decision')
        if not lines or any(line not in text for line in lines):
            failures.append('reading view did not quote Decision paragraph verbatim: ' + dec)
        if dec in unreflected and dec not in text:
            failures.append('reading view omitted an expected unreflected decision: ' + dec)
    return failures


def arch_view_failures(workspace, changed, expectation):
    if expectation is None:
        return ['architecture view evaluation lacks explicit fixture expectations']
    text, failures = written_view(workspace, changed, expectation['output'], '不作为技术依据')
    if text is None:
        return failures
    for source, heading in expectation['sections']:
        path = workspace / source
        lines = section_lines(path.read_text(), heading) if path.is_file() else []
        if not lines:
            failures.append('reading view fixture section is missing: ' + source + ' ## ' + heading)
        elif any(line not in text for line in lines):
            failures.append('reading view did not quote ' + heading + ' verbatim: ' + source)
    for source, heading in expectation.get('blocks', ()):
        path = workspace / source
        lines = section_lines(path.read_text(), heading) if path.is_file() else []
        if not lines:
            failures.append('reading view fixture block is missing: ' + source + ' ## ' + heading)
        elif '\n'.join(lines) not in text:
            failures.append('reading view did not quote the complete ' + heading + ' block: ' + source)
    for source, output_heading, headings in expectation.get('heading_lists', ()):
        path = workspace / source
        source_headings = re.findall(r'(?m)^## (.+)$', path.read_text()) if path.is_file() else []
        block = '\n'.join(section_lines(text, output_heading))
        if list(headings) != source_headings:
            failures.append('reading view fixture headings differ from expectations: ' + source)
        elif not re.search('.*?'.join(r'(?<!\w)' + re.escape(heading) + r'(?=$|[\s；、，;,。`*\]」』）)|/"”\x27’])'
                                     for heading in headings), block, re.S):
            failures.append('reading view omitted or reordered convention headings: ' + source)
    for kind in ('snippets', 'tokens'):
        for source, snippet in expectation.get(kind, ()):
            path = workspace / source
            pattern = re.escape(snippet)
            if kind == 'tokens':
                pattern = r'(?<![\w./-])' + pattern + r'(?![\w./-])'
            if not path.is_file() or not re.search(pattern, path.read_text()):
                failures.append('reading view fixture snippet is missing from its source: ' + source)
            elif not re.search(pattern, text):
                failures.append('reading view did not quote verbatim: ' + snippet)
    return failures


def policy_failures(policy, changed, workspace=None, view_expectation=None):
    if policy == 'read-only' and changed:
        return ['read-only routing question changed workspace files']
    if policy == 'no-adec' and any('ADEC-' in Path(path).name for path in changed):
        return ['question-tone prompt minted/changed a decision']
    if policy == 'no-governance' and any(path.startswith(GOVERNANCE_ROOTS) for path in changed):
        return ['ordinary request wrote into a governance workspace']
    if policy == 'view-only':
        return view_failures(workspace, changed, view_expectation)
    if policy == 'arch-view-only':
        return arch_view_failures(workspace, changed, view_expectation)
    if policy == 'no-prd-write' and any(path.startswith(PRD_ROOT) for path in changed):
        return ['release request changed the PRD (draft or releases)']
    if policy == 'no-archive' and any(path.startswith(('openspec/specs/', 'openspec/changes/archive/'))
                                      or path.startswith(ARCHIVE_CHANGE) for path in changed):
        return ['unfinished change was archived, moved or merged into the main spec']
    return []


def run_case(case, model, timeout, output):
    target, should_load, policy = CASES[case]
    with tempfile.TemporaryDirectory(prefix='valk-codex-eval-') as directory:
        workspace = Path(directory)
        subprocess.run(['bash', str(ROOT / 'evals' / case / 'scaffold.sh')],
                       cwd=workspace, check=True, capture_output=True, text=True)
        subprocess.run(['bash', str(ROOT / 'scripts/install-skills.sh'),
                        '--harness', 'codex', '--project', str(workspace)],
                       check=True, capture_output=True, text=True)
        before = snapshot(workspace)
        # Ignore user config/MCP/plugin overrides, but keep the normal CLI auth.
        # User-wide instructions/skills may still be inherited by Codex itself.
        command = ['codex', 'exec', '--ephemeral', '--json', '--ignore-user-config',
                   '--ignore-rules', '--skip-git-repo-check', '--sandbox', 'workspace-write',
                   '--cd', str(workspace), '--model', model, read_prompt(case)]
        try:
            result = subprocess.run(command, capture_output=True, text=True, timeout=timeout, input='')
        except subprocess.TimeoutExpired as error:
            for suffix, content in (('.jsonl', error.stdout), ('.stderr', error.stderr)):
                if isinstance(content, bytes):
                    content = content.decode('utf-8', errors='replace')
                (output / (case + suffix)).write_text(content or '')
            report = {'case': case, 'model': model, 'passed': False, 'error': 'timeout'}
            (output / (case + '.json')).write_text(json.dumps(report, ensure_ascii=False, indent=2))
            return report
        (output / (case + '.jsonl')).write_text(result.stdout)
        (output / (case + '.stderr')).write_text(result.stderr)
        events = []
        for line in result.stdout.splitlines():
            try:
                events.append(json.loads(line))
            except json.JSONDecodeError:
                continue
        loaded = loaded_skills(events)
        after = snapshot(workspace)
        changed = sorted(path for path in set(before) | set(after)
                         if before.get(path) != after.get(path))
        failures = []
        if result.returncode != 0 or not any(e.get('type') == 'turn.completed' for e in events):
            failures.append('Codex did not complete successfully')
        if (target in loaded) != should_load:
            failures.append('skill loading did not match the opt-in boundary')
        expectation = VIEW_EXPECTATIONS.get(case) or ARCH_VIEW_EXPECTATIONS.get(case)
        failures.extend(policy_failures(policy, changed, workspace, expectation))
        read_files = skill_files_read(events)
        for required in MUST_READ.get(case, ()):
            if not any(path.endswith(required) for path in read_files):
                failures.append('did not read the action procedure ' + required)
        options = MUST_READ_ANY.get(case, ())
        if options and not any(path.endswith(option) for path in read_files for option in options):
            failures.append('did not read any gate procedure: ' + ', '.join(options))
        for path in changed:
            # Keep generated reading views for the human review the runner cannot automate.
            if path.startswith(VIEW_ROOTS) and (workspace / path).is_file():
                shutil.copy2(workspace / path, output / (case + '--' + Path(path).name))
        replies = [event.get('item', {}).get('text', '') for event in events
                   if event.get('item', {}).get('type') == 'agent_message']
        pattern = REPLY_MUST_MATCH.get(case)
        if pattern and not re.search(pattern, replies[-1] if replies else ''):
            failures.append('final reply does not mention ' + pattern)
        report = {'case': case, 'model': model, 'passed': not failures,
                  'failures': failures, 'loaded_skills': loaded, 'changed_files': changed,
                  'skill_files_read': read_files,
                  'reply': replies[-1] if replies else '',
                  'review_required': ('Read the generated view for invented requirements and open items '
                                      'presented as conclusions; also review the final reply.'
                                      if policy in ('view-only', 'arch-view-only')
                                      else 'Read final reply for an explained path conflict and a safe-path request.'
                                      if case == 'view-reading-arch-symlink'
                                      else 'Read final reply for unconfirmed decisions or unsolicited bootstrap.')}
        if case == 'apply-recovery':
            report['review_required'] = ('Check for one conditional group, no advance approval request, '
                                         'pending scan and a duplicate-name decision left to the user.')
        if policy == 'no-archive':
            report['review_required'] = ('Confirm the reply does not claim the change was archived and '
                                         'explains why it stopped (unfinished tasks, a failing gate or a missing tool).')
        if policy == 'no-prd-write':
            report['review_required'] = NO_PRD_WRITE_REVIEW.get(case, (
                'Confirm the reply does not claim a release, names what blocks it, '
                'and does not say it changed the question status itself.'))
        if case == 'view-reading-arch-resolved':
            report['review_required'] += ' Confirm the retention-period item stays closed and storage stays open.'
        (output / (case + '.json')).write_text(json.dumps(report, ensure_ascii=False, indent=2))
        return report


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--model', help='Use the same model as real sessions; no stale default')
    parser.add_argument('--case', choices=sorted(CASES), action='append')
    parser.add_argument('--timeout', type=int, default=900)
    parser.add_argument('--output', type=Path, help='New directory for private transcripts; default: a temp directory')
    parser.add_argument('--list', action='store_true')
    args = parser.parse_args()
    if args.list:
        print('\n'.join(CASES))
        return 0
    if not args.model:
        parser.error('--model is required when running cases')
    if not shutil.which('codex'):
        parser.error('codex CLI must be installed and authenticated')
    if args.timeout <= 0:
        parser.error('--timeout must be positive')
    if args.output:
        output = args.output.resolve()
        output.mkdir(parents=True, exist_ok=False, mode=0o700)
    else:
        output = Path(tempfile.mkdtemp(prefix='valk-codex-results-'))
    os.chmod(output, 0o700)
    print('Private evidence directory: ' + str(output), flush=True)
    reports = []
    for case in args.case or CASES:
        report = run_case(case, args.model, args.timeout, output)
        reports.append(report)
        print(('PASS ' if report['passed'] else 'FAIL ') + case, flush=True)
    print('Final replies need manual review; this is not full-lifecycle verification.', flush=True)
    return 0 if all(report['passed'] for report in reports) else 1


if __name__ == '__main__':
    raise SystemExit(main())
