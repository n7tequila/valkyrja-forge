# 机读契约与产物落点

> **何时读本文件**：写 proposal 的 Requirement Authority 块、判定 spec delta 的 Sources、执行 trace / check，或要改产物落点时读。
> 本文件是 valkyrja-spec 的契约说明，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

## 产物落点的理由

基线落点的理由（**不要改回去**）：不放 `openspec/`——那是 CLI 拥有的 vendor 目录，
未来版本可能对未知子目录赋予含义或在 `doctor`/`validate` 中报警；
不放 `initiatives/<slug>/`——该树由 valkyrja-prd 拥有，其 check 会把外来文件判为不合契约，
且基线是**下游解释**，不属于上游需求工作区。

**不得征用 `.openspec.yaml` 的 `initiative:` 字段**承载 initiative 关联——
该字段是 vendor 定义、schema 为 `.strict()`、值为 kebab-case，与 UPPER_SNAKE 的 DOMAIN
不兼容，且是版本升级期最易碎的地方。关联信息写进基线与 proposal.md。

## 契约一：Requirement Authority（proposal.md 内，机读）

**PRD 绑定属于 change，不属于项目。** `openspec/config.yaml` 是整个 OpenSpec root 的
项目级配置，一个仓库可能同时存在多个 DOMAIN 的 PRD（DEMO / DEMO_ADMIN / …）；
把具体 PRD 路径写进 config 会让后建的 change 覆盖先建的绑定，造成**串域**。
因此每个 change 在自己的 `proposal.md` 中声明权威来源：

```markdown
## Requirement Authority

PRD-Release: docs/product/initiatives/<slug>/prd/releases/v<X.Y>.md
Baseline: docs/product/baselines/<DOMAIN>-v<X.Y>.md
Covered-FRIDs: REQ-DEMO-006, SEC-DEMO-003, NFR-DEMO-001
```

- 三个键名固定、区分大小写、各占一行，值为仓库相对路径或逗号分隔的 FRID 列表。
- 该块以 `## Requirement Authority` 二级标题定界，至下一个二级标题**或文件末尾**
  结束（块作为 proposal 最后一节完全合法——首个真实 propose 即如此，
  曾被只认"下一个标题"的解析器误报缺块）。
- 已实测确认：proposal.md 增加本自定义节不影响 `openspec validate --strict`。

**三份清单的权威顺序**（避免各自漂移）：

```
基线的 Change 划分（计划）     ← 唯一权威，人裁决的产物
        │  必须相等（V4.0）
proposal 的 Covered-FRIDs（声明）
        │  必须相等（V4.5 / V4.6）
spec delta 的 Sources（实际）
```

## 契约二：Sources 行（spec delta 与主 spec 内，机读）

每个 `### Requirement:` 标题的**下一行**必须是 `Sources: <FRID>[, <FRID>...]`
（单行逗号分隔）。ID 类型只能是 FRID，**不得直接引 RN/DEC/TM**——那会绕过
`prd/releases/` 这一唯一 API。

三条关键判定，**任何一条简化都会让 trace 失效**：

- **历史 provenance ≠ 当前 authority**：ADDED 的 Sources 必须全部
  ∈ `active` ∩ `included`；MODIFIED **沿袭的旧 ID** 允许已 DEPRECATED
  （只需 ∈ `historical`）且不得删除；MODIFIED **本次新增的 ID** 才要求
  ∈ `active` ∩ `included`。不区分二者，需求退役后该 Requirement 怎么写都过不了 trace。
- **REMOVED** 触达的 FRID 必须 ⊆ `deprecated`（否则等于下游单方面丢弃 active 需求）。
- **RENAMED 与 REMOVED 语义相反**，判定不得共用——它只改标题不退役需求，
  沿用 deprecated 门槛会禁掉一切 active 需求的标题重构。

## 契约三：addressed(change)

**不得用「delta 的 Sources 并集」代表一个 change 处理了什么**——该并集会让
MODIFIED 的历史 ID 永久误报为范围蔓延，并让 REMOVED / RENAMED 型 change
（块内无 Sources 行，并集为 ∅）**永远无法放行**。

`addressed(change)` 按 delta 操作分别计算：ADDED 取 delta Sources；
MODIFIED 取 `delta_sources − (main_sources − Covered-FRIDs)`；
REMOVED / RENAMED 从主 spec 同名（或 FROM 所指）Requirement 的 Sources **反查**。
全部输入在盘上，现算不落盘。

> 契约二、契约三的完整规则、正则、算法验算与 V1–V6 检查清单见
> **[references/trace-contract.md](references/trace-contract.md)**——
> 执行 trace / check 或判定某条 delta 是否合规时读它。

## design.md 的依据标注（与 valkyrja-arch 的接口）

- design.md 的依据标注三态：`依据: DEC-*`（产品决策强制）、`依据: ADEC-*`
  （技术决策强制）、无依据（候选方案，须注明「无决策背书，不构成约束」——指不构成项目级约束；
  本 change 内仍是实施方照做的计划，只在与权威冲突或决定了验收可观察的行为时升级，见 cross-host.md 第三节）。
  V4.8 校验其引用完整性。
- 共享接口契约引用格式 `契约名@版本`（如 `content-package@1`），
  契约本体在 `docs/architecture/contracts/`。
- `docs/architecture/` 归 valkyrja-arch 治理，本技能**只读不写**；
  发现工程内部决策缺位（design.md 被迫现编约定）时，提示用户走
  valkyrja-arch 补地基，不代铸 ADEC。
