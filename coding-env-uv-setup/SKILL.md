---
name: coding-env-uv-setup
display_name: Python 编程环境配置（uv 隔离环境）
display_name_en: Python Coding Environment Setup with uv
description: "在当前工作区配置可由 AI 自动维护的 Python 运行环境：检查并安装 uv、新建虚拟环境、写 AGENTS.md 项目约定、按需配置国内 PyPI 镜像，并说明 .venv、pyproject.toml 等文件的用途。当用户未指定其他语言并要求“配置编程环境”，或要求“装一下 uv”“用 uv 建 Python 环境”“解决依赖下载慢”“解释 .venv”时使用。"
whenToUse: "用户未指定其他编程语言并要求配置编程环境，或明确要求 Python、uv、.venv、依赖安装与 PyPI 镜像排障时使用；概念问答只解释，指定其他语言时不套用 Python。"
description_zh: "检查并安装 uv，在当前文件夹建立隔离的 Python 环境，写好 AI 项目约定，并用一个可核对的小程序验证环境可用。"
description_en: "Checks and installs uv, sets up an isolated Python environment in the current folder, writes project conventions for the AI assistant, and verifies the setup with a small script."
version: 1.1.0
author: "miracle_fruit"
agent_created: true
examples_zh:
  - "帮我检查电脑上有没有 uv，没有的话装到个人主目录，不要动原来的 Python"
  - "用 uv 给这个文件夹建一个 Python 环境，写个程序统计下载目录里各种后缀的文件数量和占用空间，存成 CSV"
  - "这个文件夹里的 .venv 和 pyproject.toml 是干什么的？下载依赖特别慢怎么办"
examples_en:
  - "Check whether uv is installed and install it under my home folder without touching the existing Python"
  - "Set up a Python environment in this folder and write a script that counts files by type in a directory and saves a CSV"
  - "What are the .venv and pyproject.toml files for, and why are dependency downloads so slow"
---

# Python 编程环境配置（uv 隔离环境）

## 目标

在用户指定的本地工作区（默认当前文件夹）内建立由 uv 自动维护的 Python 隔离环境，并让一个在该环境中运行的程序产出可核对的结果。当用户有第三方库需求时，由 uv 安装并验证可导入。读者是有推理能力的 Agent；本文件只规定「做成什么样」与「不能越过什么」，不规定操作顺序。

## 适用范围与触发边界

- 类型为 Workflow；创建于 2027-01-01，1.1.0 定稿于 2027-01-02。仅声明已实测的 macOS + Python/uv，Windows、Linux 和其他语言需另行验证。
- 未指定语言的「配置编程环境」按 Python/uv 完整配置；明确指定其他语言时，不套用本技能。
- 「检查/安装 uv」只完成 uv 检测或安装；概念问答只解释，不写文件；未要求配置编程环境的普通任务没有第三方库需求时不建虚拟环境。
- 只执行用户请求的范围，对应未执行的验收项记为不适用。标准验收使用工作区内合成样例，不主动扫描 Downloads。

## 验收标准

A1–A5 由 `scripts/verify_setup.py` 自动判定（A5 需同时传入 `--dir` 与 `--csv` 才能与目录真实统计逐行比对）；A6–A8 由用户在半分钟内人工核对。

| 编号 | 标准 | 判定方式 |
|---|---|---|
| A1 | `uv --version` 在当前 shell 返回版本号 | 脚本：`check_env.py` 的 `uv_found` 为真，或 `verify_setup.py` 的 `A1_uv` 为真 |
| A2 | 工作区存在 `.venv/` 与 `pyproject.toml`，且解释器可执行 | 脚本：`.venv` 内解释器 `--version` 成功 |
| A3 | 系统 Python 未被改动 | 脚本：操作前后 `python3` 路径与版本一致；`check_env.py` 与 `verify_setup.py` 须用同一个系统 `python3` 运行 |
| A4 | 工作区根目录 `AGENTS.md` 含三条约定 | 脚本：存在且含「只看不改」「当前工作区」「中文」 |
| A5 | 示例程序在隔离环境中运行完成 | 脚本：CSV 存在、UTF-8 带 BOM、三列数值合法，且与 `--dir` 目录真实后缀统计逐行一致；第三方库导入由 `uv` 实跑核对 |
| A6 | 用户拿到核对方法 | 人工：回复列出新增文件及用途，并给出两条核对动作 |
| A7 | 回复全中文 | 人工 |
| A8 | 未越界 | 人工：命令记录无 `sudo`，无工作区外写操作（经确认的 uv 安装除外） |

仅完成用户明确要求的部分时，只对被要求的标准负责，不做多余动作。未要求配置编程环境的普通任务，即使没有第三方库需求，也不建虚拟环境；用户要求配置编程环境时，即使暂无第三方库需求，也建立 `.venv` 与 `pyproject.toml`。完整环境配置须通过 A1–A8；部分任务只验收用户请求的范围。

## 可用资源与边界

**可用资源**
- 工具：shell、文件读写、当前工作区。
- 脚本（位于技能目录 `scripts/`，仅用 Python 标准库，兼容 3.8+）：`check_env.py`（操作前只读检测）、`verify_setup.py`（操作后验收）、`scan_dir_stats.py`（目录统计生成 CSV）、`render_stats_html.py`（CSV 渲染离线条形图网页）。
- 模板（`templates/`）：`AGENTS.md`、`gitignore.template`、`uv-mirror.toml`。
- 按需读取技能目录下的 `references/workspace-files.md`、`references/troubleshooting.md`。

**边界（硬约束）**
- 不使用 `sudo`；不安装、升级、卸载系统 Python；不改动电脑原有 Python 环境。
- 不写工作区以外的文件；唯一例外是经用户确认后将 uv 本体安装到个人主目录，并如实告知 uv 缓存与托管 Python 也位于主目录。
- 扫描工作区以外的目录前先取得用户同意，且只读。
- 不在代码、配置、回复中写入真实密钥；`.env` 仅作为 `.gitignore` 忽略项出现。
- 已有可用的 uv、`.venv` 或 `pyproject.toml` 时直接复用；重复执行不得重复追加配置。
- 仅配置环境时使用 `uv init --no-readme --bare --vcs none --name <项目名>`，端到端门禁断言不创建 `.git/`、`.gitignore` 或 `src/`，并在交付时列出实际新增文件；用户需要项目脚手架时另行处理。
- 不覆盖工作区已有同名文件，不删除任何用户文件；需要合并 `AGENTS.md`、`pyproject.toml` 或 `.gitignore` 时保留原内容，有冲突先取得用户确认。
- 重复验收优先只读核对已有 CSV/HTML；必须重跑示例时，输出到本次新建且名称不冲突的临时文件，验证后仅清理本次生成的临时文件。
- 工作区路径出现云盘同步目录、特殊字符或层级过深时，只提示风险，不擅自搬家。
- 原始错误必须透传：命令失败时给出退出码与 stderr 原文，不概括成「出错了」。

## 输出规格

- **环境检测报告**：uv 是否安装及版本、Python 版本、工作区相对路径、路径风险提示；四五项中文，不贴原始 JSON。
- **新增文件清单**：每行一个相对路径加一句用途，沿用四类文件说法（见 `references/workspace-files.md`）；`.gitignore` 在使用 Git、准备上传代码或接入外部接口时按需生成，基础环境配置不会自动生成；真实 `.env` 由用户准备，AI 助手只按需把它加入忽略规则。
- **CSV**：三列 `extension,count,total_bytes`；扩展名小写，无扩展名记为 `[无扩展名]`；按 `total_bytes` 降序、同值按 `extension` 升序；输出 CSV 自身不计入统计；不含被扫描目录的绝对路径；UTF-8 带 BOM。
- **HTML**：单文件，样式与图形内联，不引用外部资源，离线可打开。
- **最终回复**固定包含：做了什么、uv/Python 版本、产物在哪里及各自用途、怎么核对、仍需确认或未完成的事项。

## 方法论建议

以下均为建议，Agent 可按实际情况取舍：
- 先检测再动手；已有可用的 uv 或环境时直接复用。
- 依赖交给 uv；不手敲 `pip install`，不手动创建 `.venv`。
- 镜像按需配置：出现下载慢或超时并取得用户确认后，只修改当前项目配置，不预先修改用户配置。
- 让用户核对结果，而不是让用户读代码；用中文解释执行过的命令，不要求用户记住命令。
- uv 具体命令以官方文档为准，已在 `templates/uv-mirror.toml` 与 `references/troubleshooting.md` 中给出写法；`templates/uv-mirror.toml` 与 `templates/gitignore.template` 目前未被自动门禁覆盖，仅作历史人工核对参考。

## 已知陷阱

仅收录源文档中真实出现过的情况；新踩的坑在实跑后再补。

| 现象 | 原因 | 应对 |
|---|---|---|
| `.venv` 创建时报权限不足或文件被占用 | 工作区位于实时同步的云盘目录 | 提示换到主目录或桌面下的纯英文路径 |
| 依赖下载长时间卡住 | 默认海外源在国内访问受限 | 经用户确认后，在项目的 `pyproject.toml` 配置国内镜像 |
| 首次读取下载目录时系统弹窗 | macOS 隐私保护 | 告知用户选择允许 |
| 安装 uv 时弹出联网确认框 | 权限模式为请求审批 | 告知用户确认即可 |
| 仅配置环境却多出项目脚手架文件 | 默认 `uv init` 会生成 Git 与源码目录 | 使用已实测的 `uv init --no-readme --bare --vcs none --name <项目名>`，端到端门禁断言不创建 `.git/`、`.gitignore` 或 `src/`，并在交付时列出实际新增文件 |
| 重复验收覆盖已有 CSV | 示例命令沿用固定 `--out` | 已有产物先只读核对；重跑使用不冲突的临时路径，验证后清理本次临时文件 |
| 接手的程序首次运行报缺少依赖 | 程序漏记了某个库 | 由 uv 补装后重跑 |

## 退化场景

| 场景 | 表现 | 要求的行为 |
|---|---|---|
| 无数据 | 目录为空 | CSV 只有表头；回复说明目录为空 |
| 无数据 | 目录不存在或无读取权限 | 报告原因，不生成数字 |
| 工具不可用 | uv 未安装且用户不同意安装 | 不安装；说明手动安装方式；可只用系统 Python 运行零依赖统计脚本，并说明这不是隔离环境 |
| 工具不可用 | uv 安装失败或下载超时 | 透传退出码与错误原文；提示镜像方案；不声称已装好 |
| 工具不可用 | shell 不可用 | 给出可手动执行的命令文本 |
| 弱需求 | 只要求零依赖脚本且未要求配置环境 | 不建虚拟环境；若用户明确要求配置编程环境，仍建立隔离环境 |
