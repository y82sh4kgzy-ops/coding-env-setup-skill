#!/usr/bin/env bash
# 退化场景实测：空目录、目录不存在、无读取权限、uv 不可用。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SKILL="$ROOT/coding-env-uv-setup"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/coding-env-degradation.XXXXXX")"
cleanup() {
  chmod -R u+rwX "$TMP" 2>/dev/null || true
  rm -rf "$TMP"
}
trap cleanup EXIT
mkdir -p "$TMP/empty" "$TMP/blocked"

python3 "$SKILL/scripts/scan_dir_stats.py" --dir "$TMP/empty" --out "$TMP/empty.csv" >/dev/null
python3 -c '
import csv,sys
rows=list(csv.reader(open(sys.argv[1],encoding="utf-8-sig",newline="")))
assert rows==[["extension","count","total_bytes"]], rows
' "$TMP/empty.csv"
echo "PASS 空目录：CSV 仅表头"

set +e
python3 "$SKILL/scripts/scan_dir_stats.py" --dir "$TMP/missing" --out "$TMP/missing.csv" 2>"$TMP/missing.err"
RC=$?
set -e
test "$RC" -eq 2
test ! -f "$TMP/missing.csv"
echo "PASS 目录不存在：退出码 2，未生成 CSV"

printf 'secret' > "$TMP/blocked/locked.bin"
set +e
python3 - "$SKILL/scripts" "$TMP/blocked" "$TMP/blocked.csv" 2>"$TMP/blocked.err" <<'PY'
import importlib.util, sys
from pathlib import Path
scripts = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("scan_dir_stats", scripts / "scan_dir_stats.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
orig_stat = Path.stat
def flaky_stat(self, *args, **kwargs):
    if self.name == "locked.bin":
        raise OSError("permission denied (simulated)")
    return orig_stat(self, *args, **kwargs)
Path.stat = flaky_stat
sys.argv = ["scan_dir_stats.py", "--dir", sys.argv[2], "--out", sys.argv[3]]
sys.exit(mod.main())
PY
RC=$?
set -e
test "$RC" -eq 0
grep -q "无法读取的条目数: 1" "$TMP/blocked.err"
echo "PASS 无读取权限条目：计入 stderr，脚本未中断"

PATH=/usr/bin:/bin python3 "$SKILL/scripts/check_env.py" --workspace "$TMP" > "$TMP/no_uv.json"
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["uv_found"] is False, d' "$TMP/no_uv.json"
set +e
PATH=/usr/bin:/bin python3 "$SKILL/scripts/verify_setup.py" --workspace "$TMP" > "$TMP/no_uv_verify.json"
RC=$?
set -e
test "$RC" -eq 1
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["results"]["A1_uv"] is False, d' "$TMP/no_uv_verify.json"
echo "PASS uv 不可用：如实报告，不伪造成功"

set +e
python3 - "$SKILL/scripts" "$TMP/empty" "$TMP/unreadable.csv" <<'PY'
import importlib.util, os, sys
from pathlib import Path
scripts = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("scan_dir_stats", scripts / "scan_dir_stats.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
orig = os.scandir
expected = Path(sys.argv[2]).resolve()
def blocked(path):
    if Path(path).resolve() == expected:
        raise PermissionError("permission denied (simulated)")
    return orig(path)
os.scandir = blocked
sys.argv = ["scan_dir_stats.py", "--dir", sys.argv[2], "--out", sys.argv[3]]
sys.exit(mod.main())
PY
RC=$?
set -e
test "$RC" -eq 2
test ! -f "$TMP/unreadable.csv"
echo "PASS 顶层目录不可读：退出码 2，未生成 CSV"

mkdir -p "$TMP/nested/locked"
printf 'visible' > "$TMP/nested/visible.txt"
printf 'hidden' > "$TMP/nested/locked/hidden.bin"
chmod 000 "$TMP/nested/locked"
set +e
python3 "$SKILL/scripts/scan_dir_stats.py" --dir "$TMP/nested" --out "$TMP/nested.csv" 2> "$TMP/nested.err"
RC=$?
set -e
chmod 755 "$TMP/nested/locked"
test "$RC" -eq 2
test ! -f "$TMP/nested.csv"
grep -q "目录或子目录无读取权限" "$TMP/nested.err"
echo "PASS 嵌套目录不可读：退出码 2，未生成不完整 CSV"

printf 'bad,header\n1,2\n' > "$TMP/corrupt.csv"
set +e
python3 "$SKILL/scripts/verify_setup.py" --workspace "$TMP" --csv "$TMP/corrupt.csv" > "$TMP/corrupt.json"
RC=$?
set -e
test "$RC" -eq 1
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["results"]["A5_csv_output"] is False, d' "$TMP/corrupt.json"
echo "PASS 损坏 CSV：A5=false，如实失败"

mkdir -p "$TMP/outside"
printf 'outside' > "$TMP/outside/ext.txt"
ln -s "$TMP/outside" "$TMP/empty/link_dir"
python3 "$SKILL/scripts/scan_dir_stats.py" --dir "$TMP/empty" --out "$TMP/symlink.csv" > "$TMP/symlink.out"
grep -q "共 0 个文件" "$TMP/symlink.out"
echo "PASS 符号链接：不跟随、不计数"

echo "全部退化场景实测通过"
