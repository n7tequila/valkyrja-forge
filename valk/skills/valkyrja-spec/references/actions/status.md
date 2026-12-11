# status（只读）

> **何时读本文件**：现算进度与分账（status）时读。
> 本文件是 valkyrja-spec 的动作规程，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

现场扫描计算，不信任任何缓存。核心产出是 **V6.2 的八块分账**
（Implemented / Open changes / **Planned 未建** / Non-software / External / Deferred / Conflicted / Unaccounted），
外加：基线版本与状态、每个 planned change 的已建/未建与 artifact 进度
（`openspec status --change`）、**计划外 change 清单**、待澄清项、
**发版欠账**（现算：上游 `round` 大于当前 release round 的 DEC，
**剔除带 `frid-impact: none` 标记者**（与 V2.5 同判据，视图与门禁不得相反）；
非空即触发 V2.5 门限，出账靠上游发版）。

`Deferred`、`External`、`Conflicted` **必须始终单独显示，不得因已裁决而隐藏或并入已覆盖**——
它们都是「已解释但仍欠账」，与 `Non-software` 的「已解释且永久无需 spec」性质不同。
`External` 还须一并显示承担系统，否则跨系统欠账会在两边同时消失。
基线与扫描结果冲突时以扫描为准，并提示基线中的「计划」是否需要经 decompose 更新。
