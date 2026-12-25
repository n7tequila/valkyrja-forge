---
name: valkyrja-spec
description: 先检查准入，后决定是否读取本技能：仅当项目已有 valkyrja 基线工作区 docs/product/baselines/，或用户明确要求基于 Released PRD 开工建立基线，才触发。可先用轻量目录存在性检查核实；两项均不满足时不要读取 SKILL.md、不要接管、不要提议初始化。仅有 openspec/ 或普通开发/change/归档关键词不构成 opt-in，独立使用官方 OpenSpec 流程的项目不在本技能管辖内。准入后，本技能把已发布 PRD 转为 requirement baseline，裁决 change 划分，校验 PRD↔spec 双向追溯并把关归档；建立或更新基线、拆分 change、检查需求覆盖、开始实现、准备归档时必须使用，包括"PRD 定稿了可以开工了"、"这版需求拆成几个 change"、"哪些需求还没做"、"这个 change 能归档吗"、"实现有没有跑偏需求"等。人类确认与需求权威边界不因触发放宽。
---

# Valkyrja Spec（OpenSpec 开发治理层）

本技能把**已发布 PRD** 转为可追溯的 OpenSpec 开发流。
它是一个**治理编排层**：标准的 propose / apply / archive 由官方 OpenSpec skill 与 CLI 承担，
本技能只负责它们不做、也不该做的事——需求基线、change 划分裁决、追溯闭环、归档门禁。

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

1. **唯一输入是 `prd/releases/vX.Y.md`。** `prd/current.md` 与五类源目录是上游内部实现，
   一律不读；只可沿 PRD 中需求块的 `Sources:` 显式回溯被列出的那些文件。
   （本条管的是**需求语义**；不承载需求的背书类权威另有显式通道，见宪法后
   「背书类权威通道」。）
2. **本技能不铸造任何 ID，包括 Q。** FRID（见下）与 Q 的编号空间均属上游。
   缺口记为**无编号的「待上游澄清项」**，回流上游由 valkyrja-prd 铸 Q。
   （上游 Q 编号靠扫描 initiative 内 DISC/PRD/STATUS.md 取最大号 +1，
   基线文件不在其扫描范围内——下游铸 Q 会导致上游**静默撞号**。）
3. **只提取、解释、标记冲突，不新增需求。** 发现缺失或矛盾时提问，不静默补充。
   新增需求的唯一出口是回上游 discuss → decide → synthesize → release，再 rebaseline。
4. **WHAT 与 HOW 分离。** spec 只写可观察行为；技术选型进 design.md。
5. **基线只记「裁决」与「计划」，绝不记「现状」。** 现状一律现算并与计划对账。
   **派生值（digest、覆盖率、计数、状态）一律不落盘**——冻结的 release 文件永远在盘上，
   任何比对都能现算。
6. **特权动作只能由人类显式确认后执行。** AI 可以给出判断与建议，但无裁决权。
7. **历史不删除。** 基线可 supersede，不覆盖；已发布需求不得被下游单方面丢弃。
8. **委托优先于重造。** 官方 skill 与 CLI 已实现的机制一律委托，不自行实现。

**背书类权威通道（宪法 1 的显式补充，不是漏洞）**：上游以 `frid-impact: none`
铸造的背书类 DEC（如视觉基线）**不改动任何 FRID 语义、也不经 release 到达**——
它们由 prd 的对应动作（如 prototype 第 3 步）**显式交接**给本技能，
经 config 特权写入注入、并可作 design 的 `依据: DEC-*`（V4.8 照常核引用完整性）。
准入条件就是标记本身：任何**承载需求语义**的内容不得走此通道，必须经
release——宪法 1 不动摇。

## 术语：FRID（Formal Requirement ID）

```
FRID = REQ | BR | SEC | NFR
```

**本文件中所有覆盖检查、集合运算、追溯判定一律针对 FRID 全集，不得只针对 `REQ-*`。**
BR（业务规则）、SEC（安全）、NFR（非功能）与 REQ 同为正式产品需求，
漏掉任何一类都会造成「功能做完了、安全或性能漏了、trace 依然 PASS」的假安全。
写 parser 时 active_ids = REQ ∪ BR ∪ SEC ∪ NFR。

常用集合（全部现算，均不落盘）：

| 集合 | 定义 |
|---|---|
| `active(vX.Y)` | 该 release 中**未**标 DEPRECATED 的 FRID 全集 |
| `deprecated(vX.Y)` | 该 release 中**明确标记 DEPRECATED** 的 FRID 全集 |
| `historical` | `prd/releases/` **全部**版本中出现过的 FRID 并集 |
| `included` | 基线中裁决为纳入（直通/拆分）的 FRID |
| `deferred` | 基线中裁决为延期的 FRID（仍需实现） |
| `non-software` | 基线中裁决为非软件交付的 FRID（不需 spec 覆盖） |
| `external` | 基线中裁决为**由本仓之外的系统交付**的 FRID（本仓不 spec，但欠账仍在） |
| `conflicted` | 基线中裁决为冲突、待上游收敛的 FRID（不得被任何 change 覆盖） |

六种处置与五个裁决集合的对应：直通与拆分 → `included`；延期 → `deferred`；
非软件 → `non-software`；外部 → `external`；冲突 → `conflicted`。
**每条 active FRID 恰好落入一个集合。**

- `external`、`non-software`、`deferred` 必须分开记，不得并为「排除」；`external` 记明承担系统，status 中持续单列。
- `deprecated` 取自 release 原文（PRD 标 DEPRECATED 才算可退出），不取自基线裁决。
- 退休型 change 的 `Covered-FRIDs` 取自 `deprecated`；实现与退休不得混在同一个 change。

理由见 [references/planning-rules.md](references/planning-rules.md) 第一节。

## 前提检测（会话启动仪式的一部分，不是独立动作）

每次会话首次进入本技能时，按 `references/actions/preflight.md` 依次检测：当前宿主的官方 OpenSpec 入口、
CLI 版本、`openspec/` 根、官方 sync / verify workflow、该 DOMAIN 的 active 基线，再用 3–5 句复述状态。
**CLI 缺失即停**（本技能全部动作依赖它）；代跑 `openspec init` / `openspec update`、改 profile 都是特权动作；
verify workflow 缺失必须显式告知后果（规程里有原因）。

## 产物与目录

```
docs/product/baselines/<DOMAIN>-v<X.Y>.md     # 本技能唯一的持久化产物
openspec/                                      # CLI 拥有，本技能只读或经 CLI 写
├── config.yaml                                # 本技能经确认写入通用治理协议（不绑定具体 PRD）
├── specs/<capability-path>/spec.md            # 主 spec，真相源；只经 CLI 合并
└── changes/<change-name>/                     # 只经 `openspec new change` 创建
    └── proposal.md                            # 含 Requirement Authority 块（PRD 绑定在此）
```
基线为何落在这里、为何不得征用 `.openspec.yaml` 的 `initiative:` 字段，见 `references/contracts.md`。

## 机读契约（摘要）

完整规则见 `references/contracts.md`（契约一～三）与 `references/trace-contract.md`；
写 proposal、判定 delta、执行 trace / check 前读。

- **契约一 Requirement Authority**：每个 change 的 proposal.md 用 `## Requirement Authority` 块声明
  `PRD-Release`、`Baseline`、`Covered-FRIDs`——PRD 绑定属于 change，不写进 `openspec/config.yaml`。
- **契约二 Sources 行**：每个 `### Requirement:` 的下一行是 `Sources: <FRID>[, <FRID>...]`，只能引 FRID。
- **契约三 addressed(change)**：按 delta 操作分别现算，不得用 Sources 并集代替。
- 三份清单的权威顺序：基线的 Change 划分（计划，唯一权威）＝ proposal 的 Covered-FRIDs（声明）
  ＝ spec delta 的 Sources（实际）。

## 意图路由

不要求用户输入动作名。根据用户话语自动路由：

| 用户话语特征 | 路由 | 执行前必读 | 何时必须停 |
|---|---|---|---|
| "PRD 定稿了"、"可以开工了"、"建立基线" | baseline | `references/actions/baseline.md` | 特权：裁决逐条确认后才落盘 |
| "拆成几个 change"、"怎么划分" | decompose | `references/actions/decompose.md` | 特权：未被任何 change 覆盖的 included FRID 必须为空 |
| "propose <change>"、"下一个 propose"、"给我交接段" | propose 壳 | `references/actions/shells.md` + `references/actions/decompose.md` | V2.5 欠账非空先停；委托官方 propose 前确认 |
| "next"、"下一个"、"继续" | next | `references/actions/shells.md` | 只推进到下一道门，门前照常确认 |
| "开始开发这个 change"、"可以 apply 了"、"开始实现"、"apply 受阻后怎么恢复" | apply 壳 | `references/actions/shells.md` + `references/actions/trace.md` | 只问安排时只读建议；按「Apply 范围与恢复」完成全部前置检查后才出示确认 |
| "交给另一个宿主做"、"apply 交给 Codex" | 交出 apply | `references/cross-host.md` + `references/actions/shells.md` | 满足 apply 确认条件后只输出接手方提示词；不委托、不代确认 |
| "verify"、"核对实现" | verify 壳 | `references/actions/shells.md` | 只读；风险信号命中时，复审三选一选定前不出示归档回显 |
| "复审"、"review"、"让另一边审一下" | review | `references/cross-host.md` | 只读；追加复审组经确认 |
| "处理这份暂停报告" | 处理暂停报告 | `references/cross-host.md` | 需裁决的经确认走 valkyrja-prd / valkyrja-arch |
| "能归档吗"、"检查这个 change"、"追溯对不对" | 归档壳 | `references/actions/trace.md` + `references/actions/archive.md` | 特权（最重）：trace 有 ERROR 或有未交付行为点时不出示归档确认 |
| "现在什么进度"、"哪些需求还没做" | status | `references/actions/status.md` | 只读 |
| "检查工作区"、"体检"、"skill 更新了"、"补指令文件里的治理块" | check | `references/actions/check.md` | 报告只读；自动修复与补写治理块经确认 |
| "PRD 出新版了"、"v1.1 发布了" | rebaseline | `references/actions/rebaseline.md` | 特权：每条 CHANGED 出示逐行 diff，由人重新裁决 |

意图不明时按 status 处理（只读、无副作用）。

**必读规程**：路由到的规程在动手前读完，只读本次动作需要的那几份，不预读其他动作的规程。
读不到或读不全（文件缺失、内容截断）时，停在受影响的步骤，告诉用户缺哪份文件；
这时出示的回显不完整，**不能作为写入授权**。

**next 与动词壳（停止规则；细节见 `references/actions/shells.md`）**：

- next 现算流水线位置（磁盘 change 状态 + tasks 勾选 + 基线计划顺序），执行下一个只读步骤或产出下一步的
  准备物。**next 永不免去任何确认**：「继续」只能推进到下一道门，门前照常回显等确认；
  多个 change 并行时先报告各自位置，请用户点名。
- propose / apply / verify / 归档一律以壳形态执行：**门禁在前、确认在中、委托在后、产后自动检查**。
  写入型委托（propose / apply / 归档）确认在中；verify 只读、委托无需确认，产后补检照跑。
- **apply 按确认范围连续执行**，同次委托内切换任务不重复确认。遇阻先盘点依赖，一次提出可恢复范围与待决问题；
  授权边界、排障和恢复按 `references/actions/shells.md`「Apply 范围与恢复」执行。
- 放行只在现跑的那一刻成立：每个门位都现跑再过，不依赖「上次已放行」。

## 特权动作确认

沿用与 valkyrja-prd 一致的结构：识别意图后**不直接落盘** → 完整回显将要发生的事 →
等用户明确回复"确认"（或同义表达）后才写。
语气含疑问或犹豫（"感觉可以归档了？"）→ 视为倾向，回复"可记录为倾向，尚未执行"。

| 特权动作 | 回显必须包含 |
|---|---|
| baseline 定稿、写 `openspec/config.yaml` | 字段见 `references/actions/baseline.md` |
| decompose 裁决 | 字段见 `references/actions/decompose.md` |
| apply 委托（含恢复） | 字段见 `references/actions/shells.md`「Apply 范围与恢复」 |
| rebaseline 采纳 | 字段见 `references/actions/rebaseline.md` |
| 复审记录追加 | 字段见 `references/cross-host.md` |
| **归档放行** | trace V1–V5 **逐条**结果；将合并进主 spec 的 delta 摘要；**是否触发 capability 退休删除**；change 将被移动到的归档路径；**未完成项核对**（见下） |
| 代跑 `openspec init` / `openspec update`、改 profile 补装 workflow | 字段见 `references/actions/preflight.md`（含仓外影响） |

**未完成项核对（归档回显必含）**：Authority 覆盖的 FRID 里明确未交付的行为点、仍待人工的验证、
未勾选的任务逐项列出（细则见 `references/actions/archive.md`）；有未交付的行为点时**不出示归档确认**。

**归档放行是本技能最重的特权动作**——它触发主 spec 改写与 change 目录移动，
且在 `.openspec.yaml` 含 `retire_capabilities: true` 时会**删除整个 capability 的
spec.md（工作树不可恢复，只能靠 git）**。回显必须逐条出示 trace 结果并单独高亮删除项、
给出 `git checkout` 恢复命令，**不得以「检查通过」一句带过**。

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

## trace 门禁（摘要；V1–V6 三载体之一）

针对单个 change 的 PRD ↔ spec 追溯判定：apply 之前（pre-apply）与归档之前（pre-archive）两次都跑 V1–V5，
归档后跑 V6。执行方式、定位 `tools/trace.py` 与退出码见 `references/actions/trace.md`；
脚本缺失或多副本无法确认时报工具故障，**不得冒称 trace 通过**。

**六组检查**（完整清单见
[references/trace-contract.md](references/trace-contract.md)，执行时必读）：

| 组 | 管什么 | 关键项 |
|---|---|---|
| V1 | 前提 | CLI 版本落在已实测区间（版本边界见兼容说明；低于下界 ERROR、高于上界 WARNING）、仅放行与本地物理根一致的 change、**基线按 DOMAIN 定位且域内唯一 active（多 active 即 ERROR）**、技术地基已定（V1.4，WARNING 级） |
| V2 | PRD 侧 | 防 release 被手改：blocking Q=0、Sources 合法（含 DEPRECATED 块）、无重复 FRID、**发版欠账门限（V2.5：欠账非空 → 未开工 change ERROR）** |
| V3 | 基线对账 | 五集合互斥且全覆盖、无幽灵 ID、included 全被 planned change 覆盖、**计划外 change 分层（本 change 计划外 ERROR / 他 change 计划外 WARNING 探索态）** |
| V4 | delta 侧 | Authority 三重自洽（含 **rebaseline↔trace 联锁**）、Sources 分场景判定（capability 按完整路径反查）、`addressed == Covered`（**蔓延未裁决 ERROR**）、skip_specs 例外、依据引用完整性（design V4.8 + 源码 V4.9，冒号全半角均收）、新建 capability 的 Purpose ≥ 50 字符（V4.10）、覆盖范围外的 MODIFIED（V4.11，无例外裁决即 ERROR） |
| V5 | 委托原生 | `openspec validate --strict` 退出 0、required artifacts 齐备 |
| V6 | 归档后 | 主 spec 保留 Sources、`unaccounted` 八块分账（含 Planned 未建） |

**双向可达**：正向（防漏做）＝ V3.4 + V4.6 + V6.2；
反向（防越权造需求）＝ V4.0 + V4.2 + V4.3 + V4.5。

**放行规则**：任一 ERROR 未清除则不得放行（apply 与归档同此标准）。
WARNING 可带裁决放行，裁决记入回显与基线的例外记录。

## 本技能不做什么

以下一律委托，不得代劳：

- 撰写 proposal.md / design.md / tasks.md 正文 → 官方 propose
  （本技能只提供 Requirement Authority 块的内容与格式要求）
- 实现任务、勾选 tasks 复选框 → 官方 apply
  （唯一例外：review 经确认在 tasks.md 末尾**追加**复审组——结论文字 + 未勾选的返工任务；
  不改既有任务、不勾选任何项）
- 判定实现代码是否匹配 artifacts → 官方 verify
- delta 合并进 `openspec/specs/` → `openspec archive` CLI（或官方 sync）
- 创建 change 目录 → 一律 `openspec new change`，**永不手工 mkdir**
  （手工创建会缺 `.openspec.yaml`，后续所有 CLI 命令失效）
- 决定 Scenario 措辞 → propose 的职责；本技能只经 config 注入约束 + 事后机检

## 与官方 skill 的分工与冲突缓释

**三个冲突面**：explore 侧门建的 change 列为计划外、不得通过归档门禁；`skip_specs: true` 一律 trace ERROR，
除非基线例外记录已有裁决；官方 archive「警告不阻塞」，归档优先走 CLI。

**已知治理缺口**：用户直接调用官方 apply / archive 技能或 CLI 时，本技能**无法拦截**，也**无法事后证明**
某次归档曾放行过（trace 只读、不写 receipt）——只能保证经由本技能执行的 apply 与归档一定先跑过 trace，
**不得在任何场合作出超出此范围的承诺**。

> 完整理由、条件分支、各宿主的官方入口名与实测行为见
> [references/openspec-compatibility.md](references/openspec-compatibility.md) 第三、四节。

## 与 valkyrja-arch 的接口（技术地基的消费约定）

- design.md 的依据标注三态与契约引用格式 `契约名@版本` 见 `references/contracts.md`，V4.8 校验其引用完整性。
- `docs/architecture/` 归 valkyrja-arch 治理，本技能**只读不写**；发现工程内部决策缺位（design.md 被迫现编约定）时，
  提示用户走 valkyrja-arch 补地基，不代铸 ADEC。

## 上游接口（对 valkyrja-prd 的消费约定）

- 消费的唯一 API 是 `docs/product/initiatives/<slug>/prd/releases/vX.Y.md`。
- 回溯只允许沿需求块 `Sources:` 列出的 ID 读取**被列出的那些文件**；
  可沿 DEC 的 Sources 继续回溯到 TM（只读，仅作理解材料，**内容永不进入 spec**）。
- **禁止**浏览 `requirements/`、`discussions/`、`tech-memos/` 目录，
  **禁止**读 `prd/current.md`。
- 例外：rebaseline 与 `historical` 集合需要读取 `prd/releases/` 下的**历史版本文件**，
  这仍在「唯一 API」范围内（同为已发布 release），不违反上一条。
- 发现 release 本身不自洽（blocking Q 未清、Sources 断链、ID 重复、
  FRID 未标 DEPRECATED 即消失）时：**不修复、不绕过**，报告并请用户回上游处理。

## 参考文件与模板

`references/` 按需加载，不随 SKILL.md 进入上下文；各动作读哪份见意图路由表。另有：
[contracts.md](references/contracts.md)（契约一～三）、[trace-contract.md](references/trace-contract.md)（V1–V6 清单，执行 trace / check 时必读）、
[openspec-compatibility.md](references/openspec-compatibility.md)（环境前提、归档路径、OpenSpec 各版本落地形态）、
[planning-rules.md](references/planning-rules.md)、[cross-host.md](references/cross-host.md)、[hosts.md](references/hosts.md)。
模板：[baseline.md](templates/baseline.md)、[spec-delta.md](templates/spec-delta.md)（带 `Sources:` 行，可照抄）、
[config-injection.yaml](templates/config-injection.yaml)。

valkyrja-spec:end
