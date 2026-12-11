"""Guard-block checker: every repo shape the template's writing rules allow or forbid."""

import importlib.util
import os
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('guard_check', ROOT / 'valk/shared/guard_check.py')
GC = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(GC)
TEMPLATE = ROOT / 'valk/shared/guard-block.md'
BLOCK = GC.template_block(TEMPLATE)
RULES_A = '<!-- valkyrja:rules —— 由 valkyrja 技能维护；勿手改本文件 -->\n@../../AGENTS.md\n'


class GuardCheckTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.repo = Path(self.tmp.name)

    def write(self, relative, text):
        path = self.repo / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding='utf-8')

    def run_check(self):
        return GC.check(self.repo, TEMPLATE)

    def test_agents_only_repo_is_readable_by_every_host(self):
        self.write('AGENTS.md', '# project\n\n' + BLOCK + '\n')
        report = self.run_check()
        self.assertEqual(report.errors, [])
        self.assertTrue(any('reads AGENTS.md directly' in n for n in report.notes))

    def test_claude_md_without_route_is_an_error(self):
        self.write('AGENTS.md', BLOCK)
        self.write('CLAUDE.md', '# my rules\n')
        self.assertTrue(any('cannot reach' in e for e in self.run_check().errors))

    def test_rules_file_option_a_makes_it_readable(self):
        self.write('AGENTS.md', BLOCK)
        self.write('CLAUDE.md', '# my rules\n')
        self.write('.claude/rules/valkyrja.md', RULES_A)
        report = self.run_check()
        self.assertEqual(report.errors, [])
        self.assertTrue(any('option A' in n for n in report.notes))

    def test_rules_file_option_b_must_match_the_template(self):
        self.write('AGENTS.md', BLOCK)
        self.write('CLAUDE.md', '# my rules\n')
        self.write('.claude/rules/valkyrja.md', BLOCK)
        self.assertEqual(self.run_check().errors, [])
        self.write('.claude/rules/valkyrja.md', BLOCK.replace('不要直接手改', '可以手改'))
        self.assertTrue(any('drifted' in e for e in self.run_check().errors))

    def test_user_import_line_counts_and_commented_import_does_not(self):
        self.write('AGENTS.md', BLOCK)
        self.write('CLAUDE.md', '# my rules\n\n@AGENTS.md\n')
        self.assertEqual(self.run_check().errors, [])
        self.write('CLAUDE.md', '# my rules\n<!-- note @AGENTS.md -->\n')
        self.assertTrue(any('cannot reach' in e for e in self.run_check().errors))

    def test_dot_claude_import_and_symlink_count(self):
        self.write('AGENTS.md', BLOCK)
        self.write('.claude/CLAUDE.md', '@../AGENTS.md\n')
        self.assertEqual(self.run_check().errors, [])
        (self.repo / '.claude/CLAUDE.md').unlink()
        os.symlink('AGENTS.md', self.repo / 'CLAUDE.md')
        self.assertEqual(self.run_check().errors, [])

    def test_route_to_agents_without_a_matching_block_is_an_error(self):
        self.write('AGENTS.md', '# no block\n')
        self.write('CLAUDE.md', '@AGENTS.md\n')
        errors = self.run_check().errors
        self.assertTrue(any('no valkyrja block' in e for e in errors))
        self.assertTrue(any('no matching block' in e for e in errors))

    def test_old_version_and_malformed_markers_are_reported(self):
        self.write('AGENTS.md', BLOCK.replace('不要直接手改', '别改'))
        self.assertTrue(any('old version' in e for e in self.run_check().errors))
        self.write('AGENTS.md', BLOCK + '\n' + BLOCK)
        self.assertTrue(any('malformed' in e for e in self.run_check().errors))

    def test_legacy_claude_block_is_a_migration_warning(self):
        self.write('AGENTS.md', BLOCK)
        self.write('CLAUDE.md', '# rules\n' + BLOCK)
        report = self.run_check()
        self.assertEqual(report.errors, [])
        self.assertTrue(any('pre-0.16' in w for w in report.warnings))
        self.write('.claude/rules/valkyrja.md', RULES_A)
        self.assertTrue(any('two copies' in w for w in self.run_check().warnings))

    def test_override_file_is_warned(self):
        self.write('AGENTS.md', BLOCK)
        self.write('AGENTS.override.md', '# codex only\n')
        self.assertTrue(any('AGENTS.override.md' in w for w in self.run_check().warnings))

    def test_cli_exit_codes(self):
        self.assertEqual(GC.main([str(self.repo), '--template', str(TEMPLATE)]), 1)
        self.write('AGENTS.md', BLOCK)
        self.assertEqual(GC.main([str(self.repo), '--template', str(TEMPLATE)]), 0)
        self.assertEqual(GC.main([str(self.repo), '--template', str(self.repo / 'missing.md')]), 2)


if __name__ == '__main__':
    unittest.main()
