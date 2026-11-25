# 项目状态

| 事项 | 状态 | 依据 |
| --- | --- | --- |
| 复赛规则与 rc8 接口 | 已核对 | 官方 v2.0 规则、rc8 规范、脚本和 toy 示例 |
| TI-ONE 镜像、数据与 Metadata 挂载 | 团队已验证 | Phase 0 任务说明 |
| 双 H20 申请、COS 输出持久化 | 团队已验证 | Phase 0 任务说明 |
| 实际 CPU / 内存配额、双卡 NCCL | 待验证 | 需要获准的环境内检查 |
| 公共训练索引与 Lance | 本阶段已核对各任务汇总计数 | [报告生成方式](data_overview.md)，逐 sample_id 核验待做 |
| Git 工作流 | Main-only | 日常从 `main` 提交，发布按完整 commit，已验收里程碑按需打标签 |
| Git SHA → ZIP → 本地同步目录 | Phase 0 实现 | [部署脚本](../scripts/deploy.py) 与通过的本地模拟验收 |
| COS 至 TI-ONE 执行本阶段 ZIP | 待平台验收 | [部署指南](deployment.md) |
| 有限批次调度 | 本地模拟验收 | [批次清单、配置快照和回执](orchestration.md)，实际 TI-ONE 执行待验证 |
| E01–E04 | Planned | [实验登记](../experiments/README.md) |

## E01 启动条件

1. 确认本队赛道及官方待答疑项，在获准环境核对数据 ID、被试隔离、类型、真实形状和预处理口径。
2. 核验 CBraMod 的代码 revision、权重公开可得性、许可证、SHA-256 和输入约束。通过已有授权渠道准备权重。
3. 固定被试级划分、种子、任务别名的标签顺序和实验训练配置。先检查公开训练小样及官方 toy API 兼容性。
4. 确认 TI-ONE 镜像依赖与 CPU、内存配额。若 E01 需要双卡，先在获准任务验证 NCCL collective。
5. 审查代码发布及输出路径，完成 COS 下载复核。获取团队的实际任务启动授权，再开启最小基线运行。
