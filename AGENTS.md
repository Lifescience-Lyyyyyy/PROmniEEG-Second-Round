# OmniEEG Challenge · Team 22

开发前读 [README](README.md)、[比赛规则](docs/competition_rules.md)、[部署和操作](docs/deployment.md)与[批次配置](docs/orchestration.md)。

- Windows 保留 Codex、浏览器和 COSBrowser。开发、测试、打包和 Git 命令通过 WSL2 执行。
- `main` 维护稳定成果。开始前查状态，团队同步用 `git pull --ff-only origin main`。三人各自实验无需每次 push，可用本地 commit 发布。在同一文件工作前协调，提交前运行测试和检查 diff。保留队友修改及历史，禁止 force push。
- 按自己的 `code/member_*` 前缀发布。训练绑定完整 commit 和 ZIP SHA-256。保留唯一 Run ID、配置、数据与划分版本、权重版本、种子、日志、bACC 和 checkpoint。
- 代码、已授权的汇总图表和成果可进入团队私库。原始 EEG、输入 JSON、逐样本 Metadata、ID、划分文件、私有配置、日志、权重和凭证留在各自获准的位置。
- 正式数据和 Metadata 保持只读。以被试隔离划分，统计拟合仅用训练折，保持官方标签顺序。禁止使用隐藏测试数据拟合或调参，保持官方评测定义。Toy 仅供接口检查。
- 使用 TI-ONE 任务式建模，按已批准的资源与时限运行有限批次。动态追加任务须获得组委会许可。云端调试改动回到本地代码，发布新快照。
