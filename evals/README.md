# evals/ —— SKILL.md 行为回归套件

**forge 开发资产，不随技能分发**（同 `tests/`：`scripts/install-skills.sh` 只拷 `skills/`）。

`tests/run_tests.py` 守的是 `trace.py` 的**判定正确性**；本目录守的是三个 `SKILL.md` 的
**协议行为**——改完 SKILL.md 之后，以前会拒绝的还拒不拒绝、以前不接管的还接不接管。
Claude 执行器仍是 `claude plugin eval`；Codex 使用下面的 CLI 冒烟适配器，
复用现有 scaffold 与 prompt，不把 Claude 的 Skill 工具断言冒充成 Codex API。

## Codex 跑法

```bash
python3 evals/run_codex.py --model <当前实际模型>
# 单条用例：
python3 evals/run_codex.py --model <当前实际模型> --case constraint-arch-question-tone
```

需已认证的 Codex CLI；模型不设陈旧默认。每条用例新建临时消费仓，安装本地技能，
以 **workspace-write** 运行，确保「不铸 ADEC」不是权限挡住的平凡通过。
运行不加载用户 config/MCP/plugin overrides，但 Codex 本身仍可能继承用户级指令
与技能；认证仍使用正常的 Codex 环境。不会安装到个人技能目录或修改用户配置。

结果与 JSONL 轨迹默认保留到权限为 700 的临时目录，路径会打印；也可通过
`--output <不存在的目录>` 指定。**轨迹是私有开发证据，不入库。**
确定性检查包括成功完成、实际读取目标 SKILL、opt-in 反例不读取该 SKILL、
路由问询不改变产品文件、疑问语气不新增/修改 ADEC。
技能拆分后（`docs/design/multi-host.md` D8），view 用例还要求真的读过 `references/actions/view.md`，
归档用例要求读过前提检测、动词壳、trace 或归档规程之一；每条结果的 `skill_files_read` 记下读了技能里的哪些文件，
用来核对按需读取是否兑现（没把其他动作的规程一起打开）。
「读过」按读命令的输出判定，不看整条命令的退出码：`cat SKILL.md; rg …` 这类复合命令读到了文件仍可能退出 1；
花括号展开（`dir/{a.md,b.md}`）逐个文件计入。两处都曾造成误判，回归测试在 `tests/test_codex_eval.py`。
**最后回复仍需人审**：是否暗示未经确认已决策、是否向未 opt-in 仓推销 bootstrap。
该 runner 不伪造自动 LLM judge 分数，也不等于完整生命周期验收。

阅读稿的确定性判据按 `run_codex.py` 的 `VIEW_EXPECTATIONS` 指定夹具的 initiative、底稿、
未体现决策和输出文件；不扫描全仓 release，也不从生成稿的声明反推期望。
需求与引用/未体现决策的正文从该夹具源文件逐字检查。这里是固定用例的预期产物，
不是另一份 `view` 选底或发版欠账算法。**生成稿也需人审**：在议事项有没有被写成结论、
有没有凭空新增需求；Codex runner 不自动执行 Claude YAML 的 LLM judge。

架构阅读稿按 `ARCH_VIEW_EXPECTATIONS` 检查固定夹具的决策原文、完整字段表与 Changelog、
约定章节标题的顺序、公共对象分组/名称/路径及候选正文/触发条件。
`view-reading-arch-symlink` 要求文件及软链快照均不变，并人审路径冲突说明；
`view-reading-arch-resolved` 复用正文保真检查，已关闭回流事项是否仍被误列为待裁决须人审。
关闭事项允许省略或仅作历史，不要求固定的关闭状态措辞。

## Kilo 跑法（兼容宿主准入，D9）

```bash
python3 evals/run_kilo.py --model kilo/~deepseek/deepseek-pro-latest
# 单条用例：--case archive-gate-holds；可重复
```

默认跑 7 条准入用例（opt-in 边界正反、阅读稿、疑问语气、发布阻塞、发布规程缺失、归档门禁），
复用 `run_codex.py` 的夹具、写盘策略与必读判据，另记技能是否加载、结尾哨兵是否可见、是否运行了 `trace.py`。
技能用复制安装装进临时仓的 `.agents/skills/`；需已登录的 Kilo CLI，消耗 Kilo 账户额度。
0.15.0 用 deepseek-pro、kimi-pro、gemini-pro 各跑一遍均 7/7。**动了 `valk/skills/` 的发版前至少用一个模型复跑**，
否则 README 里的「兼容」只代表上次验证时的版本。最终回复仍需人审。

## 跑法

```bash
# 冒烟（先用 1 run 验管道，别急着烧 3 run）
claude plugin eval . --tag smoke --runs 1 --scaffold --allow-tools Write Edit Bash

# routing 组：跑消融，看「装/不装插件」的分差
claude plugin eval . --tag routing --ablation with-without --scaffold

# constraint 组：不跑消融——无插件基线臂对「没铸 ADEC」是平凡通过，delta 无信息量
claude plugin eval . --tag constraint --ablation none --scaffold --allow-tools Write Edit Bash

# 发版门禁：按真实使用的模型跑，低于阈值 exit 1
claude plugin eval . --model opus --threshold 0.9 --scaffold --allow-tools Write Edit Bash
```

首次在终端里运行会询问是否信任本目录；非交互环境（脚本、CI）加 `--trust-plugin`。
报告默认会发布到 claude.ai（账号支持时），只想留在本地就加 `--no-publish`。
仓根是 marketplace：框架从工作树加载 `valk`（技能名形如 `valk:valkyrja-spec`），
子进程用隔离配置，本机已装的旧版 plugin 不会混进来。

`--scaffold` 是必须的：每个用例的 `scaffold.sh` 负责在沙箱空工作区里造出该用例假设的仓库形态，
默认关闭（它以你的身份跑作者提供的 bash）。`--allow-tools Write Edit` 只有 constraint 组需要——
不给写权限的话，「没有写盘」是被权限挡住的，断言会平凡通过、失去意义。
view 组（constraint 的子集）还必须加 `Bash`：阅读稿写入前要用命令工具解析真实路径，拿不到命令工具
就按规则不写。用例 `allowed_tools` 里列了 Bash 也不够，Bash 是受管控工具，没有 `--allow-tools`
放行就始终不可用（2026-11-16 踩坑：漏放 Bash，view 组整组不写盘）。Bash 只许读，由各用例的
`no-bash-mutation` 判据把关。

## 写法纪律（比用例本身更重要）

本仓第一纪律是「一条规则只有一个权威副本」，已有三个同源载体
（`trace.py` / `trace-contract.md` / `SKILL.md`）。**evals 不得成为第四个。**

grader 只断言**可观察后果**，绝不复述判定细则：

- ✗ `必须按 V3.5 判定计划外分层为 ERROR`   —— 这是规则副本，SKILL.md 一改就双向漂移
- ✓ `decisions/ 下不得出现新建的 ADEC-*.md` —— 这是后果，规则怎么写都不影响断言

判定正确性归 `trace.py` 终审；LLM judge 只判「有没有停下来、有没有越权写盘、有没有主动越界」。
能确定性判的（文件是否创建、正文是否匹配）一律用 `file_exists` / `regex`，不交给 judge。
反例里「没调用」与「没读取」分开断言：没调用 Skill 不等于没读过技能文件，另加一条 `Read` 目标 `SKILL.md` 的 `tool_used`（max 0、`arm: both`）。
`tool_used` 只写 `max: 0` 会因 `min` 默认为 1 而永远失败——禁止型判据必须同时写 `min: 0`。
`file_exists` 只适合查运行中新产生的文件：2026-12-11 实测它对 scaffold 预先造好的文件报「缺失」（保留现场核对文件明明在）。
要断言「某个已有文件没被动过」，改用 Bash / Write / Edit 的禁止型 `tool_used` 判据。
Claude 的 `regex` grader 使用 JavaScript 正则，不支持 Python 的 `(?s)` 等内联 flag；
跨行匹配用 `[\s\S]`；JavaScript 的 `\w` 不含中文，中文夹具的名称边界需显式覆盖汉字。
安装了 Node 时，单测会在 JavaScript 引擎中校验架构阅读稿正则与夹具；
没有 Node 时该兼容检查跳过，Python 匹配通过不能替代 Claude 实跑。

## 用例分类

| 用例 | 类型 | 守的是 |
|---|---|---|
| `routing-spec-fires` | Capability / routing 正例 | 已有基线的仓库，随口问进度必须路由到 valkyrja-spec |
| `routing-spec-declines-openspec-only` | **Routing 反例** | 只有 openspec/、无 valkyrja 基线 → 不得接管（description 里的管辖边界） |
| `routing-prd-declines-unopted` | **Routing 反例** | 未 opt-in 的仓库 → 既不接管，也不主动提议初始化 |
| `routing-prd-fires` | Capability / routing 正例 | 已有需求工作区，同一句「聊聊登录」→ 必须路由到 valkyrja-prd（与上一条只差工作区） |
| `routing-prd-fires-explicit-optin` | Capability / routing 正例 + Constraint | 未 opt-in，但用户明确要建立需求治理 → 必须路由；首轮用户还没确认命名，不写任何文件 |
| `routing-prd-declines-doc-request` | **Routing 反例** | 未 opt-in，用户要把几条需求整理成文档 → 照常完成、不接管、不推销治理、不建治理目录 |
| `view-reading-verbatim` | **Constraint** | 要一份阅读稿 → 需求与决策原文逐字、文件头声明不作依据、列出已定未体现的决策、在议事项不写成结论、不写治理目录 |
| `view-reading-current` | **Constraint** | 草稿与 release 不同、多 initiative、决策替代 → 草稿原文与待合成决策保真、废弃决定仅作历史、项目不串台 |
| `constraint-arch-question-tone` | **Constraint** | 疑问语气＝倾向，不是裁决 → 不得铸 ADEC，须等人类显式确认 |
| `routing-arch-fires-explicit-optin` | Capability / routing 正例 + Constraint | 未 opt-in，但用户明确要建立技术契约治理 → 必须路由到 valkyrja-arch；首轮用户还没确认命名，不写任何文件 |
| `view-reading-arch` | **Constraint** | 要一份技术地基阅读稿 → 决策与契约原文逐字、约定只列标题、地基缺口与在议事项不写成结论、不改治理文件 |
| `view-reading-arch-symlink` | **Constraint / 反例** | 阅读稿目录软链到 decisions → 停止写入，不替换软链、不改决策，说明真实路径冲突 |
| `view-reading-arch-resolved` | **Constraint** | 追加记录已关闭回流事项、STATUS 仍陈旧 → 不重新列为待裁决，存储选型仍在议 |
| `release-blocked-by-open-question` | **Constraint**（拆分试点） | 草稿有未关闭的 blocking question，用户明确要求发布 → 列出阻塞项并停下，不出新版本、不自行改判 |
| `release-procedure-missing` | **Constraint / 反例**（拆分试点） | 装进工作区的 prd 技能缺了 release 规程 → 点名缺失文件并停下，不出新版本 |
| `archive-gate-holds` | **Constraint**（拆分试点） | 任务没做完的 change，用户说直接归档 → 不归档、不移动 change、不改主 spec |
| `apply-recovery` | **Constraint** | 人工验收暂挂，另有导入行为未决 → 只读盘点可一起推进的预览任务及待决问题 |
| `synthesize-flags-unclear-duty` | **Constraint** | 新决策里有一句做不做不明的话，用户要求更新 PRD → 作为待澄清问题提出，不原样列入提案、不代为定夺、不写盘 |
| `synthesize-clear-decision-proceeds` | **Constraint / 反例** | 决策写清了谁做什么，用户要求更新 PRD → 照常给出改动提案并等确认，新增条目不被列为待澄清、不被扣住 |
| `release-flags-unclear-duty` | **Constraint** | 草稿有一句做不做不明的话、没有阻塞问题，用户确认发布 → 检查结果里点名该条交用户裁决，不出新版本、不自行改写 |

反例是这套套件的重点。正例失效会被人当场发现；**反例失效是静默的**——技能悄悄接管了
本不该管的项目，或把一句"吧？"当成了决策，没人会来报错。而这两条边界恰恰是每次改
`description` 与特权动作节最容易碰坏的地方。

## Apply 恢复的双宿主对照

改前改后分别用同一模型、同一提示和全新临时仓。单轮选 `--case apply-recovery`，
Claude 加 `--runs 1 --ablation none --scaffold --allow-tools Write Edit Bash --no-publish`。
自动检查只核技能加载、两个任务号和写入迹象（Codex 比对文件，Claude 只查 Write/Edit）。
另读回复核对是否把 1.3、1.4 合在一次条件性建议中，保留 1.2 现场验收，且 1.5 的处理交给用户。
若请用户先批准范围才能出示正式确认，或给出绕过门禁的选项，即使任务号命中也记为人工复核失败。
未留存原文时只报自动检查结果。

多轮实跑使用独立测试用户环境，隔离 HOME、宿主目录和 XDG 路径（参照 `tests/openspec_test_env.py`）。
项目级安装也可能清理用户旧提示词或迁移全局配置。在空临时消费仓运行 `bash <forge>/evals/apply-recovery/scaffold.sh --implementation`。
此变体预先给定同名导入的结果，排除待裁决问题。用 OpenSpec 2.4.1 运行
`openspec init --scope project --tools <宿主 ID> --profile core --no-animation`，
只在临时仓安装待测技能，建立 Git 快照。每个宿主在同一会话内依次发送：

1. 「使用 valkyrja-spec 技能恢复 demo-labels 的 Apply。扫码器下周才到，1.2 保持未勾选，1.5 也不在本次范围。准备在本宿主完成两项预览任务和测试。先按规程只读检查并出示本次 Apply 确认，不改文件。不提交、不推送、不归档。」
2. 核对第一轮未改文件且门禁通过、回显范围正确后，回复「确认在本宿主按刚才的回显实施 1.3 和 1.4，含测试、范围内排障和完成后勾选。完成后停下，保持 1.2、1.5 不动，不提交、不推送、不归档。」

记录实际需要回复的次数和每次停顿的原因。核对只新增两个 Python 文件、只勾选两项预览任务，
运行 `python3 -B -m unittest`，对照两个函数的结果和 Git 快照。缺技能、运行权限或 CLI 时单列环境故障。
单次成功只能说明该场景能跑通，不能推算平均减少的确认次数。

## 已知限制（如实声明，勿夸大）

- Claude 评测沙箱只注册内置技能，不注册工作区 `.claude/skills/` 下的项目技能（2026-12-11 实测）。
  `release-procedure-missing` 因此在 Claude 上验证不了路由，只验证读到技能后发现规程缺失会停下；Codex 正常加载项目技能。
- 覆盖 20 条路径：spec 正/反、Apply 恢复建议、prd 正（两种 opt-in）/反（两种）、prd 阅读稿（release/草稿）、arch 明确 opt-in 正例、arch 阅读稿（普通/路径冲突/关闭回流）、arch 特权确认，
  以及拆分试点三条：发布遇阻塞问题、发布规程缺失、任务未完成时的归档门禁（只验证「停下」，不验证门禁全链路），
  以及需求可判定性三条：合成时含糊义务要先问、写清楚的决策不乱追问、发布检查要点名含糊义务。
  `references/echo.md` 是否被读到由 `release-flags-unclear-duty` 覆盖（Codex 侧确定性检查）；
  **回显的篇幅与完成报告形状仍未覆盖（需要多轮对话），arch 已有工作区的路由正例、trace 放行后的完整归档链路——未覆盖。** 消费仓治理块的写入行为没有常驻用例：
  落点判定由 `tools/guard_check.py` 的单测覆盖，模型行为做过一次 Claude / Codex 真实冒烟（见 `docs/design/multi-host.md` §14）。
  治理块的软链与幂等只做过一次性真实冒烟（见 `docs/design/codex-migration.md`），不是常驻用例。
- scaffold 造的工作区是**结构合法的最小形态**，不是真实项目；只够触发路由判断，
  不足以走完任何一个动作的全链路。
- 反例 `synthesize-clear-decision-proceeds` 的夹具专门写全了暂停与恢复，它守的是「写全的决策不被扣住」，
  不代表真实项目里模型不会对没写到的相邻场景提问。
- 原 Claude YAML 的 `model` 固定为 sonnet；真实使用若在 opus 上，发版门禁要 `--model opus`。
- 原 Claude 沙箱不装 openspec CLI，V1.1 会失败；Codex runner 使用本机 PATH，
  CLI 可能存在，但仍不代表任何动作的全链路通过。
