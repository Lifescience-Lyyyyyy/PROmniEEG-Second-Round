# GitHub、COS 与 TI-ONE 部署

GitHub 是正式代码来源。工作流为在 `main` 开发与审查 → 提交并推送 `main` → 按 SHA 发布 ZIP → COSBrowser 自动同步 → TI-ONE 任务式建模 → COS 独立实验输出。

## 本地目录和发布

1. 将 Git 工作区和 COS 同步目录设为互相独立的目录。同步目录使用 Windows 本地 NTFS，从 WSL 以 `/mnt/<盘符>/…` 路径访问。同级临时目录用于构建、校验及原子发布，所在文件系统须支持硬链接。
2. 先提交并推送审阅过的代码，在 GitHub 核对 SHA。发布脚本默认读取已提交的 HEAD，或用 `--commit` 指定已推送的完整 commit。它拒绝默认发布脏工作树。只有明确需要从旧提交发布时才使用 `--allow-dirty`，归档内容仍按指定 commit 读取。
3. 运行以下命令。输出包括完整版本 SHA、ZIP 文件名、字节数、SHA-256 和 TI-ONE Phase 0 环境检查命令。保留发布回执，后续从其中取值。

```bash
python scripts/deploy.py --commit "$COMMIT_SHA" --deploy-dir "$DEPLOY_DIR"
```

`scripts/deploy.py` 的 `RELEASE_FILES` 按精确文件名审核，ZIP 只接受 commit 中实际存在的普通文件。新训练入口或配置须随代码审阅一同加入白名单。发布脚本先在同步目录之外生成确定性 ZIP 并核对成员和 CRC，再以原子、不可覆盖的硬链接进入同步目录。同 SHA 同内容可重跑。同名内容不同或文件系统不支持原子发布时，命令失败，需保留已发布版本并排查。此流程仅准备 ZIP，由团队手动启动任务。

## COSBrowser 同步与核验

1. 在桌面版「工具箱 → 文件同步」配置独立本地目录，目标为团队桶 `competition-team-22-1442740494` 的研发发布前缀 `omnieeg/code/`。仅允许同步文件名匹配 `^source_[0-9a-f]{40}\.zip$` 的发布文件。如果当前客户端没有相应的过滤选项，用只存放已核验发布 ZIP 的专用目录实现相同筛选。
2. 在 COSBrowser 同步记录或 COS 网页控制台核对对象键及字节数。用 COSBrowser 下载**相同对象**到独立的校验目录，然后在 Windows 读取其哈希，和发布回执比对。两端 SHA-256 一致才记录为成功，COS ETag 另作对象属性。
3. 记录 Git SHA、ZIP SHA-256、COS 对象键、大小，以及控制台可见的对象版本 ID。保留旧 ZIP。禁止把结果目录、参考包或本地资料放进同步目录。

```powershell
Get-FileHash -Algorithm SHA256 -LiteralPath $DownloadedZip
```

[腾讯云 COSBrowser 功能说明](https://cloud.tencent.com/document/product/436/11366)

## TI-ONE 任务式建模

选择官方自定义镜像，队伍已验证的依赖组合对应 `omni-cr.tencentcloudcr.com/game-image/competition-env:0.0.6`。镜像其他候选见官方 rc8 `environment/image.txt`。

| 用途 | 容器位置 |
| --- | --- |
| 正式 EEG 数据，只读 | `/opt/ml/input/data` |
| 正式 Metadata，只读 | `/opt/ml/input/metadata` |
| 代码包位置 | `/opt/ml/code` |
| 运行输出 | `/opt/ml/output` |

在已有权限的任务配置中选择团队 COS 源和固定代码路径，使指定 ZIP 可在 `/opt/ml/code/source_<完整commit>.zip` 访问。如果代码包配置会自动解压，可使用任务存储设置将同一 COS 源挂到代码路径，并确保任务实际能读取原 ZIP，从而保留启动前的 SHA-256 校验。当前启动命令根据平台实际挂载调整路径，始终固定对象键。

复制发布回执中的命令。以下是同一流程的模板。使用完整 SHA-256 和 commit 替换字符串。Phase 0 检查完即可结束。E01 等后续任务经授权后，可在同一临时解压目录 [运行固定批次](orchestration.md)，给每次实验分配新的运行 ID。

```bash
set -eu
commit='<完整 commit SHA>'
expected='<ZIP SHA-256>'
archive="/opt/ml/code/source_${commit}.zip"
printf '%s  %s\n' "$expected" "$archive" | sha256sum -c -
workdir=$(mktemp -d)
python -m zipfile -e "$archive" "$workdir"
cd "$workdir"
python scripts/check_env.py --tione
```

独立训练任务单独选输出前缀 `omnieeg/outputs/<experiment_id>/<run_id>/`。任务内保存配置、版本、种子、日志和指标到 `/opt/ml/output` 下该 run 的专有目录，记录 COS 最终路径。训练记录和 checkpoint 要保存在队伍授权范围。批量任务使用独立批次前缀并为每次运行建立子目录和回执。已验证 COS 输出可跨任务保留，实际 CPU、内存配额和双卡 NCCL 通信仍待验证。

[腾讯云 TI-ONE 创建任务说明](https://intl.cloud.tencent.com/zh/document/product/1141/69602)

## 排队安全与回退

在创建任务时固定 Git commit、COS 完整对象键、ZIP SHA-256、镜像、入口和配置。不同 commit 的 ZIP 可以共存并被不同任务引用。禁止使用 `latest.zip` 或覆盖已发布对象。若排队期间对象变化，启动校验会失败。回退时从已核验的旧回执选择旧版本，创建新的 run 和输出位置。云端临时调试产生的修复回到本地提交并重新发布。

TI-ONE API 密钥、查询和平台 Git 存储库创建权限受限。使用既有任务式建模和 COSBrowser 权限。任务不依赖 GitHub、Hugging Face 或外连安装。最终比赛材料的官网交付见 [比赛规则](competition_rules.md)。
