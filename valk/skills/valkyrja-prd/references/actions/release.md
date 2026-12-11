# release（特权）

> **何时读本文件**：用户要发布 PRD 时，出示确认回显之前读。
> 本文件是 valkyrja-prd 的动作规程，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

确认回显前先执行 **Pre-Release Lint**，结果纳入回显：

- 硬门禁（任一不过则不得发布）：
  1. **ID 完整性**——无重复、无重编号（对照 current 历史与上一 release）；
  2. **Sources 完整性**——每个 REQ/BR/SEC/NFR 至少一个合法 RN/DEC 来源；
  3. **blocking questions = 0**（既有规则）。
- 警告项（列出供人裁决，可带警告发布，裁决记入回显）：
  4. **跨条目一致性**——扫描互相矛盾的条目对，特别注意含"任何/所有/唯一/不得"
     等全称量词的条目与其他条目的对撞，列为 potential semantic conflict；
  5. **实现泄漏**——识别规定具体实现技术的条目，核对其 Sources：
     含 DEC 背书视为经决策的强制实现约束、放行；仅溯至 TM 建议的标警。
     只提示、不自动删改。

Lint 通过或裁决后，经确认：将 `prd/current.md` 复制为 `prd/releases/vX.Y.md`（版本号由用户定，
不与 round 绑定）；release 文件头部写入版本、日期、round；round 计数 +1；
更新 STATUS.md；最后提醒用户：**下游 valkyrja-spec 现在可以基于
`prd/releases/vX.Y.md` 做 baseline / rebaseline**。
