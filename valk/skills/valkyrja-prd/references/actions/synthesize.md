# synthesize（draft）

> **何时读本文件**：整理或更新 PRD 草稿（synthesize）时，动手前读。
> 本文件是 valkyrja-prd 的动作规程，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

合成和预演都按 [PRD 模板](../../templates/prd.md) 填写文件头与一级标题。
沿用旧稿时若需调整标题，将标题的 before / after 单列进 delta，经确认后才改草稿。

**合成读写**（含首稿、旧标题修订和分步发布的第一步）。在消费仓根目录执行以下命令。
`工具` 指本技能的 `tools/prd_release.py`，草稿和 STATUS路径分别填同一主题的 `prd/current.md`
和 `STATUS.md` 的仓内相对路径。合并发布的预演和写入按 release 规程执行。

1. **提案前**执行 `python3 工具 base "草稿" --show`，以完整输出的原稿为底稿，
   保留末行原稿指纹。只有 `absent` 表示首稿。输出截断时取回全文再提案。
2. **确认后、创建目录或写任一文件前**执行 `python3 工具 check-stage --before-write "草稿" "STATUS路径"`。
   Git 和非 Git 仓都执行。路径不安全、已有暂存改动（含完整暂存）或检查失败时，两份文件都不写。
3. 通过后只用 `write-draft` 写入确认稿。沿用提案前的指纹，标准输入直接传已确认的局部修改。
   每个 before 须在原稿中唯一且互不重叠。新增段落可在 after 中保留定位原文再追加内容。

   ```bash
   python3 工具 write-draft "草稿" --base 原稿指纹 <<'JSON'
   [{"before":"原句。","after":"修订句。"}]
   JSON
   ```

   首稿用 `--base absent`，标准输入传完整首稿（含文件头）。工具在落盘时复查原稿、路径和暂存状态，
   写后再从原路径核对目录身份和草稿内容。若写后复核失败，报告草稿已写入原先打开的目录、
   原路径未能确认，停止更新 STATUS.md，不自动重写或回滚草稿。
4. 草稿写入成功后，把按模板重算的完整状态从标准输入传给 `python3 工具 write-status "STATUS路径"`。

任何一步失败都立即停止，报告已写和未写的文件，保留现场。不重取指纹绕过差异，不代为清理暂存区，
不得用编辑器、重定向或其他命令直接写草稿或状态。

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
  v1.0-draft，先做下述可判定性检查，再将可写入的条目写入 `prd/current.md`。争议点无决策的，降入 Open Questions（宪法 5、7）。
- **后续轮次**：以最新 release 为基线，仅消化本 round 新增材料，先输出 **delta 提案**：
  ```
  MODIFIED REQ-XXX-NNN   （before / after / sources）
  ADDED    REQ-XXX-NNN
  DEPRECATED REQ-XXX-NNN （原因 + 依据的 DEC）
  ```
  before / after 逐字引用被改动的句子，未改动的部分可用「…」截断，改动的字词必须完整；
  不得用转述代替原文。
  用户逐条审阅确认后，才写入 `prd/current.md`。不要每次输出全文让用户重读。
- **可判定性**：首轮的全部条目、后续轮次 delta 提案里 ADDED 与 MODIFIED 条目的 after 文本，
  逐条按 SKILL.md「特权动作确认」第 2 步的可判定性判据过一遍（判据只写在那里，此处不复述）。
  命中的条目在提案里单列为「待澄清」：引用原句、说明下游会卡在哪；可附推荐方案，
  但须标明「建议，尚未写入」。出口由用户选，未选之前该条不写入 `prd/current.md`：
  1. 铸一条 DEC 收束（走 decide），再合成；
  2. 登记为 Q（blocking 与否由用户定），该条按原文写入并在 Open Questions 列出这个 Q；
  3. 明确放行，按原文写入。
  未命中的条目照常确认、写入，不被命中的条目拖住。
- tech-memos 内容不生成 REQ；技术约束只以行为后果形式进入（宪法 6）。

出示 delta 提案的呈现方式见 `references/echo.md`；与发布合并成一次确认的条件见 `references/actions/release.md`。
