# 第一轮冻结骨干 Benchmark

17 个模型覆盖 13 个任务。221 个组合中，169 个成功、40 个经筛查跳过、12 个训练失败。`stimulus_02` 在逐任务 CSV 中标为未安排。
本次用 13 个模型的 baseline2 更新榜单。所有模型共同完成的任务为 `disease_01`，榜单按该任务的内部验证 bACC 排序。

![17 个模型的逐任务平衡准确率、共同任务成绩和覆盖范围](figures/round1/frozen_linear_probe.png)

**图 1　冻结 EEG 骨干的内部验证。** a，逐任务 bACC。× 表示筛查跳过，! 表示训练失败。b，星号任务 `disease_01` 的 bACC。c，完成任务数，满覆盖为 13。成绩取固定被试划分、单一随机种子下最佳验证 epoch。

[PDF 矢量图](figures/round1/frozen_linear_probe.pdf) · [可编辑 SVG](figures/round1/frozen_linear_probe.svg) · [逐任务源数据](tables/round1_validation_scores.csv) · [模型汇总](tables/round1_model_summary.csv)

## 结果摘要

- `disease_01` 前三名为 LEAD（74.86%）、DIVER-1（73.35%）、SeeEEG / DINOv3（68.56%）。
- 这 13 个模型的新版批次有 122 项成功、37 项跳过、10 项失败。Uni-DMFM Base、LaBraM Atom-L*、DIVER-1、ERP-FM、EEGPT 的 `sleep_01` 和 `sleep_02` 均记录 `exit -9`。
- 新旧读出均有成绩的 122 个模型与任务组合中，92 项提升，29 项下降，1 项持平，等权均值变化 +4.06 个百分点。

| 排名 | 模型 | disease_01 bACC | 已完成任务 | 读出 | 特征精度 |
| ---: | --- | ---: | ---: | --- | --- |
| 1 | LEAD | 74.86% | 10/13 | baseline2 | FP32 |
| 2 | DIVER-1 | 73.35% | 8/13 | baseline2 | FP32 |
| 3 | SeeEEG / DINOv3 | 68.56% | 13/13 | baseline2 | FP32 |
| 4 | NeuroLM | 67.93% | 12/13 | baseline | FP32 |
| 5 | CodeBrain | 67.84% | 3/13 | baseline2 | FP32 |
| 6 | CBraMod | 66.16% | 11/13 | baseline2 | FP32 |
| 7 | BrainCodes | 65.97% | 10/13 | baseline2 | FP32 |
| 8 | BrainOmni | 65.75% | 12/13 | baseline | FP32 |
| 9 | LaBraM Base | 65.63% | 12/13 | baseline2 | FP32 |
| 10 | EEGPT | 65.29% | 8/13 | baseline2 | FP32 |
| 11 | ERP-FM | 63.35% | 8/13 | baseline2 | FP32 |
| 12 | ST-EEGFormer Small | 62.76% | 12/13 | baseline2 | FP32 |
| 13 | LEAF | 61.47% | 9/13 | baseline2 | FP32 |
| 14 | LaBraM Atom-L* | 60.84% | 8/13 | baseline2 | FP32 |
| 15 | LUNA Base | 60.74% | 12/13 | baseline2 | FP32 |
| 16 | Uni-DMFM Base | 60.61% | 9/13 | baseline2 | FP32 |
| 17 | REVE Base | 55.05% | 12/13 | baseline | BF16 |

## 评测与核对口径

- 使用公开训练集 subject80-v2-seed42 被试划分。新批次同任务的 Split SHA-256 和标签顺序一致，训练与验证窗口数及类数与原榜单一致。
- 固定预训练骨干，仅训练线性头。CBraMod 和本次 13 个模型使用 baseline2，BrainOmni、NeuroLM、REVE Base 使用 baseline。共同设置为 10 epoch、AdamW、lr 0.001、weight decay 0.0001、head batch size 256、seed 42。
- 新批次成功运行的摘要、指标、运行记录和最佳 checkpoint 共核对 488 个 SHA-256。SeeEEG / DINOv3 使用续跑后的成功回执。
- 分数来自内部验证，最佳 epoch 在同一验证集上选择。正式隐藏测试由组委会评测。

[频谱单支与融合对照](evaluation_spectral_fusion.md) · [电极与模型适配](electrodes.md)
