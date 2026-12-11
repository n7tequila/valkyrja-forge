<!-- 写入产品仓库的 valkyrja 治理块。
     生成副本，勿手改：唯一来源是 forge 仓的 `valk/shared/guard-block.md`，由 `scripts/sync-shared.py`
     复制到三个技能的 templates/（技能可独立安装，必须各自自带），测试逐字比对。

     **正文只有一份，写在仓根 `AGENTS.md`**（没有就新建，只含本块）。读 AGENTS.md 的宿主
     （Codex、Kilo Code 等）由此读到。

     **Claude Code 另需一个载体**：有 `CLAUDE.md` 时它不读 `AGENTS.md`。载体是 valk 独占的
     `.claude/rules/valkyrja.md`，**用户的 `CLAUDE.md` 一个字都不改**：
       · 方案 A（默认）：文件只含两行——`<!-- valkyrja:rules —— 由 valkyrja 技能维护；勿手改本文件 -->`
         与 `@../../AGENTS.md`。Claude 会因此读到 AGENTS.md 全部内容：回显前先概括 AGENTS.md 块外的内容给用户看
       · 方案 B（用户不想让 Claude 读到 AGENTS.md 其余内容）：文件写下面的块全文，与 AGENTS.md 里的块逐字一致
     以下情形 Claude 已能读到块，不写载体：仓库既无 `CLAUDE.md` 也无 `.claude/CLAUDE.md`（Claude 直接读 AGENTS.md）；
     `CLAUDE.md` 是指向 `AGENTS.md` 的软链；`CLAUDE.md` 有独立一行 `@AGENTS.md`，或 `.claude/CLAUDE.md` 有独立一行
     `@../AGENTS.md`（用户自己写的导入属于用户，永不改动）；载体文件已在。
     导入只认独立成行的写法：写进 `<!-- -->` 注释里的导入不生效。
     Claude Code 把 `.claude/` 下的写入当作敏感操作，会单独弹权限确认（非交互运行时可能无法放行）。
     被拦时如实报告完成到哪一步，给出用户可在终端自行执行的建文件命令；不用命令工具绕过，
     不改道写进 `CLAUDE.md`。

     **不得建议把宿主专属内容写进 `AGENTS.override.md`**：Codex 遇到同目录的它会完全忽略 AGENTS.md，
     连同本块；发现该文件存在时报告。宿主专属内容放宿主自己的文件，或在 AGENTS.md 里另起一节。

     **判据是当前宿主能不能读到本块**，现状用技能目录下的 `tools/guard_check.py` 只读核对（它会写明
     验证到哪一层：内容一致 / 按已知规则会被加载；本次会话是否真加载，脚本证明不了）。

     **老项目迁移**（块写在 `CLAUDE.md` 里的旧做法）：先写 AGENTS.md 正文与 Claude 载体、用检查器确认
     能读到，再单独回显、单独确认清理 `CLAUDE.md` 里的旧块。顺序不能反。

     写入纪律（协议见各 SKILL.md 的「消费仓宿主治理块」）：
     - 先解析真实目标：目标是软链时解析到它指向的文件。确认回显必须出示
       **解析后的真实路径**与拟写的内容全文，经用户确认才写（特权动作）。
       真实路径在消费仓之外、或写入权限不明确时，停下报告，不按逻辑文件名继续写
     - 只编辑真实文件；不替换、不删除软链本身
     - 目标文件已存在 → 只插入下面的界定块，块外内容一个字不动
     - 目标文件不存在（按上面的规则确实该新建时）→ 只创建含本块的文件；**不要顺手写项目概述**
       （项目总体说明归宿主自己的初始化流程，两边各写一份必然打架）
     - 块已存在且与本模板一致 → 什么都不做（幂等）
     - 块已存在但与本模板不一致（旧版）→ 不自动改，报告「旧版护栏块」；
       要修须单独回显、单独确认，且只替换两个标记之间的内容
     - 标记异常（重复的块、缺结束标记、标记嵌套）→ 只报告，不自行挑一段替换或合并

     内容纪律：块内只写**归属与禁令**，不复述任何协议规则，
     不写任何派生值（当前基线版本、change 清单、覆盖数——写了必然过期）。
     入口只写稳定的技能名，不写某个宿主的调用写法（各宿主的精确调用名见 references/hosts.md）。
     下列路径是本协议固定的工作区约定，与具体项目无关，可原样写入；
     即使某棵树尚未建立也照写——它是归属声明，不是现状清单。 -->

<!-- valkyrja:begin —— 由 valkyrja 技能维护；勿手改本块 -->
本仓的需求与技术治理由 valkyrja 技能承担。以下路径的写入**一律经技能或 OpenSpec CLI**，
不要直接手改：

- `docs/product/initiatives/**` —— 需求讨论、决策与 PRD，入口为 `valkyrja-prd` 技能。
  其中 `prd/releases/**` 是**已发布 PRD，不可变**：要改一律发新版本，绝不编辑既有版本。
- `docs/architecture/**` —— 技术选型（ADEC）、编码约定副本、共享接口契约，入口为 `valkyrja-arch` 技能。
- `docs/product/baselines/**` 与 `openspec/**` —— 需求基线、change 与主 spec，
  入口为 `valkyrja-spec` 技能；主 spec 只经 `openspec archive` 合并。

需求以**已发布 PRD 为唯一权威**：不要凭记忆复述需求，也不要在下游就地改写或收窄它；
发现缺口或矛盾时停下来问人。

本块是 prompt 级提示、**不是强制**——真正的门禁是 valkyrja-spec 的 trace 机检
（退出码 0/1 可作 CI 门禁）。
<!-- valkyrja:end -->
