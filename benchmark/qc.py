"""Aggregate valid signal values without writing rows or identifiers."""

import json
import math
from pathlib import Path

import numpy as np


def valid_eeg(sample):
    """Internal QC view of the valid channels and timepoints."""
    return sample["eeg"].numpy()[sample["channel_mask"].numpy(), :sample["valid_length"]]


class SignalStats:
    def __init__(self):
        self.count = self.nan = self.posinf = self.neginf = 0
        self.mean = self.m2 = 0.0
        self.minimum, self.maximum = math.inf, -math.inf

    def update(self, signal):
        self.nan += int(np.count_nonzero(np.isnan(signal)))
        self.posinf += int(np.count_nonzero(np.isposinf(signal)))
        self.neginf += int(np.count_nonzero(np.isneginf(signal)))
        finite = signal[np.isfinite(signal)].astype(np.float64, copy=False)
        n = finite.size
        if n:
            count = self.count + n
            mean, var = float(finite.mean()), float(finite.var())
            delta = mean - self.mean
            self.m2 += n * var + delta**2 * self.count * n / count
            self.mean += delta * n / count
            self.count = count
            self.minimum = min(self.minimum, float(finite.min()))
            self.maximum = max(self.maximum, float(finite.max()))
        return finite

    def report(self):
        var = self.m2 / self.count if self.count else None
        return {
            "finite_values": self.count,
            "nan_values": self.nan, "positive_inf_values": self.posinf, "negative_inf_values": self.neginf,
            "min": self.minimum if self.count else None,
            "max": self.maximum if self.count else None,
            "mean": self.mean if self.count else None,
            "std": math.sqrt(var) if var is not None else None,
            "rms": math.sqrt(var + self.mean**2) if var is not None else None,
            "amplitude_unit": "unverified",
        }


def write_json(path, value):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    pending = path.with_suffix(".tmp")
    pending.write_text(json.dumps(value, indent=2, allow_nan=False) + "\n", encoding="utf-8")
    pending.replace(path)
