#!/usr/bin/env python3
"""打包技能目录；支持 flat（顶层直接 SKILL.md）与 wrapped（顶层同名目录）两种口径。"""

import argparse
import sys
import zipfile
from pathlib import Path

EXCLUDE_NAMES = {".DS_Store", "__pycache__"}
EXCLUDE_SUFFIX = (".pyc", ".pyo")


def _excluded(path):
    return any(part in EXCLUDE_NAMES or part.lower() == ".env" or part.lower().startswith(".env.")
               for part in path.parts) or path.suffix in EXCLUDE_SUFFIX


def main():
    parser = argparse.ArgumentParser(description="打包 WorkBuddy 技能 zip")
    parser.add_argument("skill_dir", help="技能目录")
    parser.add_argument("out_dir", help="输出目录")
    parser.add_argument("--layout", choices=("flat", "wrapped"), default="flat")
    parser.add_argument("--name", help="zip 文件名（不含 .zip）")
    parser.add_argument("--extra-file", action="append", default=[], help="额外复制进 zip 根目录的文件")
    args = parser.parse_args()

    skill = Path(args.skill_dir).expanduser().resolve()
    out_dir = Path(args.out_dir).expanduser().resolve()
    if not (skill / "SKILL.md").is_file():
        print("缺少 SKILL.md", file=sys.stderr)
        return 1
    extra_paths = []
    for extra in args.extra_file:
        extra_path = Path(extra).expanduser().resolve()
        if not extra_path.is_file():
            print("额外文件不存在: {}".format(extra), file=sys.stderr)
            return 1
        extra_paths.append(extra_path)

    out_dir.mkdir(parents=True, exist_ok=True)
    zip_name = args.name or skill.name
    zip_path = out_dir / (zip_name + ".zip")
    temp_path = out_dir / ("." + zip_name + ".zip.tmp")
    base = skill if args.layout == "flat" else skill.parent
    try:
        with zipfile.ZipFile(temp_path, "w", zipfile.ZIP_DEFLATED) as zf:
            for path in sorted(skill.rglob("*")):
                if _excluded(path):
                    continue
                if path.is_file():
                    zf.write(path, path.relative_to(base).as_posix())
            for extra_path in extra_paths:
                prefix = skill.name + "/" if args.layout == "wrapped" else ""
                zf.write(extra_path, prefix + extra_path.name)
        temp_path.replace(zip_path)
    except Exception:
        if temp_path.exists():
            temp_path.unlink()
        raise
    print("已生成 {}（layout={}）".format(zip_path, args.layout))
    return 0


if __name__ == "__main__":
    sys.exit(main())
