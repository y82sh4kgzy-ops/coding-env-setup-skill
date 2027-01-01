#!/usr/bin/env python3
"""递归统计目录后缀数量与体积，写出确定性 CSV（UTF-8 带 BOM，\n 换行）。"""

import argparse
import csv
import os
import sys
from collections import defaultdict
from pathlib import Path

NO_EXT = "[无扩展名]"


def main():
    parser = argparse.ArgumentParser(description="按后缀统计文件数量与占用空间")
    parser.add_argument("--dir", required=True, help="待统计目录（只读）")
    parser.add_argument("--out", required=True, help="输出 CSV 路径")
    args = parser.parse_args()

    target = Path(args.dir).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    if not target.is_dir():
        print("目录不存在或无法访问: {}".format(target.name), file=sys.stderr)
        return 2
    try:
        with os.scandir(target):
            pass
    except OSError as exc:
        print("目录无读取权限，未生成 CSV: {} ({})".format(target.name, exc.strerror or str(exc)), file=sys.stderr)
        return 2

    counts = defaultdict(int)
    sizes = defaultdict(int)
    unreadable = 0
    for entry in target.rglob("*"):
        if entry.is_symlink():
            continue
        try:
            if entry.is_file():
                ext = entry.suffix.lower() or NO_EXT
                counts[ext] += 1
                sizes[ext] += entry.stat().st_size
        except OSError:
            unreadable += 1

    rows = sorted(zip(counts.keys(), (counts[k] for k in counts), (sizes[k] for k in counts)),
                  key=lambda r: (-r[2], r[0]))
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(("extension", "count", "total_bytes"))
        for ext, count, total in rows:
            writer.writerow((ext, count, total))

    if unreadable:
        print("无法读取的条目数: {}".format(unreadable), file=sys.stderr)
    print("已统计 {} 种后缀，共 {} 个文件，输出 {}".format(len(rows), sum(counts.values()), out.name))
    return 0


if __name__ == "__main__":
    sys.exit(main())
