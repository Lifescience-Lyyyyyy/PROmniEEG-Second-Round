# OmniEEG Challenge 2026 · Team 22

本仓库支持复赛 7 个赛道、14 个匿名任务的 EEG Foundation Model Benchmark。Phase 0 建立规则索引、数据核验、可复现的实验登记和按 commit 发布的代码包。首轮基线计划从 CBraMod 开始，候选包括 REVE、LaBraM、EEGPT 及经核实符合复赛要求的其他公开权重。

| 文档 | 内容 |
| --- | --- |
| [比赛规则](docs/competition_rules.md) | 提交、Predictor API、训练边界及待答疑条款 |
| [数据概览](docs/data_overview.md) | 在获准环境核验两份检查文件并生成表格和 SVG |
| [研发指南](docs/development.md) | 本地验证、项目结构及被试级划分 |
| [部署指南](docs/deployment.md) | GitHub → 本地部署目录 → COS → TI-ONE |
| [批次调度](docs/orchestration.md) | 固定代码包、批次清单及逐次运行回执 |
| [项目状态](docs/project_status.md) | 已验证事项及开始 E01 前的检查 |
| [实验登记](experiments/README.md) | 实验编号、运行目录和 [注册表](experiments/registry.csv) |
| [Agent 约定](AGENTS.md) | 数据权限、分支工作流及实验可复现性 |

团队日常直接在 `main` 开发和提交。实验通过 YAML 或 JSON 配置管理，每次运行固定完整 commit 和 `source_<commit_sha>.zip` 的 SHA-256。已完成的研究里程碑可建立 Git Tag。

团队使用 TI-ONE 任务式建模。已验证环境记录为 Python 3.12.3、PyTorch 2.7.1+cu128、CUDA 12.8、PyLance 11.0.0，最多 2 × NVIDIA H20。正式输入挂载在 `/opt/ml/input/data` 和 `/opt/ml/input/metadata`，代码与输出分别位于 `/opt/ml/code` 和 `/opt/ml/output`。

[脚本](scripts/)、[研究包](src/omnieeg/)、[配置约定](configs/README.md)、[第三方权重登记说明](third_party/README.md)及[提交包说明](submission/README.md)均从仓库根目录访问。模型、训练和正式数据适配标记为 Planned。真实数据统计和图表按[数据概览](docs/data_overview.md)提供的方式在获准环境生成。
