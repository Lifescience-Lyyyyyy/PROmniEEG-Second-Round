# LaBraM Atom-L* P4 权重融合评估

**`ssvep_02` 的等权插值在两个划分均超过最佳单模型。** 用原始 Full FT 与 P2 空间增强各占一半，在 Split42 达到 **89.58% bACC**，在 Split43 达到 **86.60%**，分别比各自划分中的最佳单模型高 **0.90** 和 **2.36** 个百分点。`motor_02` 的导出配方也在两个划分超过最佳单模型。五个 Split42 导出配置在 Split43 相对原始 Full FT 的等权平均增益为 **+1.34 pp**。

## Split42 开发与导出

![Split42 权重融合和单模型比较，红框标出每行最高分](figures/p4_model_soup/p4_split42_scores.png)

**图 1｜五任务开发成绩。** 红框标出每个任务按原精度计算的最高分，包含并列。前六列比较完整候选池中的结果，末列的配方来自两个划分都有对应 checkpoint 的共享方法池。 [PDF](figures/p4_model_soup/p4_split42_scores.pdf) · [SVG](figures/p4_model_soup/p4_split42_scores.svg) · [成绩表](tables/p4_split42_summary.csv) · [全部 Soup](tables/p4_soup_scores.csv) · [Greedy 轨迹](tables/p4_greedy_trace.csv)

| 任务 | Split42 锁定并导出的配方 | Split42 bACC | Split43 bACC | Split43 vs 原始 Full FT | Split43 vs 最佳单模型 |
| --- | --- | ---: | ---: | ---: | ---: |
| `motor_02` | 50% P2 空间增强 + 50% P3 中层 Mixup | **59.77%** | 58.39% | **+1.35 pp** | **+1.35 pp** |
| `disease_02` | P2 信号增强，Greedy 保留单成员 | **77.26%** | 89.08% | −0.53 pp | −1.34 pp |
| `emotion_01` | P2 空间增强，Greedy 保留单成员 | **80.95%** | 79.22% | −0.04 pp | −0.04 pp |
| `ssvep_02` | 50% 原始 Full FT + 50% P2 空间增强 | 89.58% | **86.60%** | **+3.40 pp** | **+2.36 pp** |
| `stimulus_01` | 75% 原始 Full FT + 25% P1 LLRD | 78.04% | 52.55% | **+2.52 pp** | −1.59 pp |

表内成绩对应实际导出的 Split42 配方及其 Split43 确认，同任务同划分内取最佳单模型作比较。完整池最强 `stimulus_01` 配方在 Split42 为 **79.63%**，共享池导出方案为 **78.04%**。完整池配方缺少 Split43 末端 Mixup checkpoint，历史 Split42 训练开销约 **21 分钟**，可作为未来补跑成本的参考。 [导出配方](tables/p4_selected_configurations.csv) · [单模型成绩](tables/p4_endpoint_scores.csv) · [缺少的 Split43 成员](tables/p4_unavailable_split43_members.csv)

## Split43 确认

![17 个预先锁定配方的 Split43 增益，菱形标记导出配方，红圈标出各任务最高分](figures/p4_model_soup/p4_split43_confirmation.png)

**图 2｜17 个去重后的预锁定配方。** 菱形标出 Split42 选中并导出的配置。红圈标出每个任务在图中达到最高 bACC 的确认配方。`disease_02` 的共享池等权配方达到 **92.16%**，比原始 Full FT 高 **2.55 pp**，同一配方在 Split42 低 **0.13 pp**。`emotion_01` 的共享池等权配方在 Split43 低 **7.81 pp**。这些数字保留了预先锁定方案的全部确认结果。 [PDF](figures/p4_model_soup/p4_split43_confirmation.pdf) · [SVG](figures/p4_model_soup/p4_split43_confirmation.svg) · [17 个确认配置](tables/p4_split_confirmation.csv)

## 冻结骨干与匹配分类头

![冻结骨干融合后，使用相同的新分类头训练配置和原始骨干对照](figures/p4_model_soup/p4_frozen_backbone.png)

**图 3｜相对匹配新头对照的 bACC 差值。** 每个任务和划分内，新头初始化哈希相同，沿用相同训练配置并固定 **20 轮**。`motor_02` 的等权骨干融合在 Split42 提高 **3.34 pp**，达到预设 **+0.50 pp** 的迁移门槛，在 Split43 提高 **0.90 pp**。`stimulus_01` 的最佳骨干融合在 Split42 只提高 **0.19 pp**，因此该阶段止于 Split42。 [PDF](figures/p4_model_soup/p4_frozen_backbone.pdf) · [SVG](figures/p4_model_soup/p4_frozen_backbone.svg) · [8 组分类头成绩](tables/p4_backbone_only_scores.csv) · [启动条件与选择回执](tables/p4_backbone_only_receipts.csv)

## 权重空间与预测差异

![五任务相对较强父模型的插值增益](figures/p4_model_soup/p4_interpolation.png)

**图 4｜完整池的 117 个内部插值点。** 每条线对应一对权重，在候选权重系数 0.25、0.50、0.75 下分别评价。各任务使用独立纵轴范围，横线表示与较强父模型持平，红圈标出任务内最高增益。以每个父模型对的最佳内部点计，P1、P2、P3 分别有 **2/4、4/15、7/20** 条路径超过较强父模型。按同一划分和任务复用的 42 个共享池插值点评价也见源表。 [PDF](figures/p4_model_soup/p4_interpolation.pdf) · [SVG](figures/p4_model_soup/p4_interpolation.svg) · [插值与验证 CE](tables/p4_pairwise_interpolation.csv)

跨任务探索性相关中，超越较强父模型的增益与骨干更新方向余弦的 Pearson `r = 0.473`，与观测 CE 障壁的 `r = −0.646`，与预测分歧的 `r = 0.014`。CE 障壁仅取三个内部点的最大偏离。P4 的历史 checkpoint 配对预测分歧在五个任务均高于随机分类头配对。每个任务的配对共享端点，这些相关和比例按描述性结果解读。 [距离和更新方向](tables/p4_parameter_distances.csv) · [相对预训练更新](tables/p4_relative_updates.csv) · [预测配对统计](tables/p4_prediction_overlap.csv) · [相关性输入](tables/p4_relationships.csv) · [随机分类头对照](tables/p4_random_head_comparison.csv) · [导出方案配对诊断](tables/p4_selected_pair_diagnostics.csv)

## 运行审核

- 2026 年 12 月 5 日 16:29（北京时间）以退出码 **0** 完成。Split42 的 **44** 份和 Split43 的 **19** 份 checkpoint 全部通过兼容性检查和历史 bACC 回放。另有 **25** 个 Split43 方法缺少完成回执。核对了 **10** 项真实数据 smoke、**58** 条 Soup 记录、**17** 项锁定确认、**8** 组匹配头结果及 **205** 组预测配对。 [候选与排除原因](tables/p4_checkpoint_inventory.csv) · [验证回执](tables/p4_validation_receipts.csv)
- 预训练权重与同任务同划分的 split 哈希匹配。历史头使用相同种子，归档中缺少可核对的初始头哈希。Split42 用于配置开发，Split43 使用独立训练的对应权重复算相同成员和系数。五个导出模型均通过官方加载入口检查，使用单模型推理。 [Model Soups 论文](https://proceedings.mlr.press/v162/wortsman22a.html) · [官方实现](https://github.com/mlfoundations/model-soups/blob/main/main.py)
- 完整模型阶段五个任务累计进程墙钟 **19.2 分钟**，其中推理计时 **14.6 分钟**，累计 CPU 时间 **21.8 分钟**，单任务 CUDA 峰值分配 **1.81 GiB**。匹配头阶段修复后复用完整模型结果和已保存训练进度。 [资源使用](tables/p4_resource_usage.csv) · [匹配头训练开销](tables/p4_backbone_only_scores.csv)
