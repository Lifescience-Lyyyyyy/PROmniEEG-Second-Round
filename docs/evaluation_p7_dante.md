# P7 · DANTE-Adapt 多任务自适应时间分词基准评估

**7 项公开任务的 Split42 平均验证集 bACC 顺序为 `Adaptive` 64.44% > `Uniform*` 64.35% > `Original LaBraM Full FT` 63.83% > `Fine-only*` 63.07%。** 将 125 ms 细粒度时间切片按连续 Chunk 合并后在 **6/7 任务** 优于无压缩的 `Fine-only*`（均值 **+1.29 pp**）；`Adaptive` 在 **5/7 任务** 优于 `Original FT`（均值 **+0.61 pp**），其中 `ssvep_01`、`disease_01` 与 `ssvep_02` 分别提升 **+2.02**、**+1.95** 与 **+1.88** 个百分点。然而机制诊断同时揭示了两个限制继续放大增益的关键瓶颈：**推理期表征融合尺度失衡**（关停 DANTE 分支后 `disable_dante` 在 6/7 任务上 Δ = 0.00 pp）与 **Router 压缩惩罚饱和**（6/7 任务直接贴紧 `max_chunk_len = 8` 护栏，保留率锁死在 12.5%）。

![Split42 七任务四方法验证集 bACC 热图与分解消融差值](figures/p7_dante/p7_dante_scores.png)

**图 1｜7 个任务 × 4 种方法的 Split42 验证集性能总览。** 左图以逐行归一化热图展示 `Original FT`、`DANTE Fine-only*`、`DANTE Uniform*` 与 `DANTE Adaptive` 的验证集 bACC（红框标出每行最高分），最底行汇总 7 任务等权均值；右图对应各步骤分解增益（pp）。`*` 表示该变体已在云端 H20 上完成全部训练轮次并保存权重，仅在末行写回 `result.json` 时因无 Router 诊断字段产生 `NaN` 中断，表中与曲线均直接解析自完整训练日志。 [PDF](figures/p7_dante/p7_dante_scores.pdf) · [SVG](figures/p7_dante/p7_dante_scores.svg) · [总表数据](tables/p7_dante_all_methods_summary.csv)

## 七任务对比成绩

全部实验严格复用被试隔离划分 `public_alias_20261118_001-subject80-v2-seed42`（Split42，train/val 被试交集严格为 0）与公开骨干 `LaBraM Atom-L*`（`atom-large.safetensors`，`ff09aeda...`）。`Original FT` 来自经全部合同核对匹配的历史基线批次 `full-ft-four-models-dataset-first-20261202`。

| 任务 | 家族 · 导联 · 时长 | Original FT | Fine-only* | Uniform* | Adaptive | Δ(Uni*−Fine*) | Δ(Adp−Uni*) | Δ(Adp−Orig) | 最佳轮次 (F / U / A) |
| --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | :---: |
| `motor_02` | Motor · 22ch · 4s | 56.76% | 54.74% | 56.97% | **57.38%** | +2.23 pp | +0.41 pp | **+0.62 pp** | 8 / 7 / 3 |
| `disease_01` | Disease · 19ch · 2s | 74.82% | 74.63% | **77.93%** | 76.77% | +3.30 pp | −1.16 pp | **+1.95 pp** | 6 / 17 / 13 |
| `ssvep_01` | SSVEP · 60ch · 1s | 18.89% | 20.53% | **24.09%** | 20.91% | +3.56 pp | −3.18 pp | **+2.02 pp** | 2 / 26 / 6 |
| `disease_02` | Disease · 20ch · 10s | 75.48% | 75.36% | **75.53%** | 75.36% | +0.17 pp | −0.17 pp | −0.13 pp | 2 / 2 / 1 |
| `motor_01` | Motor · 64ch · 4s | 71.03% | 68.66% | 69.25% | **71.26%** | +0.59 pp | +2.01 pp | **+0.22 pp** | 28 / 6 / 33 |
| `ssvep_02` | SSVEP · 60ch · 2s | 86.46% | 87.71% | 86.60% | **88.33%** | −1.11 pp | +1.73 pp | **+1.88 pp** | 34 / 18 / 22 |
| `emotion_02` | Emotion · 62ch · 10s | **63.35%** | 59.84% | 60.11% | 61.07% | +0.27 pp | +0.96 pp | −2.28 pp | 2 / 14 / 1 |
| **7-Task Mean** | — | **63.83%** | **63.07%** | **64.35%** | **64.44%** | **+1.29 pp** | **+0.09 pp** | **+0.61 pp** | — |

与历史 V1 竞争参考相比（仅作参考，不混入同一控制组）：`motor_02` Uniform4 Soup 为 59.00%，`disease_02` Early MixStyle 为 76.07%，`ssvep_02` FT + Spatial Soup 为 89.58%；当前单模型 `DANTE-Adapt Adaptive` 在 Split42 上仍低于上述最优专题配方，且 **不替换当前正式 Submission V1**。

## 逐轮动力学与门控演化

![三个变体在七个任务上的逐轮验证集 bACC 曲线与最佳轮次星标](figures/p7_dante/p7_dante_dynamics.png)

**图 2｜三变体逐轮验证集 bACC 动力学（Split42）。** 长窗低被试/少样本任务（`disease_02` 10s、45 训练被试；`emotion_02` 10s、10 训练被试）在 Adaptive 第 1 轮即见顶，随后训练迅速过拟合触发早停（11 轮）；而高导联多周期任务（`motor_01`、`ssvep_02`）可持续爬坡至第 22–34 轮。 [PDF](figures/p7_dante/p7_dante_dynamics.pdf) · [SVG](figures/p7_dante/p7_dante_dynamics.svg) · [21 组逐轮日志](tables/p7_dante_all_methods_epoch_logs.csv) · [Adaptive 动力学明细](tables/p7_dante_adaptive_training_dynamics.csv)

![三变体融合门控 g=tanh(alpha) 与训练总损失演化](figures/p7_dante/p7_dante_gate_and_loss.png)

**图 3｜融合门控 $g = \tanh(\alpha)$ 与训练总损失演化。** 三个变体均从 $\alpha = 0.1$（$g \approx 0.100$）起步；在 `ssvep_01`、`ssvep_02`、`motor_01` 与 `emotion_02` 上门控随着训练快速衰减逼近 0，分类器实质上退回主要由 `LaBraM` 主干表征主导；同时无压缩的 `Fine-only*` 虽训练总损失更低（更易重建局部切片），但泛化上在 6/7 任务落后于压缩变体，说明适度时间合并起到结构正则化作用。 [PDF](figures/p7_dante/p7_dante_gate_and_loss.pdf) · [SVG](figures/p7_dante/p7_dante_gate_and_loss.svg) · [融合诊断表](tables/p7_dante_adaptive_fusion_diagnostics.csv)

## 机制诊断与关键发现

![P7-DANTE-Adapt 核心机制诊断仪表盘：融合尺度、Router 压缩护栏、跨被试泛化与计算开销](figures/p7_dante/p7_dante_diagnostics.png)

**图 4｜Adaptive 四项核心机制诊断。** `(A)` 推理隐层范数对比（对数坐标）与推理期关停 DANTE 分支的 bACC 差值；`(B)` Router Token 保留率 $N_c / N_f$ 随训练轮次的收敛曲线及 GPU 实测梯度强度；`(C)` 全训练集 bACC、整体验证 bACC、被试均值及最差验证被试表现；`(D)` H20 单卡计算耗时与峰值显存。 [PDF](figures/p7_dante/p7_dante_diagnostics.pdf) · [SVG](figures/p7_dante/p7_dante_diagnostics.svg) · [Chunk 统计](tables/p7_dante_adaptive_chunk_statistics.csv) · [跨被试差距](tables/p7_dante_adaptive_generalization_gaps.csv) · [算力消耗](tables/p7_dante_adaptive_resource_usage.csv)

1. **融合隐层尺度失衡导致推理期 `disable_dante` 贡献接近于零**：在统一分类头首层之后，`||h_LaBraM||` 为 **249.4 – 1027.6**，而经 `LayerNorm + Linear` 门控缩放后的 `||tanh(α) · h_DANTE||` 仅 **0.0051 – 2.787**（比值 `0.000016 – 0.011`）。因此在最佳验证检查点关闭 DANTE 分支后，6/7 任务的推理 bACC 差值为 **0.00 pp**（仅 `emotion_02` 变动 **−0.07 pp**）。这说明当前 `Adaptive` 的正向提升（如 `ssvep_01` +2.02 pp、`disease_01` +1.95 pp、`ssvep_02` +1.88 pp）主要源于**训练期通过统一分类头与辅助特征/频谱重构施加在共享 `LaBraM Atom-L*` 主干上的联合表征梯度正则作用**，而非推理期 `z_DANTE` 的加权投票贡献。
2. **固定压缩惩罚 `loss_comp` 使 Router 饱和于 `max_chunk_len = 8` 护栏**：云端 GPU 梯度审计实测显示 Router 确实具备非零有限的纯分类梯度（`disease_01` 上 `cls_only` 梯度范数 `1.84e-3`，`motor_02` 上 `1.39e-3`），但 `comp_only` 惩罚项单独产生的 Router 梯度（`6.67e-3` / `6.74e-3`）高达分类梯度的 **3.6× – 4.9×**。训练期所有样本均被强压缩至 `max_chunk_len = 8` 允许的最大步长，7 项任务中有 **6 项的最终 Token 保留率严格等于 `0.125`（即 $1/8$）**，`chunk_length_std = 0.0`（唯独 `emotion_02` 为 `10.01/80 = 0.1251`），导致训练集校准出的 `Uniform*` 预算（按上表 7 项任务顺序依次为 $K_{\text{uniform}} = 4, 2, 1, 10, 4, 2, 10$）与 `Adaptive` 几乎重合。这也解释了为何 `Adaptive` 与 `Uniform*` 的 7 任务均值差距仅 `+0.09 pp`。
3. **跨被试与短窗极简分块的任务分化**：`ssvep_01`（1s = 8 个 125ms slice）全窗被压至 `N_c = 1` 后反而在 `Uniform*` 取得 `+5.20 pp` 的最大单任务跃升，说明对极短高导联 SSVEP 窗而言全局池化比保留局部时序脉冲更稳健；而 `emotion_02`（10 训练被试）全训练集 bACC 达 85.61%、验证仅 61.07%，泛化落差高达 **24.54 pp**，任何辅助头结构都难以弥补被试过少导致的分布偏移。

## 运行审核与数据来源说明

- **批次与环境**：2026 年 12 月 7 日运行于双 NVIDIA H20（PyTorch 2.7.1 + cu128），运行前本地及云端 10/10 契约与真实 `LaBraM Atom-L*` 检查点冒烟测试全部通过，真实数据集 GPU 梯度审计与三任务吞吐 profiling 全通过；所有 7 组 `Adaptive` 共消耗 **4.16 GPU-hours**（`emotion_02` 单项 1.94h、峰值显存 **13.49 GiB**）。 [梯度审计](tables/p7_dante_adaptive_router_gradient_audit.csv) · [冒烟回执](tables/p7_dante_adaptive_smoke_receipts.csv) · [基线核对](tables/p7_dante_adaptive_baseline_provenance.csv) · [预算校准](tables/p7_dante_uniform_budget_calibration.csv)
- **已验证项 vs 日志解析项边界**：
  - `dante_adaptive`（**7 / 7 完整交付**）：全部写出并校验 `result.json`、`best_checkpoint.pt`、`last_checkpoint.pt` 与 TensorBoard 事件，且均通过推理确定性 / `bs=1 vs 13` / 跨样本不变性检查。
  - `dante_fine_only` 与 `dante_uniform`（**14 / 14 完成全部训练轮次，但末步 JSON 序列化报错退出**）：从完整训练日志证实，全部 14 项均已完成训练早停并保存最优与末轮检查点，仅在最终 `write_json(dest / "result.json", ...)` 时因无 Router 变体在诊断函数 `boundary_sensitivity_and_perturbations` 返回了 `float("nan")`，触发严格 `allow_nan=False` 抛出 `ValueError`；表中及图 1–3 中的 `Fine-only*` 与 `Uniform*` 数值均严格解析自这 14 份真实训练日志。
- **后续改进方向（若开启 v2，不改动当前正式 V1）**：① 对 fusion 分支接入与 `h_L` 匹配的幅值归一化及更大初始门控/分支 dropout 平衡，② 将无约束单向最小化 `loss_comp` 改为目标保留率区间铰链损失（例如目标 $0.25$–$0.50$），释放动态 Router 真正的输入自适应分割自由度。
