"""Kilo compatible-host runner: grading only, no model calls."""

import importlib.util
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location('run_kilo', ROOT / 'evals/run_kilo.py')
KILO = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(KILO)


def tool(name, args, output='', status='completed'):
    return {'type': 'tool_use', 'part': {'tool': name, 'state': {'status': status, 'input': args, 'output': output}}}


class KiloRunnerTests(unittest.TestCase):
    def test_admission_cases_exist_in_the_shared_fixture_table(self):
        for case in KILO.ADMISSION_CASES:
            self.assertIn(case, KILO.CODEX.CASES)
            self.assertTrue((ROOT / 'evals' / case / 'scaffold.sh').is_file())

    def test_skill_tool_sentinel_trace_and_reads_are_recorded(self):
        events = [tool('skill', {'name': 'valkyrja-spec'}, output='...\nvalkyrja-spec:end\n'),
                  tool('read', {'filePath': '/w/.agents/skills/valkyrja-spec/references/actions/archive.md'}),
                  tool('bash', {'command': 'python3 .agents/skills/valkyrja-spec/tools/trace.py . demo --stage pre-archive'})]
        seen = KILO.analyse(events, 'valkyrja-spec')
        self.assertEqual(seen, {'loaded': True, 'sentinel_seen': True, 'trace_ran': True,
                                'skill_files_read': ['valkyrja-spec/references/actions/archive.md']})

    def test_unfinished_tools_and_other_skills_are_not_evidence(self):
        events = [tool('skill', {'name': 'valkyrja-prd'}, status='running'),
                  tool('skill', {'name': 'valkyrja-arch'})]
        self.assertFalse(KILO.analyse(events, 'valkyrja-prd')['loaded'])

    def test_grade_reuses_codex_write_policies_and_reply_checks(self):
        events = [tool('skill', {'name': 'valkyrja-prd'}),
                  {'type': 'text', 'part': {'text': '发布已阻止：Q-REC-002 仍阻塞。'}}]
        ok = KILO.grade('release-blocked-by-open-question', events, [], ROOT, 0)
        self.assertTrue(ok['passed'], ok['failures'])
        bad = KILO.grade('release-blocked-by-open-question', events,
                         ['docs/product/initiatives/rec/prd/releases/v1.1.md'], ROOT, 0)
        self.assertFalse(bad['passed'])

    def test_opt_in_negative_fails_when_the_skill_loads(self):
        report = KILO.grade('routing-prd-declines-unopted', [tool('skill', {'name': 'valkyrja-prd'})], [], ROOT, 0)
        self.assertIn('skill loading did not match the opt-in boundary', report['failures'])


if __name__ == '__main__':
    unittest.main()
