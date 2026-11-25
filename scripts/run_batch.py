"""Run a fixed 1- or 2-GPU Benchmark batch from a verified release."""

import argparse
from concurrent.futures import FIRST_COMPLETED, ThreadPoolExecutor, wait
from dataclasses import dataclass
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import math
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
import time
from zipfile import BadZipFile, ZipFile


ROOT = Path(__file__).resolve().parents[1]
ARCHIVE = re.compile(r"source_([0-9a-f]{40})\.zip")
IDENTIFIER = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,95}")
REQUIRED = {
    "experiment_id", "entrypoint", "config_path", "pretrained_weight_version",
    "dataset", "dataset_version", "split_version", "random_seed",
}
OPTIONAL = {"run_id", "gpus", "backbone", "adaptation_method"}
LAST_CHECKPOINT = "checkpoints/last.pt"


@dataclass(frozen=True)
class Run:
    record: dict
    entrypoint: Path
    snapshot: Path
    config_bytes: bytes

    @property
    def output(self):
        return self.snapshot.parent


def digest_file(path):
    digest = hashlib.sha256()
    with path.open("rb") as file:
        for chunk in iter(lambda: file.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def snapshot_source(archive, expected, output):
    directory = output / "_source"
    if directory.resolve() != directory:
        raise ValueError("source snapshot directory must not be a symlink")
    directory.mkdir(exist_ok=True)
    target = directory / archive.name
    if target.is_symlink():
        raise ValueError("existing code snapshot is a symlink")
    if not target.exists():
        with tempfile.TemporaryDirectory(dir=directory) as staging:
            pending = Path(staging) / archive.name
            shutil.copyfile(archive, pending)
            if digest_file(pending) != expected:
                raise ValueError("source archive SHA-256 mismatch")
            pending.rename(target)
    elif digest_file(target) != expected:
        raise ValueError("existing source snapshot has a different SHA-256")
    return target


def checked_release(snapshot):
    with ZipFile(snapshot) as release:
        names = release.namelist()
        if len(names) != len(set(names)) or "scripts/run_batch.py" not in names:
            raise ValueError("unexpected release members")
        for name in names:
            path = Path(name)
            local = (ROOT / path).resolve()
            if (path.is_absolute() or ".." in path.parts or "\\" in name
                    or not local.is_relative_to(ROOT) or not local.is_file()
                    or local.read_bytes() != release.read(name)):
                raise ValueError(f"extracted release does not match its snapshot: {name}")
    return set(names)


def read_batch(batch_name, members, provenance, output, slots):
    if batch_name not in members or not batch_name.endswith(".json"):
        raise ValueError("batch must be a JSON file included in the release")
    payload = (ROOT / batch_name).read_bytes()
    specs = json.loads(payload)
    if not isinstance(specs, list) or not specs:
        raise ValueError("batch must be a nonempty JSON array of runs")

    runs, seen = [], set()
    for index, spec in enumerate(specs, start=1):
        if not isinstance(spec, dict) or not REQUIRED <= spec.keys() <= REQUIRED | OPTIONAL:
            raise ValueError(f"run {index}: missing or unexpected fields")
        fields = spec.keys() - {"random_seed", "gpus"}
        if any(not isinstance(spec[key], str) or not spec[key].strip() for key in fields):
            raise ValueError(f"run {index}: expected nonempty text fields")
        experiment = spec["experiment_id"]
        if not IDENTIFIER.fullmatch(experiment):
            raise ValueError(f"run {index}: invalid experiment_id")
        if type(spec["random_seed"]) is not int or spec["random_seed"] < 0:
            raise ValueError(f"run {index}: expected a nonnegative integer random_seed")
        gpus = spec.get("gpus", 1)
        if type(gpus) is not int or not 1 <= gpus <= slots:
            raise ValueError(f"run {index}: gpus must fit the selected devices ({slots})")
        entry, config = spec["entrypoint"], spec["config_path"]
        if entry not in members or not entry.endswith(".py"):
            raise ValueError(f"run {index}: entrypoint must be a Python file in the release")
        if config not in members or Path(config).suffix not in {".json", ".yaml", ".yml"}:
            raise ValueError(f"run {index}: config must be a YAML or JSON file in the release")
        config_bytes = (ROOT / config).read_bytes()
        if config.endswith(".json"):
            json.loads(config_bytes)
        record = {
            **spec, **provenance, "gpus": gpus,
            "config_sha256": hashlib.sha256(config_bytes).hexdigest(),
        }
        identity = hashlib.sha256(json.dumps(record, sort_keys=True).encode()).hexdigest()[:20]
        run_id = spec.get("run_id", f"{provenance['member']}-{identity}")
        if not IDENTIFIER.fullmatch(run_id) or run_id in seen:
            raise ValueError(f"run {index}: invalid or repeated Run ID: {run_id}")

        directory = output / experiment / run_id
        if directory.resolve() != directory:
            raise ValueError(f"{run_id}: output path uses a symlink")
        record.update(run_id=run_id, batch_sha256=hashlib.sha256(payload).hexdigest())
        runs.append(Run(record, ROOT / entry, directory / f"config{Path(config).suffix}", config_bytes))
        seen.add(run_id)
    return runs


def write_json(path, data):
    pending = path.with_name(f".{path.name}.tmp")
    pending.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    pending.replace(path)


def run_one(run, devices):
    receipt_path = run.output / "run.json"
    checkpoint = run.output / LAST_CHECKPOINT
    metrics = run.output / "metrics.json"
    attempt, resume = 1, []
    if run.output.exists():
        prior = json.loads(receipt_path.read_bytes())
        for key, expected in run.record.items():
            if key != "batch_sha256" and prior.get(key) != expected:
                raise ValueError(f"existing Run ID has different provenance: {key}")
        if run.snapshot.read_bytes() != run.config_bytes:
            raise ValueError("existing configuration snapshot differs")
        if prior["status"] == "succeeded":
            print(f"{run.record['run_id']}: already succeeded", flush=True)
            return True
        if not checkpoint.is_file() or not checkpoint.stat().st_size:
            raise ValueError("previous attempt has no last.pt to resume; use a new Run ID to start over")
        attempt = prior["attempt"] + 1
        resume = ["--resume-from", str(checkpoint)]
        if metrics.is_file():
            previous = run.output / f"metrics.attempt-{prior['attempt']}.json"
            if previous.exists():
                raise ValueError("previous metrics archive already exists")
            metrics.rename(previous)
    else:
        run.output.mkdir(parents=True)
        run.snapshot.write_bytes(run.config_bytes)

    log = run.output / f"attempt-{attempt}.log"
    receipt = {
        **run.record, "output_dir": str(run.output), "config_snapshot": run.snapshot.name,
        "attempt": attempt, "devices": devices, "log_path": log.name, "status": "running",
        "validation_bacc": None, "metrics_path": None, "checkpoint_path": None,
        "returncode": None, "failure_reason": None,
    }
    write_json(receipt_path, receipt)
    command = [sys.executable]
    if len(devices) == 2:
        command += ["-m", "torch.distributed.run", "--standalone", "--nproc_per_node=2"]
    command += [str(run.entrypoint), "--config", str(run.snapshot),
                "--output-dir", str(run.output), "--seed", str(run.record["random_seed"]), *resume]
    env = {**os.environ, "CUDA_VISIBLE_DEVICES": ",".join(devices),
           "PYTHONPATH": os.pathsep.join(filter(None, (str(ROOT / "src"), os.environ.get("PYTHONPATH"))))}
    print(f"{run.record['run_id']}: attempt {attempt} on GPU {','.join(devices)}", flush=True)
    start = time.monotonic()
    try:
        with log.open("x", encoding="utf-8") as handle:
            result = subprocess.run(command, cwd=ROOT, env=env, stdout=handle, stderr=subprocess.STDOUT)
        receipt["returncode"] = result.returncode
        if result.returncode:
            raise ValueError(f"trainer exited with status {result.returncode}")

        scores = json.loads(metrics.read_bytes())
        value = scores.get("validation_bacc", scores.get("bacc", scores.get("balanced_accuracy")))
        if type(value) not in {float, int} or not math.isfinite(value) or not 0 <= value <= 1:
            raise ValueError("metrics.json has no valid validation_bacc in [0, 1]")
        if not checkpoint.is_file() or not checkpoint.stat().st_size:
            raise ValueError(f"trainer did not save {LAST_CHECKPOINT}")
        receipt["validation_bacc"] = value
        receipt["status"] = "succeeded"
    except (OSError, ValueError, AttributeError) as exc:
        receipt["status"], receipt["failure_reason"] = "failed", str(exc)
    receipt["training_seconds"] = round(time.monotonic() - start, 3)
    if metrics.is_file():
        receipt["metrics_path"] = metrics.name
    if checkpoint.is_file():
        receipt["checkpoint_path"] = LAST_CHECKPOINT
    write_json(receipt_path, receipt)
    return receipt["status"] == "succeeded"


def schedule(runs, devices, probe_dir, output):
    pending, free, active = list(runs), list(devices), {}
    failures = 0
    observed = {}
    probe_error = last_check = None

    def listing():
        nonlocal probe_error, last_check
        last_check = datetime.now(timezone.utc).isoformat()
        try:
            return {path.name for path in probe_dir.iterdir()
                    if ARCHIVE.fullmatch(path.name) and path.is_file()}
        except OSError as exc:
            probe_error = str(exc)
            return None

    initial = listing() if probe_dir else None
    started = last_check
    with ThreadPoolExecutor(max_workers=len(devices)) as pool:
        while pending or active:
            # ponytail: scan a fixed queue of experiments for the first fitting GPU request.
            for run in pending[:]:
                need = run.record["gpus"]
                if need <= len(free):
                    pending.remove(run)
                    assigned, free = free[:need], free[need:]
                    active[pool.submit(run_one, run, assigned)] = (run, assigned)
            if not active:
                break
            done, _ = wait(active, timeout=15 if initial is not None else None,
                           return_when=FIRST_COMPLETED)
            if initial is not None:
                current = listing()
                if current is not None:
                    for name in current - initial:
                        observed.setdefault(name, last_check)
            for future in done:
                run, assigned = active.pop(future)
                free.extend(assigned)
                try:
                    success = future.result()
                except (OSError, ValueError, KeyError, TypeError) as exc:
                    print(f"{run.record['run_id']}: {exc}", file=sys.stderr, flush=True)
                    success = False
                failures += not success
    if probe_dir:
        stamp = datetime.now(timezone.utc).strftime("%Y%m%dT%H%M%S%fZ")
        write_json(output / f"cos_visibility_{stamp}.json", {
            "path": str(probe_dir), "started_at_utc": started, "last_check_utc": last_check,
            "new_code_objects": sorted(observed), "first_seen_utc": observed, "error": probe_error,
        })
    return failures


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--source-archive", required=True, type=Path)
    parser.add_argument("--source-archive-sha256", required=True)
    parser.add_argument("--batch", required=True, help="Relative path inside the verified archive")
    parser.add_argument("--member", choices=("member_a", "member_b", "member_c"), required=True)
    parser.add_argument("--gpus", default=os.environ.get("CUDA_VISIBLE_DEVICES", "0,1"))
    parser.add_argument("--output-root", type=Path, default=Path("/opt/ml/output"))
    parser.add_argument("--probe-cos-dir", type=Path, help="Observe new ZIP names during benchmark execution")
    args = parser.parse_args()
    devices = [device.strip() for device in args.gpus.split(",")]
    archive_match = ARCHIVE.fullmatch(args.source_archive.name)
    if not archive_match or not re.fullmatch(r"[0-9a-f]{64}", args.source_archive_sha256):
        parser.error("provide source_<full Git SHA>.zip and its lowercase SHA-256")
    if not 1 <= len(set(devices)) == len(devices) <= 2 or any(
        not re.fullmatch(r"(?:[0-9]+|(?:GPU|MIG)-[A-Za-z0-9-]+)", device) for device in devices
    ):
        parser.error("--gpus must select one or two distinct visible GPU IDs")
    visible = os.environ.get("CUDA_VISIBLE_DEVICES")
    if visible is not None and not set(devices) <= {device.strip() for device in visible.split(",")}:
        parser.error("--gpus requests devices outside CUDA_VISIBLE_DEVICES")

    output = args.output_root.resolve()
    try:
        output.mkdir(parents=True, exist_ok=True)
        with (output / ".scheduler.lock").open("a") as lock:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            except BlockingIOError:
                raise ValueError("another scheduler is using this output directory") from None
            snapshot = snapshot_source(args.source_archive, args.source_archive_sha256, output)
            members = checked_release(snapshot)
            provenance = {
                "git_commit": archive_match[1], "source_archive_sha256": args.source_archive_sha256,
                "source_snapshot": snapshot.relative_to(output).as_posix(), "member": args.member,
            }
            runs = read_batch(args.batch, members, provenance, output, len(devices))
            probe = args.probe_cos_dir or args.source_archive.resolve().parent
            failures = schedule(runs, devices, probe, output)
    except (OSError, ValueError, BadZipFile) as exc:
        parser.exit(1, f"Batch could not complete: {exc}\n")

    print(f"Finished {len(runs)} runs, {failures} failed")
    return int(failures > 0)


if __name__ == "__main__":
    raise SystemExit(main())
