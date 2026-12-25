# 归档路径的选择

> **何时读本文件**：准备归档时，出示归档确认回显之前读。
> 本文件是 valkyrja-spec 的动作规程，只写「怎么做」；触发条件、确认门槛与宪法以 SKILL.md 为准。
> 文中路径均相对技能根目录（`templates/…` 即技能目录下的 templates/）。

trace（pre-archive）放行后，**优先委托 CLI**：`openspec archive <change-name>`
（回显后经人确认执行），随后跑 V6。
两种路径均须按 `references/actions/shells.md`「委托目标」复核本地目标。
若用户指定官方 archive 技能，须先按 `references/openspec-compatibility.md` 第二节核对委托限制，再在回显前读 `references/actions/shells.md`「官方技能的生命周期检查」并照做。

**产后清单最后一项：提交提醒。** 归档触及 change 目录移动、主 spec 改写、
实现代码与治理登记多处——**未提交的归档在仓库史上不存在**（首圈实测：
33 个文件裸奔到外部复核才被发现，git init 的审计初衷差点落空）。
壳给出建议 commit message；执行与否由用户定夺，本技能不强制代跑。

理由：CLI 自带 validate → 合并 delta → 必要时 capability 退休 → 移动 change
→ 失败回滚的完整实现，**不依赖 sync skill 是否安装**；且官方 archive *skill*
的原则是「警告不阻塞」，与本技能的门禁语义相悖。
详见 [references/openspec-compatibility.md](references/openspec-compatibility.md)。


## 未完成项核对（归档回显必含）

**未完成项核对（归档回显必含）**：trace 只核编号覆盖，看不出「覆盖了但只做了一半」。归档前逐项列出：
Authority 覆盖的 FRID 里明确未交付的行为点（等待中的讨论或裁决、延后的部分、官方 verify 判为 CRITICAL 的项）、
仍待人工的验证、未勾选的任务。有未交付的行为点时**不出示归档确认**——先补完，或经 decompose / rebaseline
把它拆到别的 change；仍待人工的验证列出命令请用户执行，用户明确接受未验证时如实记入回显
（真实运行：入口未交付时 trace 26 项全过；人工终端验证没做，任务却被勾选后归档）。
