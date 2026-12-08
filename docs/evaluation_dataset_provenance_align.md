# OmniEEG 14 任务公开原库波形对齐与预处理核验报告

**为系统核实复赛 14 个任务官方训练数据与常见公开文献原库的对应关系、重采样比例、滤波/陷波处理、删减导联及标签/专家评分语义，我们在腾讯云 COS 数据集中开展了纯只读、聚合级技术核验（两轮累计抽取代表性记录比对：第一轮全 14 任务 `dataset_align`；第二轮针对 4 个待定任务的专项排查）。全部核验均遵守竞赛公平准则，仅统计通道/采样率/滤波与步长等预处理规律，不输出任何被试身份映射表或作弊用途统计。实测结果显示：在 COS 上具备可读原始 EEG 文件的 12 个任务中，共有 10 个任务取得多通道波形级铁证对齐（带通归一化互相关峰值 `|R| = 0.9592 – 0.9996`，极性一致为 `+1`），1 个暂定候选（`reliability_02`）经高频段检验证伪，1 个（`stimulus_02`）受限于 4 文件抽样范围暂未直接命中，另 2 个（`emotion_02` 与 `ssvep_02`）在当前 COS 目录缺少可用脑电数据。**

![14 任务公开原库波形相关性与核验结论](figures/dataset_provenance/fig01_provenance_waveform_correlation.png)

**图 1｜14 个复赛任务与候选公开原库的波形互相关核验总览。** 10 个任务在 `1–40 Hz` 零相位带通与多相重采样后呈现 `|R| ≥ 0.959` 的多通道确定性匹配；`reliability_02` 虽在 `1–120 Hz` 低频段出现单通道 `0.8847` 峰值，但在 `80–250 Hz` HFO 频段中位相关性仅 `0.022` 而被证伪。 [PDF](figures/dataset_provenance/fig01_provenance_waveform_correlation.pdf) · [SVG](figures/dataset_provenance/fig01_provenance_waveform_correlation.svg) · [总汇总表](tables/dataset_provenance_merged_summary.csv)

---

## 1. 核验方法与两轮设计

1. **多相重采样与零相位对齐**：使用 `fractions.Fraction` + `scipy.signal.resample_poly` 将各原库记录（`128 / 160 / 250 / 256 / 512 / 1000 / 1024 Hz`）重采样至比赛官方采样率（13 任务为 `200 Hz`，`reliability_02` 为 `1000 Hz`），在 `1–40 Hz`（`reliability_02` 扩展至 `120 Hz` 及 `80–250 Hz` HFO 频段）做四阶 `sosfiltfilt` 零相位带通。
2. **向量化多通道滑动互相关**：对每条记录预计算 `rfft` 与滑窗前缀和方差，计算多达 8 个规范化对齐导联上的平均归一化互相关 `R(lag)`，同时输出未滤波原始波形相关系数 `raw_corr`、CAR 重参考相关系数 `car_corr`、幅度单位比 `std_comp / std_orig`、`<1 Hz` 低频占比、50 Hz 工频相对邻频能量比及连续窗真实滑窗步长。
3. **两轮推进记录**：
   - **第一轮（14 任务全扫，[汇总 CSV](tables/dataset_provenance_round1_summary.csv)）**：当场实锤 `sleep_02`、`disease_02`、`motor_02`、`sleep_01`、`motor_01`、`reliability_01`、`emotion_01`、`ssvep_01` 共 8 个任务（`0.9592 – 0.9996`），同时暴露 `disease_01`（列顺序硬编码错位）、`stimulus_01`（`.mat` 实际内嵌 `128 Hz` 而非 `512 Hz`）、`stimulus_02`（扫描停留在 `PassiveListening` 1000 Hz 部分）及 `reliability_02`（单通道正负乱跳假匹配嫌疑）4 个待查项。
   - **第二轮（4 任务专项，[专项 CSV](tables/dataset_provenance_round2_focused4.csv)）**：总耗时仅 `31.3 s`，按 `Channel_Labels/` 真导联序修正 `disease_01`（升至 `0.9851`），按内嵌 `128 Hz` 修正 `stimulus_01`（升至 `0.9687`），定向扫描 `ReadingAloud/` 检查 `stimulus_02`，并在同滞后点追加 `80–250 Hz` 检验直接证伪 `reliability_02` 候选。

---

## 2. 全部 10 个“波形级铁证实锤”原库总表

| 比赛任务 | 实锤原库 | 采样率变换 | 实测最高 `\|R\|` | 未滤波 `raw_r` 中位 | 单位比 `comp/orig` | 实测步长 | 明确删减导联 | 核实确认的关键标签与预处理规则 |
|---|---|---:|---:|---:|---:|---|---|---|
| `sleep_02` | ISRUC-Sleep Subgroup I | `200 → 200 Hz` | **0.9996** | `+0.9963` | `9.93e+05` (V→µV) | `30.0 s` | `LOC-A2, ROC-A1, X1–X4` | **采用 Expert 1 评分**（匹配 `24/24`，而 Expert 2 为 `18/24`）；保留 6 导 EEG，含 50 Hz 陷波 |
| `disease_02` | Mumtaz MDD EEG | `256 → 200 Hz` | **0.9980** | **`+0.9999`** | `9.98e+05` (V→µV) | `10.0 s` | `23A-23R, 24A-24R` | **实锤 `H → y=0`，`MDD → y=1`**；`EC`/`EO` 无重叠 10 s 窗精确重合，含强 50 Hz 陷波 |
| `motor_02` | BCI Competition IV-2a | `250 → 200 Hz` | **0.9949** | `+0.9488` | `9.38e+05` (V→µV) | `8.0 s` | `EOG-LEFT, EOG-CENTRAL, EOG-RIGHT` | 包含 `E` 会话（`.gdf`）四类标签；保留 22 导 EEG，含 50 Hz 陷波 |
| `sleep_01` | HMC Sleep Staging v1.1 | `256 → 200 Hz` | **0.9948** | `+0.9430` | `9.00e+05` (V→µV) | `30.0 s` | `CHIN, E1-A2, E2-A2, ECG` | COS 上唯一完整下载的 `SN012.edf` 直接连续命中 20 窗；保留 4 导 EEG |
| `motor_01` | PhysioNet EEGMMIDB | `160 → 200 Hz` | **0.9935** | `+0.9487` | `9.41e+05` (V→µV) | `8.3 s` | 无（全 64 导） | `S001R04` / `S002R04` 精准命中左右手想象任务 `y=[0, 1]` |
| `reliability_01` | OpenNeuro ds007176 | `1000 → 200 Hz` | **0.9895** | `+0.5529` | `8.38e+05` (V→µV) | `2.0 s` (V0) | `HEO, VEO` | `sub-CTR001/ses-V0` 连续命中 24 个无重叠 2 s 窗（`raw_r=+0.986`）；60 导删眼电为 58 导 |
| `emotion_01` | FACED | `250 → 200 Hz` | **0.9890** | `+0.6851` | `1.53e+03` | `10.0 s` | **`A1, A2`** | `sub-000` 连续 3 窗步长精确 `10.0 s`（验证每段 30 s 切 3×10 s）；32 导删 `A1/A2` 为 30 导 |
| `disease_01` | Nasrabadi ADHD EEG | `128 → 200 Hz` | **0.9851** | `+0.8236` | `0.868` | `2.0 s` | 无（全 19 导） | **第二轮修正 19 列序后实锤：`ADHD → y=1`，`Control → y=0`**；无重叠 2 s 窗，滤除强烈 50 Hz 干扰 |
| `stimulus_01` | Cocktail Party (Dryad) | **`128 → 200 Hz`** | **0.9687** | `+0.8476` | `0.0017` | `2.0 s` | 无（全 128 导） | **第二轮实锤 `.mat` 内嵌采样率为 `128 Hz`**（非 512 Hz）；`Subject1_Run1` 精确 2.0 s 无重叠切窗 |
| `ssvep_01` | BETA | `250 → 200 Hz` | **0.9592** | `+0.9514` | `0.996` (同 µV) | `3.0 s` | **`A1, A2, CB1, CB2`** | `S1/S10/S11/S12.mat` 稳态命中，64 导去 4 导为 60 导，每试次间隔 3.0 s 取 1 s 窗 |

---

## 3. 第二轮 4 项专项排查与预处理规律

![第二轮 4 项专项排查与 50 Hz 工频陷波对比](figures/dataset_provenance/fig02_focused_resolution_and_preprocessing.png)

**图 2｜（左）第二轮针对 4 个疑难任务的原库核验对比；（右）7 个已确认任务原始记录与比赛数据的 50 Hz 工频能量比（对数尺度）。** `disease_01` 修正 19 列名称顺序后从 `0.807` 跃升至 `0.985`；`stimulus_01` 按 `.mat` 内嵌 `128 Hz` 上采样至 `200 Hz` 后从 `0.437` 跃升至 `0.969`；而 `reliability_02` 在 `80–250 Hz` HFO 频段相关性崩塌至 `0.022`。 [PDF](figures/dataset_provenance/fig02_focused_resolution_and_preprocessing.pdf) · [SVG](figures/dataset_provenance/fig02_focused_resolution_and_preprocessing.svg)

### 3.1 其余 4 个任务的确切核验结论

1. **`reliability_02`（暂定候选 `OpenNeuro ds003555-HFO`）— 高度证伪（假阳性碰撞）**：
   - 虽然在 `1–120 Hz` 频段单通道滑动 24 万点可撞出 `0.8847`，但在**相同滞后点**下，`80–250 Hz` HFO 核心频带中位相关仅 **`0.022`**（范围 `0.000–0.115`）；同时极性正负混杂（`pol_pos_frac = 0.42`）、幅度比在 `[0.48, 2.90]` 大幅漂移（IQR `[0.75, 1.54]`）、步长完全无规律（`27.0 s / 53.8 s / 87.5 s`）。该候选库不能作为 `reliability_02` 的原库依据。
2. **`stimulus_02`（`ChineseEEG-2 ReadingAloud`）— 4 文件抽样未实锤**：
   - 仅抽样读取 `ReadingAloud/sub-f1` 下 4 个文件（`250 Hz`），最高相关 `0.4520`（极性 `-1`、`raw_r = -0.144`）。考虑到朗读部分共 4 名被试而比赛训练集仅含 3 名，抽中的 `sub-f1` 可能恰好不在训练集中或不在样本切段内；不过频谱审计已证实比赛 `stimulus_02` 数据经历了极强的 `<1 Hz` 高通（`0.279 → 0.007`）与 `50 Hz` 陷波（`402.3 → 0.001`）。
3. **`emotion_02`（`SEED`）与 `ssvep_02`（`Wang Benchmark SSVEP`）**：
   - COS `original/emotion_02/SEED/` 仅含 `license.pdf`，无 EEG 文件；`original/` 下无 `ssvep_02` 对应原库目录，两项保留未检验标记。

---

## 4. 合规建模启发（仅基于官方训练特征机制）

1. **统一 `200 Hz` 上下重采样带来显著高频/有效带宽差异**：`disease_01`（原 `128 Hz`，Nyquist 64 Hz）与 `stimulus_01`（原 Dryad `.mat` 实为 `128 Hz`）是由低采样率上采样至 `200 Hz`，其 `> 60 Hz` 高频几乎不含真实生理信息，人工特征工程应重点关注 `1–45 Hz`。
2. **明确的工频与高通预处理规则**：`disease_01`、`disease_02`、`motor_02`、`sleep_02` 与 `stimulus_02` 在比赛端均施加了强 50 Hz 陷波与极低频衰减（`disease_02` `50 Hz` 比值 `0.631 → 0.021`），设计频域带通/小波特征应规避 50 Hz 凹口干扰。
3. **验证标签物理对应关系**：彻底确认 `disease_01` 中 `ADHD=1 / Control=0`、`disease_02` 中 `MDD=1 / H=0`（且静息态 `EC/EO` 片段呈现 `raw_r=+1.000` 精确无重叠 10 s 对齐），以及 `sleep_02` 与 ISRUC **Expert 1** 高度一致的标签语义。
