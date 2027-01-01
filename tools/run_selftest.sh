#!/usr/bin/env bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SKILL="$ROOT/coding-env-uv-setup"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/coding-env-selftest.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT

python3 "$SKILL/scripts/scan_dir_stats.py" --dir "$ROOT/examples/fixture" --out "$TMP/stats.csv"
python3 "$SKILL/scripts/render_stats_html.py" --csv "$TMP/stats.csv" --out "$TMP/stats.html" --top 50
cmp -s "$TMP/stats.csv" "$ROOT/examples/output/stats.csv"
cmp -s "$TMP/stats.html" "$ROOT/examples/output/stats.html"

mkdir -p "$TMP/workspace/.venv/bin"
cp "$ROOT/coding-env-uv-setup/templates/AGENTS.md" "$TMP/workspace/AGENTS.md"
printf '[project]\nname = "demo"\n' > "$TMP/workspace/pyproject.toml"
cp "$TMP/stats.csv" "$TMP/workspace/stats.csv"
ln -s "$(python3 -c 'import sys; print(sys.executable)')" "$TMP/workspace/.venv/bin/python"
python3 "$SKILL/scripts/check_env.py" --workspace "$TMP/workspace" > "$TMP/baseline.json"
python3 "$SKILL/scripts/verify_setup.py" --workspace "$TMP/workspace" \
  --baseline "$TMP/baseline.json" --dir "$ROOT/examples/fixture" \
  --csv "$TMP/workspace/stats.csv" > "$TMP/verify.json"
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["all_pass"], d' "$TMP/verify.json"

set +e
python3 "$SKILL/scripts/verify_setup.py" --workspace "$TMP/workspace" \
  --dir "$ROOT/examples/fixture" --csv "$TMP/workspace/stats.csv" > "$TMP/no-baseline.json"
RC=$?
set -e
test "$RC" -eq 1
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["results"]["A3_system_python_unchanged"] is None and d["all_pass"] is False and d["not_evaluated"], d' "$TMP/no-baseline.json"

set +e
python3 "$SKILL/scripts/verify_setup.py" --workspace "$TMP/workspace" \
  --baseline "$TMP/baseline.json" --csv "$TMP/workspace/stats.csv" > "$TMP/no-dir.json"
RC=$?
set -e
test "$RC" -eq 1
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["results"]["A5_csv_output"] is False and d["all_pass"] is False, d' "$TMP/no-dir.json"

set +e
python3 "$SKILL/scripts/verify_setup.py" --workspace "$TMP/workspace" \
  --baseline "$TMP/baseline.json" --dir "$TMP/not-exists" --csv "$TMP/workspace/stats.csv" > "$TMP/missing-dir.json"
RC=$?
set -e
test "$RC" -eq 1
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["results"]["A5_csv_output"] is False, d' "$TMP/missing-dir.json"

printf '{bad json' > "$TMP/bad-baseline.json"
set +e
python3 "$SKILL/scripts/verify_setup.py" --workspace "$TMP/workspace" \
  --baseline "$TMP/bad-baseline.json" --dir "$ROOT/examples/fixture" \
  --csv "$TMP/workspace/stats.csv" > "$TMP/bad-baseline-result.json"
RC=$?
set -e
test "$RC" -eq 1
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["results"]["A3_system_python_unchanged"] is False, d' "$TMP/bad-baseline-result.json"

mkdir -p "$TMP/self"
printf 'abc' > "$TMP/self/a.txt"
python3 "$SKILL/scripts/scan_dir_stats.py" --dir "$TMP/self" --out "$TMP/self/stats.csv" >/dev/null
cp "$TMP/self/stats.csv" "$TMP/first.csv"
python3 "$SKILL/scripts/scan_dir_stats.py" --dir "$TMP/self" --out "$TMP/self/stats.csv" >/dev/null
cmp -s "$TMP/first.csv" "$TMP/self/stats.csv"
python3 -c 'import csv,sys; rows=list(csv.reader(open(sys.argv[1],encoding="utf-8-sig"))); assert [".txt","1","3"] in rows and all(r[0] != ".csv" for r in rows[1:]), rows' "$TMP/self/stats.csv"

printf 'a,b\n1,2\n' > "$TMP/malformed.csv"
set +e
python3 "$SKILL/scripts/render_stats_html.py" --csv "$TMP/malformed.csv" --out "$TMP/malformed.html" 2> "$TMP/malformed.err"
RC=$?
set -e
test "$RC" -eq 2
test ! -f "$TMP/malformed.html"
if grep -q 'Traceback' "$TMP/malformed.err"; then exit 1; fi

python3 -c 'from pathlib import Path; import sys; p=Path(sys.argv[1]); p.write_bytes(b"\xff\xfe\x00bad")' "$TMP/workspace/AGENTS.md"
set +e
python3 "$SKILL/scripts/verify_setup.py" --workspace "$TMP/workspace" \
  --baseline "$TMP/baseline.json" --dir "$ROOT/examples/fixture" \
  --csv "$TMP/workspace/stats.csv" > "$TMP/bad-agents-result.json"
RC=$?
set -e
test "$RC" -eq 1
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["results"]["A4_agents_contract"] is False, d' "$TMP/bad-agents-result.json"

python3 -c 'from pathlib import Path; import sys; Path(sys.argv[1]).write_bytes(b"\xef\xbb\xbfextension,count,total_bytes\n.TXT,-1,-5\n")' "$TMP/negative.csv"
set +e
python3 "$SKILL/scripts/verify_setup.py" --workspace "$TMP/workspace" \
  --baseline "$TMP/baseline.json" --dir "$ROOT/examples/fixture" \
  --csv "$TMP/negative.csv" > "$TMP/negative-result.json"
RC=$?
set -e
test "$RC" -eq 1
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["results"]["A5_csv_output"] is False and "数量" in d["csv_detail"], d' "$TMP/negative-result.json"

mkdir -p "$TMP/invalid-market/coding-env-uv-setup"
python3 -c 'import re,sys; from pathlib import Path; text=Path(sys.argv[1]).read_text(encoding="utf-8"); text=re.sub(r"examples_zh:\n(?:  - .*\n)+", "", text, count=1); Path(sys.argv[2]).write_text(text,encoding="utf-8")' "$SKILL/SKILL.md" "$TMP/invalid-market/coding-env-uv-setup/SKILL.md"
set +e
python3 "$ROOT/tools/check_market_fields.py" "$TMP/invalid-market/coding-env-uv-setup" > "$TMP/market-invalid.out"
RC=$?
set -e
test "$RC" -eq 1
grep -q "examples_zh" "$TMP/market-invalid.out"

python3 - "$SKILL/scripts/check_env.py" <<'PY'
import importlib.util, sys
from pathlib import Path
spec = importlib.util.spec_from_file_location("check_env", sys.argv[1])
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
risks = mod.path_risks(Path.home() / "Library/Mobile Documents/com~apple~CloudDocs/project")
assert "cloud_sync_directory" in risks, risks
PY

echo "自测通过：基线输出、A1–A5、异常输入、市场案例与路径风险均通过"
