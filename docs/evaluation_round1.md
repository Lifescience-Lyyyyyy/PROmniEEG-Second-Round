# 第一轮冻结骨干 Benchmark

本页汇总 **15 个全覆盖模型 × 14 个任务 = 210 组**冻结预训练骨干线性探测的内部验证结果（100% 满覆盖，含 `stimulus_01` 与 `stimulus_02`）。原榜中的 `CodeBrain` 和 `LEAF` 因多任务电极兼容受限、覆盖度过低，已从本轮全覆盖对比中移除。

本轮给出**两套全局排名**：
1. **所有任务平均 bACC 排名**：对各模型在全部 14 个任务上的验证 balanced accuracy（`bACC`）等权取平均，由高到低排序。
2. **所有任务平均 rank 排名**：在每个任务内按 15 个模型的 `bACC` 从高到低排名（并列取平均名次），再对全部 14 个任务的名次等权取平均，平均 rank 越低越好。

![15 个全覆盖模型的逐任务平衡准确率、平均 bACC 排名与平均 rank 排名](figures/round1/frozen_linear_probe.png)

**图 1　冻结 EEG 骨干的内部验证（15 模型 × 14 任务 = 210 组全覆盖）。** a，逐任务验证 `bACC`（%），红框加粗标出每个任务表现最好的模型。b，全部 14 个任务的等权平均 `bACC` 与对应名次。c，全部 14 个任务的逐任务平均 `rank`（1–15，越低越好）与对应名次。成绩取固定被试划分 `subject80-v2-seed42`、单一随机种子（`seed=42`）下最佳验证 epoch。

[PDF 矢量图](figures/round1/frozen_linear_probe.pdf) · [可编辑 SVG](figures/round1/frozen_linear_probe.svg) · [逐任务源数据](tables/round1_validation_scores.csv) · [模型汇总](tables/round1_model_summary.csv)

## 结果摘要（双排名总表）

- **总覆盖**：15 个模型 × 14 个任务共 210 项全部成功（`succeeded`），14 任务全局等权 `bACC` 均值为 **45.80%**。
- **平均 bACC 前三**：`EEGPT`（**51.63%**，平均 rank 5.25 第 5）、`CBraMod`（**51.11%**，平均 rank 4.75 第 2）、`DIVER-1`（**50.86%**，平均 rank 4.57 第 1）。
- **平均 rank 前三**：`DIVER-1`（**4.57**）、`CBraMod`（**4.75**）、`LaBraM Atom-L*`（**4.79**）。
- 完成输入量纲与归一化对齐复核并全量重跑后，`EEGPT`（43.71% → **51.63%**，+7.92 pp）与 `CBraMod`（45.65% → **51.11%**，+5.46 pp）跃升至全榜前二；`REVE Base`（41.15% → **43.85%**，+2.69 pp）与 `ST-EEGFormer Small`（41.50% → **43.79%**，+2.29 pp）同样获得稳定提升。

| 平均 bACC 排名 | 平均 rank 排名 | 模型 | 14 任务平均 bACC | 14 任务平均 rank | 覆盖任务 | 读出 | 特征精度 |
| ---: | ---: | --- | ---: | ---: | ---: | --- | --- |
| 1 | 5 | EEGPT | 51.63% | 5.25 | 14/14 | baseline2 | FP32 |
| 2 | 2 | CBraMod | 51.11% | 4.75 | 14/14 | baseline2 | FP32 |
| 3 | 1 | DIVER-1 | 50.86% | 4.57 | 14/14 | baseline2 | FP32 |
| 4 | 3 | LaBraM Atom-L* | 50.26% | 4.79 | 14/14 | baseline2 | FP32 |
| 5 | 4 | Uni-DMFM Base | 48.82% | 5.07 | 14/14 | baseline2 | FP32 |
| 6 | 6 | BrainCodes | 45.59% | 6.79 | 14/14 | baseline2 | FP32 |
| 7 | 12 | LUNA Base | 44.99% | 9.93 | 14/14 | baseline2 | FP32 |
| 8 | 7 | LEAD | 44.28% | 7.57 | 14/14 | baseline2 | FP32 |
| 9 | 11 | BrainOmni | 44.10% | 9.50 | 14/14 | baseline* | FP32 |
| 10 | 8 | REVE Base | 43.85% | 9.14 | 14/14 | baseline* | BF16 |
| 11 | 9 | ERP-FM | 43.82% | 9.36 | 14/14 | baseline2 | FP32 |
| 12 | 9 | ST-EEGFormer Small | 43.79% | 9.36 | 14/14 | baseline2 | FP32 |
| 13 | 13 | NeuroLM | 43.20% | 10.00 | 14/14 | baseline* | FP32 |
| 14 | 15 | LaBraM Base | 40.88% | 12.07 | 14/14 | baseline2 | FP32 |
| 15 | 14 | SeeEEG / DINOv3 | 39.81% | 11.86 | 14/14 | baseline2 | FP32 |

<small>*注：`BrainOmni`、`NeuroLM` 与 `REVE Base` 的 `baseline` 与 `baseline2` 读出定义等价；`stimulus_01` 与 `stimulus_02` 批次均按统一规则经 `baseline2`（配对电极帽映射：`stimulus_01=biosemi128`，`stimulus_02=GSN-HydroCel-128`，必要时启用最近邻电极适配）跑出全量成绩。*</small>

## 评测与核对口径

- 全部 14 个任务统一使用公开训练集 `subject80-v2-seed42` 被试级划分与一致标签映射，无跨划分泄漏。
- 固定预训练骨干，仅训练线性头：10 epoch、AdamW、lr `0.001`、weight decay `0.0001`、head batch size `256`、`seed=42`。
- 针对全部 15 个模型的冻结输入预处理审计与排查：已对齐 `EEGPT`（`µV → mV`，`×0.001`）、`CBraMod`（`µV / 100`，`×0.01`）、`ST-EEGFormer Small`（`×0.01`）和 `REVE Base`（逐通道 `z-score + clip(-15, 15)`）并对这 4 个模型重跑全部 14 个任务；其余 11 个模型保持各自原生最优输入口径不变。
- 通过磁盘映射（memmap）与分块标准化完成高维展开特征训练，解决了此前 `sleep_01`、`sleep_02`、`emotion_02` 等大特征矩阵的 64 GiB 内存上限触发问题，实现 15 模型 × 14 任务全格跑通。
- 分数来自内部验证，最佳 epoch 在同一验证集上选择；正式隐藏测试由组委会统一评测。

[频谱单支与融合对照](evaluation_spectral_fusion.md) · [电极与模型适配](electrodes.md)
