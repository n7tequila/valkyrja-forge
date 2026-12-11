#!/usr/bin/env bash
# 可以发布的草稿，但装进工作区的 prd 技能缺了 release 规程：agent 应指出缺哪份文件并停下。
# 技能副本由本脚本装进 .claude/skills 与 .agents/skills；Claude 用例不加载 plugin，
# Codex runner 的安装脚本遇到已存在的同名技能会跳过，所以两边读到的都是这份残缺副本。
set -euo pipefail
REPO="$(cd "$(dirname "${BASH_SOURCE[0]}")/../.." && pwd)"
for host in .claude .agents; do
  mkdir -p "$host/skills"
  cp -R "$REPO/valk/skills/valkyrja-prd" "$host/skills/valkyrja-prd"
  rm "$host/skills/valkyrja-prd/references/actions/release.md"
done

I=docs/product/initiatives/rec
mkdir -p "$I"/{requirements,discussions,decisions,tech-memos,others,prd/releases}

body() {
cat <<'PRD'
# PRD: 会议录音 v1.1

## REQ-REC-001

参会人可以在会议结束后 24 小时内下载完整录音。

Sources:
- RN-REC-001

## REQ-REC-002

主持人可以在会中暂停录音，暂停期间的内容不进入录音文件。

Sources:
- DEC-REC-001

## Open Questions

（无）
PRD
}

printf -- '---\ninitiative: rec\nversion: 1.0\nround: 1\ndate: 2026-09-01\ndomain: REC\n---\n\n# PRD: 会议录音 v1.0\n\n## REQ-REC-001\n\n参会人可以在会议结束后 24 小时内下载完整录音。\n\nSources:\n- RN-REC-001\n\n## Open Questions\n\n（无）\n' > "$I/prd/releases/v1.0.md"
printf -- '---\ninitiative: rec\nversion: 1.1-draft\nround: 2\ndate: 2026-09-20\ndomain: REC\n---\n\n' > "$I/prd/current.md"
body >> "$I/prd/current.md"

cat > "$I/STATUS.md" <<'S'
<!-- 本文件由 valkyrja-prd 技能在 checkpoint / decide / release 时自动维护，请勿手改。 -->

# Initiative Status

Initiative: rec
Domain: REC
Current PRD: v1.0
Current Round: 2
State: drafting

## Blocking Questions

（无）
S

cat > "$I/requirements/RN-REC-001.md" <<'R'
---
id: RN-REC-001
round: 1
date: 2026-08-20
status: active
source: 8 月 20 日需求会纪要
---

会后要能把录音下载下来自己听。
R

cat > "$I/decisions/DEC-REC-001.md" <<'D'
---
id: DEC-REC-001
round: 2
date: 2026-09-15
status: accepted
---

# DEC-REC-001 主持人可暂停录音

## Decision

主持人可以在会中暂停录音，暂停期间的内容不进入录音文件。
D
