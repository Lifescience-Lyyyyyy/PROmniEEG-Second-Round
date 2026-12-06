# LaBraM Atom-L* P5 Stage II 数据优化与补跑评估

**五个实验全部补齐，四个复评候选均未晋级。** 三项新增采样的 Split42 bACC 变化为 −3.29 至 +0.12 个百分点。Stimulus02 六种方案的三折 OOF bACC 为 25.07% 至 25.42%，均接近四分类的 25% 机会水平。固定轮数 Coreset50 比随机抽取低 0.09 个百分点。

合并登记共 51 项，包含原批次的 33 项已完成实验、五项补跑和 13 项仍跳过的实验。最终完成 38 项，其中 13 项为诊断，25 项为 Full FT。Split42、Split43 和三折 LOSO 均为公开训练集上的内部被试隔离验证。 [实验登记](tables/p5_stage2_registry.csv) · [25 项 Full FT](tables/p5_stage2_scores.csv)

## 被试温度采样

| 任务 | 方法 | Original FT bACC | 采样 bACC | Δ pp |
| --- | --- | ---: | ---: | ---: |
| Disease01 | Tempered，均匀类别先验 | **74.82%** | 73.55% | −1.28 |
| Motor01 | Tempered，自然类别先验 | **71.03%** | 67.74% | −3.29 |
| Reliability02 | Tempered，自然类别先验 | 56.51% | 55.74% | −0.77 |
| Reliability02 | Tempered Balanced，均匀类别先验 | 56.51% | **56.63%** | +0.12 |

![Split42 的采样增益与 Reliability02 类别召回率](figures/p5_stage2/p5_sampling.png)

**图 1｜被试温度采样与同划分的历史 Original FT 对照。** 虚线为 +1 pp 的工程晋级门槛。Reliability02 的均衡采样将 Class 1 召回率从 78.72% 提高至 82.76%，Class 0 则从 34.30% 降至 30.49%。Macro F1 从 54.77% 降至 54.06%。相同的 Split42 下，每种方法只有一次训练，分数未作显著性检验。 [PDF](figures/p5_stage2/p5_sampling.pdf) · [SVG](figures/p5_stage2/p5_sampling.svg) · [采样成绩与覆盖统计](tables/p5_stage2_sampling.csv)

Disease01、Motor01 和 Reliability02 的 Split43 确认继续跳过。Disease02 条件扩展也未获得所需的正向证据。四项复评均未启动训练。 [晋级回执](tables/p5_stage2_completion.csv)

## Stimulus02 三折 LOSO

| 方法 | Fold 1 | Fold 2 | Fold 3 | OOF bACC |
| --- | ---: | ---: | ---: | ---: |
| Full100 | **25.47%** | 25.29% | 25.18% | 25.26% |
| Duplicate-weighted | 25.13% | 25.00% | 24.97% | 25.07% |
| Random50，固定步数 | 25.15% | 25.19% | **25.81%** | **25.42%** |
| Coreset50，固定步数 | 24.88% | **25.36%** | 25.25% | 25.19% |
| Random50，固定轮数 | 25.26% | 25.00% | 25.48% | 25.32% |
| Coreset50，固定轮数 | 25.34% | 24.92% | 25.35% | 25.24% |

![Stimulus02 三折成绩与固定轮数配对差值](figures/p5_stage2/p5_stimulus02_loso.png)

**图 2｜Stimulus02 的单折与 pooled bACC。** 圆点各对应一名留出被试，菱形由三折混淆矩阵合并后计算，覆盖 74,714 个窗口。金色圆圈标出数值最高的 OOF 结果。右图为 Coreset50 减去 Random50 的配对差值，两者都固定训练 20 轮，各用 46,740 个优化步。三折均值、折间标准差和最大预测类别占比见源表。 [PDF](figures/p5_stage2/p5_stimulus02_loso.pdf) · [SVG](figures/p5_stage2/p5_stimulus02_loso.svg) · [LOSO 源表](tables/p5_stage2_loso.csv) · [固定轮数配对](tables/p5_stage2_coreset_matched_epochs.csv)

## 补跑恢复

Stimulus02 固定轮数 Fold1 直接复用原结果。Fold2 复用了核验过的选窗，从公开预训练权重重启。Fold3 同样复用原选窗，并从第 10 轮、7,320 个优化步恢复模型、优化器和调度器。五个补跑模型的 checkpoint 推理检查均通过。 [补跑与恢复明细](tables/p5_stage2_completion.csv)

