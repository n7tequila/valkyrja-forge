"""Cross-host packaging checks; no model calls or personal installation."""

import importlib.util
import json
import re
import unittest
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]

# 宿主专属调用写法：/valk:x、$valk:x、$valkyrja-x、/valkyrja-x、$openspec-x、/openspec-x、/opsx:x。
# 只认出现在行首、空白或反引号之后的形态，路径里的 skills/valkyrja-spec/ 不算。
HOST_INVOCATION = re.compile(
    r'(?:(?<=`)|(?<=\s)|^)(?:[$/]valk:[a-z][a-z0-9-]*|\$valkyrja-[a-z]+|/valkyrja-[a-z]+'
    r'|\$openspec-[a-z-]+|/openspec-[a-z-]+|/opsx:[a-z-]+)', re.M)
# 永久豁免：openspec-compatibility.md 记的是 OpenSpec 各版本在各宿主下的落地形态（1.x 的 /opsx:*、
# 旧产物识别、不存在的写法），属版本兼容事实；当前调用形态只在宿主表（docs/design/multi-host.md D1，A 方案）。
INVOCATION_EXEMPT = {
    'valk/skills/valkyrja-spec/references/openspec-compatibility.md',
}
SKILL_BYTE_BUDGET = 24_000
# 尚未按动作拆分的技能（docs/design/multi-host.md D8）；拆完一个删一个。
BUDGET_MIGRATION_PENDING = set()  # 三个技能均已按动作拆分（D8）
ACTION_REFERENCE = re.compile(r'references/actions/[a-z0-9-]+\.md')


class PackagingTests(unittest.TestCase):
    def test_each_plugin_identity_and_version_match_all_manifests(self):
        marketplace = json.loads((ROOT / '.claude-plugin/marketplace.json').read_text())
        entries = {entry['name']: entry for entry in marketplace['plugins']}
        self.assertEqual(set(entries), {'valk', 'valk-tools'})
        for name, entry in entries.items():
            with self.subTest(plugin=name):
                portable = json.loads((ROOT / name / 'plugin.json').read_text())
                claude = json.loads((ROOT / name / '.claude-plugin/plugin.json').read_text())
                self.assertEqual(portable['name'], name)
                self.assertEqual(claude['name'], name)
                self.assertEqual(portable['version'], claude['version'])
                self.assertEqual(portable['version'], entry['version'])
                self.assertEqual(entry['source'], './' + name)
                self.assertEqual(portable['$schema'],
                                 'https://agent-plugins.org/schemas/1.0.0/plugin.schema.json')

    def test_all_skills_have_discoverable_frontmatter(self):
        for plugin, count in (('valk', 3), ('valk-tools', 4)):
            paths = sorted((ROOT / plugin / 'skills').glob('*/SKILL.md'))
            self.assertEqual(len(paths), count)
            for path in paths:
                with self.subTest(skill=path.parent.name):
                    content = path.read_text()
                    match = re.match(r'\A---\n(.*?)\n---\n', content, re.S)
                    self.assertIsNotNone(match)
                    fields = match.group(1)
                    self.assertRegex(fields, r'(?m)^name: ' + re.escape(path.parent.name) + r'\s*$')
                    self.assertRegex(fields, r'(?m)^description: \S')

    def test_consumer_guard_is_one_template_carried_by_each_skill(self):
        paths = sorted((ROOT / 'valk/skills').glob('*/templates/guard-block.md'))
        self.assertEqual(len(paths), 3)
        contents = [path.read_text() for path in paths]
        self.assertEqual(len(set(contents)), 1)
        self.assertIn('<!-- valkyrja:begin', contents[0])
        self.assertEqual(contents[0].count('<!-- valkyrja:begin'), 1)
        self.assertEqual(contents[0].count('<!-- valkyrja:end -->'), 1)
        self.assertEqual(list((ROOT / 'valk/skills').glob('*/templates/*-guard-block.md')), [])

    def test_every_skill_points_at_the_guard_template(self):
        for path in sorted((ROOT / 'valk/skills').glob('*/SKILL.md')):
            with self.subTest(skill=path.parent.name):
                self.assertIn('templates/guard-block.md', path.read_text())
        shipped = list((ROOT / 'valk').rglob('*.md')) + [ROOT / 'README.md', ROOT / 'README.zh-CN.md']
        for path in shipped:
            with self.subTest(path=str(path.relative_to(ROOT))):
                self.assertNotRegex(path.read_text(), r'(claude|agents)-guard-block')

    def test_shared_skill_passages_are_identical(self):
        # 三个技能可独立安装，只能各带一份；逐字一致由这里守，不靠人工 md5。
        starts = {'宿主适配': '## 宿主适配（共享协议）\n',
                  '回显可读性': '**回显可读性（代号不裸奔）**',
                  '回显范围': '**回显范围（列出的才执行）**',
                  '消费仓宿主治理块': '**消费仓宿主治理块**'}
        texts = {path.parent.name: path.read_text()
                 for path in sorted((ROOT / 'valk/skills').glob('*/SKILL.md'))}
        self.assertEqual(len(texts), 3)
        for label, start in starts.items():
            with self.subTest(passage=label):
                passages = set()
                for name, text in texts.items():
                    self.assertEqual(text.count(start), 1, name)
                    begin = text.index(start)
                    end = text.find('\n## ' if start.startswith('##') else '\n\n', begin + len(start))
                    passages.add(text[begin:end])
                self.assertEqual(len(passages), 1)

    def test_documented_invocation_names_exist(self):
        skills = {plugin: {p.parent.name for p in (ROOT / plugin / 'skills').glob('*/SKILL.md')}
                  for plugin in ('valk', 'valk-tools')}
        commands = {p.stem for p in (ROOT / 'valk/commands').glob('*.md')}
        bare = skills['valk'] | skills['valk-tools']
        docs = [ROOT / 'README.md', ROOT / 'README.zh-CN.md', ROOT / 'CLAUDE.md',
                ROOT / 'evals/README.md', ROOT / 'valk-tools/README.md']
        docs += sorted((ROOT / 'valk').rglob('*.md')) + sorted((ROOT / 'valk-tools').rglob('*.md'))
        pattern = re.compile(r'(?<![\w-])([$/]?)(valk-tools|valk):([a-z][a-z0-9-]*)')
        for path in docs:
            text = path.read_text()
            for prefix, plugin, name in pattern.findall(text):
                with self.subTest(path=str(path.relative_to(ROOT)), name=plugin + ':' + name):
                    known = skills[plugin] | (commands if plugin == 'valk' and prefix != '$' else set())
                    self.assertIn(name, known)
            for name in re.findall(r'(?<![\w$])\$((?:valkyrja|host|context|merge|refactor|claude)-[a-z0-9-]+)', text):
                with self.subTest(path=str(path.relative_to(ROOT)), name='$' + name):
                    self.assertIn(name, bare)

    def test_shared_sources_are_copied_verbatim_into_each_skill(self):
        # 三个技能可独立安装，共用文件各带一份；唯一来源在 valk/shared/，副本由脚本生成。
        spec = importlib.util.spec_from_file_location('sync_shared', ROOT / 'scripts/sync-shared.py')
        sync_shared = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(sync_shared)
        copies = list(sync_shared.planned_copies())
        self.assertEqual(len(copies), 3 * len(sync_shared.SHARED_FILES))
        self.assertEqual(set(sync_shared.SKILL_NAMES),
                         {p.parent.name for p in (ROOT / 'valk/skills').glob('*/SKILL.md')})
        self.assertEqual(sync_shared.stale_copies(), [],
                         'copies are stale: run scripts/sync-shared.py')

    def test_host_specific_invocations_live_only_in_the_host_table(self):
        # 正文只写裸技能名；宿主专属调用写法只登记在 references/hosts.md。
        offenders = {}
        for path in sorted((ROOT / 'valk/skills').rglob('*.md')):
            if path.name == 'hosts.md':
                continue
            relative = str(path.relative_to(ROOT))
            hits = HOST_INVOCATION.findall(path.read_text())
            if hits:
                offenders[relative] = hits
        for relative in sorted(set(offenders) - INVOCATION_EXEMPT):
            with self.subTest(path=relative):
                self.fail(f'host-specific invocation {offenders[relative]}: '
                          'write the bare skill name, see references/hosts.md')
        for relative in sorted(INVOCATION_EXEMPT):
            with self.subTest(path=relative):
                self.assertTrue((ROOT / relative).is_file(), 'exempt file no longer exists')

    def test_each_skill_main_file_fits_the_byte_budget(self):
        # 已知宿主（Antigravity）只加载 SKILL.md 正文前 24,000 字节；按整文件计，留出余量。
        for path in sorted((ROOT / 'valk/skills').glob('*/SKILL.md')):
            name = path.parent.name
            size = len(path.read_bytes())
            with self.subTest(skill=name, size=size):
                if name in BUDGET_MIGRATION_PENDING:
                    self.assertGreater(size, SKILL_BYTE_BUDGET,
                                       'fits now: remove it from BUDGET_MIGRATION_PENDING')
                else:
                    # Codex 0.180.0 插件调用实测在 8,000 字节截断，给入口预留余量。
                    budget = 7_600 if name == 'valkyrja-spec' else SKILL_BYTE_BUDGET
                    self.assertLessEqual(size, budget)

    def test_split_skills_end_with_their_truncation_sentinel(self):
        # 截断哨兵：开头只提示，完整标记只在最后一行出现一次（docs/design/multi-host.md D8）。
        for path in sorted((ROOT / 'valk/skills').glob('*/SKILL.md')):
            name = path.parent.name
            if name in BUDGET_MIGRATION_PENDING:
                continue
            with self.subTest(skill=name):
                text = path.read_text()
                marker = name + ':end'
                self.assertEqual(text.rstrip('\n').splitlines()[-1], marker)
                self.assertEqual(text.count(marker), 1)

    def test_spec_workflow_entrypoints_and_sentinel(self):
        root = ROOT / 'valk/skills/valkyrja-spec'
        workflow = (root / 'references/workflow.md').read_text()
        marker = 'valkyrja-spec:workflow:end'
        self.assertEqual(workflow.rstrip().splitlines()[-1], marker)
        self.assertEqual(workflow.count(marker), 1)
        self.assertIn('## 意图路由', workflow)
        for path in (ROOT / 'valk/commands/spec.md', root / 'references/cross-host.md'):
            with self.subTest(path=path):
                self.assertIn('references/workflow.md', path.read_text())

    def test_action_procedures_are_reachable_from_the_main_file(self):
        # 路由指向的规程必须存在；references/actions/ 里的每份规程都要能从主文件到达。
        for skill in sorted((ROOT / 'valk/skills').glob('*/SKILL.md')):
            root = skill.parent
            entry = skill.read_text()
            if root.name == 'valkyrja-spec':
                self.assertIn('先完整读取本技能的 `references/workflow.md`', entry)
                entry += (root / 'references/workflow.md').read_text()
            mentioned = set(ACTION_REFERENCE.findall(entry))
            present = {str(p.relative_to(root)) for p in (root / 'references/actions').glob('*.md')}
            with self.subTest(skill=root.name):
                self.assertEqual(sorted(mentioned - present), [], 'routed procedure missing')
                self.assertEqual(sorted(present - mentioned), [], 'procedure not reachable')

    def test_trace_is_bundled_once_with_the_spec_skill(self):
        self.assertTrue((ROOT / 'valk/skills/valkyrja-spec/tools/trace.py').is_file())
        self.assertEqual(list((ROOT / 'valk').rglob('trace.py')),
                         [ROOT / 'valk/skills/valkyrja-spec/tools/trace.py'])


if __name__ == '__main__':
    unittest.main()
