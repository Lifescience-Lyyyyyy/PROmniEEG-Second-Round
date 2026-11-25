# OmniEEG Benchmark

在仓库根目录或 `复赛code/` 下运行。TI-ONE 默认读取 `/opt/ml/input/data` 和 `/opt/ml/input/metadata`。使用比赛镜像的 PyTorch、Lance 和 TensorBoard。训练、评测与官方校验需要原版 `public_evaluation` 1.0.0-rc8，把它挂到 `/opt/ml/code/official/public_evaluation`，或通过 `--official-dir` 指定。

## 数据自检

```bash
python -m benchmark check-data --dataset all
python -m benchmark prepare-splits --seed 42
```

自检汇总 14 个任务的形状、信号质量、类别与被试统计，并对比 0、2、4、8 个 worker 的吞吐与内存。划分按被试分组，目标 80:20，报告实际比例。覆盖不足的任务会报错。报告和划分保存在 `/opt/ml/output/benchmark/`，划分、特征缓存与训练产物留在比赛环境。

## 接入和训练模型

在 `models/<模型名>/adapter.py` 提供 `load_adapter(model_dir, task, device, config, weights)`。返回对象提供以下成员。

- `backbone` 是 PyTorch 模型，由引擎冻结并切到 eval 模式。
- `preprocess(batch, config)` 负责模型专属预处理。输入提供 `eeg`、`channel_names`、`channel_mask`、`time_mask`、`sampling_rate`、`valid_length` 和 `shape`。用两个 mask 排除补齐值。
- `extract_features(model_inputs, pooling=...)` 返回有限的浮点 `[B,D]` 特征。

```bash
python -m benchmark train --model your_model --method linear_probe --dataset motor_02 \
  --weights /已授权路径/backbone.pt --device cuda:0
```

统一使用预先生成的划分。提取特征后只训练一个线性层。权重、划分、代码或预处理配置变化会使用新缓存。训练保存 `best_head.pt`、`last_head.pt` 和显式请求的 epoch 权重。用于评测时，由模型自己的 `predict.py` 加载骨干和线性头。

## 评测已有权重

模型目录提供官方格式的 `predict.py`。入口为 `load_model(model_dir, task_info, device)` 和 `predict(runtime, batch)`，其中 `model_dir` 是模型的 `checkpoints/`。预测输入只有 `eeg`（Float32 `[B,C,T]`）与 `channel_names`，输出为有限的 `[B,K]` 分数，列顺序遵循官方 `label_values`。Python 文件读取会核对选中的权重。使用原生加载器时，通过 `benchmark_checkpoint_path(runtime)` 返回实际读取的权重路径。

```bash
MODEL=/已授权路径/model
python -m benchmark evaluate --model-dir "$MODEL" --dataset all --device cuda:0
python -m benchmark evaluate --model-dir "$MODEL" --dataset motor_02 --checkpoint checkpoints/epoch30.pt
python -m benchmark evaluate --model-dir "$MODEL" --dataset all --manifest /已授权路径/selection.json
python -m benchmark compare --model-dir "$MODEL" --dataset motor_02 --checkpoints checkpoints/a.pt checkpoints/b.pt
python -m benchmark validate --model-dir "$MODEL"
```

默认从模型的任务配置选权重。映射文件示例 `{"tasks":{"motor_02":{"checkpoint":"checkpoints/a.pt"}}}`。指定非默认权重时，模型应从 `model_config.json` 的 `tasks.<任务>.checkpoint` 读取路径。评测使用临时副本。加 `--check-batches` 校验批大小 1、13 与顺序。内部评测使用验证折，按实际形状分组推理，避免给 Predictor 增加 padding。官方接口校验使用原版工具和 toy 数据。

## 查看结果

```bash
tensorboard --logdir /opt/ml/summary/benchmark
python -m benchmark summarize > /opt/ml/output/benchmark/summary.csv
```

每次运行有独立 Run ID、配置、指标、日志和权重 SHA-256。使用发布包时，启动命令同时记录 Git commit 和发布包 SHA-256。用同一任务、数据版本、划分、协议和模式比较 bACC。候选权重的最佳映射在 `sweeps/<run_id>/checkpoint_selection.json`，可用于后续内部评测。
