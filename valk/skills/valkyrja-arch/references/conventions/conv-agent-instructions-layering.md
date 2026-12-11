---
id: conv-agent-instructions-layering
concern: 横切
stack: common
version: 2026-12-11
source: 自撰
license: 自有
modified: 否
status: redistributable
---

# 智能体指令文件分层

一个仓库可能同时被多个 AI 编码宿主（Claude Code、Codex、Kilo Code 等）使用。各宿主读不同的指令文件，
同一条规则写两份必然漂移。本约定让共享规则只有一份、宿主专属规则各归其位。

## 规则

1. **共享层**：仓根 `AGENTS.md` 只写与宿主无关的指令——项目说明、命令、编码与提交约定、治理归属。
   不写某个宿主独有的工具名、调用语法、斜杠命令或沙箱说明。
2. **宿主专属层**：宿主独有的内容写在该宿主自己的文件或规则目录里，并由它**导入** `AGENTS.md`，
   方向是「专属引用共享」（宿主有原生导入机制，保证加载）。不要反过来在 `AGENTS.md` 里用文字指针
   引用专属文件——文字指针不会被自动加载。
   - Claude Code：`CLAUDE.md` 首行 `@AGENTS.md`，下面只写 Claude 专属内容；或放进 `.claude/rules/`。
   - 只读 `AGENTS.md` 的宿主（如 Codex）：专属内容在 `AGENTS.md` 里另起一节并写明适用宿主，
     或放宿主的用户级文件（如 `~/.codex/AGENTS.md`）。
3. **不用 `AGENTS.override.md` 放专属内容**：Codex 遇到同目录的它会完全忽略 `AGENTS.md`。
4. **发现重复或矛盾时合并**：两份文件说同一件事、或说法相反，合并到上面的分层形态；动的是块外内容，
   经确认才改，「是否矛盾」是判断，按建议出示。

## 采纳后的体检

`check` 提示 `AGENTS.md` 中疑似宿主专属的指令（工具名、调用语法、某宿主的沙箱或命令层说明），
标为建议、不自动改。valkyrja 治理块本身由 `tools/guard_check.py` 核对，不在此列。
