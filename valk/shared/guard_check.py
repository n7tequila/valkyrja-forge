#!/usr/bin/env python3
"""Read-only check: can each host read the valkyrja guard block in this product repo?

Generated copy: the single source is valk/shared/guard_check.py in the forge repo, copied into
each skill's tools/ by scripts/sync-shared.py. The writing rules live in templates/guard-block.md;
this script only reports. It verifies two layers of evidence and says so:
  (1) content: the block matches the template;
  (2) loadable by known host rules (AGENTS.md readers; Claude Code via CLAUDE.md imports,
      a CLAUDE.md symlink, or .claude/rules/valkyrja.md).
Whether a given session actually loaded it (3) cannot be proven by a script.

Usage:
    python3 <skill>/tools/guard_check.py [REPO] [--template PATH]
Exit codes: 0 = readable by every checked host, 1 = missing / drifted / malformed, 2 = tool failure.
"""

import argparse
import re
import sys
from dataclasses import dataclass, field
from pathlib import Path

BEGIN = '<!-- valkyrja:begin'
END = '<!-- valkyrja:end -->'
RULES_FILE = Path('.claude/rules/valkyrja.md')
# An import only counts on its own line; inside an HTML comment it does not load (Claude Code 2.1.337).
ROOT_IMPORT = re.compile(r'(?m)^[ \t]*@(?:\./)?AGENTS\.md[ \t]*$')
DOT_CLAUDE_IMPORT = re.compile(r'(?m)^[ \t]*@\.\./AGENTS\.md[ \t]*$')
RULES_IMPORT = re.compile(r'(?m)^[ \t]*@\.\./\.\./AGENTS\.md[ \t]*$')


@dataclass
class Report:
    errors: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)


def extract_block(text: str) -> tuple[str | None, str | None]:
    """Return (block, problem). Exactly one well-formed block, or a description of what is wrong."""
    begins, ends = text.count(BEGIN), text.count(END)
    if begins == 0 and ends == 0:
        return None, None
    if begins != 1 or ends != 1:
        return None, f'malformed markers ({begins} begin, {ends} end)'
    start, stop = text.index(BEGIN), text.index(END)
    if stop < start:
        return None, 'end marker before begin marker'
    return text[start:stop + len(END)], None


def template_block(template: Path) -> str:
    block, problem = extract_block(template.read_text(encoding='utf-8'))
    if block is None:
        raise ValueError(f'template has no usable block: {problem or "missing"}')
    return block


def read(path: Path) -> str | None:
    return path.read_text(encoding='utf-8') if path.is_file() else None


def check_agents(repo: Path, expected: str, report: Report) -> bool:
    """AGENTS.md holds the single copy of the block. Returns True when it matches the template."""
    text = read(repo / 'AGENTS.md')
    if text is None:
        report.errors.append('AGENTS.md is missing: hosts that read AGENTS.md see no guard block')
        return False
    block, problem = extract_block(text)
    if problem:
        report.errors.append(f'AGENTS.md: {problem}; report only, do not pick one to keep')
        return False
    if block is None:
        report.errors.append('AGENTS.md has no valkyrja block')
        return False
    if block != expected:
        report.errors.append('AGENTS.md block differs from the template (old version): report, fix only on confirmation')
        return False
    report.notes.append('AGENTS.md block matches the template (layer 1: content)')
    if (repo / 'AGENTS.override.md').exists():
        report.warnings.append('AGENTS.override.md exists: Codex ignores AGENTS.md in that directory, block included')
    return True


def claude_route(repo: Path, expected: str, agents_ok: bool, report: Report) -> None:
    """Report how Claude Code reaches the block, by its known loading rules (layer 2)."""
    claude_md, dot_claude_md = repo / 'CLAUDE.md', repo / '.claude/CLAUDE.md'
    rules_text = read(repo / RULES_FILE)
    legacy = read(claude_md) if claude_md.is_file() and not claude_md.is_symlink() else None
    legacy_block = extract_block(legacy)[0] if legacy else None

    routes = []
    if not claude_md.exists() and not dot_claude_md.exists():
        routes.append('no CLAUDE.md: Claude Code reads AGENTS.md directly')
    if claude_md.is_symlink() and claude_md.resolve() == (repo / 'AGENTS.md').resolve():
        routes.append('CLAUDE.md is a symlink to AGENTS.md')
    if legacy and ROOT_IMPORT.search(legacy):
        routes.append('CLAUDE.md imports AGENTS.md (user-owned line)')
    dot_text = read(dot_claude_md)
    if dot_text and DOT_CLAUDE_IMPORT.search(dot_text):
        routes.append('.claude/CLAUDE.md imports ../AGENTS.md (user-owned line)')
    if rules_text is not None:
        rules_block, problem = extract_block(rules_text)
        if RULES_IMPORT.search(rules_text):
            routes.append(f'{RULES_FILE} imports AGENTS.md (option A)')
        elif problem:
            report.errors.append(f'{RULES_FILE}: {problem}')
        elif rules_block == expected:
            routes.append(f'{RULES_FILE} carries the block itself (option B)')
        elif rules_block is not None:
            report.errors.append(f'{RULES_FILE} block differs from the template and AGENTS.md: two copies drifted')
        else:
            report.errors.append(f'{RULES_FILE} has neither the AGENTS.md import nor the block')

    imports_agents = any('AGENTS.md' in r and 'option B' not in r for r in routes)
    if imports_agents and not agents_ok:
        report.errors.append('Claude Code is routed to AGENTS.md, but AGENTS.md has no matching block')
    if routes:
        report.notes.append('Claude Code reaches the block via: ' + '; '.join(routes) + ' (layer 2: known loading rules)')
    elif legacy_block == expected:
        report.warnings.append('block only in CLAUDE.md (pre-0.16 layout): migrate to AGENTS.md + '
                               f'{RULES_FILE}, then clean the old block on confirmation')
    else:
        report.errors.append(f'Claude Code cannot reach the block: add {RULES_FILE} (see templates/guard-block.md)')
    if legacy_block is not None and routes:
        report.warnings.append('CLAUDE.md still holds an old guard block while another route exists: '
                               'Claude may load two copies; clean it on confirmation')


def check(repo: Path, template: Path) -> Report:
    report = Report()
    expected = template_block(template)
    agents_ok = check_agents(repo, expected, report)
    claude_route(repo, expected, agents_ok, report)
    report.notes.append('layer 3 (loaded in this session) cannot be proven by a script')
    return report


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('repo', nargs='?', default='.', type=Path)
    parser.add_argument('--template', type=Path,
                        default=Path(__file__).resolve().parents[1] / 'templates' / 'guard-block.md')
    args = parser.parse_args(argv)
    try:
        report = check(args.repo.resolve(), args.template)
    except (OSError, ValueError) as error:
        print(f'TOOL FAILURE: {error}', file=sys.stderr)
        return 2
    for label, items in (('ERROR', report.errors), ('WARNING', report.warnings), ('OK', report.notes)):
        for item in items:
            print(f'{label}: {item}')
    return 1 if report.errors else 0


if __name__ == '__main__':
    sys.exit(main())
