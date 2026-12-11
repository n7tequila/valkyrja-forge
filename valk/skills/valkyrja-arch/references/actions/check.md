# check（体检；报告只读，自动修复项另经确认执行）

> **何时读本文件**：体检架构工作区时，动手前读；核对私有源版本时同时读 `references/catalog.md`。
> 本文件是 valkyrja-arch 的动作规程，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

对照本 SKILL.md 契约体检：ID 正则与编号连续性；ADEC frontmatter 完备性与
superseded 链完整性（指向的 ID 真实存在）；契约版本与 Changelog 一致性；
采纳副本指纹完备性；`adopted-from` 版本落后（**仅提示**；带 `(source: …)`
指纹的按 `references/catalog.md` 的私有源解析顺序定位，源不可达**显式报
「跳过（源不可达）」**，不得静默通过）；
契约消费方引用落后版本（**仅提示**，升级是消费方 change 的决定）；
inventory 条目所指实现的存在性（记录了路径的条目）；
**奠基性决策齐备性**——`foundational: stack` 与 `foundational: layout`
是否各有一条 accepted ADEC（机读判据，见「ID 与格式契约」），
缺项报 `[需人工处理]` 并建议跑 `bootstrap`；已定栈有对应 catalog 条目
而未采纳的**仅提示**（少量甚至零采纳可以是合理裁决，不是缺陷）；
**投影一致性**（publish 产物）——扫描 `openspec/config.yaml` 中的
`ADEC-*`、`契约名@版本` 与约定文件引用：被引 ADEC 必须存在**且《标题》指纹
与 decisions/ 现文一致**（仅查 ID 存在性对「编号复用为不同语义」全盲），
被引 conventions/contracts 文件必须存在；指纹不匹配或文件缺失报
`[需人工处理]`（重跑 publish 重投影）；
**requires 闭包**——绑定层约定副本存在时，其 `adopted-from` 所指 catalog
条目声明的 `requires:` 基础层副本必须也已采纳，缺失报 `[需人工处理]`；
**各宿主能否读到 valkyrja 治理块**——运行 `python3 "<当前技能目录>/tools/guard_check.py" .`，按其报告分层出示
（内容一致 / 按已知规则会被加载；本次会话是否加载脚本证明不了），写入规则以 `templates/guard-block.md` 头部为准；
缺失或被外部工具抹掉时报 `[需人工处理]` 并提议补写
（经确认落盘）；旧版块与标记异常只报告、不自动改。
已采纳 `conv-agent-instructions-layering` 时，按该约定的「采纳后的体检」提示 `AGENTS.md` 中疑似宿主专属的指令（建议，不自动改）。
产出三态报告（可自动修复 / 需人工处理 / 仅报告），自动修复只改形式不改语义。
