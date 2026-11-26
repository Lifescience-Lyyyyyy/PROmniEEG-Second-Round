# 第一轮冻结骨干 Benchmark

第一轮覆盖 15 个模型、14 个任务。196 个已安排的组合中，171 个成功、25 个因兼容性跳过。其余 14 个组合未安排，均为 stimulus_02。
图中分数来自公开训练集的被试级内部验证。所有模型共同完成的任务只有 disease_01、sleep_01、sleep_02。

![第一轮 15 个模型的逐任务平衡准确率、共同任务均值和覆盖范围](figures/round1/frozen_linear_probe.png)

**图 1　冻结 EEG 骨干的首轮内部验证。** a，模型 × 任务 bACC，按百分数显示；× 为静态不兼容，横杠为未安排。b，三个星号任务等权平均，行按此值排序。c，每个模型已完成的任务数，满覆盖为 14。各单元格为一个种子及一个被试划分的结果，采用当轮验证 bACC 最优 epoch。

[PDF 矢量图](figures/round1/frozen_linear_probe.pdf) · [可编辑 SVG](figures/round1/frozen_linear_probe.svg) · [逐任务源数据](tables/round1_validation_scores.csv) · [模型汇总](tables/round1_model_summary.csv)

## 结果摘要

- 三个共同任务上，Uni-DMFM Base 为 70.11%，EEGPT 为 69.87%，LaBraM Atom-L* 为 68.12%。这组均值对睡眠任务权重较大，跨划分与跨种子波动尚未测量。
- CBraMod 完成 14/14，Uni-DMFM Base 和 SeeEEG / DINOv3 各完成 13/14。CodeBrain 完成 4/14，其完成任务均值受覆盖范围影响。
- stimulus_01 有 3 个模型完成，stimulus_02 只有 CBraMod 完成。两个 40 类 SSVEP 任务的最高 bACC 分别为 4.62% 和 9.44%，各有 14 个模型完成。

| 模型 | 共同任务均值 bACC | 已完成任务 | 特征精度 |
| --- | ---: | ---: | --- |
| Uni-DMFM Base | 70.11% | 13/14 | FP32 |
| EEGPT | 69.87% | 10/14 | FP32 |
| LaBraM Atom-L* | 68.12% | 12/14 | FP32 |
| NeuroLM | 66.62% | 12/14 | FP32 |
| LaBraM Base | 66.09% | 12/14 | FP32 |
| BrainOmni | 65.63% | 12/14 | FP32 |
| BrainCodes | 63.78% | 12/14 | FP32 |
| LEAD | 62.54% | 12/14 | FP32 |
| ST-EEGFormer Small | 61.56% | 12/14 | FP32 |
| REVE Base | 61.53% | 12/14 | BF16 |
| CodeBrain | 61.43% | 4/14 | FP32 |
| CBraMod | 61.30% | 14/14 | FP32 |
| LEAF | 50.73% | 9/14 | FP32 |
| SeeEEG / DINOv3 | 49.43% | 13/14 | FP32 |
| ERP-FM | 49.39% | 12/14 | FP32 |

## 评测与核对口径

- 采用公开训练集的 subject80-v2-seed42 划分。对同一任务，所有有效结果的 Split SHA-256、Lance 版本、标签顺序和训练／验证窗口数一致。
- 固定预训练骨干，使用 mean pooling 和线性头。共同训练设置为 10 epoch、AdamW、lr 0.001、weight decay 0.0001、head batch size 256、seed 42。REVE Base 的冻结特征使用 BF16，其余为 FP32。
- 核对任务状态、批次汇总、每次运行的摘要和最终指标。171 项成功结果对应的 513 份指标、运行记录及摘要均通过产物 SHA-256 核对。原始归档和逐样本信息留在原位置。
- 隐藏测试由组委会评测。本页记录的是一次内部验证，采用同一验证集选择当轮最佳 epoch。

通道覆盖差异见 [电极与模型适配](electrodes.md)。
