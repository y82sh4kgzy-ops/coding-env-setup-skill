#!/usr/bin/env python3
"""操作前只读环境检测；不写任何文件，始终以退出码 0 返回固定字段的 JSON。"""

import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

WATCH_FILES = ("AGENTS.md", "pyproject.toml", ".venv", ".gitignore", ".env")
CLOUD_MARKERS = (
    "onedrive", "icloud", "clouddocs", "mobile documents",
    "dropbox", "googledrive", "云盘", "同步",
)


def _run_version(cmd):
    try:
        out = subprocess.run(cmd, capture_output=True, text=True, check=False, timeout=10)
        if out.returncode == 0:
            return out.stdout.strip() or out.stderr.strip()
    except (OSError, subprocess.SubprocessError):
        pass
    return ""


def path_risks(workspace):
    risks = []
    text = str(workspace)
    low = text.lower()
    if any(m in low for m in CLOUD_MARKERS):
        risks.append("cloud_sync_directory")
    if len(workspace.parts) > 6:
        risks.append("deep_path")
    special = [c for c in workspace.name if not (c.isalnum() or c in "_-.")]
    if special:
        risks.append("special_chars_in_folder_name")
    return risks


def main():
    parser = argparse.ArgumentParser(description="只读检测当前环境")
    parser.add_argument("--workspace", default=".", help="工作区路径")
    args = parser.parse_args()

    workspace = Path(args.workspace).expanduser().resolve()
    uv_bin = shutil.which("uv")
    report = {
        "uv_found": uv_bin is not None,
        "uv_version": _run_version([uv_bin, "--version"]) if uv_bin else "",
        "python_path": sys.executable,
        "python_version": "{}.{}.{}".format(*sys.version_info[:3]),
        "workspace_name": workspace.name,
        "workspace_exists": workspace.is_dir(),
        "existing_files": [name for name in WATCH_FILES if (workspace / name).exists()],
        "path_risk": path_risks(workspace),
    }
    print(json.dumps(report, ensure_ascii=False, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
