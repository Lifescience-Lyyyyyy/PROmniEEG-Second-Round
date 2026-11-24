# OmniEEG Challenge 2026 复赛规则

技术依据为官方 `public_evaluation/` 评测包 v1.0.0-rc8 和其中的《复赛材料提交规则》v2.0（2026-11-23）。后续以官网最新公告为准。文件名和章节供在获准的官方原件中查证。原始复赛 ZIP 的 SHA-256 为 `3c56a05358e5d1aa0fd33037d044eea5334cd293e489d34484b7b97631b62dc5`。 [赛事官网](https://challenge.omni-intel.cn/)

## 参赛全程适用

- 使用官方公开训练集与 Metadata 开发，保留任务匿名代号。禁止用隐藏测试集进行训练、拟合归一化统计、欧氏对齐、测试时适应或调参。训练集统计量可用于常规预处理。依据为《复赛材料提交规则》§九、rc8 `README.md`「数据说明」「环境状态」及官网 FAQ。 [赛事官网](https://challenge.omni-intel.cn/)
- 只使用可公开下载且能披露来源的预训练权重，列明使用项，禁止未披露的私有权重。若用外部公开数据，材料需列出数据集及使用步骤。外部数据的具体用途和边界以组委会确认口径为准。依据为《复赛材料提交规则》§四、§九及官网 FAQ。 [赛事官网](https://challenge.omni-intel.cn/)
- 官网 FAQ 禁止对多个独立训练模型或 checkpoint 的预测进行投票、平均等融合。rc8 接口按任务调用并使用 manifest 的任务映射。跨任务共享骨干的数量约束、允许的任务特异适配方式列在本文待澄清项。依据为官网 FAQ、rc8 `SUBMISSION_SPEC.md`「manifest.json」。 [赛事官网](https://challenge.omni-intel.cn/)
- 正式推理只可使用 API 提供的输入和提交包内已申报文件。禁止访问网络、包外数据、评测标签、样本或被试标识及划分。依据为 rc8 `README.md`「推理接口提供的输入」「环境状态」、`SUBMISSION_SPEC.md`「推理接口约束」和《复赛材料提交规则》§九。

## 正式训练数据与任务

rc8 `README.md`「数据说明」指定以下 COS 发布位置。团队挂载别名见 [部署指南](deployment.md)。

```text
cos://eegbench-challenge-1442740494/downstream/public-release/public_alias_20261118_001
cos://eegbench-challenge-1442740494/downstream/public_release_metadata/public_alias_20261118_001
```

| 赛道 | 任务及含义 |
| --- | --- |
| 信号可靠性 | `reliability_01` 闭眼／睁眼，`reliability_02` 候选事件是否通过自动伪迹筛除 |
| 疾病诊断 | `disease_01`、`disease_02` 分别是二分类诊断 |
| 睡眠分期 | `sleep_01`、`sleep_02` 分为 W、N1、N2、N3、REM，两者整数编码顺序不同 |
| 认知与情绪识别 | `emotion_01` 九类情绪，`emotion_02` 三类情绪 |
| 自然刺激解码 | `stimulus_01` 听觉注意方向，`stimulus_02` 普通话四个声调 |
| 运动想象 | `motor_01`、`motor_02` 分别为四类运动想象 |
| SSVEP | `ssvep_01`、`ssvep_02` 分别识别 40 个频率，编号到频率的对应顺序不同 |

以正式 Metadata 的逐任务定义解释标签。rc8 README 说明 `reliability_02` 为 1000 Hz，其余任务 200 Hz。随包的 `configs/public_tasks.json` 是两个 toy 任务的运行配置。

## Predictor API v1.0

```python
load_model(model_dir: str, task_info: dict, device: str)
predict(model, batch: dict) -> np.ndarray
```

`model_dir` 指向 checkpoint 目录。根据 `task_info["dataset_name"]` 选择该任务权重。API 提供以下字段：

| 字段 | 类型 | 用途 |
| --- | --- | --- |
| `predictor_api_version` | `str` | 值为 `"1.0"` |
| `dataset_name` | `str` | 官方公开任务代号 |
| `num_classes` | `int` | K，输出列数 |
| `label_values` | `list[int]` | 输出列所对应的标签值，保持对应关系和顺序 |
| `channels` | `int` | 输入 C |
| `timepoints` | `int` | 输入 T |

`batch["eeg"]` 为 float32 `[B,C,T]`。`batch["channel_names"]` 是每个窗口按 EEG 通道顺序排列的名称列表。API 无 `task_id`，也不向推理函数传标签、ID、采样率、掩码或 split。输出为有限数值 `[B,K]`，用 `label_values[argmax(scores)]` 复原标签。推理须保持输入不变和逐窗口预测的批大小一致性。依据为 rc8 `README.md`「推理接口提供的输入」「示例提交格式」，`omnieeg_eval/lance_io.py::iter_lance_batches`、`omnieeg_eval/runner.py::evaluate_task` 与 `validate_submission.py::main`。

## 最终交付规范

- 复赛日期区间为 2026-11-23 至 12-06，截止 2026-12-06 23:59 北京时间，以官网服务器时间及最新公告为准。官网一队一文件，重新上传先删除旧文件，失败可能导致当时无有效提交。应在查询页核实状态、文件名、大小、上传时间并留凭证。邮件只用于答疑。依据为《复赛材料提交规则》§一至三、§五、§八。 [赛事官网](https://challenge.omni-intel.cn/)
- 官网推荐单一 ZIP。页面接受的通用格式还包括 RAR、7Z 及部分文档格式，推理与复现材料按归档组织。只交文档无法满足完整材料清单。禁带隐私、凭据、原始数据和无关中间产物。
- v2.0 §一明确撤销 rc8 README「提交包哈希与交付」和 `SUBMISSION_SPEC.md`「交付口径」中的本队 COS 留档义务。正式提交走官网，研发代码仍按团队流程发布到 COS。组委会如恢复双份要求，以新通知为准。
- v2.0 §四示意外层包含 `submission/`、`training/`、可选方法说明。rc8 预检将 manifest 里的训练代码和配置按推理包根目录解析，规范的示例结构把训练材料放在推理包里面。预检包内应提供可独立验证的训练文件，避免用 `../training` 指向外层。官网 ZIP 是否还需独立外层训练目录见待澄清项。

rc8 推理包根目录示意：

```text
submission/
├── manifest.json
├── predict.py
├── model.py
├── model_config.json
├── checkpoints/
├── training/
│   ├── train.py
│   └── train_config.yaml
├── requirements.txt
└── README.md
```

- `manifest_version` 和 `predictor_api_version` 为 `"1.0"`，`entrypoint` 为 `predict.py`。用 `tasks` 声明参赛任务到 `checkpoints/` 文件的映射，并用 `artifacts` 声明模型、配置、训练、依赖、文档及可选预处理的有效路径。v2.0 §六以默认全部 7 赛道 14 任务为验收口径。公开 toy 预检只运行配置中的两个任务。
- SHA-256 为小写，覆盖包内每个普通文件，排除 manifest 本身与运行生成的 Python cache。禁绝对路径、越界相对路径、符号链接和未登记文件。必需文件非空，推理依赖文件可为空。权重后缀不决定加载格式。依据为 rc8 `SUBMISSION_SPEC.md`「manifest.json」及 `omnieeg_eval/package_validation.py`。
- 根 `requirements.txt` 只申报实际必要的推理附加依赖，用 `==` 钉版，训练附加依赖单列并声明。v2.0 §六要求所需依赖已在官方镜像，rc8 `SUBMISSION_SPEC.md` 和 `environment/image.txt` 则描述镜像外依赖申报。隐藏测试期不会安装。团队按所选镜像已可运行验收，附加依赖可用性未明确前保持 Pending clarification。包 README 标明镜像和复现命令。

## 预检、toy 与隐藏评测

在官方 rc8 评测目录执行以下命令，将结果写入自选位置，保留官方原件。改动任何交付文件后先刷新准备交付的选手副本，压缩后解压再预检。

```bash
python refresh_submission_hashes.py --submission-dir "$PACKAGE"
python validate_submission.py --submission-dir "$PACKAGE" \
  --model-dir "$PACKAGE/checkpoints" --output-dir "$QC_DIR"
python evaluate.py --lance-root toy_data --submission-dir "$PACKAGE" \
  --model-dir "$PACKAGE/checkpoints" --config configs/public_tasks.json \
  --output-dir "$QC_DIR" --batch-size 16 --device cpu
```

- `validate_submission.py` 校验结构、版本、哈希、依赖申报、checkpoint、数组 shape、有限值、输入不变性以及批大小 1 和 13 的逐样本预测和 bACC 一致性。它检查训练材料但不会执行训练。
- `evaluate.py` 验包后在公开模拟 Lance 的 `toy_eval` 计算 bACC。toy 含 `disease_01`、`motor_02` 各 48 个合成窗口，分别有 32 个 `toy_train` 和 16 个 `toy_eval`。Lance 解码从展平的 float32 和 `shape` 恢复 C×T，核对通道名。示例含谱特征线性分类器、tensor-only checkpoint 和基于 `toy_train` 重建权重的代码。依据为 rc8 `toy_data/manifest.json`、`configs/public_tasks.json`、`omnieeg_eval/core.py` 和 `example_submission/`。
- 正式成绩由组委会在统一环境及隐藏测试集上产生。公开 toy 结果只用于接口验收。公开实现的 bACC 按标签求召回率再平均，缺类时报错。正式聚合、种子和赛道权重应以当轮通知为准。依据为 rc8 `README.md`「预检内容」、`SUBMISSION_SPEC.md`「推理接口约束」和 `omnieeg_eval/core.py::balanced_accuracy`。

## 团队研发约定

内部分割按被试隔离，训练统计量只用训练折，验证折用于候选与超参比较。按 alias 保留输入和标签定义。每次在独立目录保存代码、镜像、配置、种子以及数据和划分版本，真实数据及逐样本衍生物在比赛环境内处理。官方 rc8 包仅作参照与预检。

## Pending clarification

| 问题 | 需确认的边界 |
| --- | --- |
| 共享骨干与任务特异适配 | 是否有必须共享的参数、checkpoint 数或微调范围限制。rc8 包只要求任务声明和可加载的权重。 |
| 外部公开数据与权重 | 训练步骤的容许范围，公开下载资格及预训练来源披露深度。 |
| 外层训练目录 | v2.0 §四的外层 `training/` 与 rc8 可预检的内层训练材料是否都须交付。 |
| 附加推理依赖 | v2.0 §六与 rc8 依赖申报差异的执行口径。 |
| 正式形状及批处理 | 确认 reliability_02 真实 C×T、stimulus_02 实际形状分布以及隐藏评测组批方式。 |
| 赛道和计分 | v2.0 §六默认 7 赛道 14 任务，与官网 FAQ 早期赛道选择说明的关系及正式种子、权重、汇总方式。 |
| 数据导出 | 哪些聚合统计、图表和披露位置获得组委会书面许可。 |
