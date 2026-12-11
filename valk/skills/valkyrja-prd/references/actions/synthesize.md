# synthesize（draft）

> **何时读本文件**：整理或更新 PRD 草稿（synthesize）时，动手前读。
> 本文件是 valkyrja-prd 的动作规程，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

**需求进入 PRD 的路由规则（核心）**：
```
RN（active）─┬─ 内容明确 且 与现有 DEC/REQ 无冲突 ──→ 直接生成 REQ（Sources 含该 RN）
             └─ 存在选择、歧义、或与任何 DEC/RN/REQ 冲突 ──→ 进 DISC，
                须由 DEC 收束后方可生成 REQ（Sources 含该 DEC）
```
一个 REQ 可有多个来源（多个 RN + DEC 共同收敛），Sources 全部列出，不丢链。
DEC 只覆盖其自身声明解决/supersede 的范围；范围外的 RN 与 DEC 矛盾
不得静默取舍，一律记为 blocking conflict（生成 Q），直到出现针对该冲突的 DEC。
TM 永远不直接产生 REQ（宪法 6）。

**REQ ID 稳定性规则**：REQ/BR/SEC/NFR 的 ID 一旦在 `prd/current.md` 中铸造，
后续所有 draft 必须沿用——修改内容 ID 不变，废弃标 deprecated，
**禁止重新组织后重新编号**。需求拆分或合并时，必须在 delta 提案中明确告知
原 ID 的处置（如"REQ-X-003 拆分为 003（收窄后）与 012（新增）"），由用户确认。

- **首轮（无任何 release）**：通读全部 DEC + RN + DISC，按上述路由生成完整
  v1.0-draft 写入 `prd/current.md`。争议点无决策的，降入 Open Questions（宪法 5、7）。
- **后续轮次**：以最新 release 为基线，仅消化本 round 新增材料，先输出 **delta 提案**：
  ```
  MODIFIED REQ-XXX-NNN   （before / after / sources）
  ADDED    REQ-XXX-NNN
  DEPRECATED REQ-XXX-NNN （原因 + 依据的 DEC）
  ```
  用户逐条审阅确认后，才写入 `prd/current.md`。不要每次输出全文让用户重读。
- tech-memos 内容不生成 REQ；技术约束只以行为后果形式进入（宪法 6）。
