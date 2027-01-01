#!/usr/bin/env bash
# 脱敏门禁自检：验证阳性样本必命中、清洁目录零命中。
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
TMP="$(mktemp -d "${TMPDIR:-/tmp}/coding-env-privacy.XXXXXX")"
trap 'rm -rf "$TMP"' EXIT
mkdir -p "$TMP/clean/nested" "$TMP/dirty/nested"

printf 'clean content\n' > "$TMP/clean/nested/README.md"
python3 "$ROOT/tools/privacy_scan.py" --forbid "FORBIDDEN_TOKEN" "$TMP/clean" >/dev/null

printf 'token=%sabcdefghijklmnopqrstuvwxyz\n' "$(printf 'sk-')" > "$TMP/dirty/LICENSE.txt"
python3 -c 'from pathlib import Path; import sys; Path(sys.argv[1]).write_text("/"+"Users"+"/someone/no-extension\n",encoding="utf-8")' "$TMP/dirty/nested/NOTICE"
printf 'FORBIDDEN_TOKEN\n' > "$TMP/dirty/nested/.env.local"
printf 'C:\\Users\\someone\\project\n' > "$TMP/dirty/windows.txt"
printf 'SECRET=x\n' > "$TMP/dirty/.ENV"
python3 -c 'import zipfile,sys; z=zipfile.ZipFile(sys.argv[1],"w"); z.writestr("SKILL.md","/"+"Users"+"/someone\n"); z.close()' "$TMP/dirty/pack.zip"
python3 -c 'import zipfile,sys; z=zipfile.ZipFile(sys.argv[1],"w",compression=zipfile.ZIP_DEFLATED); z.writestr("nested/secret.txt","/"+"Users"+"/someone\n"*100); z.close()' "$TMP/payload"
python3 -c 'import zipfile,sys; z=zipfile.ZipFile(sys.argv[1],"w",compression=zipfile.ZIP_DEFLATED); z.writestr("nested/secret.txt","/"+"Users"+"/someone\n"*100); z.close()' "$TMP/payload.bin"

set +e
python3 "$ROOT/tools/privacy_scan.py" --forbid "FORBIDDEN_TOKEN" "$TMP/dirty" > "$TMP/dirty.out"
RC=$?
set -e
test "$RC" -eq 1
grep -q "密钥 token 形态" "$TMP/dirty.out"
grep -q "NOTICE: 个人主目录路径" "$TMP/dirty.out"
grep -q "windows.txt: Windows 用户目录路径" "$TMP/dirty.out"
grep -q "命中运行时禁用词" "$TMP/dirty.out"
grep -q ".ENV: 存在 .env 类文件" "$TMP/dirty.out"

set +e
python3 "$ROOT/tools/privacy_scan.py" "$TMP/payload" > "$TMP/payload.out"
RC=$?
set -e
test "$RC" -eq 1
grep -q "payload!nested/secret.txt: 个人主目录路径" "$TMP/payload.out"
set +e
python3 "$ROOT/tools/privacy_scan.py" "$TMP/payload.bin" > "$TMP/payload-bin.out"
RC=$?
set -e
test "$RC" -eq 1
grep -q "payload.bin!nested/secret.txt: 个人主目录路径" "$TMP/payload-bin.out"

mkdir -p "$TMP/package-skill"
printf '%s\n' '---' 'name: package-skill' '---' > "$TMP/package-skill/SKILL.md"
printf 'SECRET=x\n' > "$TMP/package-skill/.env.local"
printf 'SECRET=x\n' > "$TMP/package-skill/.ENV"
printf 'pyc\n' > "$TMP/package-skill/cache.pyc"
python3 "$ROOT/tools/build_zip.py" "$TMP/package-skill" "$TMP/dist" --layout flat --name clean --extra-file "$ROOT/LICENSE"
python3 -c 'import sys,zipfile; z=zipfile.ZipFile(sys.argv[1]); names=z.namelist(); assert "SKILL.md" in names and "LICENSE" in names and all(not n.startswith(".env") and not n.startswith(".ENV") and not n.endswith(".pyc") for n in names), names' "$TMP/dist/clean.zip"
set +e
python3 "$ROOT/tools/build_zip.py" "$TMP/package-skill" "$TMP/dist" --layout flat --name incomplete --extra-file "$TMP/not-exists.md" > "$TMP/build-missing.out" 2> "$TMP/build-missing.err"
RC=$?
set -e
test "$RC" -eq 1
test ! -f "$TMP/dist/incomplete.zip"

echo "脱敏门禁自检通过：文本、ZIP 魔数、.env 变体与打包失败路径全部覆盖"
