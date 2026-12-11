# adopt（特权）

> **何时读本文件**：从 catalog 采纳约定（adopt）时，动手前读；同时读 `references/catalog.md`。
> 本文件是 valkyrja-arch 的动作规程，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

**前置：采纳 stack 类条目前，技术栈必须已有有效 ADEC。** catalog 按
`concern × stack` 两轴组织，栈未定就无从知道该取哪条轴上的条目——
此时不得凭代码里「看起来像什么」推断，正确出口是先走 `bootstrap` 或 `decide`
定下技术栈。通用条目（`stack: common`）不受此前置约束。

**前置二：requires 闭包。** 条目 frontmatter 声明 `requires: <基础条目>` 时，
基础条目必须已被本项目采纳（`conventions/` 有其副本）——未采纳则先走基础层
的 adopt，**不得孤立采纳绑定层**。

**第三方声明传播**：`modified: 摘编` 的第三方条目（如 MIT 来源）adopt 时，
其完整版权与许可声明必须随副本传播到**消费仓**（`docs/architecture/NOTICE.md`
或仓根 NOTICE），不能只在 catalog 侧留存——副本入了谁的仓，义务就跟到谁的仓。

从 catalog 选用约定的完整管线（不得跳步）：

```
读 catalog 条目（内置或私有源，多源规则见 `references/catalog.md`）
→ 核对许可证 status（license-unknown 不得采纳入仓；local-only 只可入私有项目仓）
→ 提议项目化修改（增/删/改，逐条）→ 确认 → 落盘 conventions/（自包含副本
+ 指纹 frontmatter，私有源带 source 标识）→ 铸 ADEC 记录采纳理由与全部偏离
```

catalog 更新**不自动同步**；`check` 发现 `adopted-from` 版本落后只提示。
升级 = 新一轮 adopt + 新 ADEC。
