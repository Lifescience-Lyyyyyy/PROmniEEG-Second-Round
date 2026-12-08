# OmniEEG Challenge 2026 · Team 22

## 比赛

我们参加复赛的 7 个赛道、14 个任务。最终材料和官方评测要求见[比赛规则](docs/competition_rules.md)。

## 数据

覆盖 14 个任务、439,423 个训练窗口。[数据概览](docs/data_overview.md)包含被试和标签分布、存储形状，以及 14 个任务的信号频谱和按类别汇总图。[电极与模型适配](docs/electrodes.md)记录各任务的标准电极、双极导联、近邻策略和待确认的帽型。

## 进度与成绩

- **E00**　数据概览、独立代码发布、双卡批次调度和成绩汇总入口已就绪。
- **E01**　统一 DataLoader、被试级划分、Linear Probe 和 Checkpoint 评测已实现。第一轮 TI-ONE 冻结骨干基线已完成汇总。
- **成绩**　内部验证已覆盖 15 个全覆盖模型 × 14 个任务共 210 项冻结骨干基线、14 项频谱单支与 210 项频谱融合全部结果（已移除低覆盖的 CodeBrain 与 LEAF）。[冻结骨干基线](docs/evaluation_round1.md) · [频谱单支与融合](docs/evaluation_spectral_fusion.md) · [实验记录](experiments/registry.csv)
- **CBraMod P0**　14 个任务的四种适配方法与 `baseline2` 成绩见 [CBraMod 五方法对比](docs/evaluation_cbramod_p0.md)。
- **全量微调**　五个骨干在 14 个任务上的全量微调、CBraMod 冻结适配和各自基线见 [五骨干对比](docs/evaluation_full_finetuning.md)。
- **LaBraM 随机分类头**　固定已微调骨干，比较 5/10 个随机初始化 MLP 头、三种投票和共同错判。[随机种子与投票分析](docs/evaluation_labram_head_seeds.md)
- **被试划分稳健性**　LaBraM Atom-L* 和 EEGPT 的五任务 Split43 对比，以及 `stimulus_02` 三折留一被试验证。[划分稳健性评估](docs/evaluation_split_robustness.md)
- **扩展微调**　15 组 Split43 扩展与 20 组新骨干 Split42 微调。[五骨干划分稳健性](docs/evaluation_split_robustness_extended.md) · [九骨干筛选](docs/evaluation_new_backbone_screening.md)
- **LaBraM P1**　两任务八组跨被试微调实验及历史对照，包含方法排名、逐层权重变化和 SupCon 配对诊断。[跨被试泛化与微调对比](docs/evaluation_p1_generalization.md)
- **LaBraM P2**　五任务三种 EEG 数据增强，含 Split42 选优、Split43 固定轮次确认和 checkpoint 配对分析。[脑电数据增强评估](docs/evaluation_p2_augmentation.md)
- **LaBraM P3**　五任务四种特征空间增强，与原始 Full FT 及 P2 对比。[特征空间增强评估](docs/evaluation_p3_feature_augmentation.md)
- **LaBraM P4**　五任务的 checkpoint 插值、Model Soup、独立划分确认与冻结骨干对照。[权重融合评估](docs/evaluation_p4_model_soup.md)
- **SSVEP P7**　五种方法在 `ssvep_01` 两个被试隔离验证折上的成绩及相对 LaBraM 的配对差值。[SSVEP 专项基准](docs/evaluation_p7_ssvep_specialist_benchmark.md)
- **DANTE-Adapt P7**　七个 200 Hz 任务上 `Fine-only*`、`Uniform*` 与 `Adaptive` 相对 `LaBraM Atom-L*` 原始 Full FT 的机制消融、门控与压缩诊断。[DANTE 自适应分词评估](docs/evaluation_p7_dante.md)
- **Motor02 P7-M**　`motor_02` 上 11 种运动想象专用算法（6 种传统空间滤波/黎曼几何 + 5 种轻量化神经网络）在 Split42/Split43 相对 LaBraM 的双折基准、跨被试稳定性与错误互补性评估。[Motor02 专用算法基准](docs/evaluation_p7_motor02.md)
- **Disease P7-D**　`disease_01` 与 `disease_02` 上 65 组疾病专用基准（传统频谱/黎曼切空间/连接/1/f 分解、`A2-A1` 参考消融、`CONFOUND` 质量探针与 5 种轻量化神经模型），发现 `B03 GREEN` 在 `disease_01` 取得 `75.61% / 82.24%` 领先及 `disease_02 Split43` 幅值混杂诊断。[疾病专用算法基准](docs/evaluation_p7_disease_specialists.md)
- **Dataset Provenance Audit**　14 个复赛任务与 COS 公开原库跨采样率只读波形及预处理核验：10 项取得 `|R| = 0.9592–0.9996` 波形实锤（含 `sleep_02` Expert 1、`disease_01/02` 正负标签语义、`stimulus_01` 内嵌 `128 Hz` 实测、50 Hz 陷波与删减导联清单），并以 `80–250 Hz` 证伪 `reliability_02` 暂定候选。[公开原库波形与预处理核验](docs/evaluation_dataset_provenance_align.md)

## 三人分工

| 成员 | 建议负责 | COS 同步前缀 |
| --- | --- | --- |
| A | 数据划分与评测核对 | `code/member_a/` |
| B | 骨干、训练与基线 | `code/member_b/` |
| C | 发布、运行和成绩汇总 | `code/member_c/` |

## 三个操作

1. **发布**　从本地 commit 打包代码、批次清单和配置，由各自的 COSBrowser 同步目录上传。
2. **运行**　在 TI-ONE 使用发布命令启动固定批次，查看每次运行的日志与回执。
3. **汇总**　下载本队 COS 输出，汇总各成员的 bACC、状态和产物路径。

[同步设置和三条命令](docs/deployment.md) · [批次配置和续训](docs/orchestration.md)

## E01 数据检查

在 TI-ONE 解压发布包，在解压目录执行：

```bash
python -m benchmark check-data --dataset all
python -m benchmark prepare-splits --seed 42
```

[模型接入、评测与 TensorBoard](benchmark/README.md)
