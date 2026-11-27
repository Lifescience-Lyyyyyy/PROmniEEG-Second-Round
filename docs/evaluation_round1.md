# 第一轮冻结骨干 Benchmark

第一轮汇总含 17 个模型和 14 个任务。222 个已安排的组合中，195 个成功、27 个因兼容性跳过。另有 16 个 stimulus_02 组合未安排。
图中分数来自公开训练集的被试级内部验证。补入 LUNA Base 和 DIVER-1 后，共同任务仍为 disease_01、sleep_01、sleep_02。

![17 个模型的逐任务平衡准确率、共同任务均值和覆盖范围](figures/round1/frozen_linear_probe.png)

**图 1　冻结 EEG 骨干的内部验证。** a，模型 × 任务 bACC，以百分数显示，× 为静态不兼容，横杠为未安排。b，三个星号任务等权平均，行按此值排序。c，完成任务数，满覆盖为 14。各单元格采用单一随机种子、同一被试划分的最佳验证 epoch。

[PDF 矢量图](figures/round1/frozen_linear_probe.pdf) · [可编辑 SVG](figures/round1/frozen_linear_probe.svg) · [逐任务源数据](tables/round1_validation_scores.csv) · [模型汇总](tables/round1_model_summary.csv)

## 结果摘要

- 三个共同任务的前三名为 Uni-DMFM Base（70.11%）、EEGPT（69.87%）、LaBraM Atom-L*（68.12%）。两项共同任务属于睡眠赛道。各模型覆盖任务数不同，全已完成任务均值保留在 CSV。
- DIVER-1 和 LUNA Base 各完成 12 个任务，共同任务均值分别为 64.60% 和 58.39%，排名第 7 和第 14。
- CBraMod 完成 14/14，Uni-DMFM Base 和 SeeEEG / DINOv3 各完成 13/14。stimulus_01 有 3 个模型完成，stimulus_02 只有 CBraMod 完成。

| 排名 | 模型 | 共同任务均值 bACC | 已完成任务 | 特征精度 |
| ---: | --- | ---: | ---: | --- |
| 1 | Uni-DMFM Base | 70.11% | 13/14 | FP32 |
| 2 | EEGPT | 69.87% | 10/14 | FP32 |
| 3 | LaBraM Atom-L* | 68.12% | 12/14 | FP32 |
| 4 | NeuroLM | 66.62% | 12/14 | FP32 |
| 5 | LaBraM Base | 66.09% | 12/14 | FP32 |
| 6 | BrainOmni | 65.63% | 12/14 | FP32 |
| 7 | DIVER-1 | 64.60% | 12/14 | FP32 |
| 8 | BrainCodes | 63.78% | 12/14 | FP32 |
| 9 | LEAD | 62.54% | 12/14 | FP32 |
| 10 | ST-EEGFormer Small | 61.56% | 12/14 | FP32 |
| 11 | REVE Base | 61.53% | 12/14 | BF16 |
| 12 | CodeBrain | 61.43% | 4/14 | FP32 |
| 13 | CBraMod | 61.30% | 14/14 | FP32 |
| 14 | LUNA Base | 58.39% | 12/14 | FP32 |
| 15 | LEAF | 50.73% | 9/14 | FP32 |
| 16 | SeeEEG / DINOv3 | 49.43% | 13/14 | FP32 |
| 17 | ERP-FM | 49.39% | 12/14 | FP32 |

## 评测与核对口径

- 采用公开训练集 subject80-v2-seed42 被试划分。原有各任务已核对对应结果的 Split SHA-256、Lance 版本、标签顺序和训练／验证窗口数。新增两模型与频谱分支同任务运行的 Split SHA-256 一致，与已发布基线表的 Split ID、窗口数和类别数一致。
- 固定预训练骨干，使用 mean pooling 与线性头。共同训练设置为 10 epoch、AdamW、lr 0.001、weight decay 0.0001、head batch size 256、seed 42。REVE Base 的骨干使用 BF16，其余为 FP32。
- 新增 24 项运行的指标、运行记录和摘要共核对 72 个 SHA-256。原始批次和逐样本信息留在原位置。
- 结果为一次内部验证，最佳 epoch 在同一验证集上选择。正式隐藏测试由组委会评测。

[频谱单支与融合对照](evaluation_spectral_fusion.md) · [电极与模型适配](electrodes.md)
