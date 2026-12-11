# rebaseline（特权）

> **何时读本文件**：PRD 出新版、建立增量基线（rebaseline）时读；分类图示另读 `references/planning-rules.md` 第五节。
> 本文件是 valkyrja-spec 的动作规程，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

新 release 发布后建立增量基线。逐条**五态分类，全部机器可判，不做语义解读**：

- 新 ID → **NEW**；同 ID 比较需求块 digest：相同 → **UNCHANGED**，不同 → **CHANGED**（出示逐行 diff，由人重新裁决）。
- 新版标 DEPRECATED → **DEPRECATED**（可据此允许 REMOVED）；旧版有、新版直接消失且未标 → **DISAPPEARED → ERROR**。

- **必须比 digest**，不能只比 ID（ID 是身份不是版本）。digest **现算不落盘**：取需求块正文
  （`## <FRID>` 起至下一个二级标题，含 Sources 节）去除行尾空白与空行后的规范化哈希。
- **AI 只报告「变了」，不判断「重不重要」**：每条 CHANGED 由人重新裁决处置与受影响的既有 change。
- 逐条裁决沿用 baseline 的处置；旧基线标 `status: superseded`，不删除（宪法 7）。
- **与 trace 联锁**：采纳后既有 change 的 Authority 块仍指向旧基线，会被 V4.0(a) 拦下；须逐个更新并重新对账，
  **不得批量代改 Authority 块**。

分类图示与理由见 [references/planning-rules.md](references/planning-rules.md) 第五节。

## 确认回显必须包含

| 特权动作 | 回显必须包含 |
|---|---|
| rebaseline 采纳 | 五态分类结果（NEW/UNCHANGED/CHANGED/DEPRECATED/DISAPPEARED）；**每条 CHANGED 的逐行 diff**；受影响的既有 change 清单；旧基线将被标 superseded |
