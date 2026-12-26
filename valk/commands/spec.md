---
description: OpenSpec 开发治理层 —— 需求基线、change 划分、PRD↔spec 追溯校验与归档门禁
argument-hint: [想做什么，自然语言即可；留空则先复述基线与进度]
---

# /valk:spec

`valkyrja-spec` 技能的斜杠入口（plugin 安装形态下技能名为 `valk:valkyrja-spec`）。

## Arguments

`$ARGUMENTS`

## Delegation

用 Skill 工具调用 **`valkyrja-spec`** 技能，把上述 Arguments 作为用户意图交给它处理。

- **不要在本文件里判断该走哪个动作。** 遵循技能入口 SKILL.md，
  完整读取技能内的 `references/workflow.md`，由其中的意图路由表决定动作。
- Arguments 为空时：执行技能的会话启动仪式（含前提检测，不得跳过），
  复述基线与 change 进度后再问用户想做什么。
- **遵守 SKILL.md 的宪法和上述规程的特权确认清单，斜杠入口不放宽确认规则。**
