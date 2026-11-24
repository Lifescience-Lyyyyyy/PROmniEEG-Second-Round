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

## 项目结构

| 路径 | 用途 |
| --- | --- |
| `src/omnieeg/` | 研究代码软件包。数据接入、backbones、heads、training、evaluation 和 utils 随实现加入，当前 Planned。 |
| `configs/` | 已审阅的 dataset、model、experiment 配置，详见 [配置约定](../configs/README.md)。 |
| `scripts/` | 环境检查、Lance 检查、数据报告及代码发布。 |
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
