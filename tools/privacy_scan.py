#!/usr/bin/env python3
"""脱敏门禁：扫描技能包内个人路径、账号名与密钥形态，要求零命中。"""

import argparse
import re
import sys
from pathlib import Path

PATTERNS = {
    "个人主目录路径": re.compile(r"/Users/"),
    "GitHub 账号名": re.compile(r"y82sh4kgzy-ops"),
    "本机用户名": re.compile(r"mimashi1234"),
    "密钥 token 形态": re.compile(r"(?:sk-[A-Za-z0-9]{16,}|gh[pousr]_[A-Za-z0-9]{16,}|AIza[A-Za-z0-9_-]{20,}|xox[baprs]-[A-Za-z0-9-]{16,})"),
    "私钥头": re.compile(r"-----BEGIN .*PRIVATE KEY-----"),
}
TEXT_SUFFIX = (".md", ".py", ".toml", ".sh", ".txt", ".json", ".template", ".html", ".csv")


def main():
    parser = argparse.ArgumentParser(description="脱敏扫描")
    parser.add_argument("skill_dir", help="技能目录")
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
    if hits:
        print("脱敏扫描失败，命中 {} 处:".format(len(hits)))
        for h in hits:
            print("  - " + h)
        return 1
    print("脱敏扫描通过：0 命中")
    return 0


if __name__ == "__main__":
    sys.exit(main())
