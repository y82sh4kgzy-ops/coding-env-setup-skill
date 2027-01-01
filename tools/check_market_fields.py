#!/usr/bin/env python3
"""检查 WorkBuddy 市场上架字段、命名、版本号、中英文案例与正文篇幅。"""

import argparse
import re
import sys
from pathlib import Path

REQUIRED = (
    "name", "display_name", "display_name_en", "description",
    "description_zh", "description_en", "version", "author",
)
PLAIN_KEYS = REQUIRED + ("allowed-tools",)
EXAMPLE_KEYS = ("examples_zh", "examples_en")
PLACEHOLDERS = ("个人开发者", "your-", "your_", "TODO", "TBD", "待填", "待替换", "示例作者")


def _unquote(value):
    value = value.strip()
    if len(value) >= 2 and value[0] == value[-1] and value[0] in ('"', "'"):
        return value[1:-1].replace('\\"', '"')
    return value


def parse_frontmatter(text):
    if not text.startswith("---\n"):
        return None, None
    end = text.find("\n---\n", 4)
    if end < 0:
        return None, None
    fm_text = text[4:end]
    body = text[end + 5:]
    data = {}
    current_examples = None
    for line in fm_text.splitlines():
        item = re.match(r"^\s+-\s+(.*)$", line)
        if item and current_examples:
            data[current_examples].append(_unquote(item.group(1)))
            continue
        current_examples = None
        match = re.match(r"^([A-Za-z0-9_-]+):\s*(.*)$", line)
        if not match:
            continue
        key, value = match.group(1), match.group(2).strip()
        if key in PLAIN_KEYS:
            data[key] = _unquote(value)
        elif key in EXAMPLE_KEYS:
            data[key] = []
            current_examples = key
    return data, body


def main():
    parser = argparse.ArgumentParser(description="检查市场必填字段")
    parser.add_argument("skill_dir", help="技能目录")
    args = parser.parse_args()
    skill = Path(args.skill_dir).expanduser().resolve()
    text = (skill / "SKILL.md").read_text(encoding="utf-8")
    fm, body = parse_frontmatter(text)
    errors = []
    if fm is None:
        print("失败: frontmatter 不合法")
        return 1
    for key in REQUIRED:
        if not fm.get(key):
            errors.append("缺少必填字段 " + key)
    for key in EXAMPLE_KEYS:
        values = fm.get(key)
        if not isinstance(values, list) or not values or any(not value.strip() for value in values):
            errors.append(key + " 必须至少含一条非空案例")
        elif any(any(marker.lower() in value.lower() for marker in PLACEHOLDERS) for value in values):
            errors.append(key + " 含语义占位")
    if all(isinstance(fm.get(key), list) for key in EXAMPLE_KEYS) and len(fm[EXAMPLE_KEYS[0]]) != len(fm[EXAMPLE_KEYS[1]]):
        errors.append("examples_zh 与 examples_en 数量不一致")
    name = fm.get("name", "")
    if not re.match(r"^[a-z0-9-]+$", name) or name.startswith("-") or name.endswith("-") or "--" in name:
        errors.append("name 不符合小写 kebab-case 规范")
    if len(name) > 40:
        errors.append("name 超过 40 字符")
    if name != skill.name:
        errors.append("name 与目录名不一致")
    if not re.match(r"^\d+\.\d+\.\d+$", fm.get("version", "")):
        errors.append("version 不是三段式")
    if "<" in fm.get("description", "") or ">" in fm.get("description", ""):
        errors.append("description 含尖括号")
    if "{{" in text or "}}" in text:
        errors.append("存在未替换的 {{ }} 占位符")
    if any(marker.lower() in fm.get("author", "").lower() for marker in PLACEHOLDERS):
        errors.append("author 仍为语义占位，需替换为真实开发者昵称")
    zh_chars = len(re.findall(r"[\u4e00-\u9fff]", body))
    if zh_chars > 2500:
        errors.append("正文汉字数 {} 超过 2500".format(zh_chars))
    if errors:
        print("失败: " + "; ".join(errors))
        return 1
    print("市场字段校验通过：8 个必填字段与中英文案例齐全，name={}, version={}, 正文汉字数={}".format(
        name, fm["version"], zh_chars))
    return 0


if __name__ == "__main__":
    sys.exit(main())
