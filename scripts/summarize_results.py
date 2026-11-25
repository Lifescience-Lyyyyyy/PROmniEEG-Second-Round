"""Summarize TI-ONE run receipts as CSV for the team."""

import argparse
import csv
import json
from pathlib import Path
import sys


FIELDS = (
    "member", "experiment_id", "run_id", "status", "validation_bacc", "backbone",
    "dataset", "dataset_version", "split_version", "pretrained_weight_version",
    "adaptation_method", "random_seed", "gpus", "training_seconds", "attempt",
    "git_commit", "source_archive_sha256", "config_sha256",
    "output_path", "log_path", "metrics_path", "checkpoint_path", "failure_reason",
)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output_root", type=Path, help="Downloaded COS output directory")
    args = parser.parse_args()
    root = args.output_root.resolve()
    if not root.is_dir():
        parser.error(f"output directory not found: {root}")

    latest = {}
    try:
        for path in sorted(root.rglob("run.json")):
            record = json.loads(path.read_bytes())
            key = record.get("member", ""), record["run_id"]
            attempt = record.get("attempt", 1)
            previous = latest.get(key)
            if previous is None or attempt > previous[0]:
                latest[key] = (attempt, record, path)
            elif attempt == previous[0] and record != previous[1]:
                raise ValueError(f"conflicting receipts for {key}: {previous[2]} and {path}")
    except (OSError, ValueError, KeyError, TypeError, AttributeError) as exc:
        parser.exit(1, f"Could not summarize outputs: {exc}\n")

    writer = csv.DictWriter(sys.stdout, fieldnames=FIELDS, extrasaction="ignore")
    writer.writeheader()
    for _, record, path in sorted(latest.values(), key=lambda item: (
        item[1].get("experiment_id", ""), item[1].get("member", ""), item[1]["run_id"]
    )):
        writer.writerow({**record, "output_path": path.parent.relative_to(root).as_posix()})
    print(f"{len(latest)} run receipts", file=sys.stderr)


if __name__ == "__main__":
    main()
