# baseline（特权）

> **何时读本文件**：建立基线（baseline）时，动手前读；裁决细则另读 `references/planning-rules.md` 第二节。
> 本文件是 valkyrja-spec 的动作规程，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

解析 release 的机读区，对每条 FRID 裁决处置之一：

```
直通 ——— 内容明确、单一行为点        → 一条 Requirement
拆分 ——— 含多个可独立验证的行为点    → 多条 Requirement，Sources 全写同一原 FRID
延期 ——— 本轮不做，以后仍要实现      → deferred，status 须持续显示为「未实现」
非软件 — 不由代码交付（如写入运营文档）→ non-software，不要求 spec 覆盖，但必须记理由
外部 ——— 由本仓之外的系统交付        → external，须记明承担系统，status 持续单列
冲突 ——— 与其他条目或主 spec 矛盾    → 记待澄清项，回流上游，不得自行择一
```

判定要点（细则、理由与真实案例见 [references/planning-rules.md](references/planning-rules.md) 第二节，**裁决前必读**）：

- **混合体 FRID**：只要有一个本仓软件行为点即判 `included`（拆分）；其非软件、外部行为点必须在基线中逐点记明交付方式。
- 延期、非软件、外部分开记，不得合并为「排除」；冲突项不阻塞定稿，回流上游，持续显示为「待上游收敛」。
- 拆分只发生在 OpenSpec 层：原 FRID 不变，拆出的每条 Requirement 的 `Sources:` 都写同一 FRID，**否决子 ID 语法**；
  capability 标在行为点层级，行为点编号只是基线内序号，不外流。
- 拆分完整性不做数量自动判定；**确认回显必须逐条对照 PRD 原文要点**，并列出「原文有而未映射」的余项（拆分回显保底，不可降级）。
- **实现细节进 spec 的条件**：只有 `Sources:` 中的 DEC 在其自身范围内覆盖了这条实现细节，才算强制约束；否则降为 design.md 候选
  （注明「来自 PRD 表述，无决策背书，不构成约束」）并记待澄清项。技术名词不得进 Scenario 的 WHEN/THEN。
- **精度保真**：PRD 钉死的可观察数值与字面值原样进 spec；PRD 没给的名与值不代为发明。判据：「这个值换掉，验收会不会失败？」

裁决按「多项确认交互协议」（节奏与粒度由用户选）出示，经确认后落盘。
首次建立基线时，若 `openspec/config.yaml` 尚无治理协议，一并提议写入（见下文注入）。


## 首次定稿时的 config.yaml 注入

**config.yaml 注入**：baseline 首次定稿时（经确认）写入 `context` 与 `rules`，抑制 propose 重新追问 PRD 已定事项。
必须做到三件事：只写与具体 PRD 无关的通用协议（写死会串域）；写入后实跑
`openspec instructions specs --change <任一> --json` 验证注入生效（解析失败时 CLI 只警告并静默忽略整个文件）；
向用户说明这是 prompt 级建议、不是强制，真正的保证来自 trace 机检。

## 确认回显必须包含

| 特权动作 | 回显必须包含 |
|---|---|
| baseline 定稿 | PRD 版本与路径；逐条处置分布；**拆分项带 PRD 原文要点逐条对照**（保底，不可降级为提取物清单）；**延期/非软件/外部/冲突项逐条列全**（外部项须含承担系统）；混合体 FRID 的非软件与外部行为点；新增待澄清项；将写入的文件路径 |
| 写 `openspec/config.yaml` | 将写入的 context/rules 全文；对官方 propose 行为的影响说明 |
