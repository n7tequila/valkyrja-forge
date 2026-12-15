---
name: valkyrja-arch
description: 先检查准入，后决定是否读取本技能：仅当项目已有 docs/architecture/ 工作区，或用户明确要求在本项目建立技术契约治理（bootstrap），才触发。可先用轻量目录存在性检查核实；两项均不满足时不要读取 SKILL.md、不要接管、不要提议 bootstrap，普通技术关键词不构成 opt-in。准入后，本技能治理技术选型（ADEC）、编码约定与跨 change 共享接口契约，为 OpenSpec design.md 提供项目级技术地基。讨论技术方案、确定选型、采纳或制定编码/数据库/接口/日志/鉴权约定、定义或修订共享契约、盘点架构决策时必须使用；包括随口说"用什么存储"、"错误码怎么定"、"这个就定下来"、"把标准 API 约定拿进来"、"内容包结构得定一下"等。人类裁决与产品优先边界不因触发放宽。
---

# Valkyrja Arch（技术契约治理层）

本技能治理「**怎么建**」：技术选型、编码约定、跨 change 共享的接口契约。
它与 valkyrja-prd 同构（discuss → decide 的治理形态），但决策对象从产品语义
换成工程技术；产出被 OpenSpec 的 design.md 消费（`依据: ADEC-*`）。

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

1. **只治理「怎么建」，不治理「要不要」。** 判据是**验收可观察性**：结论若出现在
   产品验收口径（利益相关方可见、验收可测）→ 属产品侧，回上游走 TM → DEC → FRID；
   只约束工程内部 → 本技能裁决为 ADEC。**冲突时产品侧永远优先**——
   ADEC 管辖事项日后被 DEC/FRID 覆盖时，该 ADEC 标注让位，不得对抗。
2. **本技能只铸 ADEC / ADISC，不铸任何产品侧 ID。** FRID、Q、DEC、TM、RN、DISC
   的编号空间均属上游。需要产品决策时回流上游，不代铸。
3. **文件系统是记忆，对话不是。** 未落盘的技术结论下个会话视为不存在；
   有效状态变化尽快 checkpoint。
4. **特权动作只能由人类显式确认后执行**：`bootstrap`（仅落盘步骤）、`decide`、
   `adopt`、`contract`、`publish`。
   语气含疑问（"就用 IndexedDB 吧？"）视为倾向，只记入 ADISC，不铸决策。
5. **历史不删除。** ADEC 一经铸造不可变，推翻用 `superseded-by` 链；
   契约版本只增不改；catalog 采纳的偏离记录在 ADEC 中，永不静默。
6. **派生值不落盘。** 决策计数、契约消费方清单、采纳数量等一律现算；
   STATUS.md 是唯一豁免的派生缓存。`views/` 下的阅读稿是给人看的导出物，
   任何动作不读回，不算缓存（见 view）。
7. **执行靠既有工具链，本技能不造 checker。** 约定的强制力来自
   linter / 类型检查 / 架构测试（ArchUnit 等）/ CI；`publish` 至多生成起步配置，
   不接管执行。valkyrja-spec 的 trace 只做**引用完整性**检查（V4.8），不做技术正确性。
8. **catalog 是素材，不是契约。** 只有经 `adopt` 落入项目 `conventions/` 的
   自包含副本才是项目规范；**本地副本优先于 catalog**，catalog 更新不自动同步。

## 术语：技术内容的三类与工作区的四种体裁

**三类技术内容**（来源、变更节奏、治理方式都不同，不得混为一谈）：

| 类别 | 例子 | 来源 | 变更特性 |
|---|---|---|---|
| **约定** convention | 错误信封形状、DB 命名铁律 | catalog 挑选（adopt） | 极少变 |
| **选型** selection | 本项目存储用 A 不用 B | 讨论后裁决（decide） | 少变，变则 supersede |
| **契约** contract | 内容包 manifest 结构、事件载荷字段 | 必须自己设计（contract） | 会演进，**变更破坏消费方** |

**四种工作区体裁**：

| 体裁 | 落点 | 性质 |
|---|---|---|
| 决策 | `decisions/ADEC-*` | 不可变，可 supersede |
| 约定副本 | `conventions/` | 采纳自 catalog 的自包含项目版 |
| 契约 | `contracts/` | 逐份版本化，有消费方 |
| **清单** inventory | `inventory.md` | 公共对象目录，**防 AI 重复生成已有实现**——编码前先查 |

外加 **backlog 机制**（`backlog.md`）：已识别但未沉淀的规则候选，每条必含
触发场景 / 当前状态 / 未来动作 / 触发条件；被实际触发后 **graduate** 为正式
ADEC 或约定，从 backlog 移除并记入 graduate 清单。不做投机性规则。

## 奠基性决策（必须在首个 change 进入 apply 之前完成）

一类特殊的 ADEC：**变更成本与其他决策根本不同**——契约变更破坏消费方（可控）、
存储选型变更换个实现（接口隔离即可），而奠基性决策一旦有代码就**要重写**，
成本随代码量指数上升。因此它们不能等到 apply 现场才定。

| 奠基项 | 内容 | 为什么必须提前 |
|---|---|---|
| **技术栈** | 语言/运行时、框架、UI 组件库、构建工具、测试框架、包管理 | 变更要重写；且**决定 catalog 的哪条 stack 轴可用** |
| **仓库代码布局** | surface→目录映射（前端/后端/小程序各落在哪）、是否 monorepo；**在仓库内运行、测试、验证的标准命令**（含让命令跑起来的前提，如模块搜索路径）。**有哪些 surface 由产品侧范围决定，本层只裁决落位** | 多 surface 项目尤甚——第二个 surface 再补就要跨目录搬迁；只定目录不定命令，首个 apply 就会卡在「怎么跑起来」 |
| **编码约定采纳** | 按已定栈从 catalog adopt 对应条目 | 依赖上面两项 |

**技术栈是决策簇，不是单个决策**：选定语言与框架后才谈得上 UI 库、状态管理、
测试框架、编码规范——一串决策互为前提，须成组裁决。

**布局分两层**：**顶层 surface 划分必须显式裁决**（改起来最贵）；
**surface 内部结构随栈惯例走**（Vite 项目即 `src/`，Maven 项目即标准布局），
不必单独裁决，除非项目要偏离惯例。**运行、测试、验证命令随布局一起写进布局 ADEC**——
目录惯例不等于命令惯例（真实运行：只定了 `src/` 布局、没定模块搜索路径，首个 apply 在 0/7 就暂停）。
最终用户怎么调用（安装、入口）若影响验收字面，按产品边界另议，不塞进布局 ADEC。

奠基项齐备性由 `check` 核对；缺项时会话启动仪式**主动提议 `bootstrap`**。

## 工作区结构

```
docs/architecture/
├── STATUS.md            # 唯一派生缓存
├── discussions/         # ADISC-* 技术讨论，按话题建档、追加式
├── decisions/           # ADEC-*  技术决策，一决策一文件
├── conventions/         # 已采纳约定的自包含副本
├── contracts/           # 共享接口契约，逐份版本化
├── inventory.md         # 公共对象清单
├── backlog.md           # 规则候选（带触发条件）
└── views/               # 阅读稿：给人看的派生导出物，任何动作不读回（见 view）
```

工作区不存在时：先向用户提出系统名与**架构 DOMAIN**（见下），**等用户回复确认后**
才创建骨架与 STATUS.md，并主动提议 `bootstrap`（骨架只是空目录，不构成任何决策）。
确认前不落盘任何目录或文件，`docs/architecture/` 本身也不建。

## ID 与格式契约

- ID 正则：`^(ADEC|ADISC)-[A-Z][A-Z0-9]*(_[A-Z][A-Z0-9]*)*-\d{3}$`，
  如 `ADEC-DEMO_KIOSK-003`。
- **架构 DOMAIN 命名系统/代码库，不是产品**。它进入与产品侧同一个全局 DOMAIN
  注册表，遵守全部既有规则：全局唯一、一经铸造永久冻结、禁版本型命名、
  禁连字符。**即使仓库与产品 1:1 也不得复用产品 DOMAIN**——冻结规则让错误永久化；
  这是「仓库级事物不得绑定单一产品」教训的同构应用（一仓多产品时，
  架构决策不属于任何单一产品）。新铸架构 DOMAIN 前须向用户说明以上各点，名字由用户定。
- 编号由本技能分配：**分配前全仓扫描该 DOMAIN 的全部 ID 引用**
  （decisions/ 目录之外还包括 `openspec/config.yaml` 投影、各 change 的
  design.md、源码注释），取「目录最大号」与「最大被引号」之大者 +1——
  目录部分丢失时，仍被外部引用的编号**不得复用**（bootstrap 的空目录
  前置扫描是本规则的特例）；发现重复即报错停止写入。
- ADEC frontmatter 至少含 `id / date / status / superseded-by`
  （status: accepted | superseded）。
- **奠基标记**：奠基性 ADEC 的 frontmatter 另含 `foundational: stack | layout`。
  这是「奠基项齐备」唯一的机读判据——本技能的 `check` 与 valkyrja-spec 的
  trace V1.4 都以「存在 `status: accepted` 且带对应 `foundational` 标记的 ADEC」
  为准，不做语义猜测。**supersede 奠基 ADEC 时新 ADEC 必须继承标记**，
  否则推翻旧决策会让齐备性静默退化为「未定」。
- **契约版本**：每份契约 frontmatter 含 `contract / version / date`，version 为
  递增整数，变更追加 Changelog 节说明破坏性；消费方（design.md）引用格式为
  `契约名@版本`（如 `content-package@2`）。
- **契约权威标记**：接口权威在外部系统（本仓只能记录自己的理解）时，
  frontmatter 另标 `authority: external`——版本号语义变为「我方理解的第 N 版」，
  对方变更只能被动发现。无此标记默认权威在本仓。
- **采纳副本指纹**：`conventions/` 下每份文件 frontmatter 含
  `adopted-from`（catalog 条目 id + 日期版本）与 `adopted-by`（ADEC id）。
  正文是就地修改后的连贯项目版；**改了什么、为什么改，记在 ADEC 里**，
  正文不打补丁标记。

## 会话启动仪式（Session Resume）

`view` 使用该动作的现场扫描替代本节启动仪式；其他动作按下列顺序恢复。

首次进入本技能时按顺序读取（不全量扫描）：

1. `STATUS.md`
2. `decisions/` 全部文件（决策必须短，全读）
3. `contracts/` 各文件的 frontmatter（只读版本与日期，不读全文）
4. `backlog.md` 中触发条件疑似已成立的项
5. 相关的最近 ADISC（按需，不超过 3 个）

然后用 3–5 句复述：有效 ADEC 数与最近决策、契约清单与版本、已采纳约定、
待决议题，再开始工作。

**主动提议 bootstrap（这是「帮助决策」与「决策仓库」的分界线）**：复述后，
若工作区不存在、或存在但**奠基性决策缺项**（技术栈 / 仓库布局 / 对应编码约定
未采纳），**主动说明缺什么、后果是什么、建议先跑 `bootstrap`**——
不要等用户来问。奠基项缺失的后果是具体的：第一个进入 apply 的 change
会被迫在实现现场临时决定技术栈，而那个决定既没有依据也不会留痕。

## 意图路由

不要求用户输入动作名。按话语自动路由：

| 用户话语特征 | 路由 | 执行前必读 | 何时必须停 |
|---|---|---|---|
| "从零开始"、"技术地基"、"有没有定好的框架"、"该定什么" | bootstrap | `references/actions/bootstrap.md` | 探测、读产品约束、清点报告只读；第四步落盘是特权，决策簇逐点确认 |
| 探讨方案、比较技术、"聊聊用什么 XX" | discuss | 本文件 | 形成增量时 checkpoint 到 ADISC；产品侧问题标「应回流上游」 |
| "就用 X"、"定了"、"确认这个方案" | decide | 本文件 + `templates/adec.md` | 特权：回显后等确认；疑问语气只记 ADISC |
| "把 catalog 的 XX 拿进来"、"按标准约定来" | adopt | `references/actions/adopt.md` + `references/catalog.md` | 特权；技术栈未定、requires 未满足或许可证不允许时先停 |
| "定义 XX 契约"、"内容包结构定一下"、"改契约" | contract | `references/actions/contract.md` | 特权（最重）：回显列出已知消费方 |
| "架构现状"、"有哪些决策"、"约定都有什么" | status | 本文件 | 只读 |
| "生成一份给人看的阅读稿"、"把技术地基整理成文档给人看" | view | `references/actions/view.md` | 只读导出；输出真实路径冲突即停，不写任何文件 |
| "体检"、"检查架构工作区"、"补指令文件里的治理块" | check | `references/actions/check.md` | 报告只读；自动修复与补写治理块经确认 |
| "生成 lint 配置"、"把约定投影到 CI" | publish | `references/actions/publish.md` | 特权：回显每个将生成或修改的文件 |

意图不明按 discuss 处理。**特权动作永不允许仅凭推断执行。**

**必读规程**：路由到的规程在动手前读完，只读本次动作需要的那份，不预读其他动作的规程。
读不到或读不全（文件缺失、内容截断）时，停在受影响的步骤，告诉用户缺哪份文件；
这时出示的回显不完整，**不能作为写入授权**。

## 特权动作确认

沿用与 valkyrja-prd 一致的结构：识别意图 → **不落盘** → 完整回显 → 等明确
"确认"后才写。疑问语气视为倾向，仅记 ADISC。

| 特权动作 | 回显必须包含 |
|---|---|
| bootstrap | 探测到的既有技术事实逐条（含来源文件）、每条的处理提议（补铸 ADEC / 仅记录）、待定奠基项及候选、**产品侧约束如何排除了哪些候选**、将铸的全部 ADEC 编号、将 adopt 的 catalog 条目 |
| decide | ADEC 编号、结论一句话、被否备选（禁止编造）、验收可观察性判定结果（为何不属产品侧）、引用的证据（TM/ADISC/实测） |
| adopt | catalog 条目 id 与版本、许可证 status、将做的项目化修改逐条、将铸的 ADEC 编号、落盘路径 |
| contract | 契约名与新版本号、字段级变更、**已知消费方及破坏性影响**、配套 ADEC；`authority: external` 类**改列本仓内消费方适配点**（我方无权裁决对方，见 `references/actions/contract.md` 的 external 条款） |
| publish | 将生成/修改的每个文件、对 openspec/config.yaml 的注入 diff、对 CI 的影响说明 |

**contract 是本技能最重的特权**——契约有消费方，变更即破坏。回显必须列出
已知消费方（现算：grep 各 change design.md 中的 `契约名@` 引用），
不得以「已更新」一句带过。

**多点裁决默认逐点推进（step-by-step），不整批平铺**：涉及多个决策点时
（bootstrap 的奠基簇、成批 adopt 等），按**依赖顺序**排开，一次只出示一个
决策点，讲清因果——上游约束如何收敛了候选、本选择又约束哪些下游决策点——
等裁决后再进下一点。一次平铺全部选项会造成选择过载，且掩盖点与点之间的
依赖关系（真实运行反馈）。用户可显式要求整批。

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

## 短动作运行协议

其余动作的规程在 `references/actions/`，按意图路由表读取。

### discuss
自由技术讨论。职责：推进比较、指出与既有 ADEC/契约/已采纳约定的冲突、
识别值得记录的增量并 checkpoint 到 ADISC。**讨论中出现的产品侧问题**
（按验收可观察性判据）标注「应回流上游」，不在本层裁决。
一个话题一个 ADISC 文件，追加式；候选规则记入 `backlog.md`（含触发条件）。

### decide（特权）
经确认后按 `templates/adec.md` 铸 ADEC。推翻旧决策时旧 ADEC 标
`superseded-by`，不删除。ADEC 可引用 TM / DEC 作证据（只读；沿产品侧
Sources 链规则），**但权威不传递**——引用 DEC 不等于本决策变成产品承诺。

### status（只读）
现场扫描计算：有效 ADEC / superseded 链、契约清单与各自版本、已采纳约定
及其 adopted-from 版本、backlog 中触发条件已成立的项、
**引用完整性摘要**（ADEC 互引、契约消费方引用的版本是否落后）。

## catalog（约定目录）

约定条目位于本技能 `references/conventions/`，**按需加载，不随 SKILL.md 进入上下文**。
多源定位、带源指纹与许可证纪律见 `references/catalog.md`（adopt 与 check 执行前读）。
**`license-unknown` 条目不得被 adopt 入任何仓**——这是采纳前必须停下的红线。

## 与 valkyrja-prd 的边界

- 判据即宪法 1 的验收可观察性；本技能发现需要产品决策的事项时，
  在 ADISC 标注「应回流上游」并提请用户走 valkyrja-prd 的 discuss/decide。
- TM 保留原职（给产品决策供技术事实）；同一份调研两侧按 ID 互引，不复制。
- 上游 DEC 已覆盖的技术约束（如平台中立、CSS 单位禁令）**不迁移、不重铸**——
  design.md 直接 `依据: DEC-*`；本技能只补它们未覆盖的工程内部决策。

## 与 valkyrja-spec 的接口

- design.md 的依据标注三态：`依据: DEC-*`（产品决策强制）、
  `依据: ADEC-*`（技术决策强制）、无依据（候选方案，须注明不构成约束）。
- 契约引用格式 `契约名@版本`；valkyrja-spec 的 trace V4.8 校验依据标注的
  **引用完整性**（幽灵 ERROR / superseded WARNING），不校验技术正确性。
- 本技能的产物路径（`docs/architecture/`）与产品侧（`docs/product/`）平级，
  互不越界写入。

## 模板

- [adec.md](templates/adec.md) — ADEC 决策文件
- [adisc.md](templates/adisc.md) — ADISC 讨论文件
- [contract.md](templates/contract.md) — 共享接口契约
- [inventory.md](templates/inventory.md) — 公共对象清单
- [backlog.md](templates/backlog.md) — 规则候选 backlog
- [status.md](templates/status.md) — STATUS.md 结构
- [reading-view.md](templates/reading-view.md) — 阅读稿（view 动作）

valkyrja-arch:end
