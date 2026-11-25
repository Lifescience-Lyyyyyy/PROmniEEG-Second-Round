"""Resolve and isolate each selected predictor checkpoint."""

from contextlib import contextmanager
import json
import os
from pathlib import Path, PurePosixPath
import shutil
import sys
import tempfile

from .logger import sha256_file


def relative_checkpoint(value):
    if not isinstance(value, str) or "\\" in value or ":" in value:
        raise ValueError("checkpoint must be a model-relative path")
    name = PurePosixPath(value)
    if name.is_absolute() or not name.parts or ".." in name.parts:
        raise ValueError("checkpoint must be inside checkpoints/")
    if name.parts[0] != "checkpoints":
        name = PurePosixPath("checkpoints") / name
    if len(name.parts) < 2:
        raise ValueError("checkpoint must name a file")
    return name


def read_document(path):
    return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else {}


def task_entry(document, alias):
    value = document.get("tasks", document).get(alias, {})
    if isinstance(value, str):
        return {"checkpoint": value}
    if not isinstance(value, dict):
        raise ValueError(f"{alias}: invalid checkpoint task entry")
    return value


def select_checkpoint(root, alias, *, manifest=None, override=None):
    root = Path(root).resolve()
    default_manifest = read_document(root / "manifest.json")
    config = read_document(root / "model_config.json")
    local_entry = task_entry(default_manifest, alias)
    config_entry = task_entry(config, alias)
    if manifest is not None and not Path(manifest).is_file():
        raise FileNotFoundError(f"checkpoint mapping is missing: {manifest}")
    selected = task_entry(read_document(Path(manifest)), alias) if manifest is not None else local_entry
    if manifest is not None and not selected.get("checkpoint") and override is None:
        raise ValueError(f"{alias}: checkpoint mapping omits this requested task")
    value = override or selected.get("checkpoint") or config_entry.get("checkpoint")
    if not value:
        raise ValueError(f"{alias}: no checkpoint declared in manifest or model_config")
    name = relative_checkpoint(value)
    path = (root / name).resolve()
    if not path.is_relative_to(root / "checkpoints") or not path.is_file() or not path.stat().st_size:
        raise FileNotFoundError(f"{alias}: checkpoint missing, empty or outside the package: {name}")

    config_task = config.get("tasks", {}).get(alias, {})
    configurable = isinstance(config_task, dict) and isinstance(config_task.get("checkpoint"), str)
    default = local_entry.get("checkpoint") or config_entry.get("checkpoint")
    if (override is not None or manifest is not None) and not configurable:
        if not default or relative_checkpoint(default) != name:
            raise ValueError(f"{alias}: predictor cannot override weights without the model_config tasks mapping")

    digest = sha256_file(path)
    expected = default_manifest.get("file_sha256", {}).get(name.as_posix())
    if expected is not None and digest != expected:
        raise ValueError(f"{alias}: checkpoint SHA-256 disagrees with manifest: {name}")
    return {
        "name": name.as_posix(), "path": str(path), "sha256": digest,
        "configurable": configurable, "method": selected.get("method") or selected.get("training_method"),
        "pretrained_source": selected.get("pretrained_source") or default_manifest.get("pretrained_source"),
    }


@contextmanager
def stage_predictor(root, alias, selected):
    root = Path(root)
    if not (root / "predict.py").is_file():
        raise FileNotFoundError(f"predict.py missing in {root}")
    excluded = {"checkpoints", "results", "outputs", "local_resources", "__pycache__", ".git"}
    weights = {".pt", ".pth", ".bin", ".ckpt", ".safetensors", ".npz", ".onnx"}

    def ignore(directory, names):
        return [name for name in names if name in excluded or Path(name).suffix in weights
                or (Path(directory) / name).is_symlink()]

    with tempfile.TemporaryDirectory(prefix="omnieeg-predict-") as directory:
        staged = Path(directory) / "model"
        shutil.copytree(root, staged, ignore=ignore)
        name = relative_checkpoint(selected["name"])
        target = staged / name
        target.parent.mkdir(parents=True, exist_ok=True)
        target.symlink_to(selected["path"])

        manifest_path = staged / "manifest.json"
        manifest = read_document(manifest_path)
        tasks = manifest.setdefault("tasks", {})
        tasks[alias] = {**task_entry(manifest, alias), "checkpoint": name.as_posix()}
        manifest_path.write_text(json.dumps(manifest, indent=2), encoding="utf-8")

        if selected["configurable"]:
            path = staged / "model_config.json"
            config = read_document(path)
            config["tasks"][alias]["checkpoint"] = PurePosixPath(*name.parts[1:]).as_posix()
            path.write_text(json.dumps(config, indent=2), encoding="utf-8")
        yield staged, target


def observe_checkpoint(target, original):
    """Use in the isolated evaluation process to verify Python checkpoint reads."""
    filenames = {str(target), str(Path(original).resolve())}
    observed = {"read": False}

    def hook(event, args):
        if event != "open" or not isinstance(args[0], (str, bytes, os.PathLike)):
            return
        path = os.path.abspath(os.fsdecode(args[0]))
        if path in filenames:
            flags = args[2]
            if flags & (os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND):
                raise PermissionError("predictor may not write to selected checkpoint")
            observed["read"] = True

    sys.addaudithook(hook)
    return observed


def require_checkpoint_read(observed, predictor=None, runtime=None, target=None):
    if observed["read"]:
        return
    identify = getattr(predictor, "benchmark_checkpoint_path", None)
    if callable(identify) and Path(identify(runtime)).resolve() == target.resolve():
        return
    raise ValueError("predictor did not read the selected checkpoint; check its task mapping or native-loader receipt")
