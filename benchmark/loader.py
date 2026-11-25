"""Read public OmniEEG Lance windows without changing their signals."""

from dataclasses import dataclass
import hashlib
import json
import math
import operator
import os
from pathlib import Path

import lance
import numpy as np
import torch
from torch.utils.data import DataLoader, Dataset


DATA_ROOT = Path("/opt/ml/input/data")
METADATA_ROOT = Path("/opt/ml/input/metadata")
OUTPUT_ROOT = Path("/opt/ml/output/benchmark/e01")
ALIASES = tuple(f"{track}_{number:02d}" for track in (
    "reliability", "disease", "sleep", "emotion", "stimulus", "motor", "ssvep"
) for number in (1, 2))
ID_COLUMNS = ["dataset", "sample_id", "subject_id", "label"]
COLUMNS = ID_COLUMNS + ["data", "shape", "channel_names", "channel_mask", "valid_length"]


@dataclass(frozen=True)
class Task:
    alias: str
    sampling_rate: float
    label_values: tuple[int, ...]


def load_tasks(metadata_root=METADATA_ROOT, aliases=ALIASES, *, data_root=DATA_ROOT):
    """Load official rates and label order. The schema is not a source of C or T."""
    path = Path(metadata_root) / "task_manifest.json"
    if not path.is_file():
        path = Path(data_root) / "task_manifest.json"
    entries = json.loads(path.read_text(encoding="utf-8"))["datasets"]
    if isinstance(entries, list):
        lookup = {row["dataset"]: row for row in entries}
        if len(entries) != len(lookup):
            raise ValueError("duplicate alias in task_manifest.json")
    elif isinstance(entries, dict):
        lookup = entries
    else:
        raise ValueError("task_manifest.json datasets must be a list or mapping")

    tasks = {}
    for alias in aliases:
        if alias not in ALIASES or alias not in lookup:
            raise ValueError(f"missing or unsupported public task: {alias}")
        row = lookup[alias]
        rate, labels = row["sampling_rate_hz"], row["label_values"]
        expected_rate = 1000 if alias == "reliability_02" else 200
        if row.get("dataset", alias) != alias or type(rate) not in (float, int) or rate != expected_rate:
            raise ValueError(f"{alias}: manifest alias or sampling rate differs from the official release")
        if (not isinstance(labels, list) or not labels or any(type(label) is not int for label in labels)
                or len(set(labels)) != len(labels)
                or any(not -(2**63) <= label < 2**63 for label in labels)):
            raise ValueError(f"{alias}: invalid label_values")
        tasks[alias] = Task(alias, float(rate), tuple(labels))
    return tasks


class OmniEEGDataset(Dataset):
    """Map-style dataset. A worker reuses its own pinned Lance reader."""

    def __init__(self, task, data_root=DATA_ROOT, *, split_file=None, split=None):
        if task.alias not in ALIASES or not math.isfinite(task.sampling_rate) or task.sampling_rate <= 0:
            raise ValueError("invalid task")
        if (split_file is None) != (split is None) or split not in (None, "train", "val"):
            raise ValueError("provide split_file and split='train' or 'val' together")

        self.task = task
        self.path = Path(data_root) / task.alias / "dataset.lance"
        if not self.path.is_dir():
            raise FileNotFoundError(f"{task.alias}: Lance directory not found: {self.path}")
        # Open once to pin the current public release, or the version used to build the split.
        encoded = Path(split_file).read_bytes() if split_file else None
        artifact = json.loads(encoded) if encoded is not None else None
        self.split_info = None
        if artifact is not None and (artifact.get("alias") != task.alias or artifact.get("format") != 1):
            raise ValueError(f"{task.alias}: incompatible split file")
        version = artifact["lance_version"] if artifact is not None else None
        self._reader = lance.dataset(str(self.path), version=version)
        self._reader_pid = os.getpid()
        self.version = self._reader.version
        self.row_count = self._reader.count_rows()
        self.indices = None
        self._labels = set(task.label_values)

        missing = set(COLUMNS) - set(self._reader.schema.names)
        if missing:
            raise ValueError(f"{task.alias}: missing Lance columns: {sorted(missing)}")
        if artifact is not None:
            indices = artifact["indices"]
            train, val = indices["train"], indices["val"]
            if (artifact["lance_rows"] != self.row_count
                    or not all(isinstance(part, list) for part in (train, val))
                    or any(type(row) is not int for part in (train, val) for row in part)
                    or sorted(train + val) != list(range(self.row_count))):
                raise ValueError(f"{task.alias}: split indices do not partition this Lance version")
            self.indices = np.asarray(indices[split], dtype=np.int64)
            self.split_info = {key: artifact[key] for key in ("data_version", "algorithm", "split_id", "seed")}
            self.split_info["split_sha256"] = hashlib.sha256(encoded).hexdigest()

    def __getstate__(self):
        return {**self.__dict__, "_reader": None, "_reader_pid": None}

    def reader(self):
        pid = os.getpid()
        if self._reader is None or self._reader_pid != pid:
            self._reader = lance.dataset(str(self.path), version=self.version)
            self._reader_pid = pid
        return self._reader

    def __len__(self):
        return self.row_count if self.indices is None else len(self.indices)

    def __getitem__(self, index):
        return self.__getitems__([index])[0]

    def __getitems__(self, indices):
        length = len(self)
        positions = []
        for index in indices:
            index = operator.index(index)
            if not -length <= index < length:
                raise IndexError(f"{self.task.alias}: index out of range")
            index %= length
            positions.append(index if self.indices is None else int(self.indices[index]))
        if not positions:
            return []

        # PyTorch calls this once per batch. Keep Arrow's float storage until the Tensor copy.
        table = self.reader().take(positions, columns=COLUMNS)
        if table.num_rows != len(positions):
            raise ValueError(f"{self.task.alias}: Lance returned an incomplete batch")
        columns = {name: table[name] for name in COLUMNS}
        return [self._decode(columns, index, position) for index, position in enumerate(positions)]

    def _decode(self, columns, index, position):
        fields = {name: columns[name][index].as_py() for name in COLUMNS if name != "data"}
        shape = fields["shape"]
        prefix = f"{self.task.alias}: Lance row {position}"
        if (not isinstance(shape, list) or len(shape) != 2
                or any(type(size) is not int or size <= 0 for size in shape)):
            raise ValueError(f"{prefix}: invalid [channels, timepoints] shape")
        channels, timepoints = shape
        names, mask, valid_length = fields["channel_names"], fields["channel_mask"], fields["valid_length"]
        if (not isinstance(names, list) or len(names) != channels
                or any(not isinstance(name, str) for name in names)
                or not isinstance(mask, list) or len(mask) != channels
                or any(type(value) is not bool for value in mask)):
            raise ValueError(f"{prefix}: channel names or mask do not match shape")
        if type(valid_length) is not int or not 0 <= valid_length <= timepoints:
            raise ValueError(f"{prefix}: valid_length is out of bounds")
        label = fields["label"]
        if (fields["dataset"] != self.task.alias or type(label) is not int or label not in self._labels
                or any(not isinstance(fields[key], str) or not fields[key] for key in ("subject_id", "sample_id"))):
            raise ValueError(f"{prefix}: invalid task, label or identifier")

        data = columns["data"][index]
        if not data.is_valid or len(data.values) != channels * timepoints or data.values.null_count:
            raise ValueError(f"{prefix}: invalid flattened EEG length or null signal elements")
        flat = np.array(data.values.to_numpy(zero_copy_only=False), dtype=np.float32, copy=True)
        return {
            "eeg": torch.from_numpy(flat.reshape(channels, timepoints)),
            "label": label,
            "channel_names": names,
            "channel_mask": torch.tensor(mask, dtype=torch.bool),
            "sampling_rate": self.task.sampling_rate,
            "valid_length": valid_length,
            "subject_id": fields["subject_id"],
            "sample_id": fields["sample_id"],
        }


def pad_collate(samples):
    """Pad only for batching. Masks retain channel and temporal validity."""
    if not samples:
        raise ValueError("cannot collate an empty EEG batch")
    shapes = [tuple(item["eeg"].shape) for item in samples]
    batch_size = len(samples)
    channels = max(shape[0] for shape in shapes)
    timepoints = max(shape[1] for shape in shapes)
    eeg = torch.zeros((batch_size, channels, timepoints), dtype=torch.float32)
    channel_mask = torch.zeros((batch_size, channels), dtype=torch.bool)
    for row, (item, (c, t)) in enumerate(zip(samples, shapes)):
        eeg[row, :c, :t] = item["eeg"]
        channel_mask[row, :c] = item["channel_mask"]
    valid_length = torch.tensor([item["valid_length"] for item in samples], dtype=torch.long)
    return {
        "eeg": eeg,
        "label": torch.tensor([item["label"] for item in samples], dtype=torch.long),
        "channel_names": [item["channel_names"] for item in samples],
        "channel_mask": channel_mask,
        "time_mask": torch.arange(timepoints)[None, :] < valid_length[:, None],
        "sampling_rate": torch.tensor([item["sampling_rate"] for item in samples], dtype=torch.float32),
        "valid_length": valid_length,
        "shape": torch.tensor(shapes, dtype=torch.long),
        "subject_id": [item["subject_id"] for item in samples],
        "sample_id": [item["sample_id"] for item in samples],
    }


def build_dataloader(dataset, batch_size=8, shuffle=False, num_workers=0, pin_memory=False,
                     collate_fn=pad_collate):
    options = {}
    if num_workers:
        # A native Lance reader can hold its own threads, so avoid inheriting it via fork.
        options = {"multiprocessing_context": "spawn", "prefetch_factor": 1}
    return DataLoader(dataset, batch_size=batch_size, shuffle=shuffle, num_workers=num_workers,
                      pin_memory=pin_memory, collate_fn=collate_fn, **options)
