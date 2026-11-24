"""Cross-check approved OmniEEG inspection summaries and render an internal overview."""

import argparse
from collections import Counter
from dataclasses import dataclass
import hashlib
import json
import math
from pathlib import Path
import re


# Task descriptions: official public_evaluation/README.md, 数据说明.
TRACKS = {
    "reliability": ("信号可靠性", "Signal reliability", ("闭眼／睁眼分类", "候选事件是否通过自动伪迹筛除")),
    "disease": ("疾病诊断", "Disease diagnosis", ("二分类疾病诊断", "二分类疾病诊断")),
    "sleep": ("睡眠分期", "Sleep staging", ("五阶段睡眠分期", "五阶段睡眠分期")),
    "emotion": ("认知与情绪识别", "Emotion recognition", ("九类情绪分类", "三类情绪分类")),
    "stimulus": ("自然刺激解码", "Stimulus decoding", ("听觉注意方向", "普通话四声分类")),
    "motor": ("运动想象", "Motor imagery", ("四类运动想象", "四类运动想象")),
    "ssvep": ("SSVEP", "SSVEP", ("40 类刺激频率识别", "40 类刺激频率识别")),
}
ALIASES = tuple(f"{track}_0{part}" for track in TRACKS for part in (1, 2))
META_COLUMNS = {"dataset", "sample_id", "subject_id", "label", "shape", "channel_mask"}
SHARD = re.compile(
    r"\|\s*(\w+)\s*\|\s*\[(part-\d+\.jsonl)\]\(([^)]+)\)\s*\|\s*([\d,]+)\s*\|"
)


@dataclass(frozen=True)
class Summary:
    alias: str
    rows: int
    sampling_rate: float
    channels: int | None
    timepoints: int | None
    labels: tuple[int, ...]
    unit: str
    storage: str
    signal_bytes: int | None
    shards: int
    has_split: bool

    @property
    def track(self):
        return self.alias.rsplit("_", 1)[0]

    @property
    def seconds(self):
        return self.timepoints / self.sampling_rate if self.timepoints is not None else None


def read_json(path):
    raw = path.read_bytes()
    document = json.loads(raw.decode("utf-8-sig"))
    if not isinstance(document, dict):
        raise ValueError(f"{path.name}: expected a JSON object")
    return document, hashlib.sha256(raw).hexdigest()


def arrow_list(schema, field, item):
    match = re.search(
        rf"^{field}: (fixed_size_list<item: {item}>\[(\d+)\]|(?:large_)?list<item: {item}>)$",
        schema, re.MULTILINE,
    )
    if match is None:
        raise ValueError(f"missing or unsupported Arrow field type: {field}")
    size = int(match[2]) if match[2] else None
    if size == 0:
        raise ValueError(f"zero-length fixed list: {field}")
    return match[1], size


def crosscheck(profile, review):
    documents = review["documents"]
    tasks = profile["tasks"]
    meta_tasks = documents["task_manifest.json"]["task_fields"]
    indexed_tasks = documents["manifest.json"]["task_fields"]
    for source in (tasks, meta_tasks, indexed_tasks):
        if set(source) != set(ALIASES):
            raise ValueError("Lance profile and both Metadata manifests must cover the 14 official aliases")

    index = documents["index.md"]
    if index["relevant_lines_truncated"]:
        raise ValueError("Metadata index preview is truncated")
    if not any("public training split" in line["text"].lower() for line in index["relevant_lines"]):
        raise ValueError("Metadata index does not identify the public training split")

    rows, shards, observed_shards = Counter(), Counter(), Counter()
    paths = set()
    for line in index["relevant_lines"]:
        match = SHARD.match(line["text"])
        if not match:
            continue
        alias, part, path, number = match.groups()
        count = int(number.replace(",", ""))
        if alias not in tasks or path != f"public_train_window_metadata/{alias}/{part}":
            raise ValueError(f"Metadata index line {line['line']} has an unexpected shard path or alias")
        if path in paths or count <= 0:
            raise ValueError(f"Metadata index line {line['line']} repeats a shard or has no rows")
        paths.add(path)
        rows[alias] += count
        shards[alias] += 1

    file_review = review["window_metadata"]
    if not file_review["exists"]:
        raise ValueError("Metadata shard directory was missing in the review")
    for item in file_review["files"]:
        aliases = item["task_aliases"]
        if item["format"] != ".jsonl" or len(aliases) != 1 or aliases[0] not in tasks:
            raise ValueError("Unexpected file format or alias in Metadata shard inventory")
        if set(item["record_columns"]) != META_COLUMNS:
            raise ValueError(f"{aliases[0]}: unexpected reviewed JSONL fields")
        observed_shards[aliases[0]] += 1

    expected_formats = {".jsonl": sum(shards.values())}
    if (set(shards) != set(ALIASES) or observed_shards != shards
            or file_review["format_counts"] != expected_formats
            or profile["window_metadata_format_counts"] != expected_formats):
        raise ValueError("Metadata shard inventory, index, and aggregate counts disagree")

    summaries = []
    for alias in ALIASES:
        record = tasks[alias]
        try:
            (metadata,) = meta_tasks[alias]
            (indexed,) = indexed_tasks[alias]
            if (type(record["rows_total"]) is not int or rows[alias] != record["rows_total"]
                    or rows[alias] <= 0):
                raise ValueError(
                    f"Lance rows {record['rows_total']} != Metadata index rows {rows[alias]}"
                )
            if any(entry["dataset"] != alias for entry in (metadata, indexed)):
                raise ValueError("alias differs from the Metadata manifests")
            hz = metadata["sampling_rate_hz"]
            labels = metadata["label_values"]
            if type(hz) not in {int, float} or not math.isfinite(hz) or hz <= 0:
                raise ValueError("invalid sampling rate")
            if (not isinstance(labels, list) or not labels
                    or any(type(label) is not int for label in labels)
                    or len(labels) != len(set(labels))):
                raise ValueError("label_values must contain distinct integers in official order")
            track = alias.rsplit("_", 1)[0]
            if metadata["task"] != TRACKS[track][0]:
                raise ValueError("track differs from the official README")

            storage, values = arrow_list(record["schema"], "data", "float")
            _, channels = arrow_list(record["schema"], "channel_mask", "bool")
            timepoints = None
            if values is not None and channels is not None:
                timepoints, remainder = divmod(values, channels)
                if remainder or timepoints == 0:
                    raise ValueError("fixed EEG list length is incompatible with mask length")
            unit = metadata["signal_unit"]
            if unit is not None and not isinstance(unit, str):
                raise ValueError("invalid signal unit")
        except (KeyError, TypeError, ValueError) as exc:
            raise ValueError(f"{alias}: {exc}") from exc

        summaries.append(Summary(
            alias, rows[alias], hz, channels, timepoints, tuple(labels),
            unit if unit and unit.lower() != "unknown" else "未知",
            storage, rows[alias] * values * 4 if values is not None else None,
            shards[alias], "split" in record["columns"],
        ))

    vocabulary = documents["electrode_vocab.json"]
    if (vocabulary["root_type"] != "dict" or type(vocabulary["root_count"]) is not int
            or vocabulary["root_count"] <= 0):
        raise ValueError("cannot verify the reported electrode vocabulary entry count")
    return summaries, vocabulary["root_count"]


def fmt(value, spec="g"):
    return "未知" if value is None else format(value, spec)


def report(summaries, vocabulary_count, hashes):
    lines = [
        "# OmniEEG 公开训练数据概览",
        "",
        "内部数据审查材料。生成于获准的环境，外发须先完成数据导出审查。",
        "",
        f"覆盖 {len(summaries)} 个数据集、{len(TRACKS)} 个赛道。Lance 行数与 "
        f"Metadata 索引相合，共 {sum(row.rows for row in summaries):,} 个窗口。"
        f"核对 {sum(row.shards for row in summaries)} 个 JSONL 分片的索引及检查清单。"
        f"电极词表报告 {vocabulary_count:,} 个键，实际记录电极数仍未知。",
        "",
        "| Dataset alias | 赛道 | 任务 | Lance 行数 | Metadata 窗口 | Hz | 存储 C | 推算 T | 时长 (s) | K | 标签值 | 信号单位 | Lance data 类型 | 信号估算 (GiB) | 分片 | 核验状态 |",
        "| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- | --- | ---: | ---: | --- |",
    ]
    for row in summaries:
        chinese, _, descriptions = TRACKS[row.track]
        fields = [
            row.alias, chinese, descriptions[int(row.alias[-1]) - 1], f"{row.rows:,}",
            f"{row.rows:,}", fmt(row.sampling_rate), fmt(row.channels), fmt(row.timepoints),
            fmt(row.seconds), str(len(row.labels)), ", ".join(map(str, row.labels)),
            row.unit.replace("|", r"\|"), f"<code>{row.storage.replace('<', '&lt;').replace('>', '&gt;')}</code>",
            fmt(None if row.signal_bytes is None else row.signal_bytes / 2**30, ".3f"),
            str(row.shards), "计数一致，待核验 ID",
        ]
        lines.append("| " + " | ".join(fields) + " |")

    no_split = [row.alias for row in summaries if not row.has_split]
    largest = max(summaries, key=lambda row: row.rows)
    smallest = min(summaries, key=lambda row: row.rows)
    known_sizes = [row.signal_bytes for row in summaries if row.signal_bytes is not None]
    lines.extend([
        "",
        "## 来源与核验范围",
        "",
        "- 窗口数来自 profile 的 Lance 行数和 Metadata 检查中的官方 public train 索引，"
        "并核对分片清单。此处未读取原始 JSONL 或核验分片原件的 SHA-256。",
        f"- profile 中缺少 split 列的任务数为 {len(no_split)}。官方索引说明和行数一致支持公开训练集身份。"
        "逐 sample_id 对账、去重、被试数、类别频数及逐窗口 shape 分布均待平台内核验。",
        "- C 取固定 channel_mask 容量，T 取固定 data 列表长度除以 C，时长等于 T/Hz。"
        "这些是存储维度的推算，实际有效通道、有效长度及形状需读逐窗口字段验证。",
        f"- float32 信号估算按固定列表元素数 × 4 B × 行数，已可估算的 {len(known_sizes)} 项"
        f"合计 {sum(known_sizes) / 2**30:.3f} GiB。磁盘压缩、索引、列开销和变长信号均不计入。",
        "- 采样率、标签值与物理单位来自 Metadata task manifest。任务含义来自官方 rc8 README 的「数据说明」。"
        "睡眠任务的阶段编码、SSVEP 的标签到频率映射须按 alias 分别核对。标签表仅列输出值顺序。",
        "- reliability_02 的固定展平长度可支持信号空间估算，实际 C×T 待核。"
        "stimulus_02 的 schema 允许变长，当前证据无法确定实际行长差异。",
        f"- 输入 SHA-256，Lance profile `{hashes[0]}`，Metadata review `{hashes[1]}`。",
        "",
        "## 统计图",
        "",
        "![按数据集的训练窗口数](figures/training_windows.svg)",
        "",
        "![按赛道的训练窗口数](figures/track_windows.svg)",
        "",
        "![存储通道与推算时长](figures/channel_duration.svg)",
        "",
        "![按数据集的声明类别数](figures/class_counts.svg)",
        "",
        "## Benchmark 工程影响",
        "",
        f"- 最大和最小任务分别为 {largest.alias} 与 {smallest.alias}，"
        f"窗口数相差 {largest.rows / smallest.rows:.1f} 倍。分别记录任务和赛道成绩，"
        "多任务采样时审计各任务曝光量，避免总窗口较大的任务决定聚合表现。",
        "- 按任务保留原始采样率、窗口长度、通道顺序与掩码。先验证公开预训练权重的输入合同，"
        "将需要的重采样、裁剪、padding 和通道映射及其边界条件写进实验配置。",
        "- 在平台内抽查并汇总 shape、valid_length、channel_mask。对变长任务确认真实分布"
        "及官方批处理口径。未知物理单位时保留存储值来源，并独立记录训练预处理的尺度假设。",
        "- 输出头和标签顺序按 alias 配置。真实类别频数应在确定被试级划分后单独计算，"
        "统一编码前先验证可逆映射，按官方 bACC 口径评估。",
        "- 划分以被试为单位，在训练和验证之间检查被试隔离及重复窗口。"
        "仅用训练折拟合归一化、对齐和类别权重，禁止使用隐藏测试集进行拟合或选参。",
    ])
    return "\n".join(lines) + "\n"


def plot(summaries, output):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.ticker import MaxNLocator, StrMethodFormatter

    plt.rcParams.update({
        "font.family": "DejaVu Sans",
        "font.size": 11,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "svg.fonttype": "none",
    })
    colors = dict(zip(TRACKS, ("#0072B2", "#D55E00", "#009E73", "#7654A1", "#B36B00", "#287B8E", "#A54D75")))

    def style(axis, label):
        axis.set_xlabel(label)
        axis.xaxis.set_major_formatter(StrMethodFormatter("{x:,.0f}"))
        axis.tick_params(axis="y", length=0)

    def save(figure, name):
        figure.savefig(output / name, facecolor="white")
        plt.close(figure)

    def bars(name, items, label, title):
        figure, axis = plt.subplots(figsize=(8.3, 0.32 * len(items) + 1.35), layout="constrained")
        names, heights, tracks = zip(*items)
        series = axis.barh(names, heights, color=[colors[track] for track in tracks])
        axis.bar_label(series, labels=[f"{height:,}" for height in heights], padding=5, fontsize=9)
        axis.invert_yaxis()
        axis.set_xlim(0, max(heights) * 1.22)
        axis.set_title(title, loc="left", fontweight="bold", pad=10)
        axis.xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
        style(axis, label)
        save(figure, name)

    ordered = sorted(summaries, key=lambda row: (-row.rows, row.alias))
    bars("training_windows.svg", [(row.alias, row.rows, row.track) for row in ordered],
         "Windows", "Public training windows by dataset")
    track_rows = Counter()
    for row in summaries:
        track_rows[row.track] += row.rows
    bars("track_windows.svg", [(TRACKS[key][1], count, key) for key, count in track_rows.most_common()],
         "Windows", "Public training windows by track")
    bars("class_counts.svg", [(row.alias, len(row.labels), row.track) for row in summaries],
         "Declared classes", "Declared label counts by dataset")

    figure, axes = plt.subplots(1, 2, figsize=(8.8, 6.0), sharey=True, layout="constrained")
    figure.suptitle("Stored channel capacity and inferred window duration", x=0.02, ha="left", fontweight="bold")
    for axis, field, label in zip(axes, ("channels", "seconds"), ("Stored channels", "Duration (s)")):
        for position, row in enumerate(summaries):
            value = getattr(row, field)
            if value is None:
                axis.text(0.03, position, "Unknown", transform=axis.get_yaxis_transform(),
                          color="#586473", va="center", fontsize=9)
            else:
                axis.scatter(value, position, s=31, color=colors[row.track])
        axis.set_xlim(left=0)
        style(axis, label)
    axes[0].xaxis.set_major_locator(MaxNLocator(nbins=5, integer=True))
    axes[1].xaxis.set_major_formatter(StrMethodFormatter("{x:g}"))
    axes[0].set_yticks(range(len(summaries)), [row.alias for row in summaries])
    axes[0].set_ylim(len(summaries) - 0.5, -0.5)
    save(figure, "channel_duration.svg")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", type=Path, required=True)
    parser.add_argument("--metadata-review", type=Path, required=True)
    output = parser.add_mutually_exclusive_group(required=True)
    output.add_argument("--output-dir", type=Path, help="Approved directory for report and figures")
    output.add_argument("--check-only", action="store_true", help="Verify inputs without writing files")
    args = parser.parse_args()
    repository_docs = Path(__file__).resolve().parents[1] / "docs"
    if args.output_dir is not None and args.output_dir.resolve() == repository_docs:
        parser.error("choose an approved output location outside the repository's docs directory")
    try:
        profile, profile_sha = read_json(args.profile)
        metadata, metadata_sha = read_json(args.metadata_review)
        summaries, vocabulary_count = crosscheck(profile, metadata)
        if args.output_dir is not None:
            figures = args.output_dir / "figures"
            figures.mkdir(parents=True, exist_ok=True)
            plot(summaries, figures)
            (args.output_dir / "data_overview.md").write_text(
                report(summaries, vocabulary_count, (profile_sha, metadata_sha)), encoding="utf-8"
            )
    except (OSError, KeyError, TypeError, ValueError, ImportError) as exc:
        parser.exit(1, f"Data overview failed: {exc}\n")

    print(f"datasets={len(summaries)} windows={sum(row.rows for row in summaries)} "
          f"shards={sum(row.shards for row in summaries)} vocabulary_entries={vocabulary_count}")


if __name__ == "__main__":
    main()
