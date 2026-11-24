"""Check the Python runtime and optionally the TI-ONE input mounts and GPUs."""

import argparse
import importlib.metadata
import json
import os
from pathlib import Path
import platform


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--tione", action="store_true", help="Require the TI-ONE runtime")
    parser.add_argument("--require-gpus", type=int, default=0)
    args = parser.parse_args()
    if args.require_gpus < 0:
        parser.error("--require-gpus must be nonnegative")

    info = {"python": platform.python_version(), "os": platform.system(), "cpu_visible": os.cpu_count()}
    for package in ("pylance", "pyarrow", "numpy", "scikit-learn"):
        try:
            info[package] = importlib.metadata.version(package)
        except importlib.metadata.PackageNotFoundError:
            info[package] = None

    try:
        import torch
    except ModuleNotFoundError as exc:
        if exc.name != "torch":
            raise
        torch = None

    gpus = []
    if torch is not None:
        for index in range(torch.cuda.device_count()):
            properties = torch.cuda.get_device_properties(index)
            gpus.append({"name": properties.name, "memory_gib": round(properties.total_memory / 2**30, 2)})
    info["torch"] = torch.__version__ if torch is not None else None
    info["cuda_build"] = torch.version.cuda if torch is not None else None
    info["gpus"] = gpus
    info["nccl_available_in_build"] = torch is not None and torch.distributed.is_nccl_available()

    errors = []
    if args.tione:
        for directory in ("/opt/ml/input/data", "/opt/ml/input/metadata", "/opt/ml/code"):
            path = Path(directory)
            if not path.is_dir() or not os.access(path, os.R_OK | os.X_OK):
                errors.append(f"missing or inaccessible directory: {directory}")
        output = Path("/opt/ml/output")
        if not output.is_dir() or not os.access(output, os.W_OK | os.X_OK):
            errors.append(f"missing or unwritable output directory: {output}")
        if torch is None or info["pylance"] is None:
            errors.append("TI-ONE requires PyTorch and PyLance")
    if len(gpus) < args.require_gpus:
        errors.append(f"expected at least {args.require_gpus} GPUs, found {len(gpus)}")

    print(json.dumps({**info, "errors": errors}, indent=2))
    return bool(errors)


if __name__ == "__main__":
    raise SystemExit(main())
