# OmniEEG 公开训练数据概览

14 个任务、7 个赛道，共 439,423 个训练窗口。Lance 行数与 26 个 Metadata 分片的窗口汇总一致。

## 训练数据分布

![各任务窗口数和被试数](figures/signal_analysis/01_dataset_sizes.png)

![各任务标签比例](figures/signal_analysis/02_label_distributions.png)

![存储通道数和窗口时长](figures/signal_analysis/07_shape_overview.png)

## 信号抽检

2026 年 11 月 25 日，每个任务按窗口随机抽取 1,024 个样本，种子为 42。14 个任务共 14,336 个窗口均产出了 Welch 功率谱和振幅统计。抽检范围内 NaN/Inf 点数与恒定通道数均为 0。

- 统计使用完整存储窗口的全部通道和时间点，包含其中可能存在的非 EEG 通道。`valid_length` 和 `channel_mask` 单独汇总。
- 抽样窗口的 `valid_length` 均等于 `C × T`。其中 `reliability_02` 为单通道，`C × T` 同时等于 `T`。`stimulus_02` 的 1,024 个抽样窗口均缺少通道掩码，有效通道数仍待确认。
- 跨任务归一化频谱统一展示 0–100 Hz。`reliability_02` 按 1,000 Hz 原采样率分析，完整频谱保留至 500 Hz。信号物理单位和具体预处理历史仍待确认。

![14 个任务的归一化功率谱，0–100 Hz](figures/signal_analysis/04_normalized_psd.png)

- [各任务完整频谱](figures/signal_analysis/03_psd_by_task.png)
- [相对频带功率](figures/signal_analysis/05_bandpower.png) · [RMS 与绝对振幅](figures/signal_analysis/06_amplitude.png)
- [按类别的归一化功率谱](figures/signal_analysis/08_class_psd.png) · [按类别的相对频带功率](figures/signal_analysis/09_class_bandpower.png)
- [任务汇总 CSV](figures/signal_analysis/summary.csv) · [频谱、标签计数及质控 JSON](figures/signal_analysis/report.json)

## 数据规格

| Dataset alias | 赛道 | 任务 | Lance 行数 | Metadata 窗口 | Hz | 存储 C | 存储 T | 时长 (s) | K | 标签值 | 信号单位 | Lance data 类型 | 信号估算 (GiB) | 分片 | 核验状态 |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | ---: | ---: | --- |
| reliability_01 | 信号可靠性 | 闭眼／睁眼分类 | 37,220 | 37,220 | 200 | 58 | 400 | 2 | 2 | 0, 1 | 未知 | <code>fixed_size_list&lt;item: float&gt;[23200]</code> | 3.217 | 2 | 1,024 个窗口抽样通过 |
| reliability_02 | 信号可靠性 | 候选事件是否通过自动伪迹筛除 | 34,526 | 34,526 | 1000 | 1 | 2000 | 2 | 2 | 0, 1 | 未知 | <code>fixed_size_list&lt;item: float&gt;[2000]</code> | 0.257 | 2 | 1,024 个窗口抽样通过 |
| disease_01 | 疾病诊断 | 二分类疾病诊断 | 7,560 | 7,560 | 200 | 19 | 400 | 2 | 2 | 0, 1 | 未知 | <code>fixed_size_list&lt;item: float&gt;[7600]</code> | 0.214 | 1 | 1,024 个窗口抽样通过 |
| disease_02 | 疾病诊断 | 二分类疾病诊断 | 5,660 | 5,660 | 200 | 20 | 2000 | 10 | 2 | 0, 1 | 未知 | <code>fixed_size_list&lt;item: float&gt;[40000]</code> | 0.843 | 1 | 1,024 个窗口抽样通过 |
| sleep_01 | 睡眠分期 | 五阶段睡眠分期 | 123,519 | 123,519 | 200 | 4 | 6000 | 30 | 5 | 0, 1, 2, 3, 4 | 未知 | <code>fixed_size_list&lt;item: float&gt;[24000]</code> | 11.043 | 5 | 1,024 个窗口抽样通过 |
| sleep_02 | 睡眠分期 | 五阶段睡眠分期 | 78,898 | 78,898 | 200 | 6 | 6000 | 30 | 5 | 0, 1, 2, 3, 4 | 未知 | <code>fixed_size_list&lt;item: float&gt;[36000]</code> | 10.581 | 4 | 1,024 个窗口抽样通过 |
| emotion_01 | 认知与情绪识别 | 九类情绪分类 | 9,324 | 9,324 | 200 | 30 | 2000 | 10 | 9 | 0, 1, 2, 3, 4, 5, 6, 7, 8 | 未知 | <code>fixed_size_list&lt;item: float&gt;[60000]</code> | 2.084 | 1 | 1,024 个窗口抽样通过 |
| emotion_02 | 认知与情绪识别 | 三类情绪分类 | 12,909 | 12,909 | 200 | 62 | 2000 | 10 | 3 | 0, 1, 2 | 未知 | <code>fixed_size_list&lt;item: float&gt;[124000]</code> | 5.963 | 1 | 1,024 个窗口抽样通过 |
| stimulus_01 | 自然刺激解码 | 听觉注意方向 | 26,820 | 26,820 | 200 | 128 | 400 | 2 | 2 | 0, 1 | 未知 | <code>fixed_size_list&lt;item: float&gt;[51200]</code> | 5.116 | 2 | 1,024 个窗口抽样通过 |
| stimulus_02 | 自然刺激解码 | 普通话四声分类 | 74,714 | 74,714 | 200 | 128 | 400 | 2 | 4 | 0, 1, 2, 3 | 未知 | <code>list&lt;item: float&gt;</code> | 14.251 | 3 | 1,024 个窗口抽样通过 |
| motor_01 | 运动想象 | 四类运动想象 | 6,547 | 6,547 | 200 | 64 | 800 | 4 | 4 | 0, 1, 2, 3 | 未知 | <code>fixed_size_list&lt;item: float&gt;[51200]</code> | 1.249 | 1 | 1,024 个窗口抽样通过 |
| motor_02 | 运动想象 | 四类运动想象 | 4,206 | 4,206 | 200 | 22 | 800 | 4 | 4 | 0, 1, 2, 3 | 未知 | <code>fixed_size_list&lt;item: float&gt;[17600]</code> | 0.276 | 1 | 1,024 个窗口抽样通过 |
| ssvep_01 | SSVEP | 40 类刺激频率识别 | 10,080 | 10,080 | 200 | 60 | 200 | 1 | 40 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39 | 未知 | <code>fixed_size_list&lt;item: float&gt;[12000]</code> | 0.451 | 1 | 1,024 个窗口抽样通过 |
| ssvep_02 | SSVEP | 40 类刺激频率识别 | 7,440 | 7,440 | 200 | 60 | 400 | 2 | 40 | 0, 1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11, 12, 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24, 25, 26, 27, 28, 29, 30, 31, 32, 33, 34, 35, 36, 37, 38, 39 | 未知 | <code>fixed_size_list&lt;item: float&gt;[24000]</code> | 0.665 | 1 | 1,024 个窗口抽样通过 |

## 统计口径

- 存储 C 和 T 来自 Metadata 的窗口形状统计，时长按 T ÷ 采样率计算。有效通道和有效长度依赖掩码与长度字段。
- 信号估算按形状、窗口数及每个 Float32 元素 4 字节计算，合计约 56.21 GiB。磁盘压缩与索引、列开销另计。
- 采样率、标签顺序来自 Metadata task manifest，任务含义见[比赛规则](competition_rules.md)。睡眠阶段编码及 SSVEP 标签到频率的映射按任务核对。
- 全量窗口计数来自 Lance profile 与官方公开训练索引。逐窗口 ID 对账及去重仍需在平台内完成。电极词表包含 1,054 个键。实际记录的 66 种通道布局及标准名称见 [电极与模型适配](electrodes.md)。

<details>
<summary>按窗口数、赛道和声明类别数查看原统计图</summary>

![按数据集的训练窗口数](figures/training_windows.svg)

![按赛道的训练窗口数](figures/track_windows.svg)

![存储通道与推算时长](figures/channel_duration.svg)

![按数据集的声明类别数](figures/class_counts.svg)

</details>

## Benchmark 工程影响

- 最大和最小任务分别为 sleep_01 与 motor_02，窗口数相差 29.4 倍。分别记录任务和赛道成绩，多任务采样时审计各任务曝光量，避免总窗口较大的任务决定聚合表现。
- 按任务保留原始采样率、窗口长度、通道顺序与掩码。先验证公开预训练权重的输入合同，将需要的重采样、裁剪、padding 和通道映射及其边界条件写进实验配置。
- 在平台内确认 `valid_length`、`channel_mask` 的实际语义及官方批处理口径。信号物理单位待核时，记录训练预处理使用的尺度假设。
- 输出头和标签顺序按 alias 配置。真实类别频数应在确定被试级划分后单独计算，统一编码前先验证可逆映射，按官方 bACC 口径评估。
- 划分以被试为单位，在训练和验证之间检查被试隔离及重复窗口。仅用训练折拟合归一化、对齐和类别权重，禁止使用隐藏测试集进行拟合或选参。
