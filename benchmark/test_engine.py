"""CPU-only verification using fake public windows and the unchanged official toy package."""

import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest

import lance
import numpy as np
import pyarrow as pa
import torch
from tensorboard.backend.event_processing.event_accumulator import EventAccumulator

from .loader import OmniEEGDataset, build_dataloader, load_tasks
from .metrics import use_official
from .split import require_coverage, split_file, split_name, subject_split, verified_rows


ADAPTER = """\
import torch
from torch import nn


class Adapter:
    def __init__(self, path, device):
        self.backbone = nn.BatchNorm1d(1)
        self.backbone.load_state_dict(torch.load(path, weights_only=True))
        self.device = device

    def preprocess(self, batch, config):
        assert "subject_id" not in batch and "sample_id" not in batch and "label" not in batch
        mask = batch["channel_mask"][:, :, None] & batch["time_mask"][:, None, :]
        mean = (batch["eeg"].masked_fill(~mask, 0).sum((1, 2)) / mask.sum((1, 2)))[:, None]
        return mean.to(self.device)

    def extract_features(self, x, *, pooling):
        assert pooling == "mean" and torch.is_inference_mode_enabled()
        assert not self.backbone.training and not any(p.requires_grad for p in self.backbone.parameters())
        old = self.backbone.running_mean.clone()
        result = self.backbone(x)
        assert torch.equal(old, self.backbone.running_mean)
        return result


def load_adapter(model_dir, task, device, config, weights):
    return Adapter(weights, device)
"""

PREDICTOR = """\
import json
from pathlib import Path
import torch
from torch import nn


def load_model(model_dir, task_info, device):
    assert set(task_info) == {
        "predictor_api_version", "dataset_name", "num_classes", "label_values", "channels", "timepoints"
    }
    directory = Path(model_dir)
    config = json.loads((directory.parent / "model_config.json").read_bytes())
    selected = directory / config["tasks"][task_info["dataset_name"]]["checkpoint"]
    state = torch.load(selected, map_location="cpu", weights_only=True)
    if "sign" in state:
        return state
    assert state["label_values"] == task_info["label_values"]
    head = nn.Linear(state["feature_dim"], len(state["label_values"]))
    head.load_state_dict(state["state_dict"])
    return nn.Sequential(nn.BatchNorm1d(1), head).eval()


def predict(runtime, batch):
    assert set(batch) == {"eeg", "channel_names"}
    mean = torch.from_numpy(batch["eeg"].mean(axis=(1, 2))).reshape(-1, 1)
    if isinstance(runtime, dict):
        sign = runtime["sign"]
        return torch.cat((-sign * mean, sign * mean), dim=1).numpy()
    return runtime(mean).detach().numpy()
"""


def fixture(root, alias, variable):
    rows = []
    for index in range(10):
        c, t = (1 + index % 2, 16 + 4 * (index % 2)) if variable else (2, 1000)
        rows.append({
            "dataset": alias, "sample_id": f"toy-window-{index}", "subject_id": f"toy-subject-{index // 2}",
            "label": [2, 4][index % 2], "data": [float(2 * (index % 2) - 1)] * (c * t),
            "shape": [c, t], "channel_names": ["Fp1", "Pz"][:c], "channel_mask": [True, False][:c],
            "valid_length": t - 2 if variable else t,
        })
    schema = pa.schema([
        ("dataset", pa.string()), ("sample_id", pa.string()), ("subject_id", pa.string()),
        ("label", pa.int32()), ("data", pa.list_(pa.float32()) if variable else pa.list_(pa.float32(), 2000)),
        ("shape", pa.list_(pa.int32())), ("channel_names", pa.list_(pa.string())),
        ("channel_mask", pa.list_(pa.bool_()) if variable else pa.list_(pa.bool_(), 2)),
        ("valid_length", pa.int64()),
    ])
    folder = root / "data" / alias
    folder.mkdir(parents=True)
    lance.write_dataset(pa.Table.from_pylist(rows, schema=schema), str(folder / "dataset.lance"))
    shard = root / "metadata" / "public_train_window_metadata" / alias / "part-001.jsonl"
    shard.parent.mkdir(parents=True)
    shard.write_text("".join(json.dumps({key: row[key] for key in (
        "dataset", "sample_id", "subject_id", "label"
    )}) + "\n" for row in reversed(rows)), encoding="utf-8")
    return rows


class EngineTests(unittest.TestCase):
    def test_fixed_and_variable_lance(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            fixture(root, "reliability_02", variable=False)
            fixture(root, "stimulus_02", variable=True)
            fixed, varied = (OmniEEGDataset(task, root / "data") for task in (
                task_fixture("reliability_02", 1000), task_fixture("stimulus_02", 200),
            ))
            self.assertEqual(fixed[0]["eeg"].shape, (2, 1000))
            self.assertEqual(fixed[0]["sampling_rate"], 1000)
            self.assertEqual([row["label"] for row in varied.__getitems__([1, 0, 1])], [4, 2, 4])
            batch = next(iter(build_dataloader(varied, batch_size=2)))
            self.assertEqual(batch["eeg"].shape, (2, 2, 20))
            self.assertEqual(batch["time_mask"].sum(dim=1).tolist(), [14, 18])
            self.assertEqual(batch["channel_mask"].tolist(), [[True, False], [True, False]])
            self.assertTrue((batch["eeg"][0, :, 16:] == 0).all())
            rows = verified_rows(varied, root / "metadata")
            a, stats = subject_split(rows, varied.task.label_values, 42)
            self.assertEqual((a, stats), subject_split(rows, varied.task.label_values, 42))
            self.assertEqual(stats["subject_overlap"], 0)
            self.assertEqual(stats["val"]["windows"], 2)
            self.assertEqual(stats["val"]["missing_labels"], [])
            _, one_subject = subject_split([("toy-only", 2), ("toy-only", 4)], (2, 4))
            with self.assertRaisesRegex(ValueError, "lacks class coverage"):
                require_coverage(one_subject)

    @unittest.skipUnless(os.environ.get("OMNIEEG_OFFICIAL_DIR"), "set OMNIEEG_OFFICIAL_DIR to rc8")
    def test_training_and_checkpoint_selection(self):
        official = use_official(os.environ["OMNIEEG_OFFICIAL_DIR"])
        from omnieeg_eval.core import decode_eeg_row

        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            aliases = ("reliability_02", "stimulus_02")
            decoded_row = fixture(root, aliases[0], variable=False)[0]
            fixture(root, aliases[1], variable=True)
            (root / "metadata" / "task_manifest.json").write_text(json.dumps({
                "datasets": [
                    {"dataset": alias, "sampling_rate_hz": fs, "label_values": [2, 4]}
                    for alias, fs in zip(aliases, (1000, 200))
                ],
            }), encoding="utf-8")
            model = root / "toy_model"
            (model / "checkpoints").mkdir(parents=True)
            (model / "adapter.py").write_text(ADAPTER, encoding="utf-8")
            (model / "predict.py").write_text(PREDICTOR, encoding="utf-8")
            config = model / "model_config.json"
            config.write_text(json.dumps({"tasks": {alias: {"checkpoint": "right.pt"} for alias in aliases}}))
            torch.save({"sign": 1}, model / "checkpoints" / "right.pt")
            torch.save({"sign": -1}, model / "checkpoints" / "wrong.pt")
            (model / "checkpoints" / "broken.pt").write_bytes(b"not a torch checkpoint")
            pretrained = root / "frozen.pt"
            torch.save(torch.nn.BatchNorm1d(1).state_dict(), pretrained)

            output, summary = root / "results", root / "tb"
            common = [
                "--data-root", str(root / "data"), "--metadata-root", str(root / "metadata"),
                "--split-root", str(root / "splits"), "--output-root", str(output),
            ]
            execution = ["--official-dir", str(official), "--summary-root", str(summary), "--model-dir", str(model)]

            def invoke(command, *options, expected=0):
                result = subprocess.run(
                    [sys.executable, "-m", "benchmark", command, *common, *options],
                    capture_output=True, text=True, timeout=60,
                )
                self.assertEqual(result.returncode, expected, result.stdout + result.stderr)
                return result.stdout

            tasks = load_tasks(root / "metadata", aliases)
            np.testing.assert_array_equal(
                OmniEEGDataset(tasks[aliases[0]], root / "data")[0]["eeg"].numpy(),
                decode_eeg_row(decoded_row, aliases[0]),
            )
            invoke("prepare-splits", "--dataset", *aliases)
            path = split_file(root / "splits", split_name(), aliases[1])
            frozen_split_hash = hashlib.sha256(path.read_bytes()).hexdigest()
            invoke("prepare-splits", "--dataset", *aliases)
            self.assertEqual(hashlib.sha256(path.read_bytes()).hexdigest(), frozen_split_hash)

            training = [
                *execution, "--dataset", aliases[1], "--weights", str(pretrained),
                "--feature-batch-size", "4", "--epochs", "8", "--lr", "0.15",
                "--head-batch-size", "4", "--cache-root", str(root / "cache"), "--save-epoch", "4",
            ]
            first = json.loads(invoke("train", *training).splitlines()[-1])
            second = json.loads(invoke("train", *training).splitlines()[-1])
            self.assertNotEqual(first["run_id"], second["run_id"])
            self.assertTrue(second["feature_cache"]["train_hit"] and second["feature_cache"]["val_hit"])
            head = Path(first["checkpoint_path"])
            shutil.copyfile(head, model / "checkpoints" / "probe.pt")
            self.assertTrue((head.parent / "epoch4.pt").is_file())
            events = EventAccumulator(first["tensorboard_path"]).Reload()
            self.assertIn("Metrics/bACC", events.Tags()["scalars"])

            default = json.loads(invoke(
                "evaluate", *execution, "--dataset", *aliases, "--check-batches",
            ).splitlines()[0])
            self.assertEqual(default["bacc"], 1.0)
            mapping = root / "mapping.json"
            mapping.write_text(json.dumps({"tasks": {
                aliases[0]: {"checkpoint": "checkpoints/wrong.pt"},
                aliases[1]: {"checkpoint": "checkpoints/probe.pt"},
            }}))
            config_before = config.read_bytes()
            mapped = [
                json.loads(line) for line in invoke(
                    "evaluate", *execution, "--dataset", *aliases, "--manifest", str(mapping)
                ).splitlines() if line.startswith("{")
            ]
            self.assertEqual([row["bacc"] for row in mapped], [0.0, first["bacc"]])
            self.assertEqual(mapped[1]["split_sha256"], frozen_split_hash)
            self.assertEqual(config.read_bytes(), config_before)
            self.assertEqual(
                mapped[1]["checkpoint_sha256"], hashlib.sha256(head.read_bytes()).hexdigest()
            )

            compared = invoke("compare", *execution, "--dataset", aliases[1],
                              "--checkpoints", "wrong.pt", "right.pt", "broken.pt", "missing.pt", expected=1)
            sweep = Path(compared.split("results=")[-1].strip())
            selection = json.loads((sweep / "checkpoint_selection.json").read_bytes())
            self.assertEqual(selection["tasks"][aliases[1]]["checkpoint"], "checkpoints/right.pt")
            self.assertEqual(
                [row["status"] for row in json.loads((sweep / "results.json").read_bytes())["results"]],
                ["succeeded", "succeeded", "failed", "failed"],
            )


def task_fixture(alias, rate):
    from .loader import Task

    return Task(alias, rate, (2, 4))


if __name__ == "__main__":
    unittest.main()
