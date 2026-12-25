# decompose（特权）

> **何时读本文件**：划分 change（decompose）、组装交接段或做规划自检时读。
> 本文件是 valkyrja-spec 的动作规程，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

基于基线提出 change 划分方案，产出**交接单**——**不自动批量建 change**。

- **划分纪律**：一条 FRID 的全部行为点落在同一个 change 内（V6.2 按 FRID 计覆盖，拆开会静默部分完成）；
  确需跨 change 时，在基线 Change 划分中**显式标注跨 change**，并在 status 中人工补充说明。
- 官方 propose 每次只建一个 change 并停在 planning boundary，本技能不绕过：N 路拆分＝N 个回合。
- 交接单**只存裁决字段**（名称、capabilities、覆盖 FRID、顺序与依赖、说明）；**粘贴段不预存**（派生值，宪法 5）。

**交接段现算生成**（decompose 的只读伴生，不落盘）：用户说「下一个 propose」或「propose <change>」时现场组装，
成分与格式见 [references/planning-rules.md](references/planning-rules.md) 第三节。生成后**默认走 propose 壳**：
先按 `references/actions/shells.md` 核对生命周期，经确认委托官方 propose，产后自动 trace（pre-apply）+ 规划自检。此时交接段是交给官方 propose 的内部材料，
回显标明「供官方 propose 使用，无需复制」，不以可粘贴的代码块呈现——它不是跨宿主的交出提示词；
用户说明只要交接段自行去贴时，才以可复制的块交付，交付后即停、不代跑。

**规划自检**（propose 产后、出示 apply 确认前；只读，单宿主与跨宿主都做；逐项细则见 planning-rules.md 第四节）：

1. **安全与非功能对照**：每条 SEC / NFR（及带数值、时限的 FRID）在 design / tasks 的落点；被取舍、降级或只部分满足的，列为待裁决（B）。
2. **验收行为的来源**：验收可观察行为必须有 PRD / DEC 依据；无背书的候选不得写成必做必测的行为，否则列为待裁决（B）。
3. **可执行性**：tasks 的验证与测试命令与布局 ADEC 一致且能跑；不一致属「已有权威可答」，经确认用 update workflow 修正；
   **布局 ADEC 没写运行与测试命令，本身就是技术约定空缺（C）**，列为待裁决，不因无可对照而跳过。

有待裁决项时不出示 apply 确认，按 cross-host.md 第三节「暂停交回」格式报告，先归口 valkyrja-prd / valkyrja-arch。

「已建 / 未建」状态由 `status` 现算，**不写入基线**（宪法 5）。

## 确认回显必须包含

| 特权动作 | 回显必须包含 |
|---|---|
| decompose 裁决 | planned change 列表（名称/capability/覆盖 FRID/顺序依赖）；未被任何 change 覆盖的 `included` FRID（**必须为空**）；与磁盘既有 change 的冲突 |
