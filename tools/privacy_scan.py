#!/usr/bin/env python3
"""脱敏门禁：扫描目录、单文件或 zip 内全部文本条目，要求零命中。

- 覆盖所有文本文件（含无扩展名与大写后缀），并检查任意层级的 .env / .env.* 文件。
- 禁用个人标识通过 --forbid 在调用时注入，不写入公开仓库。
- 自动排除本扫描脚本自身，避免正则字面量自匹配。
"""

import argparse
import re
import sys
import zipfile
from pathlib import Path

SELF = Path(__file__).resolve()
PATTERNS = {
    "个人主目录路径": re.compile("/" + "Users" + "/"),
    "密钥 token 形态": re.compile(r"(?:sk-[A-Za-z0-9]{16,}|gh[pousr]_[A-Za-z0-9]{16,}|AIza[A-Za-z0-9_-]{20,}|xox[baprs]-[A-Za-z0-9-]{16,})"),
    "私钥头": re.compile("-----" + "BEGIN " + ".*PRIVATE KEY" + "-----"),
}
ENV_NAME = re.compile(r"^\.env(?:\..*)?$")


def _check_text(label, text, forbid, hits):
    for name, pat in PATTERNS.items():
        if pat.search(text):
            hits.append("{}: {}".format(label, name))
    for word in forbid:
        if word and word in text:
            hits.append("{}: 命中运行时禁用词".format(label))


def _scan_zip(path, forbid, hits):
    try:
        with zipfile.ZipFile(path) as zf:
            for info in zf.infolist():
                if info.is_dir():
                    continue
                name = info.filename
                if ENV_NAME.search(Path(name).name):
                    hits.append("{}: 存在 .env 类文件".format(name))
                if "__MACOSX/" in name or ".DS_Store" in name:
                    hits.append("{}: 包内杂质".format(name))
                try:
                    text = zf.read(info).decode("utf-8", errors="ignore")
                except (OSError, RuntimeError, zipfile.BadZipFile):
                    continue
                _check_text("{}!{}".format(path.name, name), text, forbid, hits)
    except zipfile.BadZipFile:
        hits.append("{}: 非法 zip".format(path.name))


def _is_zip(path):
    with path.open("rb") as fh:
        return fh.read(4) in (b"PK\x03\x04", b"PK\x05\x06", b"PK\x07\x08")


def _scan_path(target, forbid, hits):
    if target.suffix.lower() == ".zip" and _is_zip(target):
        _scan_zip(target, forbid, hits)
        return
    if target.is_file():
        if ENV_NAME.search(target.name):
            hits.append("{}: 存在 .env 类文件".format(target.name))
        if target.resolve() == SELF:
            return
        _check_text(str(target.name), target.read_text(encoding="utf-8", errors="ignore"), forbid, hits)
        return
    for path in sorted(target.rglob("*")):
        if ".git" in path.parts or path.resolve() == SELF:
            continue
        if path.is_file():
            if ENV_NAME.search(path.name):
                hits.append("{}: 存在 .env 类文件".format(path.relative_to(target)))
            if path.suffix.lower() == ".zip" and _is_zip(path):
                _scan_zip(path, forbid, hits)
            else:
                _check_text(str(path.relative_to(target)),
                            path.read_text(encoding="utf-8", errors="ignore"), forbid, hits)


def main():
    parser = argparse.ArgumentParser(description="脱敏扫描（目录 / 单文件 / zip）")
    parser.add_argument("targets", nargs="+", help="待扫描路径")
    parser.add_argument("--forbid", action="append", default=[], help="运行时注入的禁用词（可重复）")
    args = parser.parse_args()
    hits = []
    for raw in args.targets:
        path = Path(raw).expanduser().resolve()
        if not path.exists():
            print("路径不存在: {}".format(raw), file=sys.stderr)
            return 2
        _scan_path(path, args.forbid, hits)
    if hits:
        print("脱敏扫描失败，命中 {} 处:".format(len(hits)))
        for h in hits:
            print("  - " + h)
        return 1
    print("脱敏扫描通过：0 命中（共 {} 个目标）".format(len(args.targets)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
