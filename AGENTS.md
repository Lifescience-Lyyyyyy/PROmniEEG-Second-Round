# OmniEEG Challenge · Team 22

本仓库维护复赛的数据接入、预训练骨干 Benchmark、实验追溯和可复现提交。先读 [README](README.md)、[比赛规则](docs/competition_rules.md)、[数据概览](docs/data_overview.md)、[项目状态](docs/project_status.md)、[实验登记](experiments/README.md)及[批次调度](docs/orchestration.md)，再检查拟更改模块和现有测试。

## 开发与运行

- Windows 保留 Codex 与桌面工具。开发和测试通过默认 WSL2，在对应 Linux 路径执行。
- GitHub 为正式代码来源，`main` 是唯一长期分支。开始前检查工作区并快进同步远程 `main`。日常工作直接在 `main` 提交。仅高风险重构或确需隔离时使用临时分支，合并后可清理。删除远程分支须确认已合并并取得用户批准。
- 多 Agent 按模块分工，避免同时编辑同一文件。提交前测试、检查 diff 和暂存区，并写清提交目的。冲突时保留队友改动，禁止 force push、擅自重写 Git 历史或覆盖现有工作。
- 使用 TI-ONE 任务式建模。数据和 Metadata 分别只读挂载到 `/opt/ml/input/data` 和 `/opt/ml/input/metadata`。代码为 `/opt/ml/code`，输出为 `/opt/ml/output`。已验证 Python 3.12.3、PyTorch 2.7.1+cu128、CUDA 12.8、PyLance 11.0.0 和最多双 H20。
- 用已推送 commit 生成不可变代码包，校验 ZIP SHA-256。权限受限时使用既有授权路径。禁止开发机、云端修改正式源码及擅自启动云任务。

## 数据与评测

- 真实 EEG、逐条 Metadata、被试与样本 ID、划分文件、未经许可的汇总与图表、权重、日志和密钥仅放在获准环境。私有 GitHub 同样在比赛数据环境之外。
- 分开记录事实、结构推算与待确认项。禁止用匿名任务特征识别来源。保持每个任务的 label_values 顺序、预处理证据和评测边界。
- 在公共训练数据上做被试级划分，所有拟合、特征选择和调参限定在允许的数据中。禁止使用隐藏测试集训练、归一化、对齐、自适应或调参。禁止将被试 ID、样本 ID 或 API 未提供的字段作为推理特征。
- 保持正式 bACC 等评测定义与官方口径一致。官方评测包只读使用。Toy 分数只记录为接口证据。

## 可复现性

- 每次运行记录实验与运行 ID、完整 Git commit、源 ZIP SHA-256、配置快照、权重版本、数据与划分版本、随机种子以及状态、指标和 checkpoint 路径。保留镜像、权重来源和权重 SHA-256。模型、策略、LoRA、超参数和消融差异通过配置管理。区分 Planned、已验证和失败状态。
- 按已核验的代码包和固定批次清单运行有限任务。使用 Git Tag 记录已完成的研究里程碑。
- 保留历史实验与失败证据。每个新任务完成后更新项目状态及相关实验记录。禁止覆盖旧 run 或填写推测分数。
