"""Frozen adapter, cached features, and a single trainable linear classifier."""

import csv
import json
from pathlib import Path
import sys
import time

import torch
from torch import nn
from torch.nn import functional as F
from torch.utils.data import DataLoader, TensorDataset

from .features import atomic_torch_save, cached_features, load_adapter
from .loader import OmniEEGDataset
from .logger import RunLogger, code_version, sha256_file
from .metrics import PROTOCOL, classification_metrics, use_official
from .qc import write_json
from .split import split_file


def fit(task, args):
    use_official(args.official_dir)
    root = Path(args.model_dir).resolve()
    weights = Path(args.weights).resolve()
    if not weights.is_file() or not weights.stat().st_size:
        raise FileNotFoundError(f"pretrained weights missing or empty: {weights}")
    config = json.loads(Path(args.preprocess_config).read_bytes()) if args.preprocess_config else {}
    if not isinstance(config, dict):
        raise ValueError("preprocess configuration must be a JSON object")
    weight_sha = sha256_file(weights)
    code = code_version(root)
    artifact = split_file(args.split_root, args.split_id, task.alias)
    train = OmniEEGDataset(task, args.data_root, split_file=artifact, split="train")
    val = OmniEEGDataset(task, args.data_root, split_file=artifact, split="val")
    if train.split_info["split_id"] != args.split_id or not len(train) or not len(val):
        raise ValueError("requested train/validation split is empty or has a mismatching ID")
    model_device, head_device = torch.device(args.device), torch.device(args.head_device)
    if any(device.type == "cuda" for device in (model_device, head_device)) and not torch.cuda.is_available():
        raise ValueError("requested CUDA device is unavailable")
    torch.set_num_threads(args.threads)
    torch.manual_seed(args.seed)
    spec = {
        "protocol": PROTOCOL, "dataset": task.alias, "lance_version": train.version,
        **train.split_info, "model": root.name, "code_version": code,
        "pretrained_weight_sha256": weight_sha, "configuration": config, "pooling": args.pooling,
        "seed": args.seed, "label_values": list(task.label_values),
        "feature_batch_size": args.feature_batch_size, "feature_device": str(model_device),
    }
    experiment = {
        **spec, "kind": "training", "mode": "internal_validation",
        "pretrained_source": args.pretrained_source or str(weights), "pretrained_weights": str(weights),
        "epochs": args.epochs, "head_batch_size": args.head_batch_size,
        "head_device": str(head_device), "optimizer": "AdamW",
        "learning_rate": args.lr, "weight_decay": args.weight_decay,
        "loss": "CrossEntropyLoss", "class_weighting": None, "criterion": "validation_bacc",
        "save_epochs": args.save_epoch,
    }
    with RunLogger(args.output_root, args.summary_root, root.name, "linear_probe", task.alias, experiment) as log:
        cuda_devices = {device for device in (model_device, head_device) if device.type == "cuda"}
        for device in cuda_devices:
            torch.cuda.reset_peak_memory_stats(device)
        start = time.perf_counter()
        sys.path.insert(0, str(root))
        try:
            adapter = load_adapter(root, task, model_device, config, weights)
            features = {}
            for name, data in (("train", train), ("val", val)):
                features[name] = cached_features(
                    data, {**spec, "partition": name}, args.cache_root, adapter,
                    args.feature_batch_size, args.num_workers, config, args.pooling,
                )
        finally:
            sys.path.remove(str(root))
        del adapter
        train_x, train_labels, train_key, train_cached = features["train"]
        val_x, val_labels, val_key, val_cached = features["val"]
        if train_x.shape[1] != val_x.shape[1]:
            raise ValueError("train and validation feature dimensions differ")
        lookup = {label: index for index, label in enumerate(task.label_values)}
        if any(set(values.tolist()) != lookup.keys() for values in (train_labels, val_labels)):
            raise ValueError("train or validation features lack an official class")
        train_y = torch.tensor([lookup[label] for label in train_labels.tolist()], dtype=torch.long)
        val_y = torch.tensor([lookup[label] for label in val_labels.tolist()], dtype=torch.long)
        recent = {"train": train_key, "val": val_key, "train_hit": train_cached, "val_hit": val_cached}
        log.info["feature_cache"] = recent
        log.writer.add_text("Run/FeatureCache", json.dumps(recent), 0)

        torch.manual_seed(args.seed)
        head = nn.Linear(train_x.shape[1], len(task.label_values)).to(head_device)
        optimizer = torch.optim.AdamW(head.parameters(), lr=args.lr, weight_decay=args.weight_decay)
        loader = DataLoader(TensorDataset(train_x, train_y), batch_size=args.head_batch_size, shuffle=True,
                            generator=torch.Generator().manual_seed(args.seed))
        validate = DataLoader(TensorDataset(val_x, val_y), batch_size=args.head_batch_size)
        labels = torch.tensor(task.label_values, dtype=torch.long)
        best_bacc, best = -1.0, None
        ckpt_dir = log.output / "checkpoints"
        columns = ("epoch", "train_loss", "val_loss", "bacc", "accuracy", "macro_f1", "elapsed_seconds")
        with (log.output / "history.csv").open("w", newline="", encoding="utf-8") as handle:
            history = csv.DictWriter(handle, fieldnames=columns, extrasaction="ignore")
            history.writeheader()
            for epoch in range(1, args.epochs + 1):
                head.train()
                train_loss = 0.0
                for x, y in loader:
                    optimizer.zero_grad(set_to_none=True)
                    loss = F.cross_entropy(head(x.to(head_device)), y.to(head_device))
                    if not torch.isfinite(loss):
                        raise ValueError("linear probe loss became nonfinite")
                    loss.backward()
                    optimizer.step()
                    train_loss += loss.item() * len(y)

                head.eval()
                val_loss, predictions = 0.0, []
                with torch.inference_mode():
                    for x, y in validate:
                        logits = head(x.to(head_device))
                        if not torch.isfinite(logits).all():
                            raise ValueError("linear probe produced nonfinite validation logits")
                        val_loss += F.cross_entropy(logits, y.to(head_device), reduction="sum").item()
                        predictions.append(labels[logits.argmax(dim=1).cpu()])
                scores = classification_metrics(val_labels.numpy(), torch.cat(predictions).numpy(), task.label_values)
                values = {
                    **scores, "epoch": epoch, "train_loss": train_loss / len(train_y),
                    "val_loss": val_loss / len(val_y), "elapsed_seconds": time.perf_counter() - start,
                    "peak_gpu_memory_mib": max(
                        (torch.cuda.max_memory_allocated(device) / 2**20 for device in cuda_devices), default=None
                    ),
                }
                state = {
                    "format": "omnieeg-linear-head-v1", "epoch": epoch,
                    "state_dict": {key: value.detach().cpu() for key, value in head.state_dict().items()},
                    "feature_dim": train_x.shape[1], "label_values": list(task.label_values),
                    "pretrained_weight_sha256": weight_sha, "configuration": config,
                    "pooling": args.pooling, "split_id": args.split_id, "split_sha256": train.split_info["split_sha256"],
                }
                atomic_torch_save(ckpt_dir / "last_head.pt", state, replace=True)
                if epoch in args.save_epoch:
                    atomic_torch_save(ckpt_dir / f"epoch{epoch}.pt", state)
                if scores["bacc"] > best_bacc:
                    best_bacc, best = scores["bacc"], values
                    atomic_torch_save(ckpt_dir / "best_head.pt", state, replace=True)
                history.writerow(values)
                handle.flush()
                log.log({
                    "Loss/train": values["train_loss"], "Loss/val": values["val_loss"],
                    "Metrics/bACC": scores["bacc"], "Metrics/Accuracy": scores["accuracy"],
                    "Metrics/Macro_F1": scores["macro_f1"], "Training/LearningRate": args.lr,
                    "Training/Best_bACC": best_bacc, "Performance/TrainingTime": values["elapsed_seconds"],
                    "Performance/PeakGPUMemory": values["peak_gpu_memory_mib"],
                }, epoch)

        path = ckpt_dir / "best_head.pt"
        log.info.update(checkpoint_path=str(path), checkpoint_sha256=sha256_file(path),
                        training_method="linear_probe")
        write_json(log.output / "metrics.json", best)
        write_json(log.output / "checkpoint_selection.json", {
            "dataset": task.alias, "best_head": "checkpoints/best_head.pt", "epoch": best["epoch"],
            "bacc": best_bacc, "export_format": "head only; requires the model's own Predictor package",
        })
    return {**log.info, "bacc": best_bacc, "output_path": str(log.output)}
