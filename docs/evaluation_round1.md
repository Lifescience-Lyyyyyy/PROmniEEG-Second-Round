# 第一轮冻结骨干 Benchmark

17 个模型覆盖 13 个任务。221 个组合中，169 个成功、40 个经筛查跳过、12 个训练失败。`stimulus_02` 在逐任务 CSV 中标为未安排。
本次用 13 个模型的 baseline2 更新榜单。每个任务内按 bACC 从高到低排名，并列取平均名次。每个模型对成功任务的名次等权取平均，平均 rank 越低越好。

![17 个模型的逐任务平衡准确率、平均名次和覆盖范围](figures/round1/frozen_linear_probe.png)

**图 1　冻结 EEG 骨干的内部验证。** a，逐任务 bACC。× 表示筛查跳过，! 表示训练失败。b，各模型在成功任务上的平均 rank。c，完成任务数，满覆盖为 13。各模型参与排名的任务及任务内参评模型数可能不同。成绩取固定被试划分、单一随机种子下最佳验证 epoch。

[PDF 矢量图](figures/round1/frozen_linear_probe.pdf) · [可编辑 SVG](figures/round1/frozen_linear_probe.svg) · [逐任务源数据](tables/round1_validation_scores.csv) · [模型汇总](tables/round1_model_summary.csv)

## 结果摘要

- 平均 rank 前三为 DIVER-1（3.12，8/13 项）、LaBraM Atom-L*（3.88，8/13 项）、CodeBrain（4.00，3/13 项）。
- 这 13 个模型的新版批次有 122 项成功、37 项跳过、10 项失败。Uni-DMFM Base、LaBraM Atom-L*、DIVER-1、ERP-FM、EEGPT 的 `sleep_01` 和 `sleep_02` 均记录 `exit -9`。
- 新旧读出均有成绩的 122 个模型与任务组合中，92 项提升，29 项下降，1 项持平，等权均值变化 +4.06 个百分点。

| 排名 | 模型 | 平均 rank | 已完成任务 | 读出 | 特征精度 |
| ---: | --- | ---: | ---: | --- | --- |
| 1 | DIVER-1 | 3.12 | 8/13 | baseline2 | FP32 |
| 2 | LaBraM Atom-L* | 3.88 | 8/13 | baseline2 | FP32 |
| 3 | CodeBrain | 4.00 | 3/13 | baseline2 | FP32 |
| 4 | Uni-DMFM Base | 4.83 | 9/13 | baseline2 | FP32 |
| 5 | CBraMod | 5.09 | 11/13 | baseline2 | FP32 |
| 6 | BrainCodes | 5.10 | 10/13 | baseline2 | FP32 |
| 7 | LEAD | 5.40 | 10/13 | baseline2 | FP32 |
| 8 | BrainOmni | 6.83 | 12/13 | baseline | FP32 |
| 9 | ERP-FM | 7.75 | 8/13 | baseline2 | FP32 |
| 10 | NeuroLM | 7.83 | 12/13 | baseline | FP32 |
| 11 | EEGPT | 8.75 | 8/13 | baseline2 | FP32 |
| 12 | LUNA Base | 9.04 | 12/13 | baseline2 | FP32 |
| 13 | SeeEEG / DINOv3 | 9.27 | 13/13 | baseline2 | FP32 |
| 14 | LEAF | 9.89 | 9/13 | baseline2 | FP32 |
| 15 | REVE Base | 10.29 | 12/13 | baseline | BF16 |
| 16 | LaBraM Base | 10.88 | 12/13 | baseline2 | FP32 |
| 17 | ST-EEGFormer Small | 11.12 | 12/13 | baseline2 | FP32 |

## 评测与核对口径

- 使用公开训练集 subject80-v2-seed42 被试划分。新批次同任务的 Split SHA-256 和标签顺序一致，训练与验证窗口数及类数与原榜单一致。
- 固定预训练骨干，仅训练线性头。CBraMod 和本次 13 个模型使用 baseline2，BrainOmni、NeuroLM、REVE Base 使用 baseline。共同设置为 10 epoch、AdamW、lr 0.001、weight decay 0.0001、head batch size 256、seed 42。
- 新批次成功运行的摘要、指标、运行记录和最佳 checkpoint 共核对 488 个 SHA-256。SeeEEG / DINOv3 使用续跑后的成功回执。
- 分数来自内部验证，最佳 epoch 在同一验证集上选择。正式隐藏测试由组委会评测。

[频谱单支与融合对照](evaluation_spectral_fusion.md) · [电极与模型适配](electrodes.md)
