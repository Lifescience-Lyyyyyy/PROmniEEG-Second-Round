# 五骨干的被试划分稳健性

LaBraM Atom-L\* 在两次内部划分上的五任务平均 bACC 均最高（**75.19% → 71.83%**）。加入 DIVER-1、Uni-DMFM Base 和 CBraMod 后，Split43 的逐任务冠军分散到三个骨干。Uni-DMFM Base 在 Split43 的平均 bACC 为 **66.92%**，排名第二。

![五个骨干的 Split42、Split43 逐任务 bACC 及其配对变化](figures/extended_full_ft/five_backbone_splits.png)

**图 1　五任务的内部验证成绩与逐任务配对变化。** 前两面板的红圈按原始精度标记每个任务和等权平均列的最高分。末面板为 Split43 减 Split42，单位为百分点。 [PDF](figures/extended_full_ft/five_backbone_splits.pdf) · [SVG](figures/extended_full_ft/five_backbone_splits.svg) · [逐任务成绩、名次和训练指标](tables/split43_extended_scores.csv)

| 骨干 | Split42 平均 bACC | Split43 平均 bACC | 两划分均值 | 逐任务较低分的均值 | 平均变化（pp） | 平均名次（42 → 43） |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| LaBraM Atom-L\* | **75.19%** | **71.83%** | **73.51%** | **68.94%** | -3.36 | 1.60 → 1.80 |
| Uni-DMFM Base | 60.25% | 66.92% | 63.58% | 59.07% | +6.67 | 3.60 → 2.60 |
| DIVER-1 | 61.04% | 63.86% | 62.45% | 58.54% | +2.82 | 3.40 → 3.20 |
| CBraMod | 61.23% | 63.83% | 62.53% | 60.68% | +2.60 | 3.20 → 3.50 |
| EEGPT | 68.56% | 60.90% | 64.73% | 60.08% | -7.66 | 3.20 → 3.90 |

- **`disease_02` 的第一名换了模型。** Split42 上 EEGPT 以 **84.92%** 领先。Split43 上五个骨干均有提升，Uni-DMFM Base 以 **92.96%** 居首，DIVER-1 以 **90.55%** 排第二。
- **`stimulus_01` 对模型选择和划分都敏感。** LaBraM、EEGPT 和 CBraMod 分别下降 **27.97、40.42、2.77 pp**。DIVER-1 和 Uni-DMFM Base 分别上升 **11.44、20.64 pp**，后者以 **56.27%** 排在 Split43 第一。
- **LaBraM 在 `emotion_01` 和 `motor_02` 两次均领先。** `emotion_01` 约为 **79.25%**，其对第二名 Uni-DMFM Base 的优势从 **10.34** 缩至 **8.76 pp**。在 `motor_02` 上，LaBraM 和 CBraMod 分别稳定在约 **57%** 和 **50%**。两次验证各含两名被试，DIVER-1 则下降 **6.52 pp**。
- **`ssvep_02` 领先组仍高于 80%。** Split43 上 DIVER-1、LaBraM 和 EEGPT 分别为 **83.89%、83.19%、80.97%**。

## 评测口径

新增 **15 组**均完成，复用此前同一 Split43 的 10 组 LaBraM 与 EEGPT 成绩。五个骨干在每个任务上使用同一份 Split43 manifest。训练与验证在划分内部按被试隔离，Split42 和 Split43 的验证被试交集均为零，两侧类别齐全。成绩表中的划分哈希、固定轮次、逐任务名次和历史分数均已交叉核对。

Split42 记录历史最佳验证轮次的 bACC。Split43 从各自公开预训练权重独立开始，训练固定轮次后评分，预算取对应模型和任务的 Split42 最佳轮次。两列差值包含验证被试变化和 checkpoint 选择口径的差异。每个任务等权，逐任务并列取平均名次。汇总回执可核对分数来源及计算，逐样本预测和原始划分不在共享表内。 [原始全量微调报告](evaluation_full_finetuning.md) · [前一批双骨干评估与 LOSO](evaluation_split_robustness.md)

同批次的四个新骨干在另一组共用任务上的结果见 [九骨干筛选](evaluation_new_backbone_screening.md)。
