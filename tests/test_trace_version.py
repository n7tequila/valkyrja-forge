"""V1.1 version boundaries, independent of the installed OpenSpec CLI."""
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest

ROOT = Path(__file__).resolve().parents[1]
TRACE = ROOT / 'valk/skills/valkyrja-spec/tools/trace.py'


class TraceVersionTests(unittest.TestCase):
    def test_supported_and_unsupported_versions(self):
        with tempfile.TemporaryDirectory(prefix='valk-version-') as directory:
            cli = Path(directory) / 'openspec'
            cli.write_text(f'#!{sys.executable}\nimport os, sys\n'
                           'if sys.argv[1:] == ["--version"]:\n'
                           '    print(os.environ["TEST_OPENSPEC_VERSION"])\n'
                           'else:\n    sys.exit(1)\n')
            cli.chmod(0o755)
            for version, expected in [('1.8.9', 'low'), ('1.9.0', 'ok'), ('1.10.0', 'ok'),
                                      ('2.0.0', 'ok'), ('2.4.0', 'ok'), ('2.4.1', 'ok'),
                                      ('2.4.2', 'high'), ('2.5.0', 'high'), ('3.0.0', 'high')]:
                with self.subTest(version=version):
                    result = subprocess.run(
                        [sys.executable, str(TRACE), str(ROOT / 'tests/fixtures/repo'), 'case-added'],
                        env=dict(os.environ, PATH=directory, TEST_OPENSPEC_VERSION=version),
                        capture_output=True, text=True, timeout=30)
                    self.assertNotEqual(result.returncode, 2, result.stdout + result.stderr)
                    lines = '\n'.join(line for line in result.stdout.splitlines() if 'V1.1' in line)
                    self.assertEqual('版本过低' in lines, expected == 'low', lines)
                    self.assertEqual('高于已实测验证区间' in lines, expected == 'high', lines)
                    if expected == 'ok':
                        self.assertIn('✓ V1.1', lines)
                    self.assertEqual('✗ V1.1' in lines, expected == 'low')
                    self.assertEqual('! V1.1' in lines, expected == 'high')


if __name__ == '__main__':
    unittest.main()
