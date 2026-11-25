"""One entry point for data checks, frozen training, official-compatible evaluation and summaries."""

import argparse
import csv
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

from .loader import ALIASES, DATA_ROOT, METADATA_ROOT, OmniEEGDataset, load_tasks
from .logger import RESULTS_ROOT, SUMMARY_ROOT, run_id
from .metrics import use_official
from .qc import write_json
from .split import DATA_VERSION, SPLIT_ROOT, require_coverage, save_split, split_file, split_name
from .split import subject_split, verified_rows


OFFICIAL_ROOT = Path(os.environ.get("OMNIEEG_OFFICIAL_DIR", "/opt/ml/code/official"))


def task_names(requested, available=ALIASES):
    names = tuple(available) if requested == ["all"] else tuple(requested)
    if not names or len(set(names)) != len(names) or any(name not in available for name in names):
        raise ValueError(f"choose unique tasks from {', '.join(available)}, or all")
    return names


def check_data(args):
    from .smoke_test import main

    return main([
        "--data-root", str(args.data_root), "--metadata-root", str(args.metadata_root),
        "--output-dir", str(args.output_root / "e01"), "--seed", str(args.seed),
        "--batch-size", str(args.batch_size), "--batches", str(args.batches),
        "--tasks", *task_names(args.dataset),
    ])


def prepare_splits(args):
    identifier = args.split_id or split_name(args.data_version, args.seed)
    tasks = load_tasks(args.metadata_root, task_names(args.dataset), data_root=args.data_root)
    results, failed = {}, False
    for alias, task in tasks.items():
        stats = {}
        try:
            dataset = OmniEEGDataset(task, args.data_root)
            rows = verified_rows(dataset, args.metadata_root)
            indices, stats = subject_split(rows, task.label_values, args.seed)
            if subject_split(rows, task.label_values, args.seed)[0] != indices:
                raise ValueError("split is not reproducible")
            require_coverage(stats)
            path = split_file(args.split_root, identifier, alias)
            digest = save_split(path, dataset, indices, args.seed, data_version=args.data_version,
                                split_id=identifier)
            result = {"status": "succeeded", "split_sha256": digest, "path": str(path), **stats}
        except (OSError, ValueError, KeyError, RuntimeError) as exc:
            failed = True
            result = {"status": "failed", "error": str(exc), **stats}
        results[alias] = result
        print(json.dumps({"dataset": alias, "split_id": identifier, **result}), flush=True)
    report = args.output_root / "splits" / f"prepare-{run_id()}.json"
    write_json(report, {"split_id": identifier, "data_version": args.data_version, "seed": args.seed,
                        "tasks": results})
    return int(failed)


def trainer(args):
    from .linear_probe import fit

    if args.model_dir is None:
        if not args.model:
            raise ValueError("provide --model or --model-dir")
        args.model_dir = Path("models") / args.model
    tasks = load_tasks(args.metadata_root, task_names(args.dataset), data_root=args.data_root)
    rows = []
    for alias, task in tasks.items():
        try:
            rows.append(fit(task, args))
        except Exception as exc:
            rows.append({"dataset": alias, "status": "failed", "error": f"{type(exc).__name__}: {exc}"})
        print(json.dumps(rows[-1], ensure_ascii=False), flush=True)
    write_json(args.output_root / "sweeps" / f"train-{run_id()}.json", {"results": rows})
    return int(any(row["status"] != "succeeded" for row in rows))


def candidate(job, scratch):
    config, result = scratch / "job.json", scratch / "result.json"
    write_json(config, job)
    result.unlink(missing_ok=True)
    completed = subprocess.run([sys.executable, "-m", "benchmark.evaluator", str(config), str(result)],
                               capture_output=True, text=True)
    if completed.stdout:
        print(completed.stdout, end="")
    if result.is_file():
        return json.loads(result.read_bytes())
    return {"status": "failed", "dataset": job["dataset"], "checkpoint": job["checkpoint"],
            "error": completed.stderr.strip() or f"evaluation process exited {completed.returncode}"}


def evaluate(args):
    official = use_official(args.official_dir)
    from omnieeg_eval.core import load_public_tasks

    available = load_public_tasks(official / "configs/public_tasks.json")[1] if args.toy else ALIASES
    aliases = task_names(args.dataset, available)
    candidates = args.checkpoints if args.command == "compare" else [args.checkpoint]
    if any(candidates) and len(aliases) != 1:
        raise ValueError("explicit checkpoint candidates require one dataset; use --manifest for multiple tasks")

    rows = []
    with tempfile.TemporaryDirectory(prefix="omnieeg-evaluation-") as directory:
        for alias in aliases:
            for checkpoint in candidates:
                job = {
                    key: str(value) if isinstance(value, Path) else value
                    for key, value in vars(args).items()
                    if key not in {"handler", "dataset", "command", "checkpoint", "checkpoints"}
                }
                job.update(dataset=alias, checkpoint=checkpoint, official_dir=str(official))
                rows.append(candidate(job, Path(directory)))
                print(json.dumps(rows[-1], ensure_ascii=False), flush=True)

    sweep = args.output_root / "sweeps" / run_id()
    sweep.mkdir(parents=True)
    best = {}
    for row in rows:
        if row["status"] == "succeeded":
            previous = best.get(row["dataset"])
            if previous is None or row["bacc"] > previous["bacc"]:
                best[row["dataset"]] = row
    selections = {"tasks": {alias: {"checkpoint": row["checkpoint"]} for alias, row in best.items()}}
    write_json(sweep / "checkpoint_selection.json", selections)
    tracks = {}
    for track in sorted({alias.split("_")[0] for alias in aliases}):
        requested = [alias for alias in aliases if alias.startswith(f"{track}_")]
        values = [best[alias]["bacc"] for alias in requested if alias in best]
        tracks[track] = {"requested_tasks": len(requested), "succeeded": len(values),
                         "mean_bacc": sum(values) / len(values) if values else None}
    write_json(sweep / "results.json", {
        "mode": "official_toy" if args.toy else "internal_validation", "tasks": list(aliases),
        "tracks": tracks, "results": rows, "selected": best,
        "internal_mean_bacc_all_14": sum(row["bacc"] for row in best.values()) / 14
        if not args.toy and len(best) == 14 else None,
    })
    print(f"results={sweep}")
    return int(any(row["status"] != "succeeded" for row in rows))


def validate(args):
    official = use_official(args.official_dir)
    model = args.model_dir.resolve()
    output = args.output_root / model.name / "official_validation" / run_id()
    return subprocess.run([
        sys.executable, str(official / "validate_submission.py"), "--submission-dir", str(model),
        "--model-dir", str(model / "checkpoints"), "--output-dir", str(output), "--device", args.device,
    ], cwd=official, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1"}).returncode


def summarize(args):
    columns = (
        "mode", "protocol", "model", "method", "training_method", "dataset", "run_id", "status", "bacc",
        "accuracy", "macro_f1", "data_version", "lance_version", "split_id", "split_sha256", "seed",
        "checkpoint", "checkpoint_path", "checkpoint_sha256", "pretrained_source", "pretrained_weight_sha256",
        "git_commit", "source_archive_sha256", "source_sha256",
        "runtime_seconds", "inference_seconds", "samples_per_second", "peak_gpu_memory_mib", "output_path",
    )
    if not args.output_root.is_dir():
        raise FileNotFoundError(f"result directory missing: {args.output_root}")
    writer = csv.DictWriter(sys.stdout, fieldnames=columns, extrasaction="ignore")
    writer.writeheader()
    for path in sorted(args.output_root.rglob("run_info.json")):
        info = json.loads(path.read_bytes())
        metrics = path.with_name("metrics.json")
        if metrics.is_file() and info["status"] == "succeeded":
            info.update(json.loads(metrics.read_bytes()))
        code = info.get("code_version", {})
        writer.writerow({
            **info, "git_commit": code.get("release"), "source_archive_sha256": code.get("source_archive_sha256"),
            "source_sha256": code.get("source_sha256"), "output_path": str(path.parent),
        })
    return 0


def parser():
    root = argparse.ArgumentParser(description=__doc__)
    commands = root.add_subparsers(dest="command", required=True)

    def command(name, handler, *, data=False, run=False):
        cli = commands.add_parser(name)
        cli.set_defaults(handler=handler)
        cli.add_argument("--output-root", type=Path, default=RESULTS_ROOT)
        if data:
            cli.add_argument("--dataset", nargs="+", default=["all"])
            cli.add_argument("--data-root", type=Path, default=DATA_ROOT)
            cli.add_argument("--metadata-root", type=Path, default=METADATA_ROOT)
            cli.add_argument("--seed", type=int, default=42)
        if run:
            cli.add_argument("--official-dir", type=Path, default=OFFICIAL_ROOT)
            cli.add_argument("--summary-root", type=Path, default=SUMMARY_ROOT)
            cli.add_argument("--split-root", type=Path, default=SPLIT_ROOT)
            cli.add_argument("--split-id", default=split_name())
            cli.add_argument("--device", default="cpu")
            cli.add_argument("--threads", type=int, default=1)
            cli.add_argument("--pretrained-source")
        return cli

    cli = command("check-data", check_data, data=True)
    cli.add_argument("--batch-size", type=int, default=8)
    cli.add_argument("--batches", type=int, default=16)
    cli = command("prepare-splits", prepare_splits, data=True)
    cli.add_argument("--split-root", type=Path, default=SPLIT_ROOT)
    cli.add_argument("--split-id")
    cli.add_argument("--data-version", default=DATA_VERSION)

    cli = command("train", trainer, data=True, run=True)
    cli.add_argument("--model")
    cli.add_argument("--model-dir", type=Path)
    cli.add_argument("--method", choices=["linear_probe"], default="linear_probe")
    cli.add_argument("--weights", required=True, type=Path)
    cli.add_argument("--cache-root", type=Path, default=RESULTS_ROOT / "feature_cache")
    cli.add_argument("--preprocess-config", type=Path)
    cli.add_argument("--pooling", default="mean")
    cli.add_argument("--head-device", default="cpu")
    cli.add_argument("--num-workers", type=int, default=0)
    cli.add_argument("--feature-batch-size", type=int, default=32)
    cli.add_argument("--head-batch-size", type=int, default=256)
    cli.add_argument("--epochs", type=int, default=30)
    cli.add_argument("--lr", type=float, default=1e-3)
    cli.add_argument("--weight-decay", type=float, default=1e-4)
    cli.add_argument("--save-epoch", type=int, nargs="*", default=[])

    for name in ("evaluate", "compare"):
        cli = command(name, evaluate, data=True, run=True)
        cli.add_argument("--model-dir", required=True, type=Path)
        cli.add_argument("--manifest", type=Path)
        cli.add_argument("--method")
        cli.add_argument("--toy", action="store_true")
        cli.add_argument("--check-batches", action="store_true")
        cli.add_argument("--batch-size", type=int, default=16)
        if name == "compare":
            cli.add_argument("--checkpoints", nargs="+", required=True)
        else:
            cli.add_argument("--checkpoint")

    cli = command("validate", validate)
    cli.add_argument("--model-dir", required=True, type=Path)
    cli.add_argument("--official-dir", type=Path, default=OFFICIAL_ROOT)
    cli.add_argument("--device", default="cpu")
    command("summarize", summarize)
    return root


def main():
    cli = parser()
    args = cli.parse_args()
    if getattr(args, "seed", 0) < 0 or getattr(args, "num_workers", 0) < 0:
        cli.error("seed and num_workers must be nonnegative")
    for flag in ("batch_size", "batches", "threads", "epochs", "feature_batch_size", "head_batch_size", "lr"):
        if getattr(args, flag, 1) <= 0:
            cli.error(f"{flag} must be positive")
    if args.command == "train" and (args.weight_decay < 0 or any(
        not 1 <= epoch <= args.epochs for epoch in args.save_epoch
    )):
        cli.error("weight_decay must be nonnegative and requested save epochs must exist")
    try:
        return args.handler(args)
    except (OSError, ValueError, KeyError, RuntimeError) as exc:
        cli.exit(1, f"Benchmark failed: {exc}\n")


if __name__ == "__main__":
    raise SystemExit(main())
