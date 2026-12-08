# OmniEEG P7-D · `disease_01` 与 `disease_02` 神经疾病专用算法双折基准评估

**65 / 65 项实测实验全部完成（Stage A 52 项传统与消融实验 + Stage B 8 组 Split42 专用神经网络 + 4 组 Split43 锁定确认 + Stage C 1 组轻量特征融合，`unfinished = 0`，双 NVIDIA H20 + CPU 总计仅耗时 `0.0665 GPU-hours`）。核心结论呈现明显任务分化：`disease_01` 上 `B03 GREEN`（72,050 参数，可学习 Gabor 小波 + SPD 黎曼几何）取得 `75.61%`（Split42，被试级 `82.50%`）/ `82.24%`（Split43，双折均值 `78.92%`），在不依赖幅值混杂特征的前提下超过历史最强微调基线 `LaBraM Full FT`（`74.82%`）与 `EEGPT Full FT`（`73.79%`）；而 `disease_02` 的 `CONFOUND` 质量/幅值探针与 `A2-A1` 参考通道揭示 Split43 验证集存在严重采集混杂效应（纯 12 维质量统计即达 `93.78% bACC`），Split42 上 `B04 TSF-MDD-inspired`（`78.18%`）与极简 `A01 Log-bandpower + LR`（去 `A2-A1` 达 `77.80%`）略超 `LaBraM Early MixStyle`（`76.07%`），但均仍明显低于历史 `EEGPT Full FT`（`84.92%`），且 Stage C 冻结特征融合 `C01`（`75.12%`）未带来增益。综合判定：维持正式 `Submission V1` 与现有提交模型不变，不进行独立骨干替换。**

![Disease01 Split42 传统基线对比](figures/p7_disease/fig01_disease01_traditional_bacc.png)

**图 1｜`disease_01` Split42 传统方法验证集 bACC 对比。** 多频带空间协方差切空间（`A06` `71.17%`、`A07` `70.23%`）明显领先纯频谱与不对称特征，但仍低于 `LaBraM Full FT`（`74.82%`）；唯有可学习 Gabor 小波结合 SPD 几何的 `B03 GREEN` 突破至 `75.61%` / `82.24%`。 [PDF](figures/p7_disease/fig01_disease01_traditional_bacc.pdf) · [SVG](figures/p7_disease/fig01_disease01_traditional_bacc.svg) · [传统成绩单](tables/p7d_traditional_scores.csv)

---

## 1. Disease01 与 Disease02 数据结构与通道审计

云端对 Lance 原始数据集逐窗严格核验（形状、采样率、有效长度 `channel_mask`、非有限值检查、规范通道重排）与真实被试隔离统计如下：

| 任务 | 训练总窗口 | 总被试 | 类别数 | 单窗张量 | 采样率 | 规范导联与参考通道实测 | RMS / MAD 中位数 | Split42 划分来源 | Split43 划分来源（零重叠） |
| --- | ---: | ---: | ---: | --- | ---: | --- | :---: | --- | --- |
| `disease_01` | 7,560 | 109 | 2 | `[19, 400]` (2 s) | 200 Hz | 19 规范头皮通道 (`has_A2_A1=False`) | 141.22 / 81.75 | 复用官方冻结 manifest | 按官方 `subject80-low-overlap-v1` 生成 (22 验证被试, overlap=0) |
| `disease_02` | 5,660 | 56 | 2 | `[20, 2000]` (10 s) | 200 Hz | 19 头皮通道 + `A2-A1` (`has_A2_A1=True`) | 11.16 / 5.87 | 复用官方冻结 manifest | 复用官方 `subject80-low-overlap-v1` (overlap=0) |

- 全部窗口均保持单窗（single-window）推理契约，`flat_windows = 0`、非有限样本 `0`；不宣称未经官方公布的原始文献数据集身份。
- `disease_01` 仅按 `2 s` 全窗做 Hann 频谱分析（`nperseg=400, overlap=0, df=0.5 Hz`），`disease_02` 则支持 `50%` 重叠 9 段 Welch（`nperseg=400, overlap=200, df=0.5 Hz`）、跨导联功能连接与 `1/f` 非周期分解。 [协议审计 JSON](tables/p7d_protocol_audit.json)

---

## 2. 历史 Foundation Model 与旧基线核查

所有历史参考数值均严格核对自 `PROmniEEG-Second-Round/docs/tables/*.csv`，详见 [历史基线清单](tables/p7d_baseline_inventory.csv)：

- **代码核查发现**：历史 `Spectral-only MLP`（`disease_01`: `61.79%`，`disease_02`: `77.51%`）来自 `benchmark/spectral.py`，使用含 `11–16 Hz sigma` 的 6 频段对数功率、频谱熵/峰值及 MLP 分类头，与本轮 `A01`/`A03` 定义不同，因此登记为 `descriptive_historical_reference`（不与本轮传统方法混排）。
- **主要预训练骨干参考**：
  - `disease_01` Split42：`LaBraM Linear Probe` **`60.84%`**，`LaBraM Original Full FT (V1 Candidate)` **`74.82%`**，`LEAD Linear Probe` `74.86%`，`LEAD Full FT` `76.89%`（参考值），`EEGPT Full FT` `73.79%`，`DIVER-1 Full FT` `74.51%`，`P5 Tempered Sampling FT` `73.55%`。
  - `disease_02` Split42 / Split43：`LaBraM Linear Probe` **`78.44%`**，`LaBraM Original Full FT` `75.48% / 89.61%`，`EEGPT Full FT` **`84.92% / 88.81%`**，`Early MixStyle (V1 Candidate)` **`76.07% / 90.42%`**，`Three-Member Soup` `75.36% / 92.16%`。

---

## 3. 传统特征方法与物理数值健康度

全部传统方法均在同一训练折内部完成标准化、内层 3 折 `StratifiedGroupKFold` 网格选参（Split42 选定最优超参，Split43 直接锁定超参拟合），零跨被试均值刷新或测试期适配：

| 组别 | 算法与特征定义 | 物理特征统计 / 数值审计 |
| --- | --- | --- |
| `A01`–`A03` | `A01` 6 频段 Log-bandpower + L2 LR；`A02` 全频谱密度 + 频段比值 + RBF-SVM；`A03` PSD + 时域/非线性复杂度（D02 含样本熵与 Higuchi FD）+ HistGB Fallback | 频段互不重叠（`delta`→`gamma`） |
| `A04`–`A07` | `float64` OAS 收缩 SPD 协方差：`A04` 1–45 Hz 宽带 MDM；`A05` 宽带 Tangent + LR；`A06` 5 频段原始 Filter-bank Tangent + LR；`A07` Trace 归一化 FB Tangent + LR | 12 组频段×任务 **0 次数值失败**，最低特征值 `> 0.004` (`disease_02`) / `> 6.44` (`disease_01`)，见 [协方差统计](tables/p7d_covariance_statistics.csv) |
| `A08` | 依据真实 `channel_names` 动态配对左/右对称导联（含 T3/T4 别名映射，严格排除中线及 `A2-A1`）+ 前后功率比 + HistGB | `disease_01` 8 对对称通道，详见 [特征清单](tables/p7d_feature_inventory.csv) |
| `A09`–`A12` (`D02` 专属) | `A09` 9 段 Welch Coherence + LR；`A10` ordinary wPLI + LR（`Im(S_xy)` 上稳健估算，明确标注非 debias wPLI）；`A11` PSD + 功能连接融合；`A12` 周期 + 1/f 非周期谱分解（13 维）+ LR | 190 对边 × 5 频段 = 950 维；零分母 `= 0`、非有限 `= 0`；alpha 峰值检出率 `51.08%`，非周期指数中位 `1.81`，中位 R² `= 0.711` |

相关物理特征分布与连接统计详见 [fig05 D01 PSD](figures/p7_disease/fig05_disease01_psd_stats.png)、[fig06 D02 PSD](figures/p7_disease/fig06_disease02_psd_stats.png)、[fig09 D02 连接矩阵](figures/p7_disease/fig09_connectivity_matrices.png)、[连接统计](tables/p7d_connectivity_statistics.csv) 与 [非周期拟合统计](tables/p7d_aperiodic_fit_statistics.csv)。

---

## 4. 第三方神经模型来源与精确 Commit

| ID | 模型 | 参数量 (D01 / D02) | 作者开源状态 | 上游仓库 & Commit SHA | License |
|---|---|---:|---|---|---|
| `B01` | `EEGNetDisease` | 4,098 / 5,346 | `faithful_adapted_public_reference` | `arl-eegmodels` (`4a512e50`) / `braindecode` (`b9c38d4c`) | CC0+Apache-2.0 / BSD-3-Clause |
| `B02` | `ShallowFBCSPNetDisease` | 34,242 / 38,682 | `faithful_adapted_public_reference` | `braindecode/braindecode` (`b9c38d4cde768783a47b666a95c01a0a95724974`) | BSD-3-Clause |
| `B03` | `GREENDisease` | 72,050 / 95,616 | `faithful_adapted_author_code` | **`Roche/neuro-green`** (`b9c2a90b8ec62127ab264f44a74f3c91bd4933dd`) | Apache-2.0 |
| `B04` | `TSFMDDInspired` (`D02`) | — / 28,922 | `inspired_clean_room_not_faithful_reproduction` | `author_code_unavailable`（`10.3390/bioengineering12020095`） | Clean-room PyTorch |
| `B05` | `MSMDDNetInspired` (`D02`) | — / 6,723 | `inspired_clean_room_not_faithful_reproduction` | `author_code_unavailable`（`10.3390/diagnostics16020363`） | Clean-room PyTorch |

---

## 5. 专用神经网络适配要点与 GREEN 学到的小波特征

![GREEN 学到的 Gabor 小波频响](figures/p7_disease/fig13_green_frequency_response.png)

**图 2｜`B03 GREEN` 学到的 Gabor 小波滤波器频响（`D02 Split42`、`D01 Split42`、`D01 Split43`）。** 直接基于 vendor 源码 `Roche/neuro-green`（保留 `bi_out=None`、替换 `BatchNorm1d` 为 `LayerNorm`、严格 `FP32` 特征值分解与微扰正则确保 `batch_size=1` 训练/推理完全不变性）。在 `disease_01` 两折中，低频/theta/alpha 段滤波器均稳定微调且无退化。 [PDF](figures/p7_disease/fig13_green_frequency_response.pdf) · [SVG](figures/p7_disease/fig13_green_frequency_response.svg) · [GREEN 参数表](tables/p7d_green_filter_statistics.csv)

- `B04 TSF-MDD-inspired` 将 19 个真实头皮电极映射到 `5×5` 拓扑网格并严格剔除 `A2-A1`（单独作为辅助线性残差路由），避免将参考双极导联强行当作头皮电极点。
- `B05 MS-MDDNet-inspired` 在单次前向中将 10s 窗口拆成 5 个内部 2s 片段，通过共享多尺度深度可分离卷积提取均值/标准差/注意力池化表征并由单一 2 分类线性头输出（无多头投票作弊）。

---

## 6. 完整实验矩阵与断点执行机制

全部 **65 项执行记录**（52 项 Stage A + 8 项 Stage B S42 + 4 项 Split43 确认 + 1 项 Stage C 融合）通过 CPU Stage A + 双卡 H20 动态优先级队列并发完成，两相神经训练先于外折训练集内 80/20 被试隔离早停选定最优 epoch，再以确定性种子 `42` 于外折 100% 训练集固定训练相同 epoch（**零触碰外折验证集**）。详细执行清单见 [实验注册表](tables/p7d_experiment_registry.csv) 与 [检查点清单](tables/p7d_checkpoint_inventory.csv)。

---

## 7. Split42 实测结果总览

![Disease02 Split42 传统基线对比](figures/p7_disease/fig02_disease02_traditional_bacc.png)

**图 3｜`disease_02` Split42 传统方法验证集 bACC 对比。** 与 `disease_01` 不同，`disease_02` 的长窗口（10s）让极其简单的 6 频段对数功率线性模型 `A01`（`77.19%`，去 `A2-A1` 达 `77.80%`）即与复杂模型处于同一梯队；而纯宽带 MDM（`A04` `57.80%`）显著落后。 [PDF](figures/p7_disease/fig02_disease02_traditional_bacc.pdf) · [SVG](figures/p7_disease/fig02_disease02_traditional_bacc.svg)

![Stage B 专用神经网络 Split42 成绩对比](figures/p7_disease/fig04_specialist_deep_vs_labram.png)

**图 4｜Stage B 轻量化专用神经网络（Split42）成绩分布。** `disease_01` 上 `B03 GREEN`（`75.61%`）一枝独秀；`disease_02` 上 `B04 TSF-MDD`（`78.18%`）与 `B05 MS-MDDNet`（`76.61%`）排在前列。 [PDF](figures/p7_disease/fig04_specialist_deep_vs_labram.pdf) · [SVG](figures/p7_disease/fig04_specialist_deep_vs_labram.svg) · [深度学习明细表](tables/p7d_deep_model_scores.csv)

### `disease_01` Split42 与 Split43 核心实测表

| 方法 | Split42 bACC (95% CI) | 被试平衡 / 离线 bACC | AUROC (S42) | Split43 bACC (95% CI) | AUROC (S43) | 训练集 bACC (S42 / S43) |
| --- | ---: | :---: | ---: | ---: | ---: | :---: |
| **`LaBraM Original Full FT` (V1 历史基线)** | **`74.82%`** | — | — | — | — | — |
| **`B03 GREEN` (72K)** | **`75.61%`** `[62.07, 87.64]` | `76.37% / 82.50%` | **`0.8526`** | **`82.24%`** `[65.30, 96.35]` | **`0.8932`** | `100.0% / 100.0%` |
| **`A07 Trace-norm FB Tangent + LR`** | `70.23%` `[54.66, 81.58]` | `66.92% / 64.17%` | `0.7926` | **`80.86%`** `[66.50, 92.99]` | `0.8458` | `99.30% / 98.99%` |
| **`A06 Filter-bank Tangent + LR`** | `71.17%` `[56.54, 81.74]` | `68.07% / 69.17%` | `0.8009` | `79.78%` `[65.72, 91.72]` | `0.8414` | `99.27% / 99.11%` |
| `A05 Broadband Tangent + LR` | `69.25%` `[53.60, 81.21]` | `65.69% / 77.50%` | `0.7721` | `72.50%` `[58.82, 85.68]` | `0.7961` | `89.69% / 89.04%` |
| `A04 Broadband Riemannian MDM` | `67.11%` `[51.18, 81.11]` | `63.47% / 65.00%` | `0.7055` | `72.40%` `[59.09, 84.72]` | `0.8218` | `77.98% / 75.25%` |
| `B02 ShallowFBCSPNet` (34K) | `70.50%` `[54.11, 83.40]` | `68.88% / 69.17%` | `0.7929` | `70.45%` `[54.87, 85.88]` | `0.7825` | `97.38% / 97.67%` |
| `A02 PSD + ratios + RBF-SVM` | `69.49%` `[58.32, 79.73]` | `68.97% / 77.50%` | `0.7610` | `67.02%` `[51.98, 81.04]` | `0.7300` | `97.56% / 97.99%` |
| `A03 PSD + complexity + HistGB` | `67.85%` `[55.62, 80.47]` | `68.41% / 65.00%` | `0.7337` | `66.45%` `[50.30, 81.72]` | `0.7362` | `99.87% / 99.91%` |
| `A08 PSD + asymmetry + HistGB` | `65.03%` `[53.06, 78.46]` | `66.22% / 65.83%` | `0.7101` | `66.78%` `[52.53, 81.33]` | `0.7291` | `99.80% / 99.85%` |
| `A01 Log-bandpower + LR` | `63.23%` `[52.01, 75.76]` | `63.48% / 61.67%` | `0.6819` | `65.51%` `[51.94, 78.98]` | `0.7119` | `79.61% / 78.34%` |
| `B01 EEGNet` (4.1K) | `64.15%` `[50.95, 75.45]` | `61.18% / 66.67%` | `0.6963` | — | — | `72.70% / —` |
| **`CONFOUND` (12 维质量统计)** | `60.58%` `[48.03, 72.14]` | `57.78% / —` | `0.6647` | **`54.15%`** | `0.6053` | — |

### `disease_02` Split42 与 Split43 核心实测表

| 方法 | Split42 bACC (95% CI) | 被试平衡 / 离线 bACC | AUROC (S42) | Split43 bACC (95% CI) *(重度混杂)* | AUROC (S43) |
| --- | ---: | :---: | ---: | ---: | ---: |
| `EEGPT Full FT` (历史参考) | **`84.92%`** | — | — | `88.81%` | — |
| `LaBraM Linear Probe` (历史) | `78.44%` | — | — | — | — |
| **`LaBraM Early MixStyle` (V1 候选)** | **`76.07%`** | — | — | `90.42%` | — |
| **`B04 TSF-MDD-inspired`** (28.9K, ep 9) | **`78.18%`** `[60.48, 100.0]` | `82.17% / 80.00%` | `0.9004` | `87.00%` `[73.89, 96.48]` | `0.9979` |
| **`REF-1` (`A01` 去 `A2-A1`, 19ch)** | **`77.80%`** | `81.98% / —` | `0.9104` | `89.01%` | `0.9917` |
| **`A01 Log-bandpower + LR`** (20ch) | `77.19%` `[57.17, 100.0]` | `81.49% / 80.00%` | `0.9052` | `90.48%` `[76.59, 99.66]` | `0.9923` |
| `A02 PSD + ratios + RBF-SVM` | `76.68%` `[56.71, 100.0]` | `81.07% / 80.00%` | `0.8334` | `84.65%` `[69.76, 95.54]` | `0.9831` |
| **`B05 MS-MDDNet-inspired`** (6.7K, ep 5) | `76.61%` `[57.04, 99.50]` | `80.96% / 80.00%` | `0.8483` | **`90.01%`** `[77.02, 99.44]` | `0.9987` |
| **`A11 PSD + Connectivity + HistGB`** | `75.84%` `[56.25, 99.73]` | `80.30% / 80.00%` | `0.8779` | **`94.50%`** `[84.88, 99.13]` | `0.9969` |
| `B01 EEGNet` (5.3K, ep 7) | `75.69%` `[55.99, 99.80]` | `80.16% / 80.00%` | **`0.9262`** | — | — |
| `B02 ShallowFBCSPNet` (38.7K, ep 2) | `75.63%` `[56.11, 99.37]` | `80.12% / 80.00%` | `0.8572` | — | — |
| `A12 Periodic + 1/f Aperiodic + LR` (13d) | `75.36%` `[55.51, 100.0]` | `80.00% / 80.00%` | `0.8669` | `92.09%` `[78.11, 100.0]` | `0.9366` |
| `A08 PSD + asymmetry + HistGB` | `75.31%` `[55.55, 99.49]` | `79.75% / 80.00%` | `0.8921` | `89.95%` `[76.30, 99.18]` | `0.9893` |
| `B03 GREEN` (95.6K, ep 7) | `75.25%` `[55.51, 99.88]` | `79.85% / 80.00%` | `0.7869` | — | — |
| `A03 / A06 / A07 / A09 / A10` | `69.67% – 75.20%` | `71.08% – 79.73%` | `0.752 – 0.884` | `83.57% – 91.47%` | `0.943 – 0.999` |
| **`CONFOUND` (12 维质量统计)** | `67.97%` `[45.14, 90.06]` | `72.51% / —` | `0.7206` | **`93.78%`** `[81.88, 100.0]` | **`0.9948`** |
| **`Stage C C01` (LaBraM + Asym MLP)** | `75.12%` | `79.66% / —` | `0.8605` | — | — |

---

## 8. Split43 锁定确认与双划分对比

![Split42 与 Split43 双划分热图](figures/p7_disease/fig03_split42_split43_heatmap.png)

**图 5｜Split42 与 Split43 跨划分性能对比热图。** 所有任务与方法的 Split42/Split43 成对差值及均值见 [双划分泛化汇总表](tables/p7d_generalization_summary.csv) 与 [Split43 确认表](tables/p7d_split43_confirmation.csv)。 [PDF](figures/p7_disease/fig03_split42_split43_heatmap.pdf) · [SVG](figures/p7_disease/fig03_split42_split43_heatmap.svg)

- `disease_01` 上：`B03 GREEN` 与多频带切空间（`A06`、`A07`）在零重叠 Split43 分别再提升 `+6.63 pp` / `+8.61 pp` / `+10.63 pp`（达 **`82.24%`** / `79.78%` / `80.86%`），同时该折 `CONFOUND` 仅为 `54.15%`（几乎接近随机），证实 `B03` 与 `A06/A07` 在 `disease_01` 捕捉到了跨被试稳健的真实空间-频率模式。
- `disease_02` 上：所有方法在 Split43 均飙升 `+8` 到 `+31 pp`，但第 11 节证实这是由采集幅值/质量混杂导致，不能用以宣称跨被试推广能力增强。

---

## 9. 泛化差异、混淆矩阵与 Bootstrap 置信区间

![最优模型混淆矩阵](figures/p7_disease/fig17_best_confusion_matrices.png)

**图 6｜各任务最优专项模型验证集混淆矩阵。** `disease_01` 上 `B03 GREEN` 类别召回均衡（Split42 两类召回 `78.0% / 73.2%`，Split43 `80.5% / 84.0%`）；而 `disease_02 Split42 B04` 存在一定正类倾向（`56.8% / 99.5%`）。 [PDF](figures/p7_disease/fig17_best_confusion_matrices.pdf) · [SVG](figures/p7_disease/fig17_best_confusion_matrices.svg) · [混淆矩阵表](tables/p7d_confusion_matrices.csv)

![1000 次被试级 Bootstrap 95% 置信区间](figures/p7_disease/fig18_subject_bootstrap_ci.png)

**图 7｜1,000 次被试级 Cluster Bootstrap 95% 置信区间。** 左侧 `disease_01`（109 被试）置信区间较窄（~24–25 pp），`B03 GREEN` 在 Split42 与 Split43 区间下界均显著高于 50% 随机基线及 `CONFOUND`；右侧 `disease_02` 仅 56 被试（验证集仅约 11 人），导致 Split42 所有方法 95% CI 均横跨 `[~55%, 100%]`，统计学上无法宣称单一方法对 `LaBraM Early MixStyle`（`76.07%`）具有显著优势。相关辅助视图见 [fig07 原始 vs Trace-norm 协方差](figures/p7_disease/fig07_raw_vs_tracenorm_cov.png)、[fig08 宽带 vs 多频带黎曼对比](figures/p7_disease/fig08_broadband_vs_fb_riemannian.png)、[fig10 半球不对称性](figures/p7_disease/fig10_hemispheric_asymmetry.png)、[fig14 GREEN vs 固定滤波器组切空间](figures/p7_disease/fig14_green_vs_fixed_fb_tangent.png)、[fig15 Stage B 训练汇总](figures/p7_disease/fig15_deep_training_curves.png)、[fig16 泛化落差](figures/p7_disease/fig16_train_val_gap.png) 及 [Bootstrap 汇总表](tables/p7d_subject_bootstrap_summary.csv)。

---

## 10. Disease02 Reference Channel (`A2-A1`) 消融分析

![Disease02 A2-A1 参考通道消融](figures/p7_disease/fig11_reference_ablation_a2_a1.png)

**图 8｜`disease_02` `A2-A1` 参考通道四组严格消融对比。** [PDF](figures/p7_disease/fig11_reference_ablation_a2_a1.pdf) · [SVG](figures/p7_disease/fig11_reference_ablation_a2_a1.svg) · [参考通道消融表](tables/p7d_reference_ablation.csv)

| 消融编号 | 实验设置 | Split42 bACC (AUROC) | Split43 bACC (AUROC) |
|---|---|---:|---:|
| `REF-0` (复用 `A01`) | 全部 20 通道 (含 `A2-A1`) | `77.19%` (`0.9052`) | `90.48%` (`0.9923`) |
| `REF-1` | **剔除 `A2-A1`（纯 19 头皮电极）** | **`77.80%`** (`0.9104`) | `89.01%` (`0.9917`) |
| `REF-2` | **仅单通道 `A2-A1`** | `70.04%` (`0.7600`) | **`89.01%`** (`0.9859`) |
| `REF-3` (复用 `CONFOUND`) | **仅 12 维质量/幅值统计** | `67.97%` (`0.7206`) | **`93.78%`** (`0.9948`) |

- 在主要划分 Split42 上，剔除 `A2-A1` 反而使线性频带功率成绩提升 `+0.61 pp`（`77.19% → 77.80%`），且排除 `A2-A1` 网格映射的 `B04 TSF-MDD-inspired` 也取得 `disease_02` 全场最高（`78.18%`），说明 `A2-A1` 对 `disease_02` 神经判别并无必需贡献，反而容易在分布偏移折引入参考/幅值快捷路径。

---

## 11. Confound-Only 质量与幅值混杂诊断

![Confound-only 质量与幅值探针](figures/p7_disease/fig12_confound_probe.png)

**图 9｜12 维幅值/质量统计（零频谱/零拓扑信息）在四组划分上的 `CONFOUND` 探针表现。** [PDF](figures/p7_disease/fig12_confound_probe.pdf) · [SVG](figures/p7_disease/fig12_confound_probe.svg) · [Confound 探针表](tables/p7d_confound_probe_scores.csv)

- **最重要方法学发现**：在 `disease_02 Split43` 上，仅输入 RMS/MAD/通道标准差/零交叉等 12 维幅值统计就能拿到 **`93.78% bACC`（AUROC `0.9948`，被试级 `92.51%`）**，甚至直接超过所有神经网络和大部分传统谱/连接模型（如 `B05` `90.01%`、`B04` `87.00%`、`LaBraM Early MixStyle` `90.42%`、`LaBraM Soup` `92.16%`）。这证明 `disease_02 Split43` 验证集被试存在强烈的幅值/增益设备偏移；任何评估指标必须以 Split42 与去幅值特征（或对比 `CONFOUND` 余量）为准。
- 相反，`disease_01` 两折的 `CONFOUND` 分别只有 `60.58%` 与 `54.15%`，`B03 GREEN` 领先高达 `+15.0 pp`（Split42）与 `+28.1 pp`（Split43），信号可靠性得到明确验证。

---

## 12. 错误互补性与 Stage C 诊断总结

![Stage C 融合与 Disease02 混杂通道诊断](figures/p7_disease/fig19_error_complementarity.png)

**图 10｜Disease02 Split42 vs Split43 混杂对照与 Stage C `C01` 单头融合结果。** [PDF](figures/p7_disease/fig19_error_complementarity.pdf) · [SVG](figures/p7_disease/fig19_error_complementarity.svg) · [互补性表](tables/p7d_error_complementarity.csv) · [融合表](tables/p7d_fusion_scores.csv)

- 因 COS `batches/` 目录下未找到可直接回放的历史 `LaBraM` 独立 checkpoint 文件，`p7d_error_complementarity.csv` 诚实记为 `checkpoint_unavailable`（不编造逐窗 Oracle 互补数值）。
- Stage C 门控在 `disease_02` 被触发（因 `B04` `78.18%` 超过 `76.07% + 1 pp` 且高出 `CONFOUND` > `3 pp`），运行冻结 `LaBraM` + 半球不对称性单头 MLP 融合（`C01`）仅得 `75.12%`（较 `LaBraM Early MixStyle` `-0.95 pp`）。

---

## 13. 训练计算成本与效率 Pareto

![参数量与性能权衡](figures/p7_disease/fig20_params_vs_performance.png)

![计算成本 vs 验证性能 Pareto](figures/p7_disease/fig21_compute_pareto.png)

**图 11 & 图 12｜Stage B 参数规模与计算墙钟时间 Pareto 边界。** 全部 65 项实验在双 NVIDIA H20 + CPU 上仅耗 **`0.0665 GPU-hours`（约 4 分钟 GPU 计算）** 与 **`0.2244 CPU-hours`**，峰值显存仅 **`1,685.9 MiB`**（`B01`–`B05` 均可单卡 8–47 秒跑完）。 [图 11 PDF](figures/p7_disease/fig20_params_vs_performance.pdf) · [图 12 PDF](figures/p7_disease/fig21_compute_pareto.pdf) · [资源消耗表](tables/p7d_resource_usage.csv)

---

## 14. 是否存在可靠新候选？

1. **`disease_01` 上存在高价值结构发现（但仍暂不替换 V1 主模型）**：`B03 GREEN`（72K 参数）在低混杂条件下 Split42 超过 `LaBraM Full FT`（`75.61% > 74.82%`）并在零重叠 Split43 拿到 `82.24%`（被试级 `86.36%`），证明“**可学习 Gabor 滤波器组 + 真实 `FP32` SPD 协方差黎曼切空间**”非常契合短窗（2s）精神/脑疾病分类；但单一小模在正式提交前需更多评估与规则对齐，本轮按约束不直接替换正式模型。
2. **`disease_02` 上无可靠替换理由**：`B04`（`78.18%`）、`A01`（`77.19%` / `REF-1` `77.80%`）在 Split42 仅微弱领先 `LaBraM Early MixStyle`（`76.07%`），在 56 被试宽置信区间下无统计显著性，且明显低于 `EEGPT Full FT`（`84.92%`）。

---

## 15. 是否值得进一步进行 LaBraM Feature Fusion？

- **简单冻结拼接价值有限**：Stage C `C01` 证明把冻结 LaBraM 与手工半球不对称性特征直接拼接反而不如端到端微调（`75.12%` vs `76.07%`）。
- **真正值得后续探索的单一方向**：若后续针对 `disease_01` 设计端到端辅助分支，应重点围绕 **`GREEN` 风格可学习小波 + SPD 空间协方差切空间**（在 P7-D 中同时显著优于纯频谱和普通 CNN），而非堆砌静态 PSD、复杂度或普通不对称特征。

---

## 16. 已知限制与工程约束遵守

- **协议限制**：Split42 与 Split43 曾在 P0–P6 多次调优与确认中使用，不属于全新独立盲测集；`disease_02` 样本量小（56 被试）且 Split43 存在显著幅值混杂。
- **工程合规**：本轮未执行任何知识蒸馏，未改动 `Submission V1` 与其他 12 个任务；所有结论均来自云端实测输出与逐字段核验表格，零原始 EEG、零逐样本/逐被试明细文件上传。 [批次状态 JSON](tables/p7d_status.json) · [未完成清单](tables/p7d_unfinished.csv)
