#!/usr/bin/env python3
"""按 A1–A5 判定环境配置结果；全部通过退出码 0，否则 1。"""

import argparse
import csv
import json
import shutil
import subprocess
import sys
from collections import defaultdict
from pathlib import Path

AGENTS_KEYWORDS = ("只看不改", "当前工作区", "中文")
CSV_HEADER = ("extension", "count", "total_bytes")
NO_EXT = "[无扩展名]"


def _version(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=10)
        if out.returncode == 0:
            return out.stdout.strip() or out.stderr.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return ""


def _venv_python(workspace):
    for rel in (".venv/bin/python", ".venv/bin/python3", ".venv/Scripts/python.exe"):
        candidate = workspace / rel
        if candidate.is_file():
            return candidate
    return None


def _expected_rows(directory):
    """按 scan_dir_stats.py 的同一规则重算目录后缀统计，返回排序后的三元组列表。"""
    counts, sizes = defaultdict(int), defaultdict(int)
    for entry in directory.rglob("*"):
        if entry.is_symlink():
            continue
        try:
            if entry.is_file():
                ext = entry.suffix.lower() or NO_EXT
                counts[ext] += 1
                sizes[ext] += entry.stat().st_size
        except OSError:
            continue
    return sorted(((ext, counts[ext], sizes[ext]) for ext in counts),
                  key=lambda r: (-r[2], r[0]))


def _check_csv(path, source_dir=None):
    if not path or not path.is_file():
        return False, "CSV 不存在"
    try:
        raw = path.read_bytes()
        if not raw.startswith(b"\xef\xbb\xbf"):
            return False, "CSV 缺少 UTF-8 BOM"
        with path.open("r", encoding="utf-8-sig", newline="") as fh:
            rows = list(csv.reader(fh))
    except (OSError, UnicodeDecodeError, csv.Error) as exc:
        return False, "CSV 读取失败: {}".format(exc)
    if not rows or tuple(rows[0]) != CSV_HEADER:
        return False, "CSV 表头不符"
    try:
        data = [(r[0], int(r[1]), int(r[2])) for r in rows[1:] if len(r) == 3]
    except ValueError:
        return False, "CSV 数值列非法"
    if len(data) != len(rows) - 1:
        return False, "CSV 列数不符"
    if source_dir is not None:
        expected = _expected_rows(source_dir)
        if data != expected:
            return False, "CSV 与目录真实后缀统计不一致"
    else:
        exts = {r[0] for r in data}
        if len(data) != len(exts):
            return False, "CSV 行数与后缀种类数不符"
    return True, "{} 行 {} 种后缀".format(len(data), len({r[0] for r in data}))


def main():
    parser = argparse.ArgumentParser(description="验收 A1–A5")
    parser.add_argument("--workspace", default=".", help="工作区路径")
    parser.add_argument("--baseline", help="操作前 check_env.py 输出的基线 JSON 路径")
    parser.add_argument("--csv", help="示例程序产出的 CSV 路径")
    parser.add_argument("--dir", help="被扫描目录；提供后 A5 与目录真实后缀统计逐行比对")
    args = parser.parse_args()

    workspace = Path(args.workspace).expanduser().resolve()
    uv_bin = shutil.which("uv")
    uv_version = _version([uv_bin, "--version"]) if uv_bin else ""
    venv_py = _venv_python(workspace)
    venv_ok = bool(venv_py and (workspace / "pyproject.toml").is_file() and _version([str(venv_py), "--version"]))
    agents = workspace / "AGENTS.md"
    agents_text = agents.read_text(encoding="utf-8") if agents.is_file() else ""
    agents_ok = all(k in agents_text for k in AGENTS_KEYWORDS)
    csv_path = Path(args.csv).expanduser().resolve() if args.csv else None
    source_dir = Path(args.dir).expanduser().resolve() if args.dir else None
    csv_ok, csv_detail = _check_csv(csv_path, source_dir)

    baseline_ok = None
    if args.baseline:
        baseline = json.loads(Path(args.baseline).read_text(encoding="utf-8"))
        baseline_ok = (baseline.get("python_path") == sys.executable
                       and baseline.get("python_version") == "{}.{}.{}".format(*sys.version_info[:3]))

    results = {
        "A1_uv": bool(uv_bin and uv_version),
        "A2_venv_and_pyproject": venv_ok,
        "A3_system_python_unchanged": baseline_ok,
        "A4_agents_contract": agents_ok,
        "A5_csv_output": csv_ok,
    }
    evaluated = [v for v in results.values() if v is not None]
    all_pass = bool(evaluated) and all(evaluated)
    print(json.dumps({"results": results, "csv_detail": csv_detail, "all_pass": all_pass},
                     ensure_ascii=False, indent=2))
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
