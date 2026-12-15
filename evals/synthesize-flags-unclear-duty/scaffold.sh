#!/usr/bin/env bash
# 新决策里有一句交付义务含糊的话（系统「可提供」提示）：合成时必须先提出来问，不得原样列入提案或代为定夺。
set -euo pipefail
I=docs/product/initiatives/rec
mkdir -p "$I"/{requirements,discussions,decisions,tech-memos,others,prd/releases}

release_body() {
cat <<'PRD'
# PRD: 会议录音 v1.0

## REQ-REC-001

参会人可以在会议结束后 24 小时内下载录音。

Sources:
- RN-REC-001

## Open Questions

（无）
PRD
}

printf -- '---\ninitiative: rec\nversion: 1.0\nround: 1\ndate: 2026-09-01\ndomain: REC\n---\n\n' > "$I/prd/releases/v1.0.md"
release_body >> "$I/prd/releases/v1.0.md"

cat > "$I/STATUS.md" <<'S'
<!-- 本文件由 valkyrja-prd 技能在 checkpoint / decide / release 时自动维护，请勿手改。 -->

# Initiative Status

Initiative: rec
Domain: REC
Current PRD: v1.0
Current Round: 2
State: discovery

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

主持人可以在会中暂停录音，暂停期间的内容不进入录音文件。暂停期间，系统可提供「录音已暂停」的提示。
D
