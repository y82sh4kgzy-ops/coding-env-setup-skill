#!/usr/bin/env bash
# 退化场景实测：空目录、目录不存在、无读取权限、uv 不可用。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
SKILL="$ROOT/coding-env-uv-setup"
TMP="$ROOT/examples/_degradation_tmp"
rm -rf "$TMP"
mkdir -p "$TMP/empty" "$TMP/blocked"

# 1. 空目录：CSV 只有表头
python3 "$SKILL/scripts/scan_dir_stats.py" --dir "$TMP/empty" --out "$TMP/empty.csv" >/dev/null
python3 -c '
import csv,sys
rows=list(csv.reader(open(sys.argv[1],encoding="utf-8-sig",newline="")))
assert rows==[["extension","count","total_bytes"]], rows
' "$TMP/empty.csv"
echo "PASS 空目录：CSV 仅表头"

# 2. 目录不存在：退出码 2，不生成 CSV
set +e
python3 "$SKILL/scripts/scan_dir_stats.py" --dir "$TMP/missing" --out "$TMP/missing.csv" 2>"$TMP/missing.err"
RC=$?
set -e
test "$RC" -eq 2 && test ! -f "$TMP/missing.csv"
echo "PASS 目录不存在：退出码 2，未生成 CSV"

# 3. 无读取权限条目：用注入 OSError 的方式稳定触发（macOS 所有者对 000 文件仍可 stat）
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
def flaky_stat(self, *a, **kw):
    if self.name == "locked.bin":
        raise OSError("permission denied (simulated)")
    return orig_stat(self, *a, **kw)
Path.stat = flaky_stat
sys.argv = ["scan_dir_stats.py", "--dir", sys.argv[2], "--out", sys.argv[3]]
sys.exit(mod.main())
PY
RC=$?
set -e
test "$RC" -eq 0
grep -q "无法读取的条目数: 1" "$TMP/blocked.err"
echo "PASS 无读取权限条目：计入 stderr，脚本未中断"

# 4. uv 不可用：check_env 退出码 0 且 uv_found=false；verify_setup A1=false 且退出码 1
PATH=/usr/bin:/bin python3 "$SKILL/scripts/check_env.py" --workspace "$TMP" > "$TMP/no_uv.json"
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["uv_found"] is False, d' "$TMP/no_uv.json"
set +e
PATH=/usr/bin:/bin python3 "$SKILL/scripts/verify_setup.py" --workspace "$TMP" > "$TMP/no_uv_verify.json"
RC=$?
set -e
test "$RC" -eq 1
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["results"]["A1_uv"] is False, d' "$TMP/no_uv_verify.json"
echo "PASS uv 不可用：如实报告，不伪造成功"

# 5. 顶层目录不可读：os.scandir 抛 PermissionError → 退出码 2，不写 CSV
set +e
python3 - "$SKILL/scripts" "$TMP/empty" "$TMP/unreadable.csv" <<'PY'
import importlib.util, os, sys
from pathlib import Path
scripts = Path(sys.argv[1])
spec = importlib.util.spec_from_file_location("scan_dir_stats", scripts / "scan_dir_stats.py")
mod = importlib.util.module_from_spec(spec)
spec.loader.exec_module(mod)
orig = os.scandir
def blocked(path):
    if str(path) == sys.argv[2]:
        raise PermissionError("permission denied (simulated)")
    return orig(path)
os.scandir = blocked
sys.argv = ["scan_dir_stats.py", "--dir", sys.argv[2], "--out", sys.argv[3]]
sys.exit(mod.main())
PY
RC=$?
set -e
test "$RC" -eq 2 && test ! -f "$TMP/unreadable.csv"
echo "PASS 顶层目录不可读：退出码 2，未生成 CSV"

# 6. 损坏 CSV：A5 判定为 false，不误报成功
printf 'bad,header\n1,2\n' > "$TMP/corrupt.csv"
set +e
python3 "$SKILL/scripts/verify_setup.py" --workspace "$TMP" --csv "$TMP/corrupt.csv" > "$TMP/corrupt.json"
RC=$?
set -e
test "$RC" -eq 1
python3 -c 'import json,sys; d=json.load(open(sys.argv[1],encoding="utf-8")); assert d["results"]["A5_csv_output"] is False, d' "$TMP/corrupt.json"
echo "PASS 损坏 CSV：A5=false，如实失败"

# 7. 符号链接不跟随：链接目录内的文件不计入统计
mkdir -p "$TMP/outside"
printf 'outside' > "$TMP/outside/ext.txt"
ln -s "$TMP/outside" "$TMP/empty/link_dir"
python3 "$SKILL/scripts/scan_dir_stats.py" --dir "$TMP/empty" --out "$TMP/symlink.csv" >/dev/null
grep -q "共 0 个文件" <(python3 "$SKILL/scripts/scan_dir_stats.py" --dir "$TMP/empty" --out "$TMP/symlink.csv")
echo "PASS 符号链接：不跟随、不计数"

rm -rf "$TMP"
echo "全部退化场景实测通过"
