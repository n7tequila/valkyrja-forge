"""Real-CLI contracts needed before raising the tested OpenSpec upper bound."""
import json
import re
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest

if __package__:
    from .openspec_test_env import protected_env
else:
    from openspec_test_env import protected_env


@unittest.skipUnless(shutil.which('openspec'), 'OpenSpec CLI not installed')
class OpenSpecCompatibilityTests(unittest.TestCase):
    def test_governance_contracts(self):
        with tempfile.TemporaryDirectory(prefix='valk-compat-') as directory, \
                protected_env(Path(directory)) as env:
            self.assertEqual(Path(env['HOME']), Path(directory) / 'user')
            self.assertEqual(Path(env['CODEX_HOME']), Path(env['HOME']) / '.codex')
            self.assertNotIn('OPENSPEC_SKILLS_SCOPE', env)
            root = Path(directory) / 'consumer'
            root.mkdir()

            def run(*args, code=0):
                result = subprocess.run(['openspec', *args], cwd=root, env=env,
                                        stdin=subprocess.DEVNULL, capture_output=True, text=True, timeout=30)
                self.assertEqual(result.returncode, code, result.stdout + result.stderr)
                return result.stdout

            def write(path, content):
                target = root / path
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text(content)

            version = tuple(map(int, re.search(r'(\d+)\.(\d+)\.(\d+)', run('--version')).groups()))
            scope = ['--scope', 'project'] if '--scope' in run('init', '--help') else []
            if version == (2, 4, 1):
                self.assertEqual(json.loads(run('config', 'list', '--json'))['profile'], 'core')
                run('config', 'get', 'workflows', code=1)
            run('init', '--tools', 'codex,claude', '--profile', 'core', '--no-animation', *scope)
            for host in ('.agents', '.claude'):
                self.assertTrue((root / host / 'skills/openspec-apply-change/SKILL.md').is_file())
            # 2.4.0 accepts the flag but only 2.4.1+ persists it at init.
            if version >= (2, 4, 1):
                self.assertIn('skillsScope: project', (root / 'openspec/config.yaml').read_text())
            if version == (2, 4, 1):
                profile = Path(env['XDG_CONFIG_HOME']) / 'openspec/config.json'
                plan = json.loads(run('update', '--dry-run', '--json'))
                self.assertFalse(profile.exists())
                # The CLI abbreviates paths under its own HOME.
                paths = [item['path'].replace('~/', env['HOME'] + '/', 1)
                         for item in plan['changes']]
                self.assertIn(profile.resolve(), [Path(path).resolve() for path in paths])
            run('update')
            if version == (2, 4, 1):
                self.assertEqual(json.loads(profile.read_text())['profile'], 'core')
                self.assertIn('skillsScope: project', (root / 'openspec/config.yaml').read_text())
            for host in ('.agents', '.claude'):
                self.assertTrue((root / host / 'skills/openspec-apply-change/SKILL.md').is_file())
            config = ('schema: spec-driven\n' + ('skillsScope: project\n' if scope else '') +
                      'context: Compatibility context sentinel.\nrules:\n'
                      '  specs:\n    - Keep compatibility rule sentinel.\n')
            write('openspec/config.yaml', config)
            purpose = 'Provide a stable example capability for testing governance metadata and nested archive behavior.'
            requirement = ('### Requirement: Existing behavior\nSources: REQ-T-001\n\n'
                           'The system SHALL preserve the existing behavior.\n\n'
                           '#### Scenario: existing\n- WHEN a request arrives\n- THEN return the expected result\n')
            write('openspec/specs/cap/spec.md', '# cap\n\n## Purpose\n' + purpose +
                  '\n\n## Requirements\n\n' + requirement)
            run('new', 'change', 'compat-probe')
            base = 'openspec/changes/compat-probe/'
            write(base + 'proposal.md', '# Proposal\n\n## Why\nVerify compatibility.\n\n'
                  '## What Changes\nPreserve metadata.\n\n## Capabilities\n'
                  '### New Capabilities\n- `nested/leaf`: example\n'
                  '### Modified Capabilities\n- `cap`: example\n\n'
                  '## Impact\nTest only.\n\n## Requirement Authority\n'
                  'Baseline: docs/product/baselines/T-v1.0.md\nCovered-FRIDs: REQ-T-001, REQ-T-002\n')
            write(base + 'design.md', '# Design\n\nPreserve the existing interfaces.\n')
            tasks = '## 1. Implementation\n- [x] 1.1 Implement behavior\n\n## Workflow follow-up\n- Archive later\n'
            write(base + 'tasks.md', tasks)
            modified = ('### Requirement: Existing behavior\nSources: REQ-T-001, REQ-T-002\n\n'
                        'The system SHALL return the revised result.\n\n'
                        '#### Scenario: existing\n- WHEN a request arrives\n- THEN return the revised result\n')
            write(base + 'specs/cap/spec.md', '## MODIFIED Requirements\n\n' + modified)
            added = requirement.replace('Existing behavior', 'New behavior')
            write(base + 'specs/nested/leaf/spec.md', '## Purpose\n' + purpose +
                  '\n\n## ADDED Requirements\n\n' + added)
            run('validate', 'compat-probe', '--strict')
            listing = json.loads(run('list', '--changes', '--json'))
            self.assertIn('compat-probe', [item['name'] for item in listing['changes']])
            instructions = json.loads(run('instructions', 'specs', '--change', 'compat-probe', '--json'))
            self.assertIn('Compatibility context sentinel.', instructions['context'])
            self.assertIn('Keep compatibility rule sentinel.', instructions['rules'])
            unbound = json.loads(run('instructions', 'specs', '--json', code=1))
            self.assertNotIn('Keep compatibility rule sentinel.', json.dumps(unbound))
            self.assertEqual(json.loads(run('instructions', 'apply', '--change', 'compat-probe', '--json'))['state'], 'all_done')
            write(base + 'tasks.md', tasks + '\n## 2. Review\n- [ ] 2.1 Review changes\n')
            pending = json.loads(run('instructions', 'apply', '--change', 'compat-probe', '--json'))
            self.assertEqual(pending['state'], 'ready')
            self.assertIn('Review changes', json.dumps(pending['tasks']))
            if version == (2, 4, 1):
                self.check_lifecycle(run, write, config)
            run('validate', 'compat-probe', '--strict')
            write(base + 'tasks.md', tasks + '\n## 2. Review\n- [x] 2.1 Review changes\n')
            write('openspec/config.yaml', 'schema: [\n')
            ignored = run('instructions', 'specs', '--change', 'compat-probe', '--json')
            self.assertNotIn('Compatibility context sentinel.', ignored)
            # Before 1.16, validate silently ignored malformed project config.
            run('validate', 'compat-probe', '--strict', code=1 if version >= (1, 16, 0) else 0)
            write('openspec/config.yaml', config)
            run('archive', 'compat-probe', '--yes')
            for capability, expected in [('cap', modified), ('nested/leaf', added)]:
                merged = (root / 'openspec/specs' / capability / 'spec.md').read_text()
                self.assertIn(expected.strip(), merged)
                self.assertIn(purpose, merged)
                run('validate', capability, '--type', 'spec', '--strict')
                shown = json.loads(run('show', capability, '--type', 'spec', '--json'))
                self.assertEqual(len(shown['requirements']), 1)
                shown_text = shown['requirements'][0]['text']
                self.assertEqual(shown_text.splitlines()[0], expected.splitlines()[1])
                self.assertIn(expected.splitlines()[3], shown_text)
            nested = root / 'openspec/specs/nested/leaf/spec.md'
            merged = nested.read_text()
            for length, code in ((49, 1), (50, 0)):
                nested.write_text(merged.replace(purpose, 'x' * length))
                run('validate', 'nested/leaf', '--type', 'spec', '--strict', code=code)

    def check_lifecycle(self, run, write, config):
        path = 'openspec/config.yaml'
        hooks = ('lifecycle:\n  actions:\n    note:\n      instructions: Review the report.\n'
                 '  triggers:\n    - on: change.create.completed\n      action: note\n      mode: auto\n'
                 '    - on: change.archive.before\n      action: note\n      mode: suggest\n'
                 '    - on: change.apply.before\n      action: note\n      mode: auto\n'
                 '    - on: change.apply.completed\n      action: note\n      mode: suggest\n')
        args = ('instructions', 'apply', '--change', 'compat-probe', '--json')
        write(path, config + hooks)
        create = json.loads(run('instructions', 'create', '--json'))
        archive = json.loads(run('instructions', 'archive', '--change', 'compat-probe', '--json'))
        self.assertEqual(create['lifecycle']['completed'][0]['mode'], 'auto')
        self.assertEqual(archive['lifecycle']['before'][0]['mode'], 'suggest')
        actions = json.loads(run(*args))['lifecycle']
        self.assertEqual(actions['before'][0]['mode'], 'auto')
        self.assertEqual(actions['completed'][0]['mode'], 'suggest')
        write(path, config + hooks.replace('mode: auto', 'mode: invalid'))
        invalid = json.loads(run(*args))
        self.assertEqual(invalid['state'], 'ready')
        self.assertIn('lifecycleError', invalid)
        write(path, config)


if __name__ == '__main__':
    unittest.main()
