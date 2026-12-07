# P7-M · `motor_02` 运动想象专用算法双折基准评估

**11 种 `motor_02` 运动想象（MI）专用算法在两折被试隔离划分（Split42 / Split43）上的从零训练表现均显著低于预训练骨干 `LaBraM Atom-L*`：`M07 EEGNet` 取得最高专用模型两折均值 `47.94%`（`48.62%` / `47.25%`），`M11 TCFormer` 均值 `44.67%`（`44.18%` / `45.17%`），6 种传统空间滤波与黎曼几何算法均值分布在 `32.90% – 36.20%`，而对齐回放的 `LaBraM Original Full FT` 为 `56.89%`（`56.76%` / `57.03%`）、`LaBraM Uniform4 Soup` 为 `59.68%`（`59.12%` / `60.24%`）。** 跨被试误差拆解揭示了明确原因：在分布相近被试上，`M07 EEGNet` 最高可达 `68.48%`（`subject_1882...`）与 `58.69%`（`subject_d51d...`），但所有从零训练专用模型在强分布偏移被试（`subject_81e7...` 与 `subject_c5ba...`）上均跌至 `21.9% – 37.4%`；相比之下，经大规模 EEG 预训练的 `LaBraM Uniform4 Soup` 仍能守住 `50.71%` / `47.82%` 的最差被试底线。依据第 19 节量化判别准则，全部 11 项方法判定为 `negative_standalone`（纠错率最高 `21.5% < 30%` 门槛），**直接支持 Branch C 决策：保留 `LaBraM` 主干及当前正式 `Submission V1`，不引入独立 MI 专用模型分支。**

![11 种 MI 专用算法与 LaBraM 双折验证集 BAcc 总览](figures/p7_motor02/fig01_specialist_vs_labram_bacc.png)

**图 1｜11 种 MI 专用算法与 `LaBraM` 基座在 Split42 / Split43 上的验证集 bACC 总览。** 蓝色柱为 6 种传统空间滤波/黎曼几何基线（`M01`–`M06`），橙色柱为 5 种轻量化专用神经网络（`M07`–`M11`）；两条虚线对应对齐回放的 `LaBraM Uniform4 Soup`（`59.68%`）与 `LaBraM Original Full FT`（`56.89%`）。 [PDF](figures/p7_motor02/fig01_specialist_vs_labram_bacc.pdf) · [SVG](figures/p7_motor02/fig01_specialist_vs_labram_bacc.svg) · [双折汇总表](tables/p7m_dual_split_summary.csv)

---

## 1. 基准设计、数据审计与内层 CV 协议

- **任务与标签语义**：严格限定于公开数据集 `motor_02`（22 规范导联，无 EOG；`800` 时间点 @ `200 Hz`，Nyquist `100 Hz`；`4` 分类匿名整数标签 `Label0–Label3`，不套用 BCI Competition IV-2a 肢体标签假设）。`Split42` 含 `3,271` 训练窗口（6 被试）/`935` 验证窗口（2 被试）；`Split43` 含 `3,133` 训练窗口（6 被试）/`1,073` 验证窗口（2 被试），两折训练/验证被试完全隔离且覆盖全部 4 类。
- **纯净隔离约束**：零外部数据集、零预训练权重、零测试期微调/被试对齐（无 EA/RA/BN 统计刷新）、零数据增强；`M01–M06` 与 `M07–M11` 的全部特征提取、滤波、协方差归一化、参考均值计算（`tsupdate=False`）及超参选择均严格局限在当前拟合折训练集内部。
- **内层被试隔离 CV（3 折，4 训练 / 2 验证）**：每个外折将 6 名训练被试均分为 3 个互不相交的两两验证子集。经典可调算法（`M03, M05, M06`）在内层 CV 上网格选择正则/特征数后全外折重训；神经网络（`M07–M11`）先在内层 3 折运行早停（`max_epochs=200, patience=30, AdamW lr=1e-3, wd=1e-4, batch_size=64, FP32`）取得 `E_final = max(1, round(median(inner_best_epochs)))`，再于外折全量训练集按相同余弦调度轨迹固定训练 `E_final` 轮。 [内层划分清单](tables/p7m_inner_split_manifest.json) · [预处理审计](tables/p7m_preprocessing_audit.csv)

---

## 2. 权威开源实现来源与双折综合成绩

所有神经网络均直接植入或按物理时间严格从 `250 Hz → 200 Hz` 缩放自官方开源实现，模型源码、许可及精确 Commit SHA 已完整登记于 [来源登记表](tables/p7m_source_registry.csv)（[JSON](tables/p7m_source_registry.json)）与 [模型清单](tables/p7m_model_inventory.csv)。

| 方法 | 家族 | 参数量 | 上游 Commit / 框架 | Split42 bACC | Split43 bACC | 两折均值 ± 标准差 | 训练集 bACC (S42 / S43) | Δ vs Orig | Δ vs Soup | 最差被试 bACC |
| --- | --- | ---: | --- | ---: | ---: | ---: | :---: | ---: | ---: | ---: |
| **LaBraM Uniform4 Soup** | 预训练基座融合 | 46M+ | `p4_merge` 历史权重回放 (bf16)* | **59.12%** | **60.24%** | **59.68%** | — | +2.79 pp | 基准 | **47.82%** |
| **LaBraM Original Full FT** | 预训练基座微调 | 46M+ | `p0_full_ft` 历史权重回放 | **56.76%** | **57.03%** | **56.89%** | — | 基准 | -2.79 pp | **47.16%** |
| **M07 EEGNet** | 轻量化时空 CNN | 7,204 | Braindecode `b9c38d4c` / ARL | **48.62%** | **47.25%** | **47.94% ± 0.68%** | 61.1% / 66.9% | -8.96 pp | -11.74 pp | 25.95% |
| **M11 TCFormer** | 时域卷积 + RoPE GQA + TCN | 124,172 | `Altaheri/TCFormer` `701a3616` | **44.18%** | **45.17%** | **44.67% ± 0.50%** | 81.6% / 75.2% | -12.22 pp | -15.01 pp | 27.48% |
| **M09 EEGCCT-2** | Conv Tokenizer + Transformer | 33,317 | `aikesha/EEGCCT` `8006f5c0` | 40.06% | 44.42% | 42.24% ± 2.18% | 64.0% / 68.7% | -14.65 pp | -17.44 pp | 26.01% |
| **M10 ShallowConvNet** | 浅层滤波器组 CNN | 45,884 | Braindecode `b9c38d4c` | 40.10% | 43.00% | 41.55% ± 1.45% | 89.7% / 74.8% | -15.34 pp | -18.13 pp | 25.82% |
| **M08 FBCNet** | 9 频带空谱 LogVar CNN | 11,812 | `ravikiran-mane/FBCNet` `de1bbdd8` | 36.10% | 36.52% | 36.31% ± 0.21% | 76.8% / 51.3% | -20.58 pp | -23.37 pp | 24.81% |
| **M02 CSP + Shrinkage LDA** | 传统空间滤波 (8–30 Hz) | 0 | `scipy.linalg.eigh` + LDA | 32.25% | 40.15% | 36.20% ± 3.95% | 56.8% / 53.8% | -20.69 pp | -23.48 pp | 21.93% |
| **M06 FBTS + LR** | 9 频带黎曼切空间 | 0 | `pyRiemann` / float64 AIRM | 30.94% | 41.08% | 36.01% ± 5.07% | 100.0% / 93.4% | -20.88 pp | -23.67 pp | 26.53% |
| **M03 FBCSP + Linear SVM** | 9 频带 CSP + ANOVA | 0 | 4–40 Hz FBCSP + LinearSVC | 28.50% | 41.15% | 34.83% ± 6.32% | 76.7% / 73.9% | -22.07 pp | -24.85 pp | 25.78% |
| **M01 LogBP + Shrinkage LDA** | Welch 6 频带功率谱 | 0 | `scipy.signal.welch` + LDA | 31.66% | 35.79% | 33.72% ± 2.06% | 55.2% / 57.4% | -23.17 pp | -25.96 pp | 25.45% |
| **M05 TS + LR** | 8–30 Hz 黎曼切空间 | 0 | `pyRiemann` / float64 AIRM | 33.47% | 32.68% | 33.08% ± 0.39% | 72.0% / 73.6% | -23.82 pp | -26.61 pp | 25.97% |
| **M04 Riemannian MDM** | 8–30 Hz Karcher 测地均值 | 0 | `pyRiemann` / float64 AIRM | 24.74% | 41.06% | 32.90% ± 8.16% | 41.7% / 43.7% | -23.99 pp | -26.78 pp | 22.47% |

> `*` 注：`LaBraM Uniform4 Soup` 历史 P4 fp32 存档值为 `59.00% / 59.96%`（均值 `59.48%`）；本次在 H20 上以相同 `bf16` 精确对齐 `sample_id` 顺序重放得到 `59.12% / 60.24%`（`+0.12/+0.28 pp` 为精度舍入差）。BCI Competition IV-2a 等跨库文献基线列于 [文献参考对比表](tables/p7m_literature_reference.csv)，因电极拓扑、采样长度与任务定义不同，明确标记不可跨库直接比较。 [22 组完整成绩单](tables/p7m_specialist_scores.csv) · [基线差值表](tables/p7m_baseline_comparison.csv)

---

## 3. 机制分析：跨被试分布漂移、空间滤波局限与过拟合

![每被试 BAcc 热图](figures/p7_motor02/fig03_per_subject_heatmap.png)

**图 2｜全部方法 × 验证集被试的 bACC 热图。** 所有 11 个从零训练专用模型在 `Split43` 被试 `subject_1882...` 上表现尚可（如 `M07 EEGNet` `68.48%`、`M11 TCFormer` `62.90%`、`M02 CSP` `54.20%`），但在 `subject_81e7...` 与 `subject_c5ba...` 上集体跌落至 `21.9% – 37.4%` 的近随机区间。 [PDF](figures/p7_motor02/fig03_per_subject_heatmap.pdf) · [SVG](figures/p7_motor02/fig03_per_subject_heatmap.svg) · [分被试明细表](tables/p7m_per_subject_scores.csv)

![训练集与验证集泛化落差及训练动力学](figures/p7_motor02/fig10_overfitting_gap.png)

**图 3｜训练集 vs 验证集 bACC 泛化落差。** 从零训练的专用模型并非“训练不足”，而是严重受限于跨被试分布漂移：神经网络在 30 个内层折上全部正常触发 `patience=30` 早停（最终外折 Refit 训练集 bACC 达 `61%–90%`），传统多频带方法 `M06 FBTS` 在 Split42 训练集达 `100.00%` 却仅在验证集取得 `30.94%`。 [PDF](figures/p7_motor02/fig10_overfitting_gap.pdf) · [SVG](figures/p7_motor02/fig10_overfitting_gap.svg) · [训练轮次预算](tables/p7m_training_budget.csv) · [逐轮动力学日志](tables/p7m_training_dynamics.csv)

- **传统线性方法为何普遍处于 `32%–36%`**：在仅 6 名训练被试的跨被试场景下，未做被试域对齐（如 Euclidean Alignment）时，8–30 Hz CSP（`M02`）与黎曼切空间（`M04`–`M06`）极易将个体头型与静息态基底方差吸收为类别边界，导致特征维度越大（如 `M06` `2,277` 维）过拟合越严重。相关辅助诊断见 [纯训练集 Mu 频谱地形 (fig06)](figures/p7_motor02/fig06_erd_psd_motor02.png)、[FBCSP 频带选择 (fig07)](figures/p7_motor02/fig07_csp_fbcsp_band_importance.png)、[黎曼类质心测地距离 (fig08)](figures/p7_motor02/fig08_riemann_class_centroid_distances.png) 与 [神经训练曲线 (fig09)](figures/p7_motor02/fig09_neural_training_curves.png)。
- **为什么 `M07 EEGNet` 在 5 个神经网络中最稳（`47.94%`）**：仅 `7,204` 参数的深度可分离时空卷积极强地抑制了对 6 名训练被试的过拟合；而参数量与自由度更高的多频带 CNN（`M08 FBCNet`，缺少跨被试正则，Split43 上 `Label2` 召回跌至 `0%`）或浅层滤波器组（`M10` 训练集 `89.74%`）在强漂移验证被试上损失显著更多泛化性。参见 [归一化混淆矩阵 (fig05)](figures/p7_motor02/fig05_confusion_matrices_top_methods.png)、[各类别 F1 热图 (fig04)](figures/p7_motor02/fig04_per_class_f1_heatmap.png) 与 [被试下限与均值散点 (fig17)](figures/p7_motor02/fig17_mi_subject_variability.png)。

---

## 4. 错误互补性与诊断性 Oracle 上界（相对 `LaBraM Uniform4 Soup`）

![错误 Jaccard 相似度与纠错率](figures/p7_motor02/fig11_error_jaccard_complementarity.png)

**图 4｜各专用模型与 `LaBraM Uniform4 Soup` 的错误相似度（Jaccard）与 LaBraM 错判纠错率。** 所有 11 项方法在两折上的 LaBraM 错判纠错率分布在 `8.6% – 21.5%`，均未触及 `30%` 互补筛选门槛；错误 Jaccard 处于 `0.452 – 0.552`，说明双方的困难样本高度重合于同一批低信噪比/强偏移样本。 [PDF](figures/p7_motor02/fig11_error_jaccard_complementarity.pdf) · [SVG](figures/p7_motor02/fig11_error_jaccard_complementarity.svg) · [互补性总表](tables/p7m_error_complementarity.csv)

![Oracle 诊断增益上界图](figures/p7_motor02/fig12_oracle_gain_diagnostics.png)

**图 5｜样本级诊断性 Oracle 上界增益（非可部署集成）。** 该曲线假设存在理想样本级先知门控（任一模型对即算对），仅反映纠错潜在上限；实际离线集成在专用模型整体落后 `11.7–26.8 pp` 的条件下无法直接兑现。 [PDF](figures/p7_motor02/fig12_oracle_gain_diagnostics.pdf) · [SVG](figures/p7_motor02/fig12_oracle_gain_diagnostics.svg)

| 代表方法 | Split | Error Jaccard | 纠错率 (Fix Rate) | 分歧率 (Disagreement) | 双方共错样本 | 仅专模修正样本 | Oracle 诊断 bACC (`增益，不可部署`) |
| --- | :---: | ---: | ---: | ---: | ---: | ---: | ---: |
| `M07 EEGNet` | S42 / S43 | 0.534 / 0.539 | **21.5%** / 18.5% | 39.6% / 38.3% | 300 / 349 | 82 / 79 | 67.86% (+8.74 pp) / 67.66% (+7.42 pp) |
| `M10 ShallowConvNet` | S42 / S43 | 0.524 / 0.489 | 15.2% / **20.1%** | 45.5% / 46.1% | 324 / 342 | 58 / 86 | 65.34% (+6.21 pp) / 68.32% (+8.08 pp) |
| `M06 FBTS + LR` | S42 / S43 | 0.491 / 0.487 | 11.5% / 18.7% | 53.9% / 46.0% | 338 / 348 | 44 / 80 | 63.82% (+4.70 pp) / 67.77% (+7.53 pp) |
| `M11 TCFormer` | S42 / S43 | 0.543 / 0.552 | 16.8% / 15.4% | 41.4% / 38.3% | 318 / 362 | 64 / 66 | 66.00% (+6.88 pp) / 66.43% (+6.19 pp) |

详细按类别与按被试纠错分布见 [类别互补表](tables/p7m_per_class_complementarity.csv)、[被试互补表](tables/p7m_per_subject_complementarity.csv)、[fig13 类别纠错矩阵](figures/p7_motor02/fig13_per_class_correction_matrix.png) 与 [fig14 被试纠错矩阵](figures/p7_motor02/fig14_per_subject_correction_matrix.png)。

---

## 5. 算力审计、工程验证与结论分支

![计算与推理效率 Pareto](figures/p7_motor02/fig15_efficiency_pareto.png)

**图 6｜专模推理延迟 vs 验证集 bACC Pareto 边界。** 轻量化专模推理延迟仅 `0.025 – 0.611 ms/window`；双 NVIDIA H20 + CPU 并发完成全部 22 组外折及 40 次神经拟合仅消耗 **`0.481 GPU-hours`**（峰值显存 `1,731 MiB` 来自 `M11 TCFormer`）。 [PDF](figures/p7_motor02/fig15_efficiency_pareto.pdf) · [SVG](figures/p7_motor02/fig15_efficiency_pareto.svg) · [资源消耗表](tables/p7m_resource_usage.csv)

![P7-M 最终研究汇总记分卡](figures/p7_motor02/fig18_research_summary_matrix.png)

**图 7｜P7-M 全量研究记分卡与分支决策矩阵。** 配套补充视图：[Split42 vs Split43 稳定性散点 (fig02)](figures/p7_motor02/fig02_dual_split_stability.png) · [MI vs SSVEP 范式结构对照 (fig16)](figures/p7_motor02/fig16_mi_vs_ssvep_comparison.png)。

- **全链路运行审核（22/22 零失误）**：[状态文件](tables/p7m_status.json) 确认 `completed_experiments = 22 / 22`，[未完成清单](tables/p7m_unfinished.csv) 为空；全 22 组模型通过 `strict_load_status = passed` 与 `B=1/13/64` 推理一致性烟雾测试（`repeat_diff = 0.0`, `b1_vs_b13_diff <= 7.15e-4`，见 [推理烟雾测试](tables/p7m_inference_smoke.csv) 及 [检查点回执](tables/p7m_training_receipts.csv)）。其余汇总文件：[内层 CV 得分](tables/p7m_inner_cv_scores.csv)、[已选超参](tables/p7m_selected_hyperparameters.csv)、[shape traces](tables/p7m_shape_traces.csv)、[续跑记录](tables/p7m_resume_receipts.csv)、[混淆矩阵](tables/p7m_confusion_matrices.csv)、[类别分数](tables/p7m_per_class_scores.csv)、[实验注册表](tables/p7m_experiment_registry.csv)。
- **直接工程决策（Branch C）**：实验定量证实——不同于高度依赖谐波锁相先验的 SSVEP 任务，`motor_02` 少被试跨被试 MI 任务的核心瓶颈不是缺少空间滤波器或轻量 CNN 局部归纳偏置，而是**未见被试分布漂移**；预训练 EEG Foundation Model（`LaBraM Uniform4 Soup`，`59.68%`）提供的跨被试表示下界远高于任何从零训练专模（最高 `47.94%`）。因此 **维持正式 `Submission V1`（`LaBraM Uniform4 Soup`）不变，不开启 `motor_02` 独立专模蒸馏或融合分支。**
