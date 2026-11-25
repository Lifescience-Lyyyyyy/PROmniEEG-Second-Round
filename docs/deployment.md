# 三人发布、运行与汇总

GitHub 私库的 `main` 保存稳定代码和团队成果。临时实验可以使用本地 commit 发布。三人的工作区和试验设置可各自演进。需要与日常 main 保持独立时，用 `git worktree add --detach <试验目录> main` 在独立目录提交本地实验。

## COSBrowser 一次设置

在 Windows 各自创建一个独立 NTFS 同步目录，放在 Git 工作区外，例如 `D:\OmniEEG-sync\member_a`。在 COSBrowser 的「工具箱 → 文件同步」中，使用已有的团队权限选择桶 `competition-team-22-1442740494`，分别设置：

| 成员 | 同步目标前缀 |
| --- | --- |
| A | `code/member_a/` |
| B | `code/member_b/` |
| C | `code/member_c/` |

同步目录只放发布脚本交付的 `source_<完整commit>.zip`。支持过滤时使用 `^source_[0-9a-f]{40}\.zip$`。上传完成后核对对象键、大小和下载件的 SHA-256。此目录与配置、日志、数据、权重及结果目录保持独立。

## 1. 发布

把可共享的 Python 训练入口和 YAML/JSON 配置纳入本地 commit，批次列表放在 `configs/batches/`。私有参数及凭证从获准路径在运行时读取。以下是 A 的发布方式，B、C 替换成员名和自己的目录：

```bash
python scripts/deploy.py --member member_a --deploy-dir /mnt/d/OmniEEG-sync/member_a \
  --batch configs/batches/baseline.json
```

脚本只读取 commit 中的白名单文件。代码路径为 `src/omnieeg/`、`benchmark/` 的运行模块及已审核的工具和训练入口，配置路径为 `configs/{batches,datasets,models,experiments}/`。ZIP 在同步目录外完成校验，随后原子交付。同名异内容会报错。回退时直接选旧回执中的 ZIP 与 SHA-256。

## 2. 运行

在 TI-ONE 使用已验证镜像 `omni-cr.tencentcloudcr.com/game-image/competition-env:0.0.6`。把自己的 `code/member_*/` 挂到 `/opt/ml/code`，保持 `/opt/ml/input/data` 和 `/opt/ml/input/metadata` 只读。为任务选择 1–2 张 GPU、有限时长，以及独立 COS 输出前缀，例如 `outputs/member_a/<batch-id>/`。

复制发布回执里的启动命令。它先校验 ZIP SHA-256，再解压并运行选定批次。若只申请一张 GPU 且容器未设置 `CUDA_VISIBLE_DEVICES`，可在调度命令末尾加 `--gpus 0`。任务输出写在 `/opt/ml/output`，其中 `_source/` 保存代码快照，每个 Run ID 有独立目录。[批次字段、续训和可见性验证](orchestration.md)

## 3. 汇总

把队伍 COS 输出下载到获准的目录，在 WSL 汇总：

```bash
python scripts/summarize_results.py "$DOWNLOADED_OUTPUT_DIR" > "$RESULTS_CSV"
```

CSV 按成员、实验及 Run ID 列出 bACC、状态、版本和产物位置。同一 Run ID 的重复副本取最新尝试，同次尝试内容冲突会报错。把团队可共享的稳定成绩登记到 [实验表](../experiments/registry.csv)。
