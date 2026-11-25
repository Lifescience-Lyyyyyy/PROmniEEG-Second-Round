# TI-ONE 有限批次

在一个经授权的 TI-ONE 任务中，用同一个已核验的代码包依次执行固定实验清单。每次实验独立读取配置快照，使用单独输出目录。由 TI-ONE 的任务时限和资源配置约束整个批次。批次启动后清单固定，任务结束时容器退出。暂不使用动态任务追加或常驻 GPU Worker。

## 准备批次

从已推送的完整 Git commit [构建并核验代码包](deployment.md)。将审阅过的 Python 训练入口和 YAML 或 JSON 实验配置加入发布白名单。配置负责选择 Backbone、训练策略、LoRA、超参数及消融项，模型模块实现可复用逻辑。

将批次 JSON 单独保存在获准的队伍存储中，提交任务时固定其路径和 SHA-256。它是一个非空数组，每个元素绑定一个实验运行。以下是一项的示例，实际批次可在数组内加入多个运行：

```json
[
  {
    "experiment_id": "E01",
    "run_id": "E01-20261201T090000Z-seed42",
    "entrypoint": "scripts/train.py",
    "config_path": "configs/experiments/cbramod.yaml",
    "pretrained_weight_version": "<reviewed-checkpoint-version>",
    "dataset": "disease_01",
    "dataset_version": "<public-release-version>",
    "split_version": "<subject-split-version>",
    "random_seed": 42
  }
]
```

示例中的训练入口、配置及版本值须替换为已审阅的实际项。路径均相对于代码包根目录。运行 ID 全批次唯一，实验和运行 ID 可使用英文字母、数字、下划线和连字符。训练入口接受 `--config`、`--output-dir` 及 `--seed`，读取指定配置快照并使用指定种子。训练流程负责使用记录对应的数据、划分和权重版本，将指标写到运行目录的 `metrics.json`，checkpoint 写到 `checkpoints/`。

## 启动与回收

将任务的 COS 输出设为该批次独立的团队前缀，例如 `omnieeg/outputs/batches/<batch_id>/`。以下命令使用发布回执中的完整 SHA、ZIP 对象及独立挂载的批次清单：

```bash
set -eu
commit='<完整 Git commit SHA>'
source_sha256='<代码 ZIP SHA-256>'
batch_sha256='<批次 JSON SHA-256>'
archive="/opt/ml/code/source_${commit}.zip"
batch='/opt/ml/code/batches/<batch_id>.json'
printf '%s  %s\n' "$source_sha256" "$archive" | sha256sum -c -
workdir=$(mktemp -d)
python -m zipfile -e "$archive" "$workdir"
cd "$workdir"
python scripts/check_env.py --tione
python scripts/run_batch.py --batch "$batch" --batch-sha256 "$batch_sha256" \
  --git-commit "$commit" --source-archive-sha256 "$source_sha256"
```

调度脚本在启动任何实验前复核批次哈希、入口、配置、运行 ID 和输出位置，随后逐项运行。同批次内每次运行写入 `/opt/ml/output/<experiment_id>/<run_id>/`。保留配置快照、日志及 `run.json`。回执记录完整 commit、ZIP 和批次 SHA-256、配置及配置哈希、权重和数据版本、种子、状态与产物相对路径。未产生的指标和 checkpoint 路径留空。

某一训练入口失败时，批次继续执行剩余已列出的运行，最终返回非零状态。检查每个 `run.json` 和日志确定失败项。平台强制终止时，`running` 表示回执未写到终态，须结合平台任务状态确认。重跑使用新运行 ID，旧目录保留。按 [实验登记](../experiments/README.md) 汇总获准披露的字段。
