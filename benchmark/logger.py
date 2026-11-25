"""Run-local records and a shared TensorBoard writer."""

from datetime import datetime, timezone
import hashlib
import json
import os
from pathlib import Path
import re
import time
import uuid

from .qc import write_json


RESULTS_ROOT = Path("/opt/ml/output/benchmark")
SUMMARY_ROOT = Path("/opt/ml/summary/benchmark")


def sha256_file(path):
    with Path(path).open("rb") as handle:
        return hashlib.file_digest(handle, "sha256").hexdigest() if hasattr(
            hashlib, "file_digest"
        ) else digest_stream(handle)


def digest_stream(handle):
    digest = hashlib.sha256()
    for block in iter(lambda: handle.read(1024 * 1024), b""):
        digest.update(block)
    return digest.hexdigest()


def code_version(model_dir):
    supplied = os.environ.get("OMNIEEG_CODE_VERSION")
    root = Path(__file__).resolve().parent
    model_dir = Path(model_dir)
    digest = hashlib.sha256()
    for label, directory, sources in (
        ("benchmark", root, root.glob("*.py")),
        ("model", model_dir, model_dir.rglob("*.py")),
    ):
        for path in sorted(sources):
            digest.update(f"{label}/{path.relative_to(directory).as_posix()}\0".encode())
            digest.update(bytes.fromhex(sha256_file(path)))
    return {
        "release": supplied, "source_sha256": digest.hexdigest(),
        "source_archive_sha256": os.environ.get("OMNIEEG_SOURCE_ARCHIVE_SHA256"),
    }


def run_id():
    return datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%SZ") + "-" + uuid.uuid4().hex[:12]


class RunLogger:
    def __init__(self, output_root, summary_root, model, method, alias, info):
        values = (model, method, alias)
        if not all(re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", item) for item in values):
            raise ValueError("model, method and task must be safe path components")
        identifier = run_id()
        part = Path(*values, identifier)
        self.output = Path(output_root) / part
        self.summary = Path(summary_root) / part
        self.info = {**info, "model": model, "method": method, "dataset": alias, "run_id": identifier,
                     "status": "running", "tensorboard_path": str(self.summary)}
        self.writer = None

    def __enter__(self):
        from torch.utils.tensorboard import SummaryWriter

        self.output.mkdir(parents=True)
        self.summary.mkdir(parents=True)
        self.start = time.monotonic()
        write_json(self.output / "config.yaml", self.info)  # JSON is valid YAML.
        write_json(self.output / "run_info.json", self.info)
        try:
            self.writer = SummaryWriter(log_dir=str(self.summary))
            self.writer.add_text("Run/Configuration", json.dumps(self.info, indent=2), 0)
        except Exception as exc:
            self.__exit__(type(exc), exc, exc.__traceback__)
            raise
        return self

    def log(self, scalars, step=0):
        for name, value in scalars.items():
            if value is not None:
                self.writer.add_scalar(name, value, step)
        self.writer.flush()

    def __exit__(self, kind, exc, traceback):
        self.info.update(status="failed" if kind else "succeeded",
                         runtime_seconds=time.monotonic() - self.start)
        if exc is not None:
            self.info["error"] = f"{type(exc).__name__}: {exc}"
        try:
            write_json(self.output / "run_info.json", self.info)
        finally:
            if self.writer is not None:
                self.writer.close()
