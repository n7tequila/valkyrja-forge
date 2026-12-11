# 宿主表（hosts）

> **生成副本，勿手改。** 唯一来源是 forge 仓的 `valk/shared/hosts.md`，由 `scripts/sync-shared.py`
> 原样复制到三个技能的 `references/hosts.md`；改源后重跑脚本，测试逐字比对。
>
> **何时读本文件**：要给用户写出某个宿主的具体调用形态、为另一个宿主写交接提示词，
> 或宿主没给出技能路径、需要自己定位技能文件时。技能正文只写裸技能名，宿主差异只登记在这里。
>
> 每行注明依据（实测 / 读文档 / 待实测）与宿主版本；宿主升级后关键行要复验。

## 一、调用形态

| 宿主 | 安装方式 | valk 技能 | OpenSpec 官方技能 | 依据 |
|---|---|---|---|---|
| Claude Code | plugin | 命令 `/valk:prd`、`/valk:arch`、`/valk:spec`；技能注册名 `valk:valkyrja-prd` 等 | `/openspec-<技能>`（OpenSpec 1.x 为 `/opsx:<命令>`） | 实测 |
| Claude Code | 复制安装、`npx skills` | `/valkyrja-prd`、`/valkyrja-arch`、`/valkyrja-spec` | 同上 | 实测 |
| Codex | plugin | `$valk:valkyrja-prd`、`$valk:valkyrja-arch`、`$valk:valkyrja-spec` | `$openspec-<技能>` | 实测（0.160） |
| Codex | 复制安装、`npx skills` | `$valkyrja-prd`、`$valkyrja-arch`、`$valkyrja-spec` | 同上 | 实测 |
| Kilo Code（兼容宿主试点） | `.agents/skills/` | `/` 菜单 Skills 组里的 `/valkyrja-prd` 等，或用话说「用 valkyrja-prd 技能」 | `/openspec-<技能>` | 技能发现实测（7.8.8）；调用形态读文档 |
| Antigravity（兼容宿主试点） | `.agents/skills/` | 用话说「用 valkyrja-prd 技能」 | 同左写法 | 技能发现读文档；调用形态待实测 |
| 未登记的宿主 | — | 用自然语言，例如「请使用 valkyrja-spec 技能处理 change X」 | 同左写法 | — |

- 宿主自己列出的技能清单优先于本表。不确定接手方怎么装的，请用户在接手方的技能列表里核对。
- 给未登记的宿主写交接词时，还要要求接手方重新定位技能、运行 trace、取得确认后再继续。

## 二、目录与宿主 ID

| 宿主 | 项目技能目录 | 用户级技能目录 | OpenSpec `--tools` | `npx skills --agent` |
|---|---|---|---|---|
| Claude Code | `.claude/skills/`（可以是指向 `.agents/skills/` 的软链） | `~/.claude/skills/` | `claude` | `claude-code` |
| Codex | `.agents/skills/` | `~/.agents/skills/` | `codex` | `codex` |
| Kilo Code | `.agents/skills/`，另读 `.kilo/skills/` | `~/.agents/skills/` | `kilocode` | `kilo` |
| Antigravity | `.agents/skills/` | 待实测 | `antigravity` | `antigravity` |

OpenSpec 与 `npx skills` 给同一个宿主起的 ID 不一致，按用途取对应的列。

## 三、宿主没给出技能路径时定位本技能

正常情况下宿主会给出已加载技能的路径（Claude 给技能基目录，Codex 的技能清单带文件路径），
直接按它定位技能内的文件。只有宿主没给出时，才按当前宿主查安装位置并核对版本：

- Claude Code：`.claude/skills/<技能>/`、`~/.claude/skills/<技能>/`，或 plugin 目录；
  命令或 hook 上下文提供了 `${CLAUDE_PLUGIN_ROOT}` 时可据此定位。
- Codex：`.agents/skills/<技能>/`、`~/.agents/skills/<技能>/`，或 plugin 缓存
  `~/.codex/plugins/cache/valkyrja-forge/valk/<版本>/`。
- 其他宿主：第二节列出的项目级与用户级技能目录。

找到多份且无法确认哪份与当前加载的技能同版时报告歧义，不挑一份用；一份都没有时报工具故障。
