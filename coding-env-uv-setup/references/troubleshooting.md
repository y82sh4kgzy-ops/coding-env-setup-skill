# 环境配置排障参考

按需加载。所有情况均以透传原始错误（退出码与 stderr）为前提，不把失败概括成「出错了」。

## 工作区路径风险

在建立本地工作区之前，建议把文件夹放在个人主目录或桌面上，目录名尽量只用简单英文字母和下划线，例如 `projects/hello_workspace`。

- 避开正在实时同步的云盘文件夹（OneDrive、iCloud、企业网盘等）：`uv` 创建和更新 `.venv/` 时瞬间生成大量小文件，云盘同时扫描并锁住文件容易报权限不足或文件占用。
- 避开层级过深、带特殊字符的临时目录。
- 发现风险时只提示用户，不擅自搬家。

## 国内网络下依赖下载慢或超时

`uv` 默认连接海外官方 PyPI 源，国内访问受限时下载会长时间卡住。只修改当前项目的 `pyproject.toml`，不预先改动用户全局配置：

```toml
[[tool.uv.index]]
name = "tsinghua"
url = "https://pypi.tuna.tsinghua.edu.cn/simple"
default = true
```

阿里云镜像把 `url` 改为 `https://mirrors.aliyun.com/pypi/simple/`。模板见 `templates/uv-mirror.toml`，已在本机 `uv 0.12.5` 实跑核对。

## 权限确认弹窗

- 首次读取受系统隐私保护的下载目录时，macOS 会弹窗询问是否允许访问，告知用户选择「允许」。
- 安装 `uv` 时若权限模式为请求审批，会弹出联网安装确认框，告知用户同意即可；不绕过、不静默重试。
- 不替用户做授权决策，不代申请系统级权限。

## 实跑核对过的 uv 命令

在本机 `uv 0.12.5`、macOS 上核对通过（Windows / Linux 未实测）：

```bash
uv --version
uv init --no-readme --bare --vcs none --name <项目名>
uv venv --python 3.12
uv pip install --python .venv/bin/python <包名>
```

仅配置环境时使用上面的 `--bare --vcs none`，避免默认初始化额外创建 `.git/`、`.python-version`、`src/` 与构建配置；需要完整项目脚手架时再省略这些参数。

`uv` 本体安装到个人主目录；`uv` 的缓存与托管 Python 下载目录也位于用户主目录下，需在交付说明中如实告知。
