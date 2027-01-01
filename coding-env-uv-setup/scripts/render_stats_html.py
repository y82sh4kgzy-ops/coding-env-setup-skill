#!/usr/bin/env python3
"""把统计 CSV 渲染为单文件离线条形图网页；相同输入逐字节相同输出。"""

import argparse
import csv
import html
import sys
from pathlib import Path

STYLE = (
    "body{font-family:-apple-system,BlinkMacSystemFont,'PingFang SC',sans-serif;"
    "margin:32px auto;max-width:900px;color:#222;background:#fff}"
    "h1{font-size:20px;margin-bottom:8px}p.note{color:#666;font-size:13px}"
    "table{width:100%;border-collapse:collapse;font-size:14px}"
    "th,td{padding:6px 8px;border-bottom:1px solid #eee;text-align:left}"
    "th{background:#f7f7f7}td.num{text-align:right;font-variant-numeric:tabular-nums}"
    ".bar{height:10px;background:#3b82f6;border-radius:2px}"
)


def main():
    parser = argparse.ArgumentParser(description="生成离线条形图网页")
    parser.add_argument("--csv", required=True, help="统计 CSV 路径")
    parser.add_argument("--out", required=True, help="HTML 输出路径")
    parser.add_argument("--top", type=int, default=50, help="展示前 N 项")
    args = parser.parse_args()

    csv_path = Path(args.csv).expanduser().resolve()
    out = Path(args.out).expanduser().resolve()
    with csv_path.open("r", encoding="utf-8-sig", newline="") as fh:
        rows = list(csv.DictReader(fh))
    rows = rows[:args.top]
    max_bytes = max((int(r["total_bytes"]) for r in rows), default=0) or 1

    parts = [
        "<!doctype html>", '<html lang="zh-CN">', "<head>", '<meta charset="utf-8">',
        "<title>文件后缀统计</title>", "<style>" + STYLE + "</style>", "</head>", "<body>",
        "<h1>文件后缀占用空间统计（前 {} 项）</h1>".format(len(rows)),
        '<p class="note">数据由 scan_dir_stats.py 生成，仅含聚合数字，不含文件名或绝对路径。</p>',
        "<table><thead><tr><th>后缀</th><th>数量</th><th>占用字节</th><th>占比</th></tr></thead><tbody>",
    ]
    for r in rows:
        ext = html.escape(r["extension"])
        count = html.escape(r["count"])
        total = int(r["total_bytes"])
        width = round(total * 100 / max_bytes, 2)
        parts.append(
            '<tr><td>{}</td><td class="num">{}</td><td class="num">{}</td>'
            '<td><div class="bar" style="width:{}%"></div></td></tr>'.format(ext, count, total, width)
        )
    parts += ["</tbody></table>", "</body>", "</html>"]
    out.parent.mkdir(parents=True, exist_ok=True)
    with out.open("w", encoding="utf-8", newline="\n") as fh:
        fh.write("\n".join(parts) + "\n")
    print("已生成 {}（前 {} 项）".format(out.name, len(rows)))
    return 0


if __name__ == "__main__":
    sys.exit(main())
