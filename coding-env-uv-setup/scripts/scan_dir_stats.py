#!/usr/bin/env python3
"""递归统计目录后缀数量与体积，写出确定性 CSV（UTF-8 带 BOM，\n 换行）。"""

import argparse
import csv
import os
import stat as stat_module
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
    walk_errors = []

    def on_walk_error(exc):
        walk_errors.append(exc)

    for root, dirs, files in os.walk(str(target), topdown=True, onerror=on_walk_error, followlinks=False):
        root_path = Path(root)
        dirs[:] = sorted(name for name in dirs if not (root_path / name).is_symlink())
        for name in sorted(files):
            entry = root_path / name
            if entry.is_symlink() or entry.resolve() == out:
                continue
            try:
                info = entry.stat()
                if stat_module.S_ISREG(info.st_mode):
                    ext = entry.suffix.lower() or NO_EXT
                    counts[ext] += 1
                    sizes[ext] += info.st_size
            except OSError:
                unreadable += 1

    if walk_errors:
        exc = walk_errors[0]
        location = Path(exc.filename).name if exc.filename else target.name
        print("目录或子目录无读取权限，未生成 CSV: {} ({})".format(
            location, exc.strerror or str(exc)), file=sys.stderr)
        return 2

    rows = sorted(((ext, counts[ext], sizes[ext]) for ext in counts),
                  key=lambda row: (-row[2], row[0]))
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.writer(fh, lineterminator="\n")
        writer.writerow(("extension", "count", "total_bytes"))
        writer.writerows(rows)

    if unreadable:
        print("无法读取的条目数: {}".format(unreadable), file=sys.stderr)
    summary = "已统计 {} 种后缀，共 {} 个文件，输出 {}".format(
        len(rows), sum(counts.values()), out.name)
    if unreadable:
        summary += "；另有 {} 个条目无法读取".format(unreadable)
    print(summary)
    return 0


if __name__ == "__main__":
    sys.exit(main())
