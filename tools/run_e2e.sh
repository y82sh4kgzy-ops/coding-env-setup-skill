#!/usr/bin/env bash
# 端到端实跑 A1–A5：使用 uv 隔离环境生成示例，成功后保存判定证据。
# 前置条件：已安装 uv、可联网（下载 CPython 3.12 与 tabulate）；离线或仅装其他版本时
# 可把下方 --python 3.12 与 tabulate 替换为本地可用版本与包。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SKILL="$ROOT/coding-env-uv-setup"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/coding-env-e2e.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
WS="$TMP/workspace"
mkdir -p "$WS"

python3 "$SKILL/scripts/check_env.py" --workspace "$WS" > "$WS/baseline.json"
cp "$SKILL/templates/AGENTS.md" "$WS/AGENTS.md"

(cd "$WS" && uv init --no-readme --bare --vcs none --name e2e_demo >/dev/null)
test -f "$WS/pyproject.toml"
test ! -e "$WS/.git"
test ! -e "$WS/.gitignore"
test ! -e "$WS/src"
(cd "$WS" && printf '\n[[tool.uv.index]]\nname = "tsinghua"\nurl = "https://pypi.tuna.tsinghua.edu.cn/simple"\ndefault = true\n' >> pyproject.toml)
(cd "$WS" && uv venv --python 3.12 >/dev/null)
(cd "$WS" && uv pip install --python .venv/bin/python tabulate >/dev/null)
(cd "$WS" && .venv/bin/python -c 'import tabulate; assert tabulate.__version__')

"$WS/.venv/bin/python" "$SKILL/scripts/scan_dir_stats.py" --dir "$ROOT/examples/fixture" --out "$WS/stats.csv"
"$WS/.venv/bin/python" "$SKILL/scripts/render_stats_html.py" --csv "$WS/stats.csv" --out "$WS/stats.html" --top 50

set +e
python3 "$SKILL/scripts/verify_setup.py" --workspace "$WS" \
  --baseline "$WS/baseline.json" --dir "$ROOT/examples/fixture" \
  --csv "$WS/stats.csv" > "$TMP/e2e_verify.json"
RC=$?
set -e
cat "$TMP/e2e_verify.json"
test "$RC" -eq 0
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["all_pass"], d' "$TMP/e2e_verify.json"
cp "$TMP/e2e_verify.json" "$ROOT/examples/output/e2e_verify.json"
echo "端到端实跑通过，A1–A5 全通过（退出码 ${RC}）"
