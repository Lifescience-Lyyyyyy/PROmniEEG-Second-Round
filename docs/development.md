# 本地开发

在 Windows 保持 Codex、浏览器与 COSBrowser 可用，通过 WSL2 运行 Python、Git 和测试。Windows 仓库在 WSL 通过 `/mnt/<盘符>/…` 访问。在 WSL 目录开发时，部署目标仍可指向单独的 Windows 目录。

```bash
cd /path/to/PROmniEEG-Second-Round
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -e '.[report]'
python scripts/check_env.py
python -m unittest discover -s tests
```

Phase 0 的部署、JSON 校验和环境检查支持标准库。Matplotlib 用于报告图表，安装 `report` extra 后可运行完整测试。读取官方 Lance 需要 TI-ONE 镜像里的 PyLance。对安装环境、临时输入和模拟数据使用独立目录。

## Main-only 工作流

1. 开发前运行 `git status --short --branch`，确认现有改动归属，再切换到 `main` 并执行 `git pull --ff-only origin main`。出现分叉时先查看本地和远程提交，保留双方工作再整合。
2. 日常开发、修复、文档和 Benchmark 直接使用 `main`。多 Agent 按模块划分，避免并行修改同一文件。高风险重构或需要隔离时可用临时分支，确认合并后可清理本地分支。清理远程分支须另得用户批准。
3. 执行必要测试、检查 `git diff`、暂存区与待推送提交，写明 commit 的变更目的，然后用 `git push origin main` 推送。禁止 force push 和擅自重写历史。

将 Backbone、训练策略、LoRA、超参数和消融项保存在 YAML 或 JSON 配置中，模型实现放到可复用模块。实际运行固定一个完整 commit 和配置快照。提交时可用 Git Tag 记录已验收的里程碑，例如 `v0.1-infrastructure`、`v0.2-data`、`v0.3-benchmark`、`v0.4-backbone-selection`、`v0.5-dante`、`v0.9-submission-rc`、`v1.0-final`。

## 项目结构

| 路径 | 用途 |
| --- | --- |
| `src/omnieeg/` | 研究代码软件包。数据接入、backbones、heads、training、evaluation 和 utils 随实现加入，当前 Planned。 |
| `configs/` | 已审阅的 dataset、model、experiment 配置，详见 [配置约定](../configs/README.md)。 |
| `scripts/` | 环境检查、Lance 检查、数据报告、代码发布和 [有限批次调度](orchestration.md)。 |
| `docs/` | 规则、数据口径、研发、部署和状态文档。 |
| `experiments/` | 实验编号、运行登记和经许可的汇总。 |
| `tests/` | 无真实 EEG 的本地验收。 |
| `third_party/`、`submission/` | 第三方来源记录与最终提交工具的规划。 |
| `local_resources/` | 仅供获准材料本地使用，Git 忽略。 |

## 数据检查和实验边界

`scripts/inspect_omnieeg.py` 在 TI-ONE 从发布目录扫描 `<alias>/dataset.lance` 的 schema 和总行数，从 Metadata 目录统计分片格式。它只输出检查摘要。先确认输入根目录已挂载并选择获准的输出路径：

```bash
python scripts/inspect_omnieeg.py --data-root /opt/ml/input/data \
  --metadata-root /opt/ml/input/metadata --output "$APPROVED_RUN_DIR/profile.json"
```

新报告可配合单独取得的 Metadata review 使用。原件保持在只读挂载中。首次接入后在平台做 ID 对账、去重、真实 shape、掩码和单位检查。固定按被试隔离验证的划分版本，审计类别支持数，拟合统计量只取训练折。划分文件及 ID 不提交到 Git。保留每个任务的 label_values 顺序、通道映射和采样率来源。
