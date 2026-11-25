"""Evaluate any Predictor v1.0 on a fixed internal or official toy split."""

from collections import defaultdict
import csv
import json
from pathlib import Path
import sys
import time

import lance
import numpy as np
import torch

from .checkpoints import observe_checkpoint, require_checkpoint_read, select_checkpoint, stage_predictor
from .loader import OmniEEGDataset, load_tasks
from .logger import RunLogger, code_version
from .metrics import PROTOCOL, RC_VERSION, classification_metrics, use_official
from .qc import write_json
from .split import split_file


def evaluate_validation(dataset, predictor, checkpoint_dir, device, batch_size, verify_checkpoint,
                        *, reverse=False):
    from omnieeg_eval.core import decode_eeg_row

    positions = dataset.indices.tolist()
    if not positions:
        raise ValueError("validation split contains no windows")
    groups = defaultdict(list)
    reader = dataset.reader()
    # Project shape without copying any raw validation or EEG into another dataset.
    order = list(enumerate(positions))
    if reverse:
        order.reverse()
    for start in range(0, len(order), 8192):
        rows = order[start:start + 8192]
        values = reader.take([row for _, row in rows], columns=["shape"])["shape"].to_pylist()
        if len(values) != len(rows):
            raise ValueError("incomplete projected Lance shape batch")
        for (slot, row), shape in zip(rows, values):
            if (not isinstance(shape, list) or len(shape) != 2
                    or any(type(value) is not int or value <= 0 for value in shape)):
                raise ValueError(f"invalid EEG shape at Lance position {row}")
            groups[tuple(shape)].append((slot, row))

    labels = np.asarray(dataset.task.label_values, dtype=np.int64)
    predicted = np.empty(len(positions), dtype=np.int64)
    truth = np.empty_like(predicted)
    elapsed = 0.0
    device_name = str(device)
    columns = ["data", "shape", "channel_names", "label"]
    for (channels, timepoints), group in groups.items():
        task_info = {
            "predictor_api_version": "1.0", "dataset_name": dataset.task.alias,
            "num_classes": len(labels), "label_values": labels.tolist(),
            "channels": channels, "timepoints": timepoints,
        }
        runtime = predictor.load_model(str(checkpoint_dir), task_info, device_name)
        modules = runtime.values() if isinstance(runtime, dict) else [runtime]
        for module in modules:
            if isinstance(module, torch.nn.Module):
                module.eval()
        for start in range(0, len(group), batch_size):
            part = group[start:start + batch_size]
            slots, rows = zip(*part)
            table = reader.take(list(rows), columns=columns)
            if table.num_rows != len(part):
                raise ValueError("incomplete Lance EEG batch")
            data, shapes, names = (table[name] for name in ("data", "shape", "channel_names"))
            channel_names = names.to_pylist()
            eeg = []
            for index in range(table.num_rows):
                signal = data[index]
                if not signal.is_valid or signal.values.null_count:
                    raise ValueError("null EEG in evaluation selection")
                eeg.append(decode_eeg_row({
                    "data": signal.values.to_numpy(zero_copy_only=False),
                    "shape": shapes[index].as_py(), "channel_names": channel_names[index],
                }, dataset.task.alias))
            batch = {"eeg": np.stack(eeg), "channel_names": channel_names}
            prior_signal = batch["eeg"].copy()
            prior_names = [list(row) for row in channel_names]
            if device.type == "cuda":
                torch.cuda.synchronize(device)
            begin = time.perf_counter()
            with torch.inference_mode():
                scores = np.asarray(predictor.predict(runtime, batch))
            if device.type == "cuda":
                torch.cuda.synchronize(device)
            elapsed += time.perf_counter() - begin
            if set(batch) != {"eeg", "channel_names"} or (
                not np.array_equal(batch["eeg"], prior_signal) or batch["channel_names"] != prior_names
            ):
                raise ValueError("predictor modified its input batch")
            if scores.shape != (len(rows), len(labels)) or scores.dtype.kind not in "fiu":
                raise ValueError("predictor scores must be real numeric [B,K]")
            if not np.isfinite(scores).all():
                raise ValueError("predictor scores contain NaN/Inf")
            predicted[list(slots)] = labels[np.argmax(scores, axis=1)]
            truth[list(slots)] = table["label"].to_numpy()
        verify_checkpoint(runtime)
        del runtime

    return truth, predicted, elapsed, {f"{c}x{t}": len(rows) for (c, t), rows in groups.items()}


def device_memory(device):
    return torch.cuda.max_memory_allocated(device) / 2**20 if device.type == "cuda" else None


def run(job):
    official = use_official(job["official_dir"])
    from omnieeg_eval.core import load_public_tasks, resolve_lance_path
    from omnieeg_eval.runner import evaluate_task
    from omnieeg_eval.submission_loader import load_predict_module

    alias, root = job["dataset"], Path(job["model_dir"]).resolve()
    torch.set_num_threads(job.get("threads", 1))
    torch.manual_seed(job["seed"])
    device = torch.device(job["device"])
    if device.type == "cuda" and not torch.cuda.is_available():
        raise ValueError("requested CUDA device is unavailable")
    selected, selection_error = {}, None
    try:
        selected = select_checkpoint(root, alias, manifest=job.get("manifest"), override=job.get("checkpoint"))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        selection_error = exc
    method = job.get("method") or selected.get("method") or "unspecified"
    # Initialization failures are retained in a run record as well as the sweep summary.
    info = {
        "kind": "evaluation", "protocol": PROTOCOL, "official_evaluator": RC_VERSION,
        "mode": "official_toy" if job["toy"] else "internal_validation", "seed": job["seed"],
        "code_version": code_version(root), "requested_checkpoint": job.get("checkpoint"),
        "batch_size": job["batch_size"], "device": str(device),
        "pretrained_source": job.get("pretrained_source"),
    }
    with RunLogger(job["output_root"], job["summary_root"], root.name, method, alias, info) as log:
        if selection_error is not None:
            raise selection_error
        if job["toy"]:
            api, toy_tasks = load_public_tasks(official / "configs/public_tasks.json")
            if alias not in toy_tasks:
                raise ValueError(f"unsupported official toy task: {alias}")
            config = toy_tasks[alias]
            labels = config["label_values"]
            lance_path = resolve_lance_path(official / "toy_data", alias, config)
            eval_split = config["eval_split"]
            truth = lance.dataset(str(lance_path)).to_table(
                columns=["label"], filter=f"split = '{eval_split}'"
            )["label"].to_numpy()
            log.info.update(data_version=f"rc8:{eval_split}", split_id=f"rc8:{eval_split}")
        else:
            task = load_tasks(job["metadata_root"], [alias], data_root=job["data_root"])[alias]
            path = split_file(job["split_root"], job["split_id"], alias)
            dataset = OmniEEGDataset(task, job["data_root"], split_file=path, split="val")
            if dataset.split_info["split_id"] != job["split_id"]:
                raise ValueError("split registry ID does not match requested split")
            labels = task.label_values
            log.info.update(dataset.split_info, lance_version=dataset.version)

        log.info.update({
            "checkpoint": selected["name"], "checkpoint_path": selected["path"],
            "checkpoint_sha256": selected["sha256"],
            "pretrained_source": log.info["pretrained_source"] or selected["pretrained_source"],
            "training_method": method,
        })
        write_json(log.output / "config.yaml", log.info)
        log.writer.add_text("Run/Selection", json.dumps(log.info, indent=2), 0)
        if device.type == "cuda":
            torch.cuda.reset_peak_memory_stats(device)

        with stage_predictor(root, alias, selected) as (staged, target):
            observed = observe_checkpoint(target, selected["path"])
            sys.path.insert(0, str(staged))
            try:
                if job["toy"]:
                    def predict(size):
                        with torch.inference_mode():
                            return evaluate_task(alias, config, api, lance_path, staged, staged / "checkpoints",
                                                 size, str(device), check_input_immutable=True)

                    if device.type == "cuda":
                        torch.cuda.synchronize(device)
                    start = time.perf_counter()
                    official_result, prediction = predict(job["batch_size"])
                    if device.type == "cuda":
                        torch.cuda.synchronize(device)
                    elapsed = time.perf_counter() - start
                    require_checkpoint_read(observed)
                    if job["check_batches"] and not np.array_equal(predict(1)[1], predict(13)[1]):
                        raise ValueError("official toy prediction differs at batch sizes 1 and 13")
                    shapes = {f"{config['channels']}x{config['timepoints']}": len(truth)}
                else:
                    predictor = load_predict_module(staged)

                    def check(runtime):
                        require_checkpoint_read(observed, predictor, runtime, target)

                    truth, prediction, elapsed, shapes = evaluate_validation(
                        dataset, predictor, staged / "checkpoints", device, job["batch_size"], check
                    )
                    if job["check_batches"]:
                        check_one = evaluate_validation(dataset, predictor, staged / "checkpoints", device, 1, check)
                        check_large = evaluate_validation(dataset, predictor, staged / "checkpoints", device, 13, check,
                                                          reverse=True)
                        if not all(np.array_equal(prediction, result[1]) for result in (check_one, check_large)):
                            raise ValueError("prediction differs by batch size or reversed row order")
            finally:
                sys.path.remove(str(staged))

        values = classification_metrics(truth, prediction, labels)
        if job["toy"] and values["bacc"] != official_result["balanced_accuracy"]:
            raise ValueError("shared bACC differs from rc8 bACC")
        values.update(
            inference_seconds=elapsed, samples_per_second=len(truth) / max(elapsed, 1e-9),
            peak_gpu_memory_mib=device_memory(device), shapes=shapes,
            batch_consistency_checked=job["check_batches"],
            timing_scope="official runner including load and I/O" if job["toy"] else "predictor calls",
        )
        write_json(log.output / "metrics.json", values)
        write_json(log.output / "checkpoint_selection.json", {"tasks": {alias: {"checkpoint": selected["name"]}}})
        with (log.output / "history.csv").open("w", newline="", encoding="utf-8") as handle:
            fields = ["bacc", "accuracy", "macro_f1", "inference_seconds", "samples_per_second", "peak_gpu_memory_mib"]
            writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
            writer.writeheader()
            writer.writerow(values)
        log.log({
            "Evaluation/bACC": values["bacc"], "Evaluation/Accuracy": values["accuracy"],
            "Evaluation/Macro_F1": values["macro_f1"], "Evaluation/InferenceTime": elapsed,
            "Evaluation/SamplesPerSecond": values["samples_per_second"],
            "Evaluation/PeakGPUMemory": values["peak_gpu_memory_mib"],
        })
    return {**log.info, "bacc": values["bacc"], "output_path": str(log.output)}


def main():
    job_path, result_path = map(Path, sys.argv[1:3])
    job = json.loads(job_path.read_bytes())
    try:
        result = run(job)
    except Exception as exc:
        result = {
            "dataset": job["dataset"], "checkpoint": job.get("checkpoint"), "status": "failed",
            "error": f"{type(exc).__name__}: {exc}",
        }
    write_json(result_path, result)
    return int(result["status"] != "succeeded")


if __name__ == "__main__":
    raise SystemExit(main())
