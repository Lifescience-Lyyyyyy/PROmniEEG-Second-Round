"""TI-ONE smoke report for all public EEG tasks and DataLoader worker settings."""

import argparse
from collections import Counter
import json
import os
from pathlib import Path
import time

import torch
from torch.utils.data import Subset

from .loader import ALIASES, DATA_ROOT, METADATA_ROOT, OUTPUT_ROOT, OmniEEGDataset, build_dataloader
from .loader import load_tasks
from .qc import SignalStats, valid_eeg, write_json
from .split import subject_split, verified_rows


def describe_dataset(dataset):
    shapes, channels, active_channels, valid_lengths = Counter(), Counter(), Counter(), Counter()
    stats = SignalStats()
    for start in range(0, len(dataset), 8):
        samples = dataset.__getitems__(range(start, min(start + 8, len(dataset))))
        for item in samples:
            c, t = item["eeg"].shape
            shapes[f"{c}x{t}"] += 1
            channels[c] += 1
            active_channels[int(item["channel_mask"].sum())] += 1
            valid_lengths[item["valid_length"]] += 1
            stats.update(valid_eeg(item))
    return {
        "shapes": dict(shapes),
        "stored_channel_counts": dict(sorted(channels.items())),
        "active_channel_counts": dict(sorted(active_channels.items())),
        "valid_lengths": dict(sorted(valid_lengths.items())),
        "signal": stats.report(),
    }


def process_tree_rss():
    """Observed sum of Linux process RSS, including DataLoader workers."""
    pending, seen = [os.getpid()], set()
    rss = 0
    while pending:
        pid = pending.pop()
        if pid in seen:
            continue
        seen.add(pid)
        base = Path("/proc") / str(pid)
        try:
            for line in (base / "status").read_text().splitlines():
                if line.startswith("VmRSS:"):
                    rss += int(line.split()[1]) * 1024
                    break
            pending.extend(map(int, (base / "task" / str(pid) / "children").read_text().split()))
        except (FileNotFoundError, ProcessLookupError):
            continue
    return rss


def describe_batch(batch):
    # Summaries must never expose the contents of channel or sample ID lists.
    return {
        name: ({"shape": list(value.shape), "dtype": str(value.dtype)}
               if isinstance(value, torch.Tensor) else {"type": "list", "length": len(value)})
        for name, value in batch.items()
    }


def time_loader(dataset, batch_size, workers, n_batches, pin_memory):
    # Consume a bounded sampler to completion so native reads finish before worker shutdown.
    subset = Subset(dataset, range(min(len(dataset), batch_size * (n_batches + 1))))
    begin = time.perf_counter()
    loader = build_dataloader(subset, batch_size=batch_size, num_workers=workers, pin_memory=pin_memory)
    iterator = iter(loader)
    first = next(iterator)
    seconds_to_first_batch = time.perf_counter() - begin
    peak = process_tree_rss()
    fields = describe_batch(first)
    first_size = int(first["eeg"].shape[0])
    del first
    count = 0
    start = last_batch = time.perf_counter()
    for index, batch in enumerate(iterator):
        last_batch = time.perf_counter()
        count += int(batch["eeg"].shape[0])
        if index % 4 == 0:
            peak = max(peak, process_tree_rss())
        del batch
    seconds = last_batch - start
    peak = max(peak, process_tree_rss())
    if not count:
        count, seconds = first_size, seconds_to_first_batch
    return {
        "num_workers": workers,
        "samples": count,
        "samples_per_second": count / max(seconds, 1e-9),
        "seconds_to_first_batch": seconds_to_first_batch,
        "observed_process_tree_peak_rss_mib": peak / 2**20,
    }, fields


def run_task(task, args):
    dataset = OmniEEGDataset(task, args.data_root)
    rows = verified_rows(dataset, args.metadata_root)
    indices, split = subject_split(rows, task.label_values, args.seed)
    # Compute again from the same aligned metadata to check determinism.
    repeated, _ = subject_split(rows, task.label_values, args.seed)
    if indices != repeated:
        raise ValueError(f"{task.alias}: split is not reproducible")
    result = {
        "alias": task.alias, "samples": len(dataset), "lance_version": dataset.version,
        "sampling_rate_hz": task.sampling_rate, "subjects": split["subjects_total"],
        "class_counts": {
            label: count + split["val"]["class_counts"][label]
            for label, count in split["train"]["class_counts"].items()
        },
        "lance_metadata_checks": {
            "sample_ids_labels_and_subjects_match": True, "reproducible_split": True,
        },
        "split_seed": args.seed, "split": split,
        **describe_dataset(dataset),
    }

    measurements, batch_fields = [], None
    for workers in (0, 2, 4, 8):
        try:
            measured, fields = time_loader(dataset, args.batch_size, workers, args.batches, args.pin_memory)
            batch_fields = batch_fields or fields
        except (OSError, RuntimeError, ValueError, StopIteration) as exc:
            measured = {"num_workers": workers, "error": type(exc).__name__ + ": " + str(exc)}
        measurements.append(measured)
    successes = [m for m in measurements if "samples_per_second" in m]
    # Prefer the smallest worker count within 5% of the best observed throughput.
    best = max((m["samples_per_second"] for m in successes), default=float("inf"))
    result.update({
        "batch_fields": batch_fields,
        "batch_size": args.batch_size, "pin_memory": args.pin_memory,
        "throughput": measurements,
        "recommended_num_workers": next((
            m["num_workers"] for m in successes if m["samples_per_second"] >= 0.95 * best
        ), None),
    })
    return result


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=DATA_ROOT)
    parser.add_argument("--metadata-root", type=Path, default=METADATA_ROOT)
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_ROOT)
    parser.add_argument("--tasks", nargs="+", choices=ALIASES, default=ALIASES)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--batch-size", type=int, default=8)
    parser.add_argument("--batches", type=int, default=16)
    parser.add_argument("--pin-memory", action="store_true")
    args = parser.parse_args(argv)
    if args.batch_size <= 0 or args.batches <= 0 or args.seed < 0:
        parser.error("batch size and batches must be positive; seed must be nonnegative")
    torch.set_num_threads(1)
    tasks = load_tasks(args.metadata_root, args.tasks, data_root=args.data_root)

    results, failed = {}, False
    for alias, task in tasks.items():
        try:
            result = run_task(task, args)
            failed |= result["recommended_num_workers"] is None
            print(json.dumps({
                "task": alias, "samples": result["samples"],
                "recommended_num_workers": result["recommended_num_workers"],
                "split_warnings": result["split"]["warnings"],
            }), flush=True)
        except (KeyError, OSError, ValueError, RuntimeError) as exc:
            result, failed = {"error": f"{type(exc).__name__}: {exc}"}, True
            print(f"{alias}: {result['error']}", flush=True)
        results[alias] = result
        write_json(args.output_dir / "dataloader_smoke.json", results)
    return int(failed)


if __name__ == "__main__":
    raise SystemExit(main())
