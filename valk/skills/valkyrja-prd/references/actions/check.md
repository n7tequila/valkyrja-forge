# check（工作区契约体检）

> **何时读本文件**：执行工作区契约体检时，动手前读。
> 本文件是 valkyrja-prd 的动作规程，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

将工作区与**当前 SKILL.md 契约**逐项比对——不做新旧 skill 版本对比，
不需要任何历史信息；不符的原因（契约演进或当初写错）不影响修复。
全部现算，不信任缓存。检查项：

1. **ID 契约**：全工作区所有 ID 对照当前正则；重复 ID；Q 跨文件撞号；DOMAIN 一致性。
2. **目录契约**：工作区位于规范根路径 `docs/product/initiatives/` 下；
   requirements/ 只含 RN 文件；外部原文位于 others/originals/。
3. **Frontmatter 契约**：各类文件必备字段齐全（如 RN 的 status/source）。
4. **引用完整性**：所有 Sources / superseded-by / resolved-by / Closes Questions
   指向的 ID 在工作区内真实存在。
5. **PRD 机读区契约**：current.md 的区块定界、Sources 多行列表格式、Q 头格式
   （复用 Pre-Release Lint 的 1、2 号检查，见 `references/actions/release.md`，扩展到全工作区语境）。
6. **STATUS 一致性**：等同 status 修复的检查项。
7. **冻结版本**：prd/releases/ 下文件**仅报告不合项，永不就地修改**。
8. **各宿主能否读到 valkyrja 治理块**：运行 `python3 "<当前技能目录>/tools/guard_check.py" .`，
   按其报告分层出示（内容一致 / 按已知规则会被加载；本次会话是否加载脚本证明不了）。写入规则以
   `templates/guard-block.md` 头部为准。缺失或被外部工具抹掉时报 `[需人工处理]` 并提议补写
   （经确认落盘）；旧版块与标记异常只报告、不自动改。

产出**体检报告**，每项标注三种处置之一：
`[可自动修复]`（纯形式：ID 格式、frontmatter 补齐、文件移位、Source→Sources 改写）、
`[需人工处理]`（涉及语义或裁决：重复 ID 让位、语义性修改——后者转入
discuss/decide 正常流程，不属于 check）、
`[仅报告（冻结）]`（release 文件；若下游需要消费不合契约的旧 release，
唯一出口是发布**格式迁移版**——内容不变、仅格式对齐、
delta 注明 format migration only，走正常 release 流程）。

自动修复按"多项确认交互协议"出示、经用户确认后执行，逐文件说明变更。
**迁移只改形式、永不改语义。**

Session Resume 时若读盘发现明显不合当前契约的内容，应建议执行 check，不自动执行。
本节检查清单同时是未来治理脚本（CI 化）的行为规范草案。
