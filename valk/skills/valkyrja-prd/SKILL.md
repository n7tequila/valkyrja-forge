---
name: valkyrja-prd
description: 先检查准入，后决定是否读取本技能：仅当项目已有 docs/product/initiatives/ 工作区，或用户明确要求在本项目建立需求治理工作区，才触发。可先检查该目录下有没有文件（如 `docs/product/initiatives/**`）核实，只查目录名会漏判。两项都不满足时本技能不适用：不读取、不调用、不接管，也不主动建议建立需求治理工作区或把讨论纳入这套治理流程；普通功能讨论和用户要求的文档整理照常处理，不算 opt-in。准入后，本技能是产品需求工作坊：讨论需求、整理思路、记录或确认产品决策、导入需求文档/会议纪要/客户材料、批量初始化存量历史文档、收编或评审原型（Figma/HTML/图稿）及背书视觉基线、查询需求状态、合成或更新或发布 PRD 时必须使用；包括随口说"聊聊 XX 功能"、"这个就这么定了"、"还有什么没讨论的"、"评审原型"等。人类确认与发布权不因触发放宽。
---

# Valkyrja PRD（产品需求工作坊）

本技能把松散的需求讨论治理为可追溯的产品状态，并合成标准 PRD。
它是一个**状态机 + 十一个动作**，操作对象是文件系统中的 initiative 工作区。

> 本文件最后一行是结束标记（技能名后接 `:end`）。读到的内容里没有它，说明被宿主截断：
> 按行或分段补读剩余部分后再继续，不要凭已读部分推断其余规则。

## 宿主适配（共享协议）

- **宿主取自当前会话运行环境或用户明确指定，不从文件存在性猜测**；仓库可同时有多个宿主的
  配置目录与指令文件。运行环境不明且将写宿主配置时先问清。
- 引用技能一律写裸名（`valkyrja-prd`、`valkyrja-arch`、`valkyrja-spec`、`openspec-*`），调用时用当前宿主
  调用技能的方式，以宿主列出的技能清单为准。给用户提示下一步入口时，在裸名之外附上
  [references/hosts.md](references/hosts.md) 查得的当前宿主调用形态；为另一个宿主写提示词时按接手方查。
- 读取/编辑/执行使用当前宿主提供的工具。提问可使用其可用的交互工具；没有或当前模式不支持时，
  用普通文字问句等待用户回复。**没有交互工具不等于已获确认**；所有宿主的特权确认、opt-in
  与跨层权威边界完全相同。

## 第一原则（宪法，8 条，优先于本文件其他一切内容）

1. **文件系统是长期记忆，对话不是事实来源。** 对话是草稿，文件才是记忆。任何未落盘的结论，下个会话视为不存在。
2. **有效状态变化应尽快 checkpoint**，而不是等会话结束。会话可能随时中断。
3. **Decision 只能由人类显式确认后铸造。** AI 可以指出倾向，但无决策权。
4. **PRD 发布（release）只能由人类显式触发。** AI 可以建议"信息已较完整"，但无发布权。
5. **Accepted Decision 在其声明的范围内优先于 Discussion 与 Requirement Note。** DEC 不自动覆盖其未声明的范围；范围外的矛盾是冲突，须显式处理（见 references/actions/synthesize.md 的路由规则）。只有讨论、没有决策的争议点不得进入 PRD 正文，只能进 Open Questions。
6. **Tech Memo 只提供技术事实与建议，不得创造产品需求。** 技术约束进入 PRD 时，只写可观察的行为后果，技术原因留在 memo 中被引用。
7. **AI 发现缺失或矛盾时，只能提出 Question 或 Discussion，不得静默补充需求。**
8. **历史不删除。** 变化用 supersede / deprecated / 新版本表达；ID 永不复用、永不重编号。

## 工作区结构

每个需求主题（initiative）一个目录，**规范根路径为仓库的 `docs/product/initiatives/`**
（`docs/` 统一收纳全部文档，未来还将容纳 business-rules、architecture 等兄弟目录）：

```
docs/product/initiatives/<slug>/
├── STATUS.md            # 唯一豁免缓存，见下文
├── requirements/        # RN-*  规范化需求条目，**只允许 RN 文件**
├── discussions/         # DISC-* 讨论话题文件，按话题建档、追加式
├── decisions/           # DEC-*  决策，一决策一文件，轻量结构化
├── tech-memos/          # TM-*  技术讨论，自由格式
├── prototype/           # 系统原型：original/v<N>/ 原件；v<N>/ 背书基线包（见 prototype 动作）
├── others/              # 其他材料；originals/ 子目录存放不可修改的外部原文
└── prd/
    ├── current.md       # 可无限次重新生成的草稿
    └── releases/        # v1.0.md, v1.1.md … 发布即冻结，只增不改
```

若用户提及的 initiative 目录不存在：先向用户提出主题名与 DOMAIN 代号
（如 MEETING、DEMO、PROJECT_MODULE，规则见"ID 与格式契约"），**等用户回复确认后**
才创建骨架目录与 STATUS.md，再进入正常流程。确认前不落盘任何目录或文件，
`docs/product/initiatives/` 本身也不建。
若在非规范路径发现既有工作区（如根目录下的 `product/initiatives/`）：照常使用，
但提示用户可整体移动到规范路径——工作区内部引用均为 ID 或 initiative 相对路径，
整树移动不破坏任何内容；此项亦纳入 check 的目录契约报告。

## ID 与格式契约

- ID 正则：`^(RN|DISC|DEC|TM|Q|REQ|BR|SEC|NFR)-[A-Z][A-Z0-9]*(_[A-Z][A-Z0-9]*)*-\d{3}$`，
  如 `DEC-MEETING-008`、`RN-DEMO-001`、`REQ-PROJECT_MODULE-003`。
- DOMAIN 规则：每段以大写字母开头、可含大写字母与数字，段间以下划线分隔
  （如机构_子系统）；下划线不得出现在开头、结尾或连续出现。
  **连字符是 ID 的结构保留符，DOMAIN 内禁止使用**。
  **禁止版本型 DOMAIN**（如 PROJECT_V2）——版本由 PRD version 表达，
  不进入稳定 ID namespace。DOMAIN 须**跨 initiative 全局唯一**——REQ ID 会流出
  initiative 进入下游 baseline/spec 引用，那里没有 initiative 上下文，
  重名即全局撞车。**DOMAIN 一旦用于铸造任意 ID 即永久冻结，不得重命名**——
  改名等于对该域下全部 ID 批量重编号，违反宪法 8；initiative 的显示名称
  与目录 slug 可以变化，DOMAIN 不随之变化。
  新建 initiative 确认 DOMAIN 时须主动向用户说明以上各点。
- 编号由本技能分配：扫描对应目录取最大号 +1；发现重复 ID 立即报错并停止写入。
  **例外：`Q-*` 没有独立目录**——下一个 Q 编号须扫描本 initiative 内所有 DISC、
  PRD（current 与 releases）及 STATUS.md 中已出现的 Q ID 后取最大号 +1。
- REQ/BR/SEC/NFR 只在 synthesize 时于 PRD 内铸造；RN/DISC/DEC/TM/Q 在日常动作中铸造。
- 每个源文档（RN/DISC/DEC/TM）头部带 YAML frontmatter，至少含 `id`、`round`、`date`。
  DEC 另可带可选标记 `frid-impact: none`——声明本决策**不改动任何 FRID 语义**
  （背书类/流程类决策），不计入下游发版欠账（V2.5 豁免），synthesize 亦不
  产生 PRD 正文变更。该标记必须在 decide 确认回显中显式出示并说明理由——
  被误标的需求变更会绕过欠账门限，这是标记唯一的信任边界。
- PRD 内每条需求以二级标题定界：`## REQ-XXX-NNN`，区块内含 `Sources:` 节
  （每行一个 `- ID`，至少一个 RN 或 DEC）；
  Open Questions 节内每个问题以 `### Q-XXX-NNN [blocking|non-blocking] @owner` 起始。
  该格式是下游机器解析的契约，不得变体。

## 会话启动仪式（Session Resume）

每次会话首次进入某个 initiative 时，按顺序读取（不要全量扫描）：

1. `STATUS.md`
2. `prd/current.md`（无则读最新 release，均无则跳过）
3. `decisions/` 全部文件（决策必须短，全读）
4. STATUS.md 中列出的 blocking questions
5. 与当前话题相关的最近 DISC 文件（按需，不超过 3 个）

然后用 3-5 句话向用户复述当前状态（版本、轮次、最近决策、悬而未决的问题），再开始工作。
其余目录按需检索，不预读。

## 意图路由

不要求用户输入 mode 名。根据用户话语自动路由：

| 用户话语特征 | 路由 | 执行前必读 | 何时必须停 |
|---|---|---|---|
| 探讨、比较方案、提出想法、"聊聊 XX" | discuss | 本文件 | 形成增量时走 checkpoint |
| "就按 X"、"定了"、"确认采用"、"记下来作为决策" | decide | 本文件 + `templates/decision.md` + `references/echo.md` | 特权：回显后等确认 |
| 上传/粘贴外部文档、"看看这份材料" | import | `references/actions/import.md` | 出示导入提案，确认后才落盘 |
| 新建 initiative 且已有一批存量文档、"把这些历史材料导进来" | bootstrap | `references/actions/import.md` | 清点报告逐节裁决；疑似历史决策是 decide 级特权 |
| 拿到原型稿、"评审原型"、"背书为视觉基线"、原型大改 | prototype | `references/actions/prototype.md` | 收编与评审不需确认；背书一步是特权 |
| "现在什么状态"、"还有什么没定" | status | 本文件 | 只读 |
| "next"、"下一步"、"接下来做什么" | next | 本文件 | 只读现算 status，给出唯一建议的下一步与理由；下一步是 synthesize 时接着出 delta 提案并停在确认前；是 decide 或 release 时只提议、不出确认回显（宪法 3、4） |
| "生成阅读稿"、"出一份给人看的 PRD"、"把 PRD 和讨论合成一份看看" | view | `references/actions/view.md` | 只读导出；输出真实路径冲突即停，不写任何文件 |
| "检查工作区"、"格式体检"、"skill 更新了，看看有什么影响"、"补指令文件里的治理块" | check | `references/actions/check.md` | 报告只读；自动修复与补写治理块经确认 |
| "整理一版 PRD"、"更新 PRD" | synthesize-draft | `references/actions/synthesize.md` + `references/echo.md` | 后续轮次的 delta 提案逐条确认后才写 current |
| "发布"、"这版定稿为 vX.Y" | release | `references/actions/release.md` + `references/echo.md` | 特权：先跑 Pre-Release Lint；有 open 的 blocking question 一律阻止 |

意图不明时按 discuss 处理。**decide 与 release 永远不允许仅凭推断执行**——见特权确认。

**必读规程**：路由到的规程在动手前读完，只读本次动作需要的那份，不预读其他动作的规程。
读不到或读不全（文件缺失、内容截断）时，停在受影响的步骤，告诉用户缺哪份文件；
这时出示的回显不完整，**不能作为写入授权**。

## 特权动作确认（decide / release 共用）

1. 识别到决策/发布意图后，**不直接落盘**。
2. 完整回显将要发生的事：
   - decide：DEC 编号、结论一句话、来源讨论、被否备选（如有，禁止编造）、将关闭的 Q（如有）；
     带 `frid-impact: none` 标记时须显式出示标记并说明豁免理由。
     结论涉及安全、数据保留、时限、上限、次数等承诺时，须带**可验收的界限**（何时、多久、几次、多少）；
     一句话里打包了多种状态或情形时，逐一说明每种情形何时发生、能否做到——
     做不到的情形是待澄清问题，不是措辞细节（真实运行：「取出、过期或销毁后必须删除」里
     「过期」一项在无常驻进程的命令行工具中做不到即时删除，拖到 apply 才暴露，多发了一版 PRD）。
     **可判定性判据**：结论须让下游能判断做不做、怎样算做到。两类写法是待澄清问题：
     交付义务含糊（主语是系统或交付方，却写「可、可以、视情况、尽量、必要时」；
     用户「可以」做某事是授予能力，不算）；分支未列全（行为以某状态为条件却没写
     该状态不成立时怎样，或操作改变了状态却没写之后怎样）。只提问、可附建议，
     不代为补全（宪法 7）。
   - release：版本号、相对上一 release 的 delta 摘要、blocking questions 检查结果，
     以及 Pre-Release Lint 结果（规程见 `references/actions/release.md`）。
3. 等待用户明确回复"确认"（或同义表达）后才写文件。
4. 语气含疑问或犹豫（"就按 B 吧？"、"感觉可以定了？"）→ 视为倾向，回复
   "可记录为倾向，尚未铸造为正式 Decision"，仅在 DISC 中记录立场。
5. release 时若存在 open 的 blocking question：**一律阻止发布**，列出清单。
   `prd/releases/` 中的版本必须是下游可无条件消费的——这是不变量，无例外。
   若用户认为某个 Q 实际不应阻塞：正确出口是将其**显式改判为 non-blocking**
   （在该 Q 的 Status 行记录改判理由与日期），或铸造一个回答它的 DEC——
   而不是带着 blocking 项发布。改判本身是特权动作，需回显确认。

**回显可读性（代号不裸奔）**：出示确认回显、改动提案、判断清单，或动作完成后向用户报告
之前，先读 [references/echo.md](references/echo.md) 并照做——代号附一句现读现算的释义、
先总账后条目、通过的检查合并成一行、完成报告固定五项，细则只写在那里。它只管呈现，
不放宽任何「回显必须包含」的完整性要求；读不到这份文件时按「必读规程」处理。

**回显范围（列出的才执行）**：确认回显必须列出确认后将发生的**全部**动作，包括对外动作——推送、打 tag、开 PR、写本仓之外的路径；回显没列出的动作不得借这次确认执行，需要时另行回显确认。用户先前给过的长期授权（如「以后都同步到远端」）也要在回显里写明这次会执行，不能默默执行（真实运行：归档回显只写了「提交」，实际还推送了远端）。

**消费仓宿主治理块**：块正文只有一份模板 `templates/guard-block.md`，所有宿主共用；
正文写进仓根 `AGENTS.md`，Claude Code 经 valk 独占的 `.claude/rules/valkyrja.md` 读到，用户的 `CLAUDE.md` 不改。
写哪里、块算不算已在、软链、旧版块与老项目迁移，都只按模板头部判定（唯一权威，此处不复述）；
现状用 `tools/guard_check.py` 只读核对。
该文件在宿主正常加载项目指令时提供**技能未被触发时的护栏**；不能把文件存在等同于
一定被加载或强制生效。两个时机提议写入界定块：**首次在本仓落盘治理文件后**
（prd 首个 release / arch bootstrap 落盘 / spec baseline 定稿），以及**任何一次特权确认时
发现当前宿主读不到这个块**（含被外部工具抹掉、以及协议升级前的老项目）。
提议＝回显**解析软链后的真实路径**与块全文、经确认才落盘（特权动作），每会话至多提议一次，
被拒不再重复。
回显时必须如实说明：**该块是 prompt 级提示、不是强制**，门禁仍是 trace 机检与 CI。

## 多项确认交互协议

适用于任何一次出示多个待确认项的场景（bootstrap 清点报告、synthesize delta 提案、
import 提案、批量疑似 DEC 裁决等）：

1. 待确认项超过 5 条时，先询问用户偏好，两个维度各选其一：
   - **节奏**：逐条确认 / 分组分批 / 一次性批量；
   - **粒度**：简略（每条一行）/ 详细（含原文摘录与理由）。
   同一会话内记住偏好，不重复询问；用户可随时切换。
2. 简略模式下，任何一条都可应用户要求"展开"查看详情。
   **例外保底：疑似历史 DEC 无论何种粒度，每条至少显示结论一句话 + 来源文件**——
   决策确认是最重的授权动作，不允许退化为标题清单。
3. 无论节奏与粒度如何：**确认必须显式且可枚举**。用户须明确指出各项处置
   （"全部确认"、"1、3、5 确认，2 否决，其余转 DISC"均可）；
   沉默、跳过、"差不多就这样"不构成确认，未被点名的项默认悬置并再次询问。
4. 批量确认不降低权威等级：整批确认 DEC 等同于对每条完成一次 decide 确认，
   宪法 3 的约束原样适用。

## Checkpoint 机制（贯穿所有动作）

**触发时机**：讨论形成新结论、新问题、立场变化、导入新信息——即"有效状态变化"时立即执行，
不积攒到会话末尾。一次长讨论应有多次 checkpoint，如同数据库事务。

**执行方式**：
1. 向用户出示本次增量摘要（将写入/修改哪些文件、各自要点，控制在 10 行内）。
2. 用户确认或修正后落盘。涉及产品语义的内容（RN/DISC/DEC/Q）未经确认不得落成正式状态；
   仅 STATUS.md 这类派生缓存可随确认过的变更自动刷新。
3. 同步更新 STATUS.md。

**DISC 文件粒度规则**：讨论按**话题**建档，不按次数建档。
一个话题一个文件（如 `DISC-MEETING-018-录像暂停.md`），
后续 checkpoint 以带日期的条目**追加**进同一文件，形成话题内时间线。
新话题才开新文件。文件数量应与话题数同阶，而非与讨论次数同阶。

## 短动作运行协议

其余动作的规程在 `references/actions/`，按意图路由表读取。

### discuss
自由讨论。职责：推进思考、指出与既有 DEC/PRD 的冲突（宪法 5）、识别值得记录的增量并触发 checkpoint。
讨论中出现的未决问题记为 Q（写入相关 DISC，并在成为阻塞项时列入 STATUS.md）。

### decide
经确认后：按 `templates/decision.md` 生成 DEC 文件；若该决策回答了某个 Q，将其标记
`answered by DEC-XXX-NNN`；若推翻旧决策，旧 DEC 标记 `superseded-by`，不删除（宪法 8）。

### status
现场扫描目录计算（不信任任何缓存）：当前 round、PRD 版本、DEC 总数、
open questions（blocking/non-blocking 分列）、活跃 DISC 话题、
距离可 synthesize 的缺口（哪些争议无决策、哪些 blocking Q 无答案）、
**发版欠账**（现算：`round` 大于最近 release round 的 DEC，
**剔除带 `frid-impact: none` 标记者**——背书类无可发内容，与 V2.5 门限同判据，
仪表盘与门禁不得给出相反结论。
非空时下游 valkyrja-spec 的 V2.5 门限会阻止新 change 开工；出账靠发版。
铸 DEC 即开始欠账——拍板是有代价的承诺动作，防碎片化拍板）。
若发现 STATUS.md 与扫描结果不符，以扫描为准并更新 STATUS.md。

## STATUS.md 规则

STATUS.md 是全系统**唯一被豁免的派生缓存**，仅为加速 Resume 而存在：

- **任何已确认的持久化状态变化发生后**（checkpoint、decide、import、bootstrap、
  synthesize、Q 改判、release、status 修复等，含未来新增动作），由本技能重算刷新；人不手改。
- State 生命周期：`discovery →(synthesize)→ drafting →(release)→ released →(新材料/新讨论)→ discovery`。
  新建 initiative 初始为 discovery；release 后 Current PRD 更新为新版本、Round +1。
- 只含：当前 PRD 版本、当前 round、DOMAIN 代号、initiative 状态一词、blocking questions ID 列表。
- **不得**加入任何统计字段（决策数、讨论数等）——那些现算。
- 与目录扫描结果冲突时，扫描为准。
- 不得以本文件为先例增加第二个缓存文件。

模板见 `templates/status.md`。

## 下游接口（对 valkyrja-spec 的承诺）

- 本 initiative 对下游的**唯一 API 是 `prd/releases/vX.Y.md`**。
- view 生成的阅读稿（默认 `docs/product/views/`）是给人看的导出物，下游与本技能都不得消费。
- `prd/current.md` 与五类源目录是内部实现，下游禁止直接消费；
  下游仅可沿 PRD 中 `Sources:` 链接显式回溯。**PRD Requirement 的权威来源
  只允许 RN 与 DEC；TM 是 supporting evidence，通过 DEC 的 Sources 链继续回溯**——
  技术建议永远不能绕过产品决策直接获得需求权威。
- 因此本技能必须保证：每个 release 自洽、符合 ID 与格式契约、Open Questions 状态如实。

## 模板

- [decision.md](templates/decision.md) — DEC 文件结构（铸造决策时使用）
- [discussion.md](templates/discussion.md) — DISC 话题文件结构（新话题建档时使用）
- [prd.md](templates/prd.md) — PRD 标准结构（synthesize 时使用，含下游语法契约）
- [prototype-manifest.md](templates/prototype-manifest.md) — 原型基线包清单
- [status.md](templates/status.md) — STATUS.md 结构

requirements/、tech-memos/、others/ 刻意不设内容模板（自由格式），但 frontmatter 要求：

- **RN（requirements/）**：`id / round / date / status / source`。
  `status`: active | superseded | withdrawn（superseded 时另加 `superseded-by`）；
  `source`: 该 RN 提取自哪份原始材料（如 `others/originals/客户需求说明.docx`，或"口述"）。
  RN 被推翻/合并/废弃时只改 status，不删除（宪法 8）。
  导入的原始人工文件本身不可修改，AI 只生成提取物。
- **TM（tech-memos/）**：`id / round / date`。
- **others/**：连 frontmatter 也不强制。

valkyrja-prd:end
