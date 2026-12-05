# LaBraM Atom-L* P2 脑电数据增强评估

**空间增强在 `ssvep_02` 的两个被试划分均提高了 bACC**，Split42 提高 **2.22 个百分点**，Split43 提高 **1.04 个百分点**。其余四个任务的入选方法在 Split43 均低于原始 Full FT，`stimulus_01` 降幅最大，为 **8.02 个百分点**。

## 成绩与确认结果

![Split42 的四种配置及 Split43 的历史对照和固定预算确认成绩](figures/p2_augmentation/p2_split_scores.png)

**图 1｜五任务内部验证 bACC。** 红圈按原始精度标出每个任务、每个划分内的最高分。Split42 在三个增强方法中选最高分，包括三个方法都低于对照的 `stimulus_01`。Split43 每个任务只测试该入选方法。 [PDF](figures/p2_augmentation/p2_split_scores.pdf) · [SVG](figures/p2_augmentation/p2_split_scores.svg) · [逐组成绩与训练开销](tables/p2_augmentation_scores.csv)

| 任务 | Split42 选出的增强 | Split42 原始 → 增强 | Split43 原始 → 增强 | Split43 增益（pp） | 固定轮次 |
| --- | --- | ---: | ---: | ---: | ---: |
| `motor_02` | 空间 | 56.76% → 57.45% | 57.03% → 56.35% | −0.68 | 7 |
| `disease_02` | 信号 | 75.48% → 77.26% | 89.61% → 89.08% | −0.53 | 7 |
| `emotion_01` | 空间 | 79.25% → 80.95% | 79.26% → 79.22% | −0.04 | 46 |
| `ssvep_02` | 空间 | 86.46% → 88.68% | 83.19% → 84.24% | **+1.04** | 34 |
| `stimulus_01` | 信号 | 78.00% → 75.85% | 50.03% → 42.01% | −8.02 | 6 |
| **五任务均值** | 逐任务选优 | **75.19% → 76.04%** | **71.83% → 70.18%** | **−1.65** | — |

![相对于同任务同划分历史 Full FT 的 bACC 改变](figures/p2_augmentation/p2_confirmation_delta.png)

**图 2｜逐任务选优的增益在两个划分间变化。** Split42 的选择后均值提高 **0.85 pp**。Split43 下降 **1.65 pp**，两划分等权后下降 **0.40 pp**。 [PDF](figures/p2_augmentation/p2_confirmation_delta.pdf) · [SVG](figures/p2_augmentation/p2_confirmation_delta.svg) · [每任务均值与较差划分成绩汇总](tables/p2_augmentation_summary.csv)

### 固定方法的 Split42 表现

| 配置 | 五任务平均 bACC | 平均名次 | 胜–负任务数 |
| --- | ---: | ---: | ---: |
| 原始 Full FT | **75.19%** | 2.40 | — |
| 信号增强 | 75.00% | 2.40 | 3–2 |
| 空间增强 | 73.73% | **2.00** | 3–2 |
| 跨被试同类 Mixup | 72.37% | 3.20 | 1–4 |

空间增强的平均名次最高，其五任务均值受 `stimulus_01` 的 **−11.82 pp** 拖累。Mixup 只在 `ssvep_02` 胜过原始 Full FT（**+1.67 pp**），该任务的 Split43 确认名额由空间增强获得。 [固定方法平均分与排名](tables/p2_augmentation_split42_methods.csv)

## 训练动态与配对诊断

![stimulus_01 Split42 的验证曲线和前八轮增强训练 bACC](figures/p2_augmentation/p2_stimulus_dynamics.png)

**图 3｜`stimulus_01` 的增强训练到第 2 轮已接近饱和。** 三种方法第 2 轮的增强训练 bACC 为 **99.92%–99.96%**，固定训练子集关闭增强后第 1 轮均为 **100%**。原始 Full FT 的历史训练 bACC 缺失。其归档最佳验证分 **78.00%** 以菱形标出。 [PDF](figures/p2_augmentation/p2_stimulus_dynamics.pdf) · [SVG](figures/p2_augmentation/p2_stimulus_dynamics.svg) · [逐轮训练指标](tables/p2_augmentation_training_dynamics.csv)

| Split43 任务 | 错 → 对（窗口） | 对 → 错（窗口） | 被试级宏平均召回提高 |
| --- | ---: | ---: | ---: |
| `motor_02` | 122 | 130 | 1 / 2 |
| `disease_02` | 6 | 13 | 1 / 11 |
| `emotion_01` | 116 | 106 | 9 / 22 |
| `ssvep_02` | 98 | 83 | 4 / 6 |
| `stimulus_01` | 940 | 1,369 | 3 / 6 |

配对回放使用同一验证窗口。被试级指标只对该被试出现的类别计算宏平均召回。窗口翻转数衡量逐窗口对错，bACC 对类别等权，因此 `emotion_01` 的净翻转为 **+10 个窗口**，bACC 仍低 **0.04 pp**。`stimulus_01` 两类召回分别下降 **13.22** 和 **2.81 pp**。 [两划分配对计数](tables/p2_paired_prediction_counts.csv) · [按官方类别的召回率](tables/p2_paired_class_recall.csv)

跨被试同类 Mixup 的实际应用比例在 `motor_02`、`disease_02` 和 `stimulus_01` 约为 50%，在 `emotion_01` 和 `ssvep_02` 分别为 **41.24%** 和 **39.33%**。后两者可找到合法配对的样本为 **82.24%** 和 **78.40%**。SSVEP smoke 回执记录 **官方类别到频率的映射缺失**，本批次产生通用频带统计，目标频率及谐波保持没有得到验证。 [增强应用率与信号统计](tables/p2_augmentation_diagnostics.csv)

## 审核与比较口径

- 正式批次于 **2026 年 12 月 5 日 02:48（北京时间）**以退出码 0 完成。7 项 smoke、15 组 Split42、5 组 Split43 和 10 项配对回放均成功。修复后复用 15 组原始 Split42 训练产物。复核了 **492** 条逐轮记录、**397** 条有混淆矩阵的验证分数和历史对照，20 组正式训练共 **6.40 GPU 小时**。
- 两个验证划分沿用 [被试划分稳健性实验](evaluation_split_robustness.md) 的清单。每个划分内训练和验证按被试隔离，两侧验证被试不同。各方法使用同一划分哈希及原始预训练权重，延用历史 batch size 和 BF16。两次划分均属于内部验证，当前对比基于单个训练种子。
- Split42 用最高验证 bACC 选方法和轮次。Split43 保留 50 轮调度曲线，只在预定训练预算结束时评估。空间增强的 `ssvep_02` 结果使用 **34 轮**，历史对照使用 **21 轮**。Split42 同为 21 轮时，空间增强为 **85.14%**、原始 Full FT 为 **86.46%**。观察到的确认增益对应完整训练配置，训练时长也随配置改变。
