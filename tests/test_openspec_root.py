"""Trace must bind the local change to the target selected by OpenSpec."""
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

if __package__:
    from .openspec_test_env import protected_env
else:
    from openspec_test_env import protected_env

ROOT = Path(__file__).resolve().parents[1]
TRACE = ROOT / 'valk/skills/valkyrja-spec/tools/trace.py'
NAME = 'demo-labels'


class TraceRootTests(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix='valk-root-')
        self.addCleanup(directory.cleanup)
        self.base = Path(directory.name).resolve()
        stack = ExitStack()
        self.addCleanup(stack.close)
        self.env = stack.enter_context(protected_env(self.base))
        self.repo = self.base / 'local'
        self.repo.mkdir()
        self.change = self.repo / 'openspec/changes' / NAME
        self.other = self.base / 'other'
        self.other.mkdir()
        self.run_ok('bash', str(ROOT / 'evals/apply-recovery/scaffold.sh'), '--implementation')

    def run_command(self, *args):
        return subprocess.run(args, cwd=self.repo, env=self.env, stdin=subprocess.DEVNULL,
                              capture_output=True, text=True, timeout=30)

    def run_ok(self, *args):
        result = self.run_command(*args)
        self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
        return result.stdout

    def assert_blocked(self, stage='pre-apply'):
        result = self.run_command(sys.executable, str(TRACE), '.', NAME, '--stage', stage)
        self.assertEqual(result.returncode, 1, result.stdout + result.stderr)
        self.assertIn('✗ V1.2', result.stdout)

    def test_targets_and_paths(self):
        # Vary just one field per run, keeping every other gate green.
        cli = self.base / 'openspec'
        cli.write_text(f'#!{sys.executable}\n' + """
import os, sys
print(os.environ[sys.argv[1]])
sys.exit(int(os.environ.get('FAIL') == sys.argv[1]))
""")
        cli.chmod(0o755)
        self.env.update(PATH=str(self.base), **{'--version': '2.4.1'})
        alias = self.base / 'alias'
        alias.symlink_to(self.repo, target_is_directory=True)
        target = {'root': {'path': str(alias), 'source': 'nearest'}}
        named = dict(target, changeName=NAME)
        status = dict(named, changeRoot=str(self.change), artifacts=[{'id': 'tasks', 'status': 'done'}])
        apply = dict(named, changeDir=str(self.change), tasks=[{'sourcePath': str(self.change / 'tasks.md')}])
        replies = {'context': target, 'status': status, 'instructions': apply,
                   'list': dict(target, changes=[{'name': NAME}]),
                   'validate': dict(target, items=[{'id': NAME, 'type': 'change', 'valid': True}])}
        self.env.update({cmd: json.dumps(data) for cmd, data in replies.items()})
        self.run_ok(sys.executable, str(TRACE), str(alias), NAME)
        for flags in [('--store', 'demo-store'), ('--store=demo-store',)]:
            result = self.run_command(sys.executable, str(TRACE), '.', NAME, *flags)
            self.assertEqual(result.returncode, 2, result.stdout + result.stderr)
        foreign = self.other / 'openspec/changes' / NAME
        shutil.copytree(self.change, foreign)
        for cmd, patch in [('context', {'root': {'path': '.'}}), ('context', {'root': {}}),
                           ('context', {'root': {'path': str(alias), 'source': 'store'}}),
                           ('status', {'changeRoot': str(foreign)}), ('status', {'changeName': 'other'}),
                           ('instructions', {'changeDir': str(foreign)}),
                           ('instructions', {'tasks': {}}),
                           ('instructions', {'tasks': [{'sourcePath': str(foreign / 'tasks.md')}]})] + [
                               (key, {'root': {'path': str(self.other)}}) for key in replies]:
            with self.subTest(cmd=cmd, patch=patch):
                self.env[cmd] = json.dumps(dict(replies[cmd], **patch))
                self.assert_blocked()
                self.env[cmd] = json.dumps(replies[cmd])
        self.env['FAIL'] = 'instructions'
        self.run_ok(sys.executable, str(TRACE), '.', NAME, '--stage', 'pre-archive')
        self.assert_blocked()
        self.env['FAIL'] = 'context'
        self.assert_blocked('pre-archive')
        del self.env['FAIL']
        self.env['status'] = 'invalid JSON'
        self.assert_blocked('pre-archive')
        self.env['status'] = json.dumps(status)
        shutil.rmtree(self.change)
        self.change.symlink_to(foreign, target_is_directory=True)
        self.assert_blocked('pre-archive')

    @unittest.skipUnless(shutil.which('openspec'), 'OpenSpec CLI not installed')
    def test_same_name_in_external_store(self):
        if self.run_ok('openspec', '--version').strip() != '2.4.1':
            self.skipTest('OpenSpec 2.4.1 store fixture')
        self.run_ok('openspec', 'store', 'setup', 'demo-store', '--path', str(self.other),
                    '--no-init-git', '--json')
        foreign = self.other / 'openspec/changes' / NAME
        shutil.copytree(self.change, foreign)
        (foreign / 'tasks.md').write_text('## 1. Other work\n- [ ] 1.1 Review another task\n')
        args = ('openspec', 'instructions', 'apply', '--change', NAME, '--json')
        for path, flags in [(self.change, []), (foreign, ['--store', 'demo-store'])]:
            data = json.loads(self.run_ok(*args, *flags))
            self.assertEqual(data['state'], 'ready')
            self.assertEqual(Path(data['changeDir']).resolve(), path)
        # Simulate a host passing its store selection only on delegation.
        self.env['REAL_CLI'] = shutil.which('openspec')
        wrapper = self.base / 'openspec'
        wrapper.write_text('#!/bin/sh\nif [ "$1" = instructions ]; then set -- "$@" --store demo-store; fi\n'
                           'exec "$REAL_CLI" "$@"\n')
        wrapper.chmod(0o755)
        self.env['PATH'] = str(self.base) + os.pathsep + self.env['PATH']
        self.assert_blocked()
