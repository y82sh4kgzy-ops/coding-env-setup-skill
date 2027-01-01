#!/usr/bin/env python3
"""按 A1–A5 判定环境配置结果；全部通过退出码 0，否则 1。"""

import argparse
import csv
import json
import os
import shutil
import stat as stat_module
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


def _expected_rows(directory, exclude_path):
    counts, sizes = defaultdict(int), defaultdict(int)
    walk_errors = []
    stat_errors = []

    def on_walk_error(exc):
        walk_errors.append(exc)

    for root, dirs, files in os.walk(str(directory), topdown=True, onerror=on_walk_error, followlinks=False):
        root_path = Path(root)
        dirs[:] = sorted(name for name in dirs if not (root_path / name).is_symlink())
        for name in sorted(files):
            entry = root_path / name
            if entry.is_symlink() or entry.resolve() == exclude_path:
                continue
            try:
                info = entry.stat()
                if stat_module.S_ISREG(info.st_mode):
                    ext = entry.suffix.lower() or NO_EXT
                    counts[ext] += 1
                    sizes[ext] += info.st_size
            except OSError as exc:
                stat_errors.append(exc)
    if walk_errors:
        raise walk_errors[0]
    if stat_errors:
        raise stat_errors[0]
    return sorted(((ext, counts[ext], sizes[ext]) for ext in counts),
                  key=lambda row: (-row[2], row[0]))


def _check_csv(path, source_dir):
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
        data = [(row[0], int(row[1]), int(row[2])) for row in rows[1:] if len(row) == 3]
    except ValueError:
        return False, "CSV 数值列非法"
    if len(data) != len(rows) - 1:
        return False, "CSV 列数不符"
    if any(count < 1 or total < 0 for _, count, total in data):
        return False, "CSV 数量必须大于 0，字节数不得为负数"
    if any(ext != NO_EXT and (not ext.startswith(".") or len(ext) < 2 or ext != ext.lower())
           for ext, _, _ in data):
        return False, "CSV 后缀必须为小写扩展名或 [无扩展名]"
    extensions = {row[0] for row in data}
    if len(data) != len(extensions):
        return False, "CSV 行数与后缀种类数不符"
    if data != sorted(data, key=lambda row: (-row[2], row[0])):
        return False, "CSV 未按字节数降序、后缀升序排列"
    if source_dir is None:
        return False, "缺少 --dir，无法与真实目录统计比对"
    if not source_dir.is_dir():
        return False, "扫描目录不存在或不是目录"
    try:
        expected = _expected_rows(source_dir, path)
    except OSError as exc:
        return False, "目录真实统计失败: {}".format(exc)
    if data != expected:
        return False, "CSV 与目录真实后缀统计不一致"
    return True, "{} 行 {} 种后缀".format(len(data), len(extensions))


def _check_baseline(raw_path):
    if not raw_path:
        return None, "未提供 --baseline，A3 未评估"
    try:
        baseline = json.loads(Path(raw_path).expanduser().read_text(encoding="utf-8"))
        if not isinstance(baseline, dict):
            return False, "基线 JSON 顶层不是对象"
    except (OSError, UnicodeDecodeError, json.JSONDecodeError) as exc:
        return False, "基线读取失败: {}".format(exc)
    expected_version = "{}.{}.{}".format(*sys.version_info[:3])
    unchanged = (baseline.get("python_path") == sys.executable
                 and baseline.get("python_version") == expected_version)
    return unchanged, "系统 Python 路径与版本一致" if unchanged else "系统 Python 路径或版本已变化"


def main():
    parser = argparse.ArgumentParser(description="验收 A1–A5")
    parser.add_argument("--workspace", default=".", help="工作区路径")
    parser.add_argument("--baseline", help="操作前 check_env.py 输出的基线 JSON 路径")
    parser.add_argument("--csv", help="示例程序产出的 CSV 路径")
    parser.add_argument("--dir", help="被扫描目录；A5 必须与目录真实后缀统计逐行比对")
    args = parser.parse_args()

    workspace = Path(args.workspace).expanduser().resolve()
    uv_bin = shutil.which("uv")
    uv_version = _version([uv_bin, "--version"]) if uv_bin else ""
    venv_py = _venv_python(workspace)
    venv_ok = bool(venv_py and (workspace / "pyproject.toml").is_file()
                   and _version([str(venv_py), "--version"]))
    agents = workspace / "AGENTS.md"
    try:
        agents_text = agents.read_text(encoding="utf-8") if agents.is_file() else ""
        agents_ok = all(keyword in agents_text for keyword in AGENTS_KEYWORDS)
        agents_detail = "AGENTS.md 约定完整" if agents_ok else "AGENTS.md 缺失或约定不完整"
    except (OSError, UnicodeDecodeError) as exc:
        agents_ok = False
        agents_detail = "AGENTS.md 读取失败: {}".format(exc)
    csv_path = Path(args.csv).expanduser().resolve() if args.csv else None
    source_dir = Path(args.dir).expanduser().resolve() if args.dir else None
    csv_ok, csv_detail = _check_csv(csv_path, source_dir)
    baseline_ok, baseline_detail = _check_baseline(args.baseline)

    results = {
        "A1_uv": bool(uv_bin and uv_version),
        "A2_venv_and_pyproject": venv_ok,
        "A3_system_python_unchanged": baseline_ok,
        "A4_agents_contract": agents_ok,
        "A5_csv_output": csv_ok,
    }
    all_pass = all(value is True for value in results.values())
    not_evaluated = [key for key, value in results.items() if value is None]
    print(json.dumps({
        "results": results,
        "not_evaluated": not_evaluated,
        "baseline_detail": baseline_detail,
        "agents_detail": agents_detail,
        "csv_detail": csv_detail,
        "all_pass": all_pass,
    }, ensure_ascii=False, indent=2))
    return 0 if all_pass else 1


if __name__ == "__main__":
    sys.exit(main())
