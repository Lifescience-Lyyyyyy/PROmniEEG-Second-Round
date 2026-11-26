# 任务电极与模型通道适配

本页按 14 个公开训练任务、66 种实际布局整理。标准命名、差分导联、未确认帽型标签分别记录。
归并后有 66 个标准电极名称、63 条双极导联、2 个待核标签，以及 256 个分属于两套未确认帽型的标签。每窗通道数以布局内的实测输入行数为准。

- [66 种布局及标准化通道顺序](tables/electrode_layouts.csv)
- [原写法与标准名对照](tables/electrode_alias_crosswalk.csv)
- [19 个模型 × 14 个任务适配明细](tables/model_electrode_adaptations.csv)

## 各任务实测通道

| 任务 | 布局数 | 每窗通道数 | 归并后的标签数 | 标签概览与注意事项 |
| --- | ---: | ---: | ---: | --- |
| reliability_01 | 1 | 58 | 58 | 标准命名；LEAF 检查模板槽位冲突。 |
| reliability_02 | 52 | 1 | 52 | 1000 Hz，每窗仅一条导联。52 种布局各对应一个有方向的差分信号，见布局表。 |
| disease_01 | 1 | 19 | 19 | 常用 19 路标准命名。 |
| disease_02 | 1 | 20 | 20 | 旧颞区名归并，A2–A1 是一条差分信号。 |
| sleep_01 | 1 | 4 | 4 | C3-M2、C4-M1、F4-M1、O2-M1。去 EEG 前缀，保留原始乳突导联与极性。 |
| sleep_02 | 1 | 6 | 6 | C3-A2、C4-A1、F3-A2、F4-A1、O1-A2、O2-A1。保留 A1/A2 参考端点，独立于 M1/M2。 |
| emotion_01 | 2 | 30 | 30 | 两个布局的旧颞区名归并，分别核验模型入口。 |
| emotion_02 | 1 | 62 | 62 | CB1、CB2。CB1/CB2 标签保留待核；部分模型显式排除两路。 |
| stimulus_01 | 1 | 128 | 128 | A 组 1–32；B 组 1–32；C 组 1–32；D 组 1–32。帽型版本和坐标待核。 |
| stimulus_02 | 1 | 128 | 128 | E 组 1–128。帽型版本和坐标待核。 |
| motor_01 | 1 | 64 | 64 | 清除末尾点号，按标准大小写呈现。 |
| motor_02 | 1 | 22 | 22 | 22 路；固定低通道数模型需检查容量。 |
| ssvep_01 | 1 | 60 | 60 | 60 路；LEAF 可能保留 PO3/PO4 并排除对应冲突输入。 |
| ssvep_02 | 1 | 60 | 60 | 60 路；同一标签的大小写归一。 |

## 标准化规则

- 去除名称首尾空白、EEG 前缀、末尾点号以及 REF、LE、AVG、AR 参考标注，统一大小写和连字符。T3→T7、T4→T8、T5→P7、T6→P8，双极导联逐端处理。原始写法只留在对照表中。 [ACNS 电极命名指南](https://www.acns.org/UserFiles/file/EEGGuideline2Electrodenomenclature_final_v1.pdf)
- F4-M1、C3-A2 等各计作一条有方向的双极导联，保留差分信号和极性。A1/A2 与 M1/M2 分别保留。前者可指耳垂，后者可指乳突，具体以原始元数据为准。 [ACNS 技术指南](https://www.acns.org/UserFiles/file/Guideline5-MinimumTechnicalStandardsforPediatricEEG_v1.pdf)
- stimulus_01 的字母组编号和 stimulus_02 的 E 编号保留各自帽型命名空间。帽型待确认时只报告标签，A1/A2 后续也要按对应电极帽解读。
- CB1、CB2 作为 emotion_02 已观测标签保留。缺少经过核实的标准坐标时，在模型适配表中记录排除或未解析。

## 哪些模型需要特殊处理

| 模型 | 处理策略 |
| --- | --- |
| REVE、BrainOmni、LUNA、DIVER-1、BrainCodes、LEAD、ERP-FM | 坐标模型。两个双极端点均可解析时，默认编码坐标中点。可显式选择阳极坐标。REVE 优先用其原版位置库，其余模型按已配置 MNE 模板或帽型。 |
| LaBraM Base、LaBraM Atom-L*、NeuroLM、EEGPT、ST-EEGFormer、LEAF | 离散词表模型。双极导联先核验两端，再尝试阳极索引。记录近似映射、重复索引和未知电极，Atom-L* 遇未知电极报错。 |
| CBraMod、Uni-DMFM、SeeEEG / DINOv3、CodeBrain | 静态入口沿用实测输入顺序。CodeBrain 的原生入口最多 19 路。 |
| LEAF | 作者 65 槽位模板会插值。PO5/PO3 或 PO6/PO4 冲突时保留实测的 PO3/PO4；其余冲突及实测模板位不足需单独检查。 |
| FEMBA、ZUNA | FEMBA 需要真实的 22 路规定双极模板。ZUNA 独立重建入口要求带可信 XYZ 的 FIF。 |

高密度帽的近邻策略需要先确认帽型和坐标系，再显式启用。当前实现以同一 head frame 下 35 mm 为阈值做确定性一对一匹配，记录距离与未选通道。这两套帽型本轮仍待确认，因此明细中的默认结果未应用这条近邻策略。 [Braindecode 位置解析](https://braindecode.org/stable/generated/channels/braindecode.modules.resolve_channel_positions.html) · [REVE 位置库](https://huggingface.co/brain-bzh/reve-positions)

适配表按最新本地静态审计生成。19 个模型共 1,254 项布局检查，1,029 项入口静态通过，包含原顺序通过、已标记的近似及明确的子集策略。其余 225 项保留未解析、模型约束或 FIF 要求。第一轮实际完成情况见 [Benchmark 结果](evaluation_round1.md)。
