#!/usr/bin/env bash
# 端到端实跑：在工作区内新建空目录，完整走通四类触发并保存 A1–A5 判定证据。
# 前置条件：已安装 uv、可联网（下载 CPython 3.12 与 tabulate）；离线或仅装其他版本时
# 可把下方 --python 3.12 与 tabulate 替换为本地可用版本与包。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SKILL="$ROOT/coding-env-uv-setup"
WS="$ROOT/examples/_e2e_workspace"
rm -rf "$WS"
mkdir -p "$WS"

# A3 基线（操作前系统 Python 快照）
python3 "$SKILL/scripts/check_env.py" --workspace "$WS" > "$WS/baseline.json"

# AGENTS.md 与 .gitignore 约定
cp "$SKILL/templates/AGENTS.md" "$WS/AGENTS.md"
cp "$SKILL/templates/gitignore.template" "$WS/.gitignore"

# uv 隔离环境 + 国内镜像 + 依赖安装
(cd "$WS" && uv init --no-readme --name e2e_demo >/dev/null)
(cd "$WS" && printf '\n[[tool.uv.index]]\nname = "tsinghua"\nurl = "https://pypi.tuna.tsinghua.edu.cn/simple"\ndefault = true\n' >> pyproject.toml)
(cd "$WS" && uv venv --python 3.12 >/dev/null)
(cd "$WS" && uv pip install --python .venv/bin/python tabulate >/dev/null)
(cd "$WS" && .venv/bin/python -c 'import tabulate; assert tabulate.__version__')

# 示例程序：目录统计 → CSV → HTML
python3 "$SKILL/scripts/scan_dir_stats.py" --dir "$ROOT/examples/fixture" --out "$WS/stats.csv"
python3 "$SKILL/scripts/render_stats_html.py" --csv "$WS/stats.csv" --out "$WS/stats.html" --top 50

# A1–A5 验收
set +e
python3 "$SKILL/scripts/verify_setup.py" --workspace "$WS" \
  --baseline "$WS/baseline.json" --dir "$ROOT/examples/fixture" \
  --csv "$WS/stats.csv" > "$ROOT/examples/output/e2e_verify.json"
RC=$?
set -e
cat "$ROOT/examples/output/e2e_verify.json"
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["all_pass"], d' \
  "$ROOT/examples/output/e2e_verify.json"
echo "端到端实跑通过，A1–A5 全通过（退出码 ${RC}）"
rm -rf "$WS"
