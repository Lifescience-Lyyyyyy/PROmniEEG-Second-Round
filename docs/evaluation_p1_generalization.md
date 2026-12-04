# LaBraM Atom-L* P1 跨被试泛化与微调对比

在 `stimulus_01` 上，逐层学习率衰减（LLRD）把 Split43 的 bACC 从 **50.03%** 提到 **54.14%**，是八组新训练中唯一超过同任务、同划分历史全量微调的结果。LLRD 在 Split42 上低 **10.52 个百分点**，原始 Full FT 的两划分均值仍最高（**64.01%**）。跨被试 SupCon 在两个任务的四个对比中均低于原始 Full FT。

## 成绩与固定训练预算

![LaBraM 四种微调配置在两个任务与两种划分上的 bACC，逐列最高分以红圈标出](figures/p1_generalization/p1_split_comparison.png)

**图 1｜各方法的内部验证 bACC。** 红圈标出同任务、同划分内的最高分。Split42 取最佳验证轮次，Split43 在对应方法的 Split42 最佳轮次结束后评分一次。Low LR 和 LLRD 仅用于 `stimulus_01`。 [PDF](figures/p1_generalization/p1_split_comparison.pdf) · [SVG](figures/p1_generalization/p1_split_comparison.svg)

| 任务 | 方法 | Split42 bACC | Split43 bACC | 两划分均值 | 两划分较低值 | 选定轮次 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `stimulus_01` | 原始 Full FT | **78.00%** | 50.03% | **64.01%** | 50.03% | 2 |
| `stimulus_01` | 跨被试 SupCon | 68.32% | 36.93% | 52.63% | 36.93% | 3 |
| `stimulus_01` | Low Backbone LR | 72.49% | 46.20% | 59.35% | 46.20% | 32 |
| `stimulus_01` | LLRD | 67.47% | **54.14%** | 60.81% | **54.14%** | 9 |
| `motor_02` | 原始 Full FT | **56.76%** | **57.03%** | **56.89%** | **56.76%** | 5 |
| `motor_02` | 跨被试 SupCon | 55.22% | 56.51% | 55.86% | 55.22% | 12 |

均值对两个划分等权。在 Split42 的历史参照轮次上，`stimulus_01` 第 2 轮的 SupCon、Low LR 和 LLRD 为 **55.74%、61.96%、67.35%**，原始 Full FT 为 **78.00%**。`motor_02` 第 5 轮的 SupCon 为 **54.24%**，原始 Full FT 为 **56.76%**。Split43 只在确认预算结束时评分，因此 LLRD 的 **+4.11 pp** 对应 9 轮与 2 轮的完整配置对比。 [逐运行成绩、等预算对照与用时](tables/p1_generalization_scores.csv) · [两划分汇总](tables/p1_generalization_summary.csv)

## 训练曲线和权重变化

![stimulus_01 Split42 上的验证和训练 bACC、损失和骨干学习率](figures/p1_generalization/p1_stimulus42_dynamics.png)

**图 2｜`stimulus_01` Split42 的训练曲线。** 点标出验证最佳轮次。原始 Full FT 的归档保留了训练损失和验证成绩。新方法的训练 bACC 来自训练时逐批前向记录，学习率取每轮开始时的记录。 [PDF](figures/p1_generalization/p1_stimulus42_dynamics.pdf) · [SVG](figures/p1_generalization/p1_stimulus42_dynamics.svg) · [两任务逐轮指标](tables/p1_training_dynamics.csv)

Low LR 的最佳验证轮次从原始配置的第 2 轮延至第 32 轮，在 Split42 的三种新方法中得分最高，Split43 仍低于原始配置 **3.83 pp**。三种新方法在各自最佳轮次的训练 bACC 均超过 **99.95%**，对应训练与验证间差距为 **27.50–32.53 pp**。训练端很快接近饱和，最高训练分无法预测哪种方法在不同验证被试上占优。

![stimulus_01 两个划分上各方法最佳或固定轮次 checkpoint 的相对权重变化](figures/p1_generalization/p1_stimulus_layer_updates.png)

**图 3｜`stimulus_01` 两个划分的逐层权重变化。** 每个点为所选 checkpoint 相对预训练值的 Frobenius 范数变化比例，纵轴为对数尺度。各方法的 checkpoint 训练轮次见图 1。LLRD 的前六个块平均变化为 **0.054% / 0.101%**（Split42 / Split43），最后六个块为 **1.89% / 2.89%**。 [PDF](figures/p1_generalization/p1_stimulus_layer_updates.pdf) · [SVG](figures/p1_generalization/p1_stimulus_layer_updates.svg) · [两任务逐层数据](tables/p1_layer_updates.csv)

## 跨被试 SupCon 的配对诊断

相似度间隔取「同类、不同被试」平均余弦相似度减去「不同类」平均相似度，在各自所选 checkpoint 的分类头隐藏表征上计算。预测翻转在同一划分的相同验证窗口上配对。翻转列是窗口数，主表 bACC 是各类召回率的平均值。

| 任务 | 划分 | 相似度间隔（Full FT → SupCon） | 共同判对 | 共同错判 | 错 → 对 | 对 → 错 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `stimulus_01` | Split42 | +0.175 → −0.028 | 3,531 | 1,049 | 136 | 654 |
| `stimulus_01` | Split43 | −0.108 → −0.014 | 1,393 | 2,105 | 582 | 1,290 |
| `motor_02` | Split42 | +0.105 → +0.100 | 440 | 329 | 76 | 90 |
| `motor_02` | Split43 | +0.054 → +0.075 | 490 | 347 | 115 | 121 |

四组 SupCon 的逐轮有效 anchor 比例平均为 **99.50%–100%**，无有效 anchor 的训练 batch 计数为 0。训练记录显示投影头和骨干均有非零梯度。相似度间隔的变化方向取决于划分，四组中「对 → 错」均多于「错 → 对」，证据支持这组 SupCon 配置在当前划分下没有带来成绩收益。 [配对计数和余弦相似度](tables/p1_paired_representations.csv)

## 审核范围

- 批次 `labram-p1-generalization-20261204-r2` 于 2026 年 12 月 4 日 19:45（北京时间）以退出码 0 完成。4 个历史 checkpoint 的回放与已发布分数一致，Split42 开发与 Split43 确认各 4 组完成。八组新训练合计 **3.63 GPU 小时**。
- 两个验证划分沿用 [被试划分稳健性实验](evaluation_split_robustness.md) 的清单。核对了每次训练的划分哈希及历史对照，确认固定预算的轮次。复算了 **129** 条带混淆矩阵的验证分数，核对 **186** 条逐轮记录、**300** 条逐层记录和 **4** 组配对计数。
- 原始 Full FT 骨干初始 LR 为 `1e-4`，Low LR 为 `3e-5`，LLRD 相邻块的衰减系数为 `0.8`，SupCon 温度和损失权重均为 `0.1`。新训练使用 BF16，`stimulus_01` 的 batch 为 32，`motor_02` 为 64。确认阶段沿用 50 轮调度轨迹，只截断训练轮次。
- 当前证据来自两个已知的内部被试划分，且各配置只运行一个训练种子。两划分平均、最低值和配对结果均为描述统计。历史训练 bACC、历史逐轮 LR 和确认阶段的中间验证分数在共享曲线中留空。配对相似度审核以聚合统计为限。
