"""Collect Lance schema and row-count aggregates inside the approved environment."""

import argparse
from collections import Counter
import json
from pathlib import Path
import re
import sys


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-root", type=Path, default=Path("/opt/ml/input/data"))
    parser.add_argument("--metadata-root", type=Path, default=Path("/opt/ml/input/metadata"))
    parser.add_argument("--output", type=Path, required=True, help="New profile in approved storage")
    args = parser.parse_args()

    for directory in (args.data_root, args.metadata_root):
        if not directory.is_dir():
            parser.error(f"directory not found: {directory}")

    from lance import dataset

    tasks = {}
    for path in sorted(args.data_root.glob("*/dataset.lance")):
        alias = path.parent.name
        if not re.fullmatch(r"(disease|emotion|motor|reliability|sleep|ssvep|stimulus)_0[12]", alias):
            continue
        table = dataset(str(path))
        tasks[alias] = {
            "schema": str(table.schema.remove_metadata()),
            "rows_total": table.count_rows(),
            "columns": table.schema.names,
        }

    if not tasks:
        parser.error(f"no challenge Lance datasets under {args.data_root}")
    shards = Counter(
        path.suffix for path in (args.metadata_root / "public_train_window_metadata").glob("*/*")
        if path.is_file()
    )
    if not shards:
        parser.error(f"no public train metadata shards under {args.metadata_root}")

    args.output.parent.mkdir(parents=True, exist_ok=True)
    with args.output.open("x", encoding="utf-8") as handle:
        json.dump({
            "note": "Official data remain in TI-ONE. Review aggregates before export.",
            "tasks": tasks,
            "window_metadata_format_counts": dict(shards),
        }, handle, indent=2)
        handle.write("\n")
    print(f"Wrote schema and row counts to {args.output}", file=sys.stderr)


if __name__ == "__main__":
    main()
