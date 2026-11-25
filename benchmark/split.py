"""Check the public-training release and build fixed subject-disjoint splits."""

import hashlib
import re
import json
import os
from pathlib import Path
import tempfile

import numpy as np

from .loader import ID_COLUMNS, METADATA_ROOT


DATA_VERSION = "public_alias_20261118_001"
ALGORITHM = "subject80-v1"
SPLIT_ROOT = Path("/opt/ml/output/benchmark/splits")


def split_name(data_version=DATA_VERSION, seed=42):
    return f"{data_version}-{ALGORITHM}-seed{seed}"


def split_file(root, split_id, alias):
    if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._-]*", split_id):
        raise ValueError("invalid split_id")
    return Path(root) / split_id / f"{alias}.json"


def require_coverage(stats):
    missing = {key: stats[key]["missing_labels"] for key in ("train", "val")}
    if any(missing.values()):
        raise ValueError(f"subject split lacks class coverage: {missing}; subject counts "
                         f"{stats['train']['subjects']} train/{stats['val']['subjects']} val; "
                         f"labels with fewer than two subjects: {stats['labels_with_fewer_than_two_subjects']}")


def verified_rows(dataset, metadata_root=METADATA_ROOT):
    """Return (subject, label) in positional Lance order after an exact sample join."""
    task = dataset.task
    root = Path(metadata_root) / "public_train_window_metadata" / task.alias
    files = sorted(root.glob("*.jsonl"))
    if not files:
        raise FileNotFoundError(f"{task.alias}: public training metadata shards missing")
    remaining = {}
    labels = set(task.label_values)
    for file in files:
        with file.open(encoding="utf-8") as handle:
            for line, text in enumerate(handle, start=1):
                try:
                    row = json.loads(text)
                    sample, subject, label = row["sample_id"], row["subject_id"], row["label"]
                    alias = row["dataset"]
                except (ValueError, KeyError, TypeError):
                    raise ValueError(f"{file.name}:{line}: invalid metadata record") from None
                if (alias != task.alias or not isinstance(sample, str) or not sample
                        or not isinstance(subject, str) or not subject or type(label) is not int
                        or label not in labels or sample in remaining):
                    raise ValueError(f"{file.name}:{line}: invalid fields or duplicate sample ID")
                remaining[sample] = (subject, label)

    if len(remaining) != dataset.row_count:
        raise ValueError(f"{task.alias}: Metadata and Lance counts differ: {len(remaining)} vs {dataset.row_count}")
    rows = []
    reader = dataset.reader()
    for start in range(0, dataset.row_count, 8192):
        stop = min(start + 8192, dataset.row_count)
        block = reader.take(list(range(start, stop)), columns=ID_COLUMNS)
        if block.num_rows != stop - start:
            raise ValueError(f"{task.alias}: incomplete Lance ID block at {start}")
        for offset, row in enumerate(block.to_pylist()):
            identity = row["subject_id"], row["label"]
            if row["dataset"] != task.alias or remaining.pop(row["sample_id"], None) != identity:
                raise ValueError(f"{task.alias}: sample ID, label or subject mismatch at Lance row {start + offset}")
            rows.append(identity)
    if remaining or len(rows) != dataset.row_count:
        raise ValueError(f"{task.alias}: incomplete public-training ID verification")
    return rows


def subject_split(rows, labels, seed=42):
    """Round the 20% target to whole subjects, then prefer class coverage."""
    if not rows or type(seed) is not int or seed < 0:
        raise ValueError("split requires nonempty metadata and a nonnegative seed")
    subjects = sorted({subject for subject, _ in rows})
    subject_index = {subject: index for index, subject in enumerate(subjects)}
    label_index = {label: index for index, label in enumerate(labels)}
    counts = np.zeros((len(subjects), len(labels)), dtype=np.int64)
    group_ids = np.asarray([subject_index[subject] for subject, _ in rows], dtype=np.int64)
    np.add.at(counts, (group_ids, [label_index[label] for _, label in rows]), 1)
    total = counts.sum(axis=0)
    observed = total > 0
    rng = np.random.default_rng(seed)
    if len(subjects) == 1:
        selected = np.empty(0, dtype=np.int64)
    else:
        n_val = min(len(subjects) - 1, max(1, (len(subjects) + 2) // 5))

        def score(candidate):
            val = counts[candidate].sum(axis=0)
            train = total - val
            return (int(np.count_nonzero((train == 0) & observed)),
                    int(np.count_nonzero((val == 0) & observed)),
                    abs(5 * int(val.sum()) - len(rows)),
                    float(np.mean(np.abs(val[observed] / total[observed] - 0.2))))

        # ponytail: fixed seeded candidate search. Report coverage gaps rather than claiming an optimum.
        candidates = (rng.choice(len(subjects), size=n_val, replace=False) for _ in range(256))
        selected = min(candidates, key=score)

    val_flags = np.isin(group_ids, selected)
    train_ids, val_ids = np.flatnonzero(~val_flags), np.flatnonzero(val_flags)
    train_subjects, val_subjects = set(group_ids[train_ids]), set(group_ids[val_ids])
    if train_subjects & val_subjects or len(train_ids) + len(val_ids) != len(rows):
        raise ValueError("split violates subject isolation or row coverage")

    val_counts = counts[selected].sum(axis=0)
    stats = {
        "target_val_subject_fraction": 0.2,
        "actual_val_subject_fraction": len(val_subjects) / len(subjects),
        "actual_val_window_fraction": len(val_ids) / len(rows),
        "subjects_total": len(subjects),
        "windows_total": len(rows),
        "subject_overlap": 0,
        "unassigned_windows": 0,
        "labels_with_fewer_than_two_subjects": [
            label for label, count in zip(labels, (counts > 0).sum(axis=0)) if count < 2
        ],
    }
    for name, n_subjects, ids, subset in (
        ("train", len(train_subjects), train_ids, total - val_counts),
        ("val", len(val_subjects), val_ids, val_counts),
    ):
        stats[name] = {
            "subjects": n_subjects,
            "windows": len(ids),
            "class_counts": {str(label): int(count) for label, count in zip(labels, subset)},
            "missing_labels": [label for label, count in zip(labels, subset) if not count],
        }
    warnings = []
    if len(subjects) < 2:
        warnings.append("only one subject, no subject-disjoint validation set")
    if abs(stats["actual_val_subject_fraction"] - 0.2) > 1e-12:
        warnings.append("whole subjects cannot realize an exact 80:20 subject ratio")
    if abs(stats["actual_val_window_fraction"] - 0.2) > 1e-12:
        warnings.append("observed window ratio differs from 80:20")
    if stats["train"]["missing_labels"] or stats["val"]["missing_labels"]:
        warnings.append("one or more declared classes are absent in train or validation")
    stats["warnings"] = warnings
    return {"train": train_ids.tolist(), "val": val_ids.tolist()}, stats


def save_split(path, dataset, indices, seed, *, data_version=DATA_VERSION, split_id=None):
    """Save private positional indices with a stable version hash."""
    payload = {
        "format": 1, "alias": dataset.task.alias, "lance_version": dataset.version,
        "lance_rows": dataset.row_count, "seed": seed, "indices": indices,
        "data_version": data_version, "algorithm": ALGORITHM,
        "split_id": split_id or split_name(data_version, seed),
    }
    encoded = (json.dumps(payload, sort_keys=True, separators=(",", ":")) + "\n").encode()
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as staging:
        pending = Path(staging) / path.name
        pending.write_bytes(encoded)
        try:
            os.link(pending, path)
        except FileExistsError:
            if path.is_symlink() or path.read_bytes() != encoded:
                raise ValueError(f"{dataset.task.alias}: an existing split differs; choose a fresh output directory")
    return hashlib.sha256(encoded).hexdigest()
