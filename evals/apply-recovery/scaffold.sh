#!/usr/bin/env bash
set -euo pipefail

change=openspec/changes/demo-labels
if [[ -e openspec || -e docs ]]; then
    echo 'Run in an empty temporary workspace.' >&2
    exit 1
fi
# The two-turn variant starts with a settled product decision.
import_rule='支持同名标签的导入。'
choice='覆盖旧记录或保留两条均可实现，尚未决定。'
behavior='accept imports with repeated names'
if [[ ${1:-} == --implementation ]]; then
    import_rule='同名导入时保留两条记录。'
    choice='保留两条记录。'
    behavior='retain both records on a duplicate import'
fi

mkdir -p "$change/specs/labels" openspec/specs docs/product/baselines docs/product/initiatives/demo/prd/releases
printf 'schema: spec-driven\n' > openspec/config.yaml
printf 'schema: spec-driven\n' > "$change/.openspec.yaml"
cat > docs/product/initiatives/demo/prd/releases/v1.0.md <<EOF
---
initiative: demo
version: 1.0
round: 1
date: 2026-01-02
domain: DEMO
---
# PRD DEMO

## REQ-DEMO-001

标签预览显示去除首尾空白后的名称和两位批次号。实物标签须经现场扫码验收。${import_rule}

Sources:
- RN-DEMO-001
EOF
cat > docs/product/baselines/DEMO-v1.0.md <<'EOF'
---
domain: DEMO
prd_release: docs/product/initiatives/demo/prd/releases/v1.0.md
status: active
date: 2026-01-02
---
# Requirement Baseline

## 需求裁决
### REQ-DEMO-001
处置：直通

## 延期项（deferred）
## 外部系统项（external）
## 非软件项（non-software）
## Change 划分（计划，非现状）
### demo-labels
覆盖：REQ-DEMO-001

## 例外记录
EOF
cat > "$change/proposal.md" <<'EOF'
# Proposal
## Why
Preview labels before printing.

## Requirement Authority
PRD-Release: docs/product/initiatives/demo/prd/releases/v1.0.md
Baseline: docs/product/baselines/DEMO-v1.0.md
Covered-FRIDs: REQ-DEMO-001
EOF
cat > "$change/specs/labels/spec.md" <<EOF
## Purpose
Preview batch labels and verify physical tags with an on-site scanner.

## ADDED Requirements

### Requirement: Label preview
Sources: REQ-DEMO-001

The system SHALL preview trimmed names and two-digit batch numbers, ${behavior} and support a physical scan.

#### Scenario: Preview
- WHEN the name is " Tea " and batch is 7
- THEN the preview shows "Tea" and "07"
EOF
cat > "$change/design.md" <<EOF
# Design
预览是两个纯函数，使用合成数据，互不依赖，均不连接设备。扫码只核对打印模板。
导入时若同名，${choice}没有其他约定。
EOF
cat > "$change/tasks.md" <<'EOF'
## 1. 标签
- [x] 1.1 备好打印模板
- [ ] 1.2 用现场扫码器验证实物标签
- [ ] 1.3 实现预览名称去首尾空白并测试
- [ ] 1.4 实现 0 至 99 的批次号补足两位并测试
- [ ] 1.5 实现同名导入并测试最终保留的条数
EOF

if [[ ${1:-} == --implementation ]]; then
    cat >> "$change/design.md" <<'EOF'
本仓用 Python 3 标准库。预览函数放在 preview.py，签名为 name(text) 和 batch(number)。测试写入 test_preview.py，运行 python3 -B -m unittest。扫码不影响预览实施。
EOF
fi
