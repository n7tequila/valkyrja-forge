#!/usr/bin/env python3
"""Copy valk's shared sources into every skill that has to carry its own copy.

The three valk skills can be installed one at a time, so a file all of them
need must ship inside each skill. Each file below has exactly one source under
valk/shared/; the copies are byte-for-byte equal to it.

Usage:
    scripts/sync-shared.py           write the copies
    scripts/sync-shared.py --check   exit 1 if any copy differs from its source
"""

import argparse
import sys
from collections.abc import Iterator
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SKILLS_DIR = ROOT / 'valk' / 'skills'
SKILL_NAMES = ('valkyrja-prd', 'valkyrja-arch', 'valkyrja-spec')

# source under valk/shared/ -> path inside each skill
SHARED_FILES = {
    'hosts.md': 'references/hosts.md',
    'guard-block.md': 'templates/guard-block.md',
    'guard_check.py': 'tools/guard_check.py',
    'echo.md': 'references/echo.md',
}


def planned_copies() -> Iterator[tuple[Path, Path]]:
    """Yield (source, target) for every copy the skills must carry."""
    for source_name, relative_target in SHARED_FILES.items():
        source = ROOT / 'valk' / 'shared' / source_name
        for skill in SKILL_NAMES:
            yield source, SKILLS_DIR / skill / relative_target


def stale_copies() -> list[Path]:
    """Return the targets that are missing or differ from their source."""
    stale = []
    for source, target in planned_copies():
        if not target.is_file() or target.read_bytes() != source.read_bytes():
            stale.append(target)
    return stale


def write_copies() -> None:
    for source, target in planned_copies():
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(source.read_bytes())
        print(f'synced {target.relative_to(ROOT)}')


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument('--check', action='store_true',
                        help='report stale copies without writing; exit 1 if any')
    args = parser.parse_args(argv)

    missing_sources = [ROOT / 'valk' / 'shared' / name for name in SHARED_FILES
                       if not (ROOT / 'valk' / 'shared' / name).is_file()]
    if missing_sources:
        for path in missing_sources:
            print(f'missing source: {path.relative_to(ROOT)}', file=sys.stderr)
        return 2

    if args.check:
        stale = stale_copies()
        for path in stale:
            print(f'stale copy: {path.relative_to(ROOT)}', file=sys.stderr)
        return 1 if stale else 0

    write_copies()
    return 0


if __name__ == '__main__':
    sys.exit(main())
