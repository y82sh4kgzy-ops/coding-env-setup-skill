#!/usr/bin/env python3
"""脱敏门禁：扫描技能包内绝对路径、密钥形态，以及运行时注入的禁用词，要求零命中。

禁用词通过 --forbid 在调用时注入，不写入公开仓库，避免扫描脚本本身泄露个人信息。
"""

import argparse
import re
import sys
from pathlib import Path

PATTERNS = {
    "个人主目录路径": re.compile("/" + "Users" + "/"),
    "密钥 token 形态": re.compile(r"(?:sk-[A-Za-z0-9]{16,}|gh[pousr]_[A-Za-z0-9]{16,}|AIza[A-Za-z0-9_-]{20,}|xox[baprs]-[A-Za-z0-9-]{16,})"),
    "私钥头": re.compile(r"-----BEGIN .*PRIVATE KEY-----"),
}
TEXT_SUFFIX = (".md", ".py", ".toml", ".sh", ".txt", ".json", ".template", ".html", ".csv")


def main():
    parser = argparse.ArgumentParser(description="脱敏扫描")
    parser.add_argument("skill_dir", help="技能目录")
    parser.add_argument("--forbid", action="append", default=[], help="运行时注入的禁用词（可重复）")
    args = parser.parse_args()
    skill = Path(args.skill_dir).expanduser().resolve()
    hits = []
    if (skill / ".env").exists():
        hits.append("存在 .env 文件")
    for path in sorted(skill.rglob("*")):
        if path.is_file() and path.suffix in TEXT_SUFFIX:
            try:
                text = path.read_text(encoding="utf-8")
            except UnicodeDecodeError:
                continue
            for label, pat in PATTERNS.items():
                if pat.search(text):
                    hits.append("{}: {}".format(path.relative_to(skill), label))
            for word in args.forbid:
                if word and word in text:
                    hits.append("{}: 命中禁用词".format(path.relative_to(skill)))
    if hits:
        print("脱敏扫描失败，命中 {} 处:".format(len(hits)))
        for h in hits:
            print("  - " + h)
        return 1
    print("脱敏扫描通过：0 命中")
    return 0


if __name__ == "__main__":
    sys.exit(main())
