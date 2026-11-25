"""The shared scorer delegates bACC to the unmodified rc8 evaluator."""

from pathlib import Path
import sys

import numpy as np


PROTOCOL = "omnieeg-internal-v1"
RC_VERSION = "1.0.0-rc8"


def use_official(path):
    path = Path(path).resolve()
    if not (path / "VERSION").is_file() and (path / "public_evaluation" / "VERSION").is_file():
        path = path / "public_evaluation"
    if not (path / "VERSION").is_file() or (path / "VERSION").read_text().strip() != RC_VERSION:
        raise ValueError(f"expected the original {RC_VERSION} public evaluation directory: {path}")
    if str(path) not in sys.path:
        sys.path.insert(0, str(path))
    return path


def classification_metrics(y_true, y_pred, labels):
    from omnieeg_eval.core import balanced_accuracy

    y_true, y_pred = np.asarray(y_true), np.asarray(y_pred)
    if y_true.ndim != 1 or y_true.shape != y_pred.shape or not len(y_true):
        raise ValueError("metrics require matching, nonempty label vectors")
    indices = {label: i for i, label in enumerate(labels)}
    try:
        truth = [indices[value] for value in y_true]
        predicted = [indices[value] for value in y_pred]
    except KeyError:
        raise ValueError("metric inputs contain labels outside the official order") from None
    matrix = np.zeros((len(labels), len(labels)), dtype=np.int64)
    np.add.at(matrix, (truth, predicted), 1)
    support = matrix.sum(axis=1)
    correct = matrix.diagonal()
    bacc = balanced_accuracy(y_true, y_pred, list(labels))
    recall = correct / support
    f1 = 2 * correct / (support + matrix.sum(axis=0))
    return {
        "bacc": bacc, "accuracy": float(correct.sum() / len(y_true)),
        "macro_f1": float(f1.mean()), "window_count": len(y_true),
        "label_values": list(labels),
        "class_support": {str(label): int(n) for label, n in zip(labels, support)},
        "per_class_recall": {str(label): float(r) for label, r in zip(labels, recall)},
        "confusion_matrix": matrix.tolist(),
    }
