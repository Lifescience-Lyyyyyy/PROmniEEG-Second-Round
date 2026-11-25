"""Run a fixed, sequential experiment batch from a verified source release."""

import argparse
from dataclasses import dataclass
import hashlib
import json
from pathlib import Path
import re
import subprocess
import sys


ROOT = Path(__file__).resolve().parents[1]
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}")
TEXT_FIELDS = {
    "experiment_id", "run_id", "entrypoint", "config_path", "pretrained_weight_version",
    "dataset", "dataset_version", "split_version",
}


@dataclass(frozen=True)
class Run:
    spec: dict
    entrypoint: Path
    config: Path
    config_bytes: bytes
    output: Path


def source_file(value, suffixes):
    path = Path(value)
    target = (ROOT / path).resolve()
    if (path.is_absolute() or ".." in path.parts or "\\" in value
            or target.suffix not in suffixes or not target.is_relative_to(ROOT)
            or not target.is_file()):
        raise ValueError(f"expected a release-relative file ({', '.join(suffixes)}): {value}")
    return target


def read_batch(batch_path, expected_sha256, output_root):
    payload = batch_path.read_bytes()
    if hashlib.sha256(payload).hexdigest() != expected_sha256:
        raise ValueError("batch manifest SHA-256 mismatch")
    specs = json.loads(payload)
    if not isinstance(specs, list) or not specs:
        raise ValueError("batch manifest must contain a nonempty JSON array of runs")

    runs, seen = [], set()
    for index, spec in enumerate(specs, start=1):
        if not isinstance(spec, dict) or set(spec) != TEXT_FIELDS | {"random_seed"}:
            raise ValueError(f"run {index}: expected exactly the documented run fields")
        if any(not isinstance(spec[key], str) or not spec[key].strip() for key in TEXT_FIELDS):
            raise ValueError(f"run {index}: expected nonempty text fields")
        experiment, run_id = spec["experiment_id"], spec["run_id"]
        if not IDENTIFIER.fullmatch(experiment) or not IDENTIFIER.fullmatch(run_id):
            raise ValueError(f"run {index}: invalid experiment_id or run_id")
        if run_id in seen:
            raise ValueError(f"duplicate run_id: {run_id}")
        if type(spec["random_seed"]) is not int or spec["random_seed"] < 0:
            raise ValueError(f"{run_id}: random_seed must be a nonnegative integer")

        output = output_root / experiment / run_id
        if output.resolve() != output or output.exists():
            raise ValueError(f"{run_id}: output already exists or uses a symlink: {output}")
        if output.parent.exists() and not output.parent.is_dir():
            raise ValueError(f"{run_id}: experiment output parent is not a directory: {output.parent}")
        entrypoint = source_file(spec["entrypoint"], (".py",))
        config = source_file(spec["config_path"], (".yaml", ".yml", ".json"))
        config_bytes = config.read_bytes()
        if config.suffix == ".json":
            json.loads(config_bytes)
        runs.append(Run(spec, entrypoint, config, config_bytes, output))
        seen.add(run_id)
    return runs


def write_receipt(output, receipt):
    pending = output / ".run.json.tmp"
    pending.write_text(json.dumps(receipt, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    pending.replace(output / "run.json")


def run_one(run, provenance):
    run.output.mkdir(parents=True)
    snapshot = run.output / f"config{run.config.suffix}"
    snapshot.write_bytes(run.config_bytes)
    receipt = {
        **run.spec,
        **provenance,
        "output_dir": str(run.output),
        "config_snapshot": snapshot.name,
        "config_sha256": hashlib.sha256(run.config_bytes).hexdigest(),
        "log_path": "run.log",
        "status": "running",
        "returncode": None,
        "metrics_path": None,
        "checkpoint_path": None,
    }
    write_receipt(run.output, receipt)
    print(f"Starting {run.spec['run_id']}", flush=True)
    with (run.output / "run.log").open("w", encoding="utf-8") as log:
        try:
            result = subprocess.run(
                [sys.executable, str(run.entrypoint), "--config", str(snapshot),
                 "--output-dir", str(run.output), "--seed", str(run.spec["random_seed"])],
                cwd=ROOT, stdout=log, stderr=subprocess.STDOUT, check=False,
            )
            receipt["returncode"] = result.returncode
        except OSError as exc:
            print(f"Could not start experiment: {exc}", file=log)
        except KeyboardInterrupt:
            receipt["status"] = "interrupted"
            write_receipt(run.output, receipt)
            raise

    if (run.output / "metrics.json").is_file():
        receipt["metrics_path"] = "metrics.json"
    if (run.output / "checkpoints").is_dir():
        receipt["checkpoint_path"] = "checkpoints/"
    succeeded = receipt["returncode"] == 0
    receipt["status"] = "succeeded" if succeeded else "failed"
    write_receipt(run.output, receipt)
    print(f"{run.spec['run_id']}: {receipt['status']}", flush=True)
    return succeeded


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--batch", type=Path, required=True)
    parser.add_argument("--batch-sha256", required=True)
    parser.add_argument("--git-commit", required=True)
    parser.add_argument("--source-archive-sha256", required=True)
    parser.add_argument("--output-root", type=Path, default=Path("/opt/ml/output"))
    args = parser.parse_args()
    for value, length, flag in (
        (args.git_commit, 40, "--git-commit"),
        (args.source_archive_sha256, 64, "--source-archive-sha256"),
        (args.batch_sha256, 64, "--batch-sha256"),
    ):
        if not re.fullmatch(rf"[0-9a-f]{{{length}}}", value):
            parser.error(f"{flag} must be a full lowercase hexadecimal digest")

    try:
        runs = read_batch(args.batch, args.batch_sha256, args.output_root.resolve())
        provenance = {
            "git_commit": args.git_commit,
            "source_archive_sha256": args.source_archive_sha256,
            "batch_sha256": args.batch_sha256,
        }
        # ponytail: one process at a time, independent TI-ONE jobs if resource needs differ.
        failures = sum(not run_one(run, provenance) for run in runs)
    except (OSError, ValueError) as exc:
        parser.exit(1, f"Batch could not complete: {exc}\n")

    print(f"Finished {len(runs)} runs, {failures} failed")
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
