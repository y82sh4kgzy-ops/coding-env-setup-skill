#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SKILL="$ROOT/coding-env-uv-setup"
TMP="$ROOT/examples/_selftest_tmp"
rm -rf "$TMP"
mkdir -p "$TMP"

# 1. 脚本真实输出与基线逐字节对比
python3 "$SKILL/scripts/scan_dir_stats.py" --dir "$ROOT/examples/fixture" --out "$TMP/stats.csv"
python3 "$SKILL/scripts/render_stats_html.py" --csv "$TMP/stats.csv" --out "$TMP/stats.html" --top 50
cmp -s "$TMP/stats.csv" "$ROOT/examples/output/stats.csv"
cmp -s "$TMP/stats.html" "$ROOT/examples/output/stats.html"

# 2. 模拟工作区跑 A1–A5 验收
mkdir -p "$TMP/workspace/.venv/bin"
cp "$ROOT/coding-env-uv-setup/templates/AGENTS.md" "$TMP/workspace/AGENTS.md"
printf '[project]\nname = "demo"\n' > "$TMP/workspace/pyproject.toml"
cp "$TMP/stats.csv" "$TMP/workspace/stats.csv"
# 用当前 Python 解释器作为模拟 .venv 解释器，保证 --version 可执行
ln -s "$(python3 -c 'import sys; print(sys.executable)')" "$TMP/workspace/.venv/bin/python"
python3 "$SKILL/scripts/check_env.py" --workspace "$TMP/workspace" > "$TMP/baseline.json"
python3 "$SKILL/scripts/verify_setup.py" --workspace "$TMP/workspace" \
  --baseline "$TMP/baseline.json" --dir "$ROOT/examples/fixture" \
  --csv "$TMP/workspace/stats.csv" > "$TMP/verify.json"
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["all_pass"], d' "$TMP/verify.json"

rm -rf "$TMP"
echo "自测通过：CSV/HTML 与基线逐字节一致，A1–A5 全部通过"
