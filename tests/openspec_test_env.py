"""Disposable user profile for the real OpenSpec CLI and its subprocesses."""
from __future__ import annotations

import os
from contextlib import contextmanager
from pathlib import Path
from unittest.mock import patch


def isolated_env(directory: Path) -> dict[str, str]:
    # Project-scoped init can still migrate global prompts and write a profile.
    # Inherit only what is needed to find/run tools, never host path overrides.
    home = directory / 'user'
    home.mkdir(parents=True)
    paths = {
        'HOME': home,
        'USERPROFILE': home,
        'APPDATA': home / 'AppData/Roaming',
        'LOCALAPPDATA': home / 'AppData/Local',
        'CODEX_HOME': home / '.codex',
        'CLAUDE_CONFIG_DIR': home / '.claude',
        'XDG_CONFIG_HOME': home / '.config',
        'XDG_DATA_HOME': home / '.local/share',
        'XDG_STATE_HOME': home / '.local/state',
        'XDG_CACHE_HOME': home / '.cache',
        'TMPDIR': directory,
        'TMP': directory,
        'TEMP': directory,
    }
    keep = ('PATH', 'SystemRoot', 'PATHEXT', 'COMSPEC', 'LANG', 'LC_ALL')
    return {
        **{key: os.environ[key] for key in keep if key in os.environ},
        **{key: str(path) for key, path in paths.items()},
        'OPENSPEC_TELEMETRY': '0',
        'OPENSPEC_NO_UPDATE_CHECK': '1',
    }


@contextmanager
def protected_env(directory: Path):
    # Keep a disposable parent profile active even if a call drops env=.
    outer = isolated_env(directory / 'outer')
    prompt = Path(outer['CODEX_HOME']) / 'prompts/opsx-apply.md'
    prompt.parent.mkdir(parents=True)
    prompt.write_text('User-owned prompt')
    outer['OPENSPEC_SKILLS_SCOPE'] = 'global'
    with patch.dict(os.environ, outer, clear=True):
        env = isolated_env(directory)
        try:
            yield env
        finally:
            if not prompt.is_file() or prompt.read_text() != 'User-owned prompt':
                raise AssertionError('OpenSpec modified the parent profile')
