#!/usr/bin/env bash
# 脱敏门禁自检：验证阳性样本必命中、清洁目录零命中。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$ROOT/examples/_privacy_tmp"
rm -rf "$TMP"
mkdir -p "$TMP/clean/nested" "$TMP/dirty/nested"

printf 'clean content\n' > "$TMP/clean/nested/README.md"
python3 "$ROOT/tools/privacy_scan.py" "$TMP/clean" --forbid "FORBIDDEN_TOKEN" >/dev/null

printf 'token=%sabcdefghijklmnopqrstuvwxyz\n' "$(printf 'sk-')" > "$TMP/dirty/LICENSE.txt"
printf 'no extension file\n' > "$TMP/dirty/nested/NOTICE"
printf 'FORBIDDEN_TOKEN\n' > "$TMP/dirty/nested/.env.local"
python3 -c 'import zipfile,sys; z=zipfile.ZipFile(sys.argv[1],"w"); z.writestr("SKILL.md","/"+"Users"+"/someone\n"); z.close()' "$TMP/dirty/pack.zip"

set +e
python3 "$ROOT/tools/privacy_scan.py" "$TMP/dirty" --forbid "FORBIDDEN_TOKEN" > "$TMP/dirty.out"
RC=$?
set -e
test "$RC" -eq 1
grep -q "密钥 token 形态" "$TMP/dirty.out"
grep -q "个人主目录路径" "$TMP/dirty.out"
grep -q "命中运行时禁用词" "$TMP/dirty.out"
grep -q "存在 .env 类文件" "$TMP/dirty.out"

rm -rf "$TMP"
echo "脱敏门禁自检通过：清洁目录 0 命中，阳性样本全部检出"
