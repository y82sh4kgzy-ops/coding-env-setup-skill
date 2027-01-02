# coding-env-setup-skill

本项目仅供个人学习、研究与非商业用途使用，**禁止商用**。源代码采用 PolyForm Noncommercial License 1.0.0 授权，全文见 `LICENSE`。

> 源码仅限非商用，市场付费版由作者另行授权。WorkBuddy 技能市场中的付费版本，是作者作为著作权人在本仓库许可之外另行授予的授权；使用者在该市场的购买行为，不改变本仓库源码的非商用许可范围。除上述市场版本外，任何对本项目的商业使用，均须事先取得作者书面同意。

## 它解决什么问题

让 AI 助手在本地工作区通过 `uv` 建立由它自己维护的 Python 隔离环境，并写好给 AI 看的项目约定 `AGENTS.md`，使不熟悉命令行的用户用中文对话即可跑通第一个依赖第三方库的程序，并拿到可核对的结果。

- 检查并安装 `uv` 到个人主目录，不改动系统 Python
- 在当前工作区建立 `.venv` 隔离环境与 `pyproject.toml`
- 按需配置国内 PyPI 镜像（清华 / 阿里云）
- 生成 `AGENTS.md` 三条项目约定，按需生成 `.gitignore`
- 用目录后缀统计脚本 + CSV + 离线 HTML 条形图做端到端验收
- 解释工作区四类文件各自职责

明确不做：系统 Python 改动、cron / OpenCode Server / 三层记忆等进阶配置、真实密钥管理、教学上架流程。

## 两个发行版

本仓库提供同一技能内核的两种发行方式，差异与取舍见 `EDITIONS.md`：

| 发行版 | 授权 | WorkBuddy 收费模式 | 适用 |
|---|---|---|---|
| 免费开源版 | PolyForm NC 1.0.0（本仓库许可） | 免费 | 个人学习、非商业使用 |
| 1 元付费版 | 作者另行授权（市场购买者） | 一次性买断 1 元 | 需商业使用授权或希望支持作者 |

两个发行版的技能正文与脚本完全相同，不存在「审核特供版本」；差异只在授权范围与上架收费设置。

## 安装方式

把本仓库的 GitHub 地址交给任意 coding agent，让它按本 README「安装方式」安装，只暴露一个根技能 `coding-env-uv-setup`；私有配置与本地路径留在本地 overlay，不进入公开仓库。

源码仓库是唯一维护入口，各 Agent 的安装入口指向它或由它同步，不分别修改安装副本。

**Kimi Code（用户级，适用于所有项目）**：在仓库根目录执行以下命令。操作会写入工作区以外的用户主目录，与技能硬边界「不写工作区以外的文件」冲突，**须由你明确确认后执行**；目标已存在时先核对，不覆盖。技能目录名以对应客户端文档为准，未在本仓库实测。

```bash
mkdir -p "$HOME/.agents/skills"
if [ -e "$HOME/.agents/skills/coding-env-uv-setup" ]; then
  echo "目标已存在，停止并先核对，不覆盖"
else
  ln -s "$(pwd)/coding-env-uv-setup" "$HOME/.agents/skills/coding-env-uv-setup"
fi
```

多 Agent 共用本机安装时，也可把该链接指向已同步的 WorkBuddy 技能目录，避免增加安装副本。

**WorkBuddy**：将 `coding-env-uv-setup/` 复制到 `~/.workbuddy/skills/`，或导入打包好的 zip；目录名以对应客户端文档为准，未在本仓库实测。以下操作会写入用户主目录，**须由你明确确认后执行**；目标已存在时先核对，不覆盖。在仓库根目录更新后核对安装版与源码版一致：

```bash
diff -rq coding-env-uv-setup "$HOME/.workbuddy/skills/coding-env-uv-setup"
```

**WorkBuddy Code 与桌面内置 CLI**：以下操作同样会写入用户主目录，**须由你明确确认后执行**；目标已存在时先核对，不覆盖。技能目录名以对应客户端文档为准，未在本仓库实测。

```bash
mkdir -p "$HOME/.codebuddy/skills"
if [ -e "$HOME/.codebuddy/skills/coding-env-uv-setup" ]; then
  echo "目标已存在，停止并先核对，不覆盖"
else
  ln -s "$HOME/.workbuddy/skills/coding-env-uv-setup" "$HOME/.codebuddy/skills/coding-env-uv-setup"
fi
```

`context-infrastructure` 的安装协议与登记文件由另一仓库提供，不在本仓库范围内。

## 目录结构

```
coding-env-setup-skill/
├── README.md             本文件
├── LICENSE               PolyForm Noncommercial License 1.0.0 官方全文
├── NOTICE.md             中文非商用许可声明（随发行包分发）
├── EDITIONS.md           免费开源版 vs 1 元付费版对比
├── CHANGELOG.md          版本记录
├── LICENSE-MARKET-PAID.md 市场付费版授权草案（确认前不得提交付费版）
├── coding-env-uv-setup/  技能包（仅此目录进 zip）
│   ├── SKILL.md
│   ├── references/       workspace-files.md、troubleshooting.md
│   ├── scripts/          check_env.py、verify_setup.py、scan_dir_stats.py、render_stats_html.py
│   └── templates/        AGENTS.md、gitignore.template、uv-mirror.toml
├── examples/             fixture/ 合成样例与 output/ 脚本真实输出基线
└── tools/                打包、市场字段校验、脱敏扫描、自测脚本（不进 zip）
```

## 校验与打包

```bash
# 1. 仓库内校验（脚本仅用标准库；E2E 另需 uv 与网络）
python3 tools/check_market_fields.py coding-env-uv-setup
python3 tools/privacy_scan.py --forbid "<需要禁止出现的个人标识>" coding-env-uv-setup .
tools/run_selftest.sh
tools/run_privacy_selftest.sh
tools/run_degradation_tests.sh
tools/run_e2e.sh

# 2. 本机内置 quick_validate.py 校验（需已安装 WorkBuddy）
CREATOR="$(dirname "$(find "${WORKBUDDY_CONFIG_DIR:-$HOME/.workbuddy}/plugins/cache/workbuddy-builtin/skill-skill-creator" -name quick_validate.py 2>/dev/null | head -n 1)")"
if [ -n "$CREATOR" ]; then python3 "$CREATOR/quick_validate.py" coding-env-uv-setup; else echo "未安装 WorkBuddy，跳过本机校验"; fi

# 3. 生成四个发行包（免费/付费 × flat/wrapped）
python3 tools/build_zip.py coding-env-uv-setup dist --layout flat --name coding-env-uv-setup-free --extra-file LICENSE --extra-file NOTICE.md
python3 tools/build_zip.py coding-env-uv-setup dist --layout wrapped --name coding-env-uv-setup-free-wrapped --extra-file LICENSE --extra-file NOTICE.md
python3 tools/build_zip.py coding-env-uv-setup dist --layout flat --name coding-env-uv-setup-paid-1cny --extra-file LICENSE --extra-file LICENSE-MARKET-PAID.md
python3 tools/build_zip.py coding-env-uv-setup dist --layout wrapped --name coding-env-uv-setup-paid-1cny-wrapped --extra-file LICENSE --extra-file LICENSE-MARKET-PAID.md

# 4. 包内容与脱敏复核
python3 tools/privacy_scan.py --forbid "<需要禁止出现的个人标识>" dist
for z in dist/*.zip; do unzip -l "$z" | head -n 20; done
```

zip 顶层结构存在两种口径：开放平台社区实测要求顶层直接是 `SKILL.md`（`flat`），客户端「导入个人技能」与本机 `package_skill.py` 要求带一层同名目录（`wrapped`）。先用 `flat` 上传，若报解析失败再改 `--layout wrapped`，以平台实时报错为准。

## 示例输出与核对方法

`examples/output/` 中的 CSV 与 HTML 均由 `examples/fixture/` 真实运行生成，并与 `tools/run_selftest.sh` 逐字节比对。README 与审核表单中涉及的数字一律取自该基线，不手工编造。

核对环境是否配好：运行 `python3 coding-env-uv-setup/scripts/check_env.py --workspace <目标目录>` 保存基线 JSON；完成配置后用同一个系统 `python3` 运行 `python3 coding-env-uv-setup/scripts/verify_setup.py --workspace <目标目录> --baseline <基线JSON> --dir <被扫描目录> --csv <统计CSV>` 查看 A1–A5 判定（A5 会与目录真实后缀统计逐行比对）。

## 平台与范围说明

首轮仅针对 macOS 验证；Windows / Linux 的路径与命令差异未实测，不声明支持。跨客户端自然语言冷启动的实测声明未在本仓库验证，本仓库仅声明 macOS 下已实测的本地门禁与端到端验收。

`context-infrastructure` 的三层记忆、cron 与 OpenCode Server 属于另一套可选进阶体系，不在本技能范围内。
