# trace 契约与检查清单（详版）

> **何时读本文件**：执行 `trace`、`check`，或需要判断某条 delta 的 Sources
> 是否合规时。SKILL.md 只保留契约摘要与 V1–V6 摘要表，trace 的执行步骤在 `references/actions/trace.md`；判定细节全在这里。
>
> **维护提醒**：本文件与本技能 `tools/trace.py`、SKILL.md 的 V1–V6 摘要表**三处同源**。
> 任何检查条目的增删改必须三处同步——V4.8 曾只进了设计文档与脚本、
> 漏了 SKILL.md 本体，由外部评估发现（三载体漂移，本项目已发生多次）。

## 契约二：Sources 行（完整规则）

每个 `### Requirement:` 标题的**下一行**必须是：

```
Sources: <FRID>[, <FRID>...]
```

- 正则：`^Sources:\s*((REQ|BR|SEC|NFR)-[A-Z][A-Z0-9]*(_[A-Z][A-Z0-9]*)*-\d{3})(\s*,\s*(REQ|BR|SEC|NFR)-[A-Z][A-Z0-9]*(_[A-Z][A-Z0-9]*)*-\d{3})*\s*$`
- 单行逗号分隔，与 PRD 的多行 `- ID` 列表**刻意不同**：该行位于 Requirement 正文区内，
  OpenSpec 会把它连同正文一并归属该 Requirement，多行 bullet 易与需求内容混淆。
- ID 类型只能是 FRID。**不得直接引 RN/DEC/TM**——那会绕过 `prd/releases/` 这一唯一 API。

### 历史 provenance 与当前 authority 的区分（关键，勿简化）

| 场景 | 规则 |
|---|---|
| ADDED Requirement | 全部 Sources 必须 ∈ `active(当前release)` ∩ `included` |
| MODIFIED Requirement — 沿袭的旧 ID | **允许**已 DEPRECATED 的 FRID 留存，只需 ∈ `historical`；不得删除 |
| MODIFIED Requirement — 本次新增的 ID | 必须 ∈ `active(当前release)` ∩ `included` |

「本次新增的 ID」机器可判：`新增集 = delta 的 Sources − 主 spec 中同名 Requirement 的 Sources`。
两侧都在盘上，现算即可，无需记录。

> 为什么必须区分：需求 DEPRECATED 后，若仍要求全部 Sources ∈ active，
> 则「保留历史 ID」与「Sources 必须活跃」两条规则直接对撞，该 Requirement
> 无论怎么写都过不了 trace。区分二者是唯一自洽解。

### capability 身份 = specs/ 下完整相对路径（勿按 basename 压平）

一切「主 spec 同名 Requirement 反查」（MODIFIED/REMOVED/RENAMED 与契约三）中，
capability 的身份是 change `specs/` 下的**完整相对路径**（可多级，如
`payments/refunds`），对应主 spec `openspec/specs/<capability-path>/spec.md`。
OpenSpec 归档按完整路径合并、保持嵌套（CLI 1.10.0 实测，见
openspec-compatibility.md）。按目录 basename 压平曾同时制造两类假结果：
合规嵌套路径被误报 V4.3（假 ERROR），以及 basename 与顶层 capability 碰撞时
反查到错误主 spec 而全绿放行（假放行——比假 ERROR 更危险）。

### REMOVED 的判定

被移除 Requirement 所引用的 FRID（从**主 spec 中同名 Requirement 的 Sources 行**反查，
REMOVED 块本身不带 Sources）必须 ⊆ `deprecated(当前release)`。
移除一个仍 `active` 的 FRID 的全部 spec 引用 → ERROR，正确出口是上游标 DEPRECATED
并发新 release，再 rebaseline。反之，已 DEPRECATED 的需求必须能被移除——
否则老需求永远删不掉。

### RENAMED 与 REMOVED 语义相反，判定不得共用

RENAMED 在 OpenSpec 中是 "Name changes only"——只改 Requirement 标题，
行为与身份都不变，因此**不要求其 FRID 已 DEPRECATED**（要求了就等于禁止一切
active 需求的标题重构）。它触达的 FRID 只需 ∈ `historical`；
覆盖关系照常由 `addressed()` 与 V4.5/V4.6 把关。

## 契约三：addressed(change)

**不得用「delta 的 Sources 并集」代表一个 change 处理了什么。** 该并集在三种场景下
与事实不符，会同时制造假警报与假放行：

| 场景 | 用 Sources 并集的后果 |
|---|---|
| MODIFIED 保留了历史 provenance ID | 历史 ID 被误判为范围蔓延，**永久假警报** |
| REMOVED（块内无 Sources 行） | 并集为 ∅，`Covered ⊆ ∅` 恒假，**正常删除型 change 永远无法放行** |
| RENAMED（块内无 Sources 行） | 同上 |

因此定义 **`addressed(change)`＝该 change 实际触达的正式需求集合**，按 delta 操作分别计算：

```
ADDED      addressed = delta 该 Requirement 的 Sources

MODIFIED   historical_exempt = main_sources − Covered-FRIDs
           addressed         = delta_sources − historical_exempt
           （main_sources = 主 spec 中同名 Requirement 的 Sources；同一 delta 内有 RENAMED 以该名为 TO 时，
            取其 FROM 所指 Requirement——OpenSpec 按 RENAMED → MODIFIED 合并，且要求 MODIFIED 写新标题）

REMOVED    addressed = 主 spec 中被移除 Requirement 的 Sources

RENAMED    addressed = 主 spec 中 FROM 所指 Requirement 的 Sources
```

`addressed(change)` 为各 delta 块结果的并集。全部输入都在盘上（主 spec + delta），
现算即可，不落盘。

验算 MODIFIED 那条公式：主 spec `Sources: OLD`，OLD 已 DEPRECATED，本次为 NEW 而改，
`Covered-FRIDs = {NEW}`，delta 按契约二必须写 `Sources: OLD, NEW`。
则 `historical_exempt = {OLD} − {NEW} = {OLD}`，`addressed = {OLD,NEW} − {OLD} = {NEW}`
——与 Covered 相等，不再误报。而若该 change 真的越权引入了计划外的 X，
`historical_exempt` 不含 X（X 不在 main_sources 中），X 会留在 addressed 里被 V4.5 抓到。

## 检查清单 V1–V6

**V1 前提**
- V1.1 CLI 可用且版本落在**已实测验证区间**（当前 [1.9.0, 2.4.1]，按 major/minor/patch 比较，区间常量在 trace.py 顶部）：
  未安装/低于下界 → ERROR；高于上界 → WARNING「兼容性断言可能失效，核对
  openspec-compatibility.md 第六节」——本仓的全部兼容断言都钉在实测版本上，
  无上界告警时 CLI 大版本变更会让 trace 以假结果运行（机制静默失效教训的自我应用）
- V1.2 **仅支持产品仓本地根**。从产品仓根运行，解析软链后核对绝对路径。
  仅仓根别名可等价，`openspec/changes/<单一名称>` 必须是该仓根下原位的真实目录。
  显式选择 store 时直接停止，不得去掉选择另查本地同名 change。脚本不接受 `--store`。
  `context`、`status`、`list`、`validate` 及 pre-apply 的 `instructions apply` 各自返回的
  `root.path` 都须等于产品仓根，不能指向 store。核对 status 的 `changeName` 和 `changeRoot`，
  pre-apply 另核对指令的 `changeName` 和 `changeDir`。任务提供 `sourcePath` 时须指向该 change 内的文件。
  目标不符或无法核对即 ERROR 并停止。委托时仍按 `references/actions/shells.md` 核对实时目标。
- V1.3 基线**按 DOMAIN 定位且域内唯一 active**：先从本 change proposal 的
  `Baseline:` 声明解析出目标基线的 `domain`，在该 DOMAIN 内取 active 基线；
  恰好一个 → 通过（报告含 DOMAIN）；零个 → ERROR；**多于一个 → ERROR**
  （rebaseline 漏标 superseded 的治理违规，必须响——按文件名静默挑一个会让
  全部检查对着错误权威计算）。声明不可解析时退化为全仓 active 集合，仍执行唯一性。
- V1.4 **技术地基已定**（仅当 `docs/architecture/` 存在时检查；无该目录则显式报
  「跳过」——不用 valkyrja-arch 的项目完全合法）：`decisions/` 下
  `foundational: stack` 与 `foundational: layout` 各须有一条
  `status: accepted` 的 ADEC → 缺项 **WARNING**：
  「技术地基未定：apply 将被迫在实现现场临时决定技术栈/布局且不留痕，
  建议先跑 valkyrja-arch 的 bootstrap」。
  WARNING 而非 ERROR 的理由：地基未定是**治理债**，不是追溯断裂，
  按放行规则可带裁决放行（裁决记入基线例外记录）。

**V2 PRD 侧**（防御 release 被手改）
- V2.1 `prd_release` 指向的文件存在
- V2.2 PRD 内 `[blocking]` 且 `Status: open` 的问题数 = 0 → 否则 ERROR
- V2.3 每个需求块含 `Sources:` 且至少一个 RN/DEC
- V2.4 无重复 FRID
- V2.5 **发版欠账门限**：欠账 :=（现算）initiative 内 `round` 大于当前 release
  `round` 的 DEC 集合，**剔除带 `frid-impact: none` 标记者**——不改 FRID 语义的
  背书类/流程类决策无可发内容，且此类决策必然在发版后铸造（如视觉基线背书），
  不豁免会造成"背书即锁死 propose"的死锁（round 缺失时退化为 date 晚于
  release date）。
  欠账非空 **且** 本 change **未开工**（tasks.md 无任何已勾选项，现算）→ **ERROR**，
  除非基线「例外记录」中有对本 change 的显式放行裁决（该行须同时含 change 名
  与「欠账」字样）。在途 change（已有勾选）不受此限——需求正式变更时由
  rebaseline 的 V4.0(a) 联锁逐个接手，两道闸接力。
  报告必须显示欠账条数与扫描的 DEC 总数（零对象与零发现须可区分）。
  理由：**决而未发的 DEC 对下游不可见**，新工作在已知过期的需求上启动是
  静默返工之源；讨论（DISC）不触发门限——决定尚不存在，谈不上跑偏；
  门限零语义判断（不依赖任何人工影响面标注，标注类方案的失效是静默的）。

**V3 基线对账**（计划 vs 现状）
- V3.1 `active(当前release)` ⊆
  （`included` ∪ `deferred` ∪ `non-software` ∪ `external` ∪ `conflicted`）
  → 差集＝漏裁决，ERROR
- V3.2 `included` / `deferred` / `non-software` / `external` / `conflicted` 五个集合
  两两互斥（每条 FRID 在基线中恰好一个处置）→ 否则 ERROR
- V3.3 基线引用的每个 FRID 在 PRD 中真实存在 → 幽灵 ID，ERROR
- V3.4 每个 `included` FRID 至少被一个 planned change 覆盖 → ERROR
- V3.5 磁盘 change 与计划对账，输出三态：已建 / 未建 / **计划外**。severity 分层：
  **被 trace 的 change 自身计划外 → 一律 ERROR**，唯一出口是 decompose 纳入计划
  ——例外记录**不开这个口**（计划外 change 一律不得通过门禁；例外通道即便开了
  也到不了绿：V4.0c 要求 Covered-FRIDs 等于基线计划，而计划外 change 的计划恒为
  空集）；**其他 change 计划外 → WARNING**（探索态是协议合法状态：不得归档，
  但不拦别的 change 放行——一刀切 ERROR 曾让一个探索态 change 拦停全部流水线，
  与 explore 侧门「不禁止」直接矛盾）。例外记录的**探索备案**（行含 change 名与
  「计划外」字样）只用于消掉他 change 的重复提醒，不改变其不得归档。
  磁盘扫描只认目录且跳过点开头项（.DS_Store 之类杂散文件不是 change）。

**V4 delta 侧**（逐 change）
- V4.0 proposal.md 含合法 `## Requirement Authority` 块，且**三重自洽**：
  (a) `Baseline:` 指向该 DOMAIN **当前 active** 的基线 → 指向 superseded 基线则 ERROR
  （**这是 rebaseline 与 trace 的联锁**：rebaseline 后所有既有 change 仍声明旧基线，
  会在此被逐个拦下，更新 Authority 块并重新对账后才能放行——需求变更不会静默穿过）；
  (b) `PRD-Release:` 等于该基线 frontmatter 的 `prd_release` → 否则 ERROR；
  (c) `Covered-FRIDs` **等于**该基线为本 change 计划的集合 → 不等则 ERROR（声明与计划漂移）
- V4.1 每个 `### Requirement:` 有且仅有一个 `Sources:` 行 → ERROR（「仅有一个」
  由块内扫描实现：块体出现第二个 `Sources:` 行即 ERROR）。附属分支：**散
  Requirement**（无 ADDED/MODIFIED/REMOVED/RENAMED 小节头）→ WARNING 并按
  ADDED 从严判定——格式异常不放过、也不武断拦死
- V4.2 Sources 中 ID 类型只能是 FRID → ERROR（防绕过 release）
- V4.3 **分场景判定**（见上「契约二」）：
  - ADDED 的全部 Sources ∈ `active` ∩ `included` → 否则 ERROR
  - MODIFIED 沿袭的旧 ID ∈ `historical` 即可（允许 DEPRECATED）→ 否则 ERROR
  - MODIFIED 本次新增的 ID ∈ `active` ∩ `included` → 否则 ERROR
  - MODIFIED 的「主 spec 对应 Requirement」按同名查找；同刀 RENAMED 时经 FROM/TO 配对取 FROM 所指者，
    两者都查不到才报「主 spec 无同名」ERROR（改名后仍按旧条目核「删除了既有 Sources」）
- V4.4a **REMOVED**：被移除 Requirement 所触达的 FRID（从主 spec 同名 Requirement 的
  Sources 反查）⊆ `deprecated(当前release)` → 否则 ERROR（不得移除仍 active 的需求）
- V4.4b **RENAMED**：FROM 所指 Requirement 触达的 FRID ⊆ `historical` 即可，
  **不要求 ∈ `deprecated`**——改标题是保持身份的 spec 重构，不是需求退役。
  沿用 REMOVED 的门槛会让任何 active 需求的纯标题重命名被误判为 ERROR。
- V4.5 `addressed(change)` ⊆ `Covered-FRIDs` → 超出部分＝范围蔓延，需人裁决。
  「放行须记入例外记录」由机器查验：例外记录中存在同时含 change 名与「蔓延」
  字样的行 → WARNING 带裁决放行；**无该行 → ERROR**（否则无人值守的 CI 里
  蔓延会以 WARNING+退出码 0 静默绿灯——与 V2.5/V4.7 的例外查验同构，
  此前唯独 V4.5 缺查验是实现缺口而非设计）
- V4.6 `Covered-FRIDs` ⊆ `addressed(change)` → 缺失部分 ERROR（漏做）
  （**在没有经批准的 V4.5 例外时**，V4.5 + V4.6 等价于
  `addressed(change) == Covered-FRIDs`；经裁决放行后合法状态为
  `addressed ⊇ Covered`。**必须用契约三的 `addressed()`，不得退化为 Sources 并集**。）
- V4.7 `.openspec.yaml` 含 `skip_specs: true` → ERROR，除非基线「例外记录」中
  存在同时含 change 名与「skip_specs」字样的行（判据与 V2.5 同构逐类隔离——
  只查 change 名会让一条欠账豁免静默连带放行 skip_specs）
- V4.8 **design.md 依据标注的引用完整性**：扫描 `依据: DEC-*` / `依据: ADEC-*`
  （**冒号全角/半角均可、可省略**；与 V4.9 共用 trace.py 顶部的同一正则常量
  CITE_RE——两处各写一份曾漂移出「全角冒号在 design.md 静默放行」的假通过），
  被引决策必须真实存在（DEC → initiative 的 `decisions/`；ADEC →
  `docs/architecture/decisions/`）→ 幽灵引用 ERROR；被引决策已 superseded → WARNING。
  三个不做：不查「该标注而未标注」（机器判不出一句话是否约束，留给 config 注入）；
  不查 DEC 范围覆盖（语义判断，维持人工）；无架构工作区不特殊豁免。
  定性：**引用完整性**检查（与 Sources 同族，防 AI 编造权威），
  不是技术正确性检查——后者属 linter/架构测试/CI，本技能不越界。

- V4.9 **源码依据引用完整性**（V4.8 的 source 延伸，verify 壳产后补检；
  两时机都跑）：扫描实现代码中注释里的 `依据: DEC-*/ADEC-*`（正则同 V4.8，
  共用 CITE_RE），判定同 V4.8——幽灵 ERROR、superseded WARNING，并报出处文件。
  **排除口径**（确定的，与 trace.py 的 V49_SKIP 常量同源）：`docs/`、`openspec/`、
  一切点开头目录（.git/.claude/.venv/.next 等自然涵盖），以及主流生态的依赖/
  构建产物目录（node_modules、dist、build、target、vendor、coverage、out、
  Pods、DerivedData、__pycache__、venv、env）——清单不得按单一项目的栈现挑，
  首版按试点 JS 栈写死曾使 Python/Java 仓每次门禁全量遍历依赖树。
  pre-apply 时扫描数通常为 0，**必须报数**（零对象≠零发现）。边界同 V4.8：
  只查引用完整性，不查「该标注未标注」、不查技术正确性——后者属仓库测试/lint（宪法 8）。
- V4.10 **新建 capability 的 Purpose**：capability（按完整路径）在 `openspec/specs/` 下尚无主 spec 时，
  其 delta 必须有 `## Purpose` 节，且正文去首尾空白后按 UTF-16 码元计 ≥ 50 → 缺失或不足均 ERROR。
  理由：archive 只在新建 capability 时读取 delta 的 Purpose，缺失落占位、过短使主 spec 的
  `validate --strict` 报 too brief；change 级 validate（V5.1）不查这一点，归档后才暴露，
  且届时只能直接改主 spec 补救。计数口径为 2.0.0 实测（49 个汉字失败、50 个通过，emoji 按 2 计）。
  已存在的 capability 不检查（其 delta 的 Purpose 会被忽略）。
- V4.11 **覆盖范围外的 MODIFIED**：某个 MODIFIED 块按契约三算出的 addressed 为空——它只沿用主 spec 原有的
  来源 ID，且这些 ID 都不在 Covered-FRIDs 里，`historical_exempt` 把它们全部豁免——说明本 change 改了别的
  change 负责的需求的规格文字，而 V4.5（蔓延）与 V4.6（漏做）都看不见。判定与 V4.5 同构：无裁决 → ERROR；
  基线「例外记录」已有裁决（行含 change 名与 `沿袭修改`）→ WARNING 放行。正道是经 decompose 把该 FRID 收编进
  本 change 的 Covered-FRIDs（基线 Change 划分标跨 change），收编后 addressed 含它，此项自然消失。
  沿袭旧 ID 同时新增 ID 的正常 MODIFIED（addressed 非空）不受影响。真实运行：补「口令」的 MODIFIED
  越出覆盖范围，trace 26 项全过，由异宿主复审发现。

**V5 委托原生**
- V5.1 `openspec validate <change> --type change --strict --json` 退出码 0
- V5.2 `openspec status --change <name> --json` 中 required artifacts 无缺失

**V6 post-archive verification**（**归档后**执行，不属于放行判定）
- V6.1 主 spec 每个 Requirement 保留 `Sources:` → 缺失 WARNING
- V6.2 计算 `unaccounted`，**仅它是 ERROR**：

  ```
  planned_unbuilt = (included − main_spec_coverage − open_change_coverage)
                    ∩ 基线计划覆盖（现算自「Change 划分」，不落盘）
  unaccounted = active
              − main_spec_coverage      （主 spec Sources 并集）
              − open_change_coverage    （未归档 change 的 addressed 并集）
              − planned_unbuilt         （已裁决纳入、计划在册、change 尚未创建）
              − non_software
              − external
              − deferred
              − conflicted
  ```

  **不得写成「active ⊆ 若干项之并，差集即缺口」**——`deferred`、`external`、
  `conflicted` 都是 `active` 的子集且都不在覆盖侧，那样算出的差集必然混入它们，
  把「已裁决延期」「由外部系统承担」「待上游收敛」误报成「漏做」。

  **`planned_unbuilt` 块由首次真实 V6 逼出**（首个中途归档实测：无此块
  Unaccounted=29 条假 ERROR，有此块 =0）——分阶段交付时大部分 included
  就是「计划在册、还没轮到建」，把它们记成缺口会让每次中途归档必报错。
  合法性由 V3.4 保证（included ⊆ 计划覆盖），故全程 Unaccounted 合法为 0；
  它剩下要抓的是真缺口：计划被改坏、覆盖蒸发、归档后计划外丢失。
  报告须分列八块，只有最后一块是 ERROR（示例为首个真实 V6 的实测值）：

  ```
  Active FRIDs    44
  ├ Implemented    4   已归档进主 spec
  ├ Open changes   0   未归档 change 覆盖中
  ├ Planned 未建  29   已裁决纳入、计划在册、change 尚未创建
  ├ Non-software   7   非软件交付（永久无需 spec）
  ├ External       4   外部系统承担（本仓不 spec，欠账仍在）
  ├ Deferred       0   已裁决延期，仍欠实现
  ├ Conflicted     0   待上游收敛
  └ Unaccounted    0   ← 真实缺口，ERROR
  ```

## 双向可达与放行

**双向可达小结**：正向（PRD → spec，防漏做）＝ V3.4 + V4.6 + V6.2；
反向（spec → PRD，防越权造需求）＝ V4.0 + V4.2 + V4.3 + V4.5。

**放行规则**：任一 ERROR 未清除则不得放行（apply 与归档同此标准）。
WARNING 可带裁决放行，裁决记入回显与基线的例外记录。

## 确定性实现

V1–V5（含 V4.8–V4.11）的确定性部分已实现为本技能 `tools/trace.py`：

```
用法   trace.py <产品仓库根> <change-name> [--skip-cli] [--stage pre-apply|pre-archive]
退出码 0 = 放行 / 1 = 有 ERROR 不得放行 / 2 = 工具自身故障（输入损坏、环境缺失）
```

0/1 可直接作 CI 门禁；**2 表示门禁没有跑完**（malformed 输入、缺参、异常），
须先修输入或环境——工具故障与门禁 ERROR 不共用退出码，CI 与 LLM 据此分流。
默认 `pre-apply`，归档壳传 `--stage pre-archive`，两者的目标核对差异见 V1.2。
`--skip-cli` 仅供离线夹具，结果不得用于放行。
运行前提：python3 ≥ 3.7（脚本自检）；执行端应先确认 `python3` 可用
（Windows 无此别名时改用 `python` / `py -3`）。
**语义判断不在脚本内**——拆分完整性、DEC 范围覆盖仍由人核对；
一个假阳性的「通过」比不检更危险。

## 机读常量表（协议常量，不可改写）

下列中文字面量被 trace.py 硬匹配，是机读协议的一部分；消费仓改写任何一个
（比如把基线节标题改一个字）会以「V3.1 漏裁决」之类的间接形态报错、不指向真因：

| 类别 | 常量 |
|---|---|
| 基线节标题 | `需求裁决`、`延期项（deferred）`、`外部系统项（external）`、`非软件项（non-software）`、`Change 划分（计划，非现状）`、`例外记录` |
| 处置枚举 | `处置：直通 / 拆分 / 冲突`（其余三类登记在各自专节，机检以专节标题为准） |
| 例外记录关键词 | 行须同时含 change 名（边界匹配——`pay` 不蹭 `pay-v2` 的裁决）与类型词：`欠账`（V2.5）/ `蔓延`（V4.5）/ `skip_specs`（V4.7）/ `沿袭修改`（V4.11）/ `计划外`（V3.5 探索备案，只消他 change 提醒、不放行本 change） |
| 依据标注 | `依据[:：]?\s*(A?DEC-…-\d{3})`（CITE_RE，V4.8/V4.9 共用） |
| DEC 豁免标记 | frontmatter 行首 `frid-impact: none`（拼写与位置都机读，写错即豁免静默失效） |

全链中文绑定是当前版本的显式限制（模板同源、非项目耦合）；国际化待真实需求出现再议。
