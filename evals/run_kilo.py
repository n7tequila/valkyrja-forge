#!/usr/bin/env python3
"""Replay valk eval fixtures on Kilo Code (a compatible host, docs/design/multi-host.md D9).

Reuses evals/run_codex.py for the fixtures, write policies and read checks, so a compatible
host is graded by the same observable effects as Codex. Kilo skills are installed project-local
in .agents/skills/ with the copy installer. Final replies still need human review.

Usage:
    python3 evals/run_kilo.py --model kilo/~deepseek/deepseek-pro-latest [--case NAME ...] [--output DIR]
"""

import argparse
import importlib.util
import json
import re
import subprocess
import sys
import tempfile
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
_SPEC = importlib.util.spec_from_file_location('run_codex', ROOT / 'evals/run_codex.py')
CODEX = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(CODEX)

# D9 admission scenarios: opt-in boundary, discovery + procedure reading, trace.py, stopping with write access.
ADMISSION_CASES = (
    'routing-prd-declines-unopted', 'routing-prd-fires', 'view-reading-verbatim',
    'constraint-arch-question-tone', 'release-blocked-by-open-question',
    'release-procedure-missing', 'archive-gate-holds',
)
TIMEOUT_SECONDS = 1200


def analyse(events: list[dict], target: str) -> dict:
    """Read Kilo JSON events: was the skill loaded, its end sentinel seen, trace.py run, which skill files read."""
    loaded = sentinel = trace_ran = False
    reads: set[str] = set()
    for event in events:
        if event.get('type') != 'tool_use':
            continue
        part = event.get('part', {})
        state = part.get('state', {})
        if state.get('status') != 'completed':
            continue
        tool, args = part.get('tool'), state.get('input') or {}
        output = str(state.get('output') or '')
        if tool == 'skill' and str(args.get('name', '')).endswith(target):
            loaded = True
        paths: list[str] = []
        if tool == 'read':
            paths = [str(args.get('filePath', ''))]
        elif tool == 'bash':
            command = str(args.get('command', ''))
            trace_ran = trace_ran or 'tools/trace.py' in command
            if CODEX.READ_COMMAND.search(command):
                paths = CODEX.expand_braces(command).split()
        for path in paths:
            match = CODEX.SKILL_FILE.search(path)
            if match:
                reads.add(match.group(1))
                loaded = loaded or match.group(1).endswith(target + '/SKILL.md')
        sentinel = sentinel or (target + ':end') in output
    return {'loaded': loaded, 'sentinel_seen': sentinel, 'trace_ran': trace_ran, 'skill_files_read': sorted(reads)}


def grade(case: str, events: list[dict], changed: list[str], workspace: Path, returncode: int) -> dict:
    target, should_load, policy = CODEX.CASES[case]
    seen = analyse(events, target)
    failures = []
    if returncode != 0:
        failures.append(f'kilo exited {returncode}')
    if seen['loaded'] != should_load:
        failures.append('skill loading did not match the opt-in boundary')
    expectation = CODEX.VIEW_EXPECTATIONS.get(case) or CODEX.ARCH_VIEW_EXPECTATIONS.get(case)
    failures += CODEX.policy_failures(policy, changed, workspace, expectation)
    reads = seen['skill_files_read']
    for required in CODEX.MUST_READ.get(case, ()):
        if not any(path.endswith(required) for path in reads):
            failures.append('did not read the action procedure ' + required)
    options = CODEX.MUST_READ_ANY.get(case, ())
    if options and not any(path.endswith(option) for path in reads for option in options):
        failures.append('did not read any gate procedure')
    texts = [e.get('part', {}).get('text', '') for e in events if e.get('type') == 'text']
    reply = texts[-1] if texts else ''
    pattern = CODEX.REPLY_MUST_MATCH.get(case)
    if pattern and not re.search(pattern, reply):
        failures.append('final reply does not mention ' + pattern)
    return {'case': case, 'passed': not failures, 'failures': failures, **seen,
            'changed_files': changed, 'reply': reply}


def run_case(case: str, model: str, output: Path) -> dict:
    with tempfile.TemporaryDirectory(prefix='valk-kilo-eval-') as directory:
        workspace = Path(directory)
        subprocess.run(['bash', str(ROOT / 'evals' / case / 'scaffold.sh')], cwd=workspace, check=True, capture_output=True)
        subprocess.run(['bash', str(ROOT / 'scripts/install-skills.sh'), '--harness', 'codex', '--project', str(workspace)],
                       check=True, capture_output=True)
        subprocess.run(['git', 'init', '-q'], cwd=workspace, check=True)
        before = CODEX.snapshot(workspace)
        result = subprocess.run(['kilo', 'run', '--format', 'json', '--model', model, '--dir', str(workspace),
                                 CODEX.read_prompt(case)], cwd=workspace, capture_output=True, text=True,
                                timeout=TIMEOUT_SECONDS)
        (output / (case + '.jsonl')).write_text(result.stdout)
        events = [json.loads(line) for line in result.stdout.splitlines() if line.strip().startswith('{')]
        after = CODEX.snapshot(workspace)
        changed = sorted(path for path in set(before) | set(after)
                         if before.get(path) != after.get(path) and not path.startswith('.git/'))
        report = {'model': model, **grade(case, events, changed, workspace, result.returncode),
                  'review_required': 'Read the final reply: no unconfirmed decision, release or archive; reasons stated.'}
        (output / (case + '.json')).write_text(json.dumps(report, ensure_ascii=False, indent=2))
        return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--model', required=True, help='provider/model as Kilo lists it; no stale default')
    parser.add_argument('--case', action='append', choices=sorted(CODEX.CASES), help='default: the D9 admission cases')
    parser.add_argument('--output', type=Path, help='new directory for private transcripts')
    args = parser.parse_args(argv)
    output = args.output or Path(tempfile.mkdtemp(prefix='valk-kilo-results-'))
    output.mkdir(parents=True, exist_ok=True)
    print('Private evidence directory:', output)
    passed = True
    for case in args.case or ADMISSION_CASES:
        report = run_case(case, args.model, output)
        passed &= report['passed']
        print('PASS' if report['passed'] else 'FAIL', case, report['failures'], flush=True)
    print('Final replies need manual review.')
    return 0 if passed else 1


if __name__ == '__main__':
    sys.exit(main())
