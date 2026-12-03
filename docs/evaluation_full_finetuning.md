# OmniEEG 五骨干全量微调对比

本页汇总 **5 个骨干、13 种配置、14 个任务，共 182 个内部验证成绩**。纳入 EEGPT、DIVER-1、LaBraM Atom-L*、Uni-DMFM Base 的全量微调与各自的 `baseline2`，以及 CBraMod 现有的四种适配方法和 `baseline2`。

**LaBraM Atom-L\* 全量微调排名第一**。14 个任务的平均 bACC 为 **65.94%**，比自身 `baseline2` 高 **15.68 个百分点**，并在 **8/14** 个任务上领跑。五个骨干全量微调后的平均 bACC 均高于各自的冻结线性基线。

![五个 EEG 骨干的 13 种配置在 14 个任务上的验证 bACC 热图，红圈标出每个任务的最高分、最高平均 bACC 和最低平均名次](figures/full_finetuning/full_finetuning_scores.png)

**图 1　全量微调、冻结适配和各模型基线的内部验证成绩。** 每个方格显示一个任务的 bACC（%），同一骨干的配置相邻。红圈标出 13 种配置中每个任务的最高分、最高平均 bACC 和最低平均名次。右侧的差值列以各骨干自身的 `baseline2` 为参照，单位为百分点。

[PDF 矢量图](figures/full_finetuning/full_finetuning_scores.pdf) · [可编辑 SVG](figures/full_finetuning/full_finetuning_scores.svg) · [182 项逐任务源数据](tables/full_finetuning_validation_scores.csv)

## 全量微调与各自 baseline2 配对比较

| 骨干 | baseline2 | 全量微调 + MLP | 平均变化 | 提升任务 |
| --- | ---: | ---: | ---: | ---: |
| LaBraM Atom-L* | 50.26% | 65.94% | +15.68 pp | 12/14 |
| EEGPT | 51.63% | 60.90% | +9.27 pp | 13/14 |
| DIVER-1 | 50.86% | 59.87% | +9.01 pp | 12/14 |
| Uni-DMFM Base | 48.82% | 58.38% | +9.56 pp | 11/14 |
| CBraMod | 51.11% | 58.23% | +7.12 pp | 12/14 |

## 13 种配置汇总

| 骨干 | 方法 | 平均 bACC | 相对本模型 baseline2 | 平均名次 | 任务第一 | 覆盖 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| LaBraM Atom-L* | Full FT + MLP | **65.94%** | +15.68 pp | **2.86** | 8/14 | 14/14 |
| EEGPT | Full FT + MLP | 60.90% | +9.27 pp | 3.79 | 2/14 | 14/14 |
| DIVER-1 | Full FT + MLP | 59.87% | +9.01 pp | 4.36 | 2/14 | 14/14 |
| Uni-DMFM Base | Full FT + MLP | 58.38% | +9.56 pp | 5.21 | 1/14 | 14/14 |
| CBraMod | Full FT + MLP | 58.23% | +7.12 pp | 5.50 | 0/14 | 14/14 |
| CBraMod | Residual adapter + MLP | 52.88% | +1.77 pp | 7.43 | 0/14 | 14/14 |
| CBraMod | ST attention + MLP | 52.49% | +1.38 pp | 8.36 | 0/14 | 14/14 |
| CBraMod | Frozen MLP | 52.24% | +1.12 pp | 8.50 | 0/14 | 14/14 |
| EEGPT | baseline2 | 51.63% | — | 9.07 | 0/14 | 14/14 |
| CBraMod | baseline2 | 51.11% | — | 8.71 | 0/14 | 14/14 |
| DIVER-1 | baseline2 | 50.86% | — | 8.64 | 0/14 | 14/14 |
| LaBraM Atom-L* | baseline2 | 50.26% | — | 9.50 | 0/14 | 14/14 |
| Uni-DMFM Base | baseline2 | 48.82% | — | 9.07 | 1/14 | 14/14 |

在这 13 种配置中，14 个任务有 13 个由全量微调配置领跑，`stimulus_02` 的最高分来自 Uni-DMFM Base 的 `baseline2`（26.60%）。

## 评测口径

- 所有配置使用公开训练数据的 `subject80-v2-seed42` 被试级划分和单一训练种子 42，报告最佳验证 epoch 的 bACC。平均 bACC 和平均名次对 14 个任务等权计算。逐任务名次在全部 13 种配置间重算，并列取平均名次。红圈和百分点差值均按原始精度计算。
- 四个新增全量微调模型的成绩取自 2026-12-03 提供的批次成绩矩阵（56/56 项）。五个冻结线性基线取自预处理对齐后的冻结骨干榜单，CBraMod 的四种适配方法取自 P0 成绩表。 [冻结骨干榜单](evaluation_round1.md) · [CBraMod P0 对比](evaluation_cbramod_p0.md)
- 全量微调联合更新预训练骨干和 MLP 头，训练最多 50 个 epoch，早停耐心为 10。`baseline2` 冻结骨干并训练线性头 10 个 epoch。相对基线的变化涵盖骨干微调、分类头和训练设置的共同影响。正式隐藏测试由组委会评测。
