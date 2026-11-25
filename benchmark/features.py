"""Extract and privately cache fixed features from a frozen external adapter."""

import hashlib
import importlib.util
import json
import os
from pathlib import Path
import sys
import tempfile

import torch

from .loader import build_dataloader


INPUTS = ("eeg", "channel_names", "channel_mask", "time_mask", "sampling_rate", "valid_length", "shape")


def load_adapter(model_dir, task, device, config, weights):
    model_dir = Path(model_dir)
    source = model_dir / "adapter.py"
    if not source.is_file():
        raise FileNotFoundError(f"training adapter missing: {source}")
    spec = importlib.util.spec_from_file_location("omnieeg_training_adapter", source)
    module = importlib.util.module_from_spec(spec)
    sys.modules[spec.name] = module
    spec.loader.exec_module(module)
    adapter = module.load_adapter(model_dir, task, device, config, weights)
    if not isinstance(adapter.backbone, torch.nn.Module):
        raise ValueError("adapter.backbone must be a torch.nn.Module")
    adapter.backbone.requires_grad_(False).eval().to(device)
    return adapter


def cache_key(spec):
    return hashlib.sha256(json.dumps(spec, sort_keys=True, allow_nan=False).encode()).hexdigest()


def atomic_torch_save(path, value, *, replace=False):
    path.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=path.parent) as staging:
        pending = Path(staging) / path.name
        torch.save(value, pending)
        if replace:
            pending.replace(path)
        else:
            os.link(pending, path)


def cached_features(dataset, spec, cache_root, adapter, batch_size, num_workers, config, pooling):
    key = cache_key(spec)
    path = Path(cache_root) / dataset.task.alias / f"{key}.pt"

    def load():
        value = torch.load(path, map_location="cpu", weights_only=True)
        x, y = value["features"], value["labels"]
        if (value["cache_key"] != key or value["spec"] != spec or x.ndim != 2
                or x.dtype != torch.float32 or y.dtype != torch.long
                or x.shape[0] != len(dataset) or y.shape != (len(dataset),)
                or not torch.isfinite(x).all()
                or not set(y.tolist()) <= set(dataset.task.label_values)):
            raise ValueError(f"incompatible feature cache: {path}")
        return x, y, key, True

    if path.exists():
        return load()
    if not len(dataset):
        raise ValueError("feature extraction requires a nonempty split")
    features, labels = [], []
    for batch in build_dataloader(dataset, batch_size=batch_size, num_workers=num_workers):
        inputs = {name: batch[name] for name in INPUTS}
        if not torch.isfinite(inputs["eeg"]).all():
            raise ValueError("nonfinite EEG in feature extraction")
        adapter.backbone.eval()
        with torch.inference_mode():
            prepared = adapter.preprocess(inputs, config)
            x = adapter.extract_features(prepared, pooling=pooling)
            if (not isinstance(x, torch.Tensor) or x.ndim != 2 or x.shape[0] != len(batch["label"])
                    or x.shape[1] <= 0 or not x.is_floating_point() or not torch.isfinite(x).all()):
                raise ValueError("adapter must return finite floating [B,D] features")
            x = x.to(device="cpu", dtype=torch.float32)
        if any(module.training for module in adapter.backbone.modules()):
            raise ValueError("adapter changed the frozen backbone out of eval mode")
        features.append(x.clone())  # Ordinary tensors can be used by the head's autograd graph.
        labels.append(batch["label"])

    x, y = torch.cat(features), torch.cat(labels)
    try:
        atomic_torch_save(path, {"cache_key": key, "spec": spec, "features": x, "labels": y})
    except FileExistsError:
        return load()
    return x, y, key, False
