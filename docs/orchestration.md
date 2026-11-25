# 批次配置与断点续训

## 配置真实实验

发布包带一个或多个 `configs/batches/*.json` 清单。每个清单在启动前固定。每项引用实际存在的训练入口和配置，例如下列格式。用团队实际的权重与划分版本替换示例中的值。

```json
[
  {
    "experiment_id": "E01",
    "entrypoint": "src/omnieeg/training/train.py",
    "config_path": "configs/experiments/cbramod.yaml",
    "backbone": "CBraMod",
    "pretrained_weight_version": "<已核验的权重版本>",
    "dataset": "disease_01",
    "dataset_version": "<数据发布版本>",
    "split_version": "<被试划分版本>",
    "random_seed": 42,
    "gpus": 1
  }
]
```

`gpus` 可填 1 或 2，省略时为 1。两个单卡任务可并行，双卡任务通过 `torchrun` 独占两张卡。双卡训练入口需使用 DDP，并由 rank 0 写产物。训练入口接受 `--config`、`--output-dir`、`--seed`，续训时还会传入 `--resume-from`。训练负责按配置读取正确的权重和被试划分、保存可恢复优化器和步数的 `checkpoints/last.pt`，并写入含 `validation_bacc` 的 `metrics.json`（取值 0–1）。checkpoint 建议先写临时文件再原子替换。

## 回执与续训

调度器按成员、代码版本和实验配置生成稳定 Run ID，也接受清单中的显式 `run_id`。每次运行写独立的 `run.json`、配置快照和尝试日志。每个输出根目录复用一份已校验的源 ZIP。某项失败会记录原因并继续其他任务，批次有失败时以非零状态退出。

在原输出目录用同一快照重跑批次即可续训。跨 TI-ONE 任务先把上一任务保存的 `_source/` 和运行目录从 COS 恢复至新的输出根目录。调度器略过已成功项，有 `last.pt` 的中断项继续执行。缺少可恢复 checkpoint 的失败项保留原记录，从头重跑须给该项新 Run ID。相同输出根目录只启动一个调度器。

## 下一次真实训练验证 COS

在下一次真实训练运行期间，通过 COSBrowser 发布一个不同 commit 的 ZIP 到同一成员前缀，记录上传完成的对象键和时间。调度器默认每 15 秒观察当前 ZIP 所在目录，批次结束时保存 `cos_visibility_*.json`。如果挂载布局不同，启动时用 `--probe-cos-dir` 指定实际可读的 COS 目录。将观测记录与上传完成时间对照。未见新文件时，先确认上传完成早于最后一次检查。

探测只观察文件名，已启动的批次始终使用其固定 ZIP 和预定任务。批次完成即退出。动态追加待组委会明确允许后再实现。
