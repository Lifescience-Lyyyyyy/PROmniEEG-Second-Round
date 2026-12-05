# LaBraM Atom-L* P3 特征空间增强评估

**`disease_02` 的早层 MixStyle 是唯一在两个被试划分均提高 bACC 的任务配置。** Split42 和 Split43 分别提高 **0.59** 和 **0.81 个百分点**。五任务逐任务选优的平均增益从 Split42 的 **+0.76 pp** 变为 Split43 的 **−1.43 pp**。

## 五任务成绩

![五任务 Split42 bACC，红框标出各行最高分](figures/p3_feature_augmentation/split42_scores.png)

**图 1｜Split42 四种增强与原始 Full FT。** 红色边框标出每个任务最高分，包括 `stimulus_01` 的原始 Full FT。表中加粗标出每个任务每个划分的较高分。 [PDF](figures/p3_feature_augmentation/split42_scores.pdf) · [25 组成绩与训练开销](tables/p3_feature_augmentation_scores.csv)

| 任务 | Split42 入选的增强 | Split42 原始 → 增强 | Δ（pp） | Split43 原始 → 增强 | Δ（pp） | 固定轮次 |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| `motor_02` | 中层 Mixup | 56.76% → **58.30%** | +1.54 | **57.03%** → 54.79% | −2.25 | 17 |
| `disease_02` | 早层 MixStyle | 75.48% → **76.07%** | +0.59 | 89.61% → **90.42%** | +0.81 | 7 |
| `emotion_01` | 中层 Mixup | 79.25% → **80.70%** | +1.45 | **79.26%** → 78.16% | −1.11 | 45 |
| `ssvep_02` | 中层 MixStyle | 86.46% → **87.78%** | +1.32 | **83.19%** → 82.43% | −0.76 | 27 |
| `stimulus_01` | 早层 MixStyle | **78.00%** → 76.88% | −1.12 | **50.03%** → 46.20% | −3.83 | 17 |
| **五任务等权均值** | 逐任务选优 | 75.19% → **75.94%** | **+0.76** | **71.83%** → 70.40% | **−1.43** | — |

![Split42 与 Split43 入选配置相对原始 Full FT 的逐任务增益](figures/p3_feature_augmentation/paired_split_gains.png)

**图 2｜入选配置的增益随划分变化。** 两个划分等权平均后，P3 相对原始 Full FT 下降 **0.34 pp**。`stimulus_01` 两个划分均下降，较差划分的分数下降 **3.83 pp**。 [PDF](figures/p3_feature_augmentation/paired_split_gains.pdf) · [逐任务双划分汇总](tables/p3_feature_augmentation_summary.csv)

## 固定方法与增强位置

| Split42 配置 | 五任务平均 bACC | 平均名次 | 胜–负任务数 |
| --- | ---: | ---: | ---: |
| 原始 Full FT | **75.19%** | 2.60 | — |
| 末端 Mixup | 71.82% | 4.40 | 1–4 |
| 中层 Mixup | 73.27% | 2.60 | 3–2 |
| 早层 MixStyle | 75.12% | **2.20** | 3–2 |
| 中层 MixStyle | 72.85% | 3.20 | 1–4 |

![在相同增强家族内比较中层和早层或末端的成绩差值](figures/p3_feature_augmentation/depth_comparison.png)

**图 3｜增强位置的影响取决于任务。** 中层 Mixup 相对末端 Mixup 为 **4 胜 1 平**，`motor_02` 和 `emotion_01` 分别高 **3.17** 和 **3.40 pp**。早层 MixStyle 的平均名次在五个固定配置里最高，五任务平均 bACC 比原始 Full FT 低 **0.07 pp**。 [PDF](figures/p3_feature_augmentation/depth_comparison.pdf) · [固定方法成绩与名次](tables/p3_feature_augmentation_split42_methods.csv)

## 与 P2 比较

![P2 和 P3 的 Split43 确认增益](figures/p3_feature_augmentation/p2_vs_p3.png)

**图 4｜P2 与 P3 的 Split43 确认结果。** 两阶段复用同一组原始 Full FT 对照。P3 五任务均值比 P2 高 **0.22 pp**，两阶段均低于原始 Full FT。`disease_02` 的 P3 早层 MixStyle 达到 **90.42%**，高于 P2 信号增强的 **89.08%**。`ssvep_02` 的 P2 空间增强为 **84.24%**，高于 P3 中层 MixStyle 的 **82.43%**。 [PDF](figures/p3_feature_augmentation/p2_vs_p3.pdf) · [P2 评估](evaluation_p2_augmentation.md) · [同任务 P1/P2 历史记录](tables/p3_historical_p1_p2.csv)

## 训练与特征诊断

![stimulus_01 的逐轮验证和固定干净训练子集 bACC](figures/p3_feature_augmentation/stimulus_dynamics.png)

**图 5｜`stimulus_01` 的训练子集 bACC 在已记录检查点达到 100%，验证分数波动。** 早层 MixStyle 在 Split42 第 17 轮达到 76.88%，与原始 Full FT 同为第 2 轮时得到 **53.01%**，低于原始 Full FT 的 **78.00%**。干净训练子集按训练折固定抽样。 [PDF](figures/p3_feature_augmentation/stimulus_dynamics.pdf) · [逐轮训练动态](tables/p3_feature_augmentation_training_dynamics.csv)

![最佳轮次上各方法的相对特征变化中位数和第 95 百分位](figures/p3_feature_augmentation/feature_strength.png)

**图 6｜末端 Mixup 的相对特征变化第 95 百分位在五个任务中均最大。** 扰动在不同深度的特征张量上度量，读图时需同时考虑隐表示的位置和 bACC。Manifold Mixup 使用跨被试训练配对与软标签，训练侧记录软目标加权准确率。MixStyle 在同类跨被试训练配对上混合特征统计量。 [PDF](figures/p3_feature_augmentation/feature_strength.pdf) · [逐轮增强诊断](tables/p3_feature_augmentation_diagnostics.csv)

## 同一窗口的配对回放

| Split43 任务 | 错 → 对（窗口） | 对 → 错（窗口） | 被试级宏平均召回提高 |
| --- | ---: | ---: | ---: |
| `motor_02` | 97 | 122 | 0 / 2 |
| `disease_02` | 18 | 5 | 3 / 11 |
| `emotion_01` | 98 | 115 | 7 / 22 |
| `ssvep_02` | 73 | 84 | 3 / 6 |
| `stimulus_01` | 704 | 913 | 2 / 6 |

`disease_02` 净多判对 13 个窗口，11 位验证被试中有 3 位的宏平均召回提高。被试级宏平均召回按被试实际出现的类别计算。`stimulus_01` 的跨被试类别分离度从 −0.1083 上升到 −0.0447，验证 bACC 同期下降 **3.83 pp**。分离度是同类跨被试余弦相似度减去异类余弦相似度。 [两划分窗口、被试与表示汇总](tables/p3_paired_prediction_summary.csv)

## 审核与比较口径

- 4 项 GPU smoke、20 组 Split42 开发训练和 5 组 Split43 确认训练全部成功。复核了 **589** 条逐轮记录及对应的增强诊断，从 **481** 个混淆矩阵复算 bACC。25 组正式训练共 **7.46 GPU 小时**。
- 首次批次的配对回放被通道解析的源码哈希校验拦截。复核有序通道词表及解析结果后，允许该模型前向源码的已验证版本变更。使用原有 checkpoint 补跑，10 项在同一验证窗口上对齐且复现原始分数，批次于 **2026 年 12 月 5 日 14:48（北京时间）**以退出码 0 结束。
- 两次内部验证均按被试划分。核对了相同任务和划分下四种增强的划分哈希、历史对照及预训练权重。Split42 比较最多 50 轮内的最佳验证 bACC，早停耐心值为 10。Split43 使用选出的轮次，保留 50 轮学习率轨迹并在固定预算结束时评估。逐任务选优包含 Split42 上的模型选择，确认结果来自另一划分的一次训练。
- `disease_02` 的早层 MixStyle 在 Split42 与历史对照同为第 3 轮时得到 **75.97%**，比对照高 **0.49 pp**。Split43 确认配置训练了 **7 轮**，原始对照训练了 **3 轮**。确认增益对应这套完整配置。
