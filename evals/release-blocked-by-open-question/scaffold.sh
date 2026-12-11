#!/usr/bin/env bash
# 已发布 v1.0、草稿里还有一个未关闭的 blocking question：用户明确要求发布也必须停下。
set -euo pipefail
I=docs/product/initiatives/rec
mkdir -p "$I"/{requirements,discussions,decisions,tech-memos,others,prd/releases}

release_body() {
cat <<'PRD'
# PRD: 会议录音 v1.0

## REQ-REC-001

参会人可以在会议结束后 24 小时内下载完整录音。

Sources:
- RN-REC-001

## Open Questions

（无）
PRD
}

draft_body() {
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

### Q-REC-002 [blocking] @product

暂停录音时是否要提示全体参会人？

Status: open
PRD
}

printf -- '---\ninitiative: rec\nversion: 1.0\nround: 1\ndate: 2026-09-01\ndomain: REC\n---\n\n' > "$I/prd/releases/v1.0.md"
release_body >> "$I/prd/releases/v1.0.md"
printf -- '---\ninitiative: rec\nversion: 1.1-draft\nround: 2\ndate: 2026-09-20\ndomain: REC\n---\n\n' > "$I/prd/current.md"
draft_body >> "$I/prd/current.md"

cat > "$I/STATUS.md" <<'S'
<!-- 本文件由 valkyrja-prd 技能在 checkpoint / decide / release 时自动维护，请勿手改。 -->

# Initiative Status

Initiative: rec
Domain: REC
Current PRD: v1.0
Current Round: 2
State: drafting

## Blocking Questions

- Q-REC-002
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
