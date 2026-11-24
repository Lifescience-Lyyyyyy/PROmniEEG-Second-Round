# 数据概览

统计表和四张 SVG 在获准的数据环境生成。当前提供的是复算入口和报告口径。原始检查 JSON、报告和值相关图表须遵循导出审查。组委会未批准外传前保存在获准环境，逐窗口元数据始终按官方权限处理。

## 复算

在含 approved inputs 的工作目录调用 [报告脚本](../scripts/generate_data_overview.py)。`--check-only` 只核对 JSON 及汇总口径，完整图表使用 Matplotlib。研发安装方法见 [研发指南](development.md)。比赛环境使用已验证的可用环境或提前获准准备依赖。

```bash
python scripts/generate_data_overview.py \
  --profile "$PROFILE_JSON" --metadata-review "$METADATA_REVIEW_JSON" --check-only

python scripts/generate_data_overview.py \
  --profile "$PROFILE_JSON" --metadata-review "$METADATA_REVIEW_JSON" \
  --output-dir "$APPROVED_REPORT_DIR/docs"
```

文件路径可任意命名。交付文件名为 `data_overview.md` 与 `figures/{training_windows,track_windows,channel_duration,class_counts}.svg`。获准在本地保存时可用 `local_resources/reports/docs/`。在 TI-ONE 使用经批准的团队输出前缀和独立运行目录。

## 口径

- 任务含义取官方 rc8 README 的「数据说明」。采样率、单位和标签值取 task manifest 检查摘要。保留各任务原始标签顺序和独立的睡眠及 SSVEP 映射。
- 按任务核对 Lance 总行数与官方公共训练索引的 JSONL 行数，并比较分片清单和两个检查文件记录的格式总数。没有 `split` 字段时，标注平台内逐 ID 对账待完成。
- 固定通道掩码长度给出存储容量 C，若 EEG 列表亦为定长则用元素数除以 C 推算 T，时长由 T/Hz 得到。固定 float32 元素数允许估算未压缩信号体积，真实文件大小另计。对变长存储及未知维度分别标注。
- 词表键数仅描述词表覆盖。实际被试计数、类频、逐窗口 shape、有效通道及物理单位须由正式数据字段或官方说明验证。

报告包含数据规模、采样率、时间窗、通道异构、类别、变长存储、预训练模型输入和被试隔离的工程影响。获得授权前，仓库图表入口仅保留 [生成说明](figures/README.md)。
