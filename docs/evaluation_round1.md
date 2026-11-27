# 第一轮冻结骨干 Benchmark

本期汇总覆盖 17 个模型和 13 个任务。221 个组合中，192 个成功、27 个因兼容性跳过、2 个训练失败。本期暂缓 `stimulus_02`，该任务在逐任务 CSV 中标记为未安排。
图中分数来自公开训练集的被试级内部验证。共同任务为 `disease_01`、`sleep_01`、`sleep_02`。

![17 个模型的逐任务平衡准确率、共同任务均值和覆盖范围](figures/round1/frozen_linear_probe.png)

**图 1　冻结 EEG 骨干的内部验证。** a，模型 × 任务 bACC，以百分数显示，× 表示静态不兼容，! 表示训练失败。b，三个星号任务等权平均，行按此值排序。c，完成任务数，满覆盖为本期 13 个任务。各单元格采用单一随机种子、同一被试划分的最佳验证 epoch。

[PDF 矢量图](figures/round1/frozen_linear_probe.pdf) · [可编辑 SVG](figures/round1/frozen_linear_probe.svg) · [逐任务源数据](tables/round1_validation_scores.csv) · [模型汇总](tables/round1_model_summary.csv)

## 结果摘要

- 三个共同任务的前三名为 Uni-DMFM Base（70.11%）、EEGPT（69.87%）、CBraMod（68.62%）。两项共同任务属于睡眠赛道。各模型覆盖任务数不同，全已完成任务均值保留在 CSV。
- CBraMod 改用 baseline2 后，共同任务均值从 61.30% 升至 68.62%，提升 7.32 个百分点，排名从第 13 升至第 3。在新旧均有成绩的 11 项上，等权均值从 43.48% 升至 48.82%，其中 `stimulus_01` 下降 11.02 个百分点。完成 11/13 项。`emotion_01` 和 `reliability_02` 在固定特征布局检查时失败。
- Uni-DMFM Base 和 SeeEEG / DINOv3 各完成 13/13。`stimulus_01` 有 3 个模型完成。

| 排名 | 模型 | 共同任务均值 bACC | 已完成任务 | 特征精度 |
| ---: | --- | ---: | ---: | --- |
| 1 | Uni-DMFM Base | 70.11% | 13/13 | FP32 |
| 2 | EEGPT | 69.87% | 10/13 | FP32 |
| 3 | CBraMod | 68.62% | 11/13 | FP32 |
| 4 | LaBraM Atom-L* | 68.12% | 12/13 | FP32 |
| 5 | NeuroLM | 66.62% | 12/13 | FP32 |
| 6 | LaBraM Base | 66.09% | 12/13 | FP32 |
| 7 | BrainOmni | 65.63% | 12/13 | FP32 |
| 8 | DIVER-1 | 64.60% | 12/13 | FP32 |
| 9 | BrainCodes | 63.78% | 12/13 | FP32 |
| 10 | LEAD | 62.54% | 12/13 | FP32 |
| 11 | ST-EEGFormer Small | 61.56% | 12/13 | FP32 |
| 12 | REVE Base | 61.53% | 12/13 | BF16 |
| 13 | CodeBrain | 61.43% | 4/13 | FP32 |
| 14 | LUNA Base | 58.39% | 12/13 | FP32 |
| 15 | LEAF | 50.73% | 9/13 | FP32 |
| 16 | SeeEEG / DINOv3 | 49.43% | 13/13 | FP32 |
| 17 | ERP-FM | 49.39% | 12/13 | FP32 |

## 评测与核对口径

- 采用公开训练集 subject80-v2-seed42 被试划分。原有各任务已核对对应结果的 Split SHA-256、Lance 版本、标签顺序和训练／验证窗口数。LUNA Base 和 DIVER-1 与频谱分支同任务运行的 Split SHA-256 一致，与已发布基线表的 Split ID、窗口数和类别数一致。
- 固定预训练骨干，仅训练线性头。CBraMod 的当前结果来自 2026-11-27 的 baseline2 批次，将按通道和时间块排列的 patch tokens 展平为特征。其余模型使用第一轮 baseline 读出。共同训练设置为 10 epoch、AdamW、lr 0.001、weight decay 0.0001、head batch size 256、seed 42。REVE Base 的骨干使用 BF16，其余为 FP32。
- CBraMod 的 13 项运行与本批划分审计的 Split SHA-256 一致，训练／验证窗口数也与原榜单一致。11 项成功运行的摘要、指标、运行记录和最佳 checkpoint 共核对 44 个 SHA-256。原始批次和逐样本信息留在原位置。
- 结果为一次内部验证，最佳 epoch 在同一验证集上选择。正式隐藏测试由组委会评测。

[频谱单支与融合对照](evaluation_spectral_fusion.md) · [电极与模型适配](electrodes.md)
