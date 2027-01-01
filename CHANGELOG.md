# 变更记录

## 1.0.2（2027-01-01）

- 三轮独立 Review 修复闭环：
  - `author` 替换为真实开发者昵称 `miracle_fruit`，字段校验拒绝语义占位。
  - 免费发行包附带 `LICENSE` 与 `NOTICE.md`，付费包附带 `LICENSE` 与授权草案（付费版发布前需作者确认，未确认前不提审）。
  - `verify_setup.py` 新增 `--dir`，A5 与目录真实后缀统计逐行比对；`scan_dir_stats.py` 增加顶层目录可读性探测。
  - `privacy_scan.py` 覆盖全文件类型、嵌套 `.env*` 与 zip 条目，支持 `--forbid` 运行时注入，自动排除脚本自身。
  - 统一 A1–A5 判定口径、`.gitignore` 按需生成、退化场景表述，补充 README 四个发行包完整命令与 `--csv`/`--dir` 验收命令。
  - 新增 `tools/run_e2e.sh` 与 `tools/run_degradation_tests.sh`，并附 `examples/output/e2e_verify.json` 实跑证据。

## 1.0.0（2027-01-01）

- 由 LLM Council（5 个订阅额度模型独立出方案、匿名互评、主席纯聚合）选定胜出方案并落地。
- 初始发布：uv 检测与安装、`AGENTS.md` 约定、国内镜像、目录统计 CSV 与离线 HTML 条形图、A1–A8 验收标准与退化场景。
- 提供免费开源版与 1 元付费版两种发行方式与对比说明。
