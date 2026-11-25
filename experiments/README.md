# 实验登记

[registry.csv](registry.csv) 记录阶段与实际运行。Planned 项留空未发生的指标、时间、显存、权重或提交。E00–E04 仅分配本仓库编号，保留团队之前的云端运行名称与结果。

| 编号 | 主题 | 状态 |
| --- | --- | --- |
| E00 | 数据核验与基础设施 | Phase 0 |
| E01 | CBraMod Baseline | Planned |
| E02 | 其他公开 EEG Foundation Model Baseline | Planned |
| E03 | 统一 Benchmark 与骨干筛选 | Planned |
| E04 | 研究方案确定后分配 | Planned |

实际运行给唯一的 `run_id`，建议 `<experiment_id>-<UTC日期时间>-<短commit>`，若有重跑追加独立后缀。按 `output_path` 定位单独的 COS 目录，保存配置快照、随机种子、数据和划分版本、权重版本、完整 Git commit、源 ZIP SHA-256、镜像、日志、指标和 checkpoint。运行结束后记录状态、验证 bACC、计量口径和可披露的训练时间、峰值显存。完整回执和配置快照保存在获准环境，注册表只登记可披露的值。批量运行方式见 [批次调度](../docs/orchestration.md)。
