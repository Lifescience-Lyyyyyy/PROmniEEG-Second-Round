"""Exercise scheduler isolation and recovery with short CPU-only test processes."""

import csv
import hashlib
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from zipfile import ZipFile


ROOT = Path(__file__).resolve().parents[1]
TRAINER = """\
import argparse
import os
from pathlib import Path
import time

parser = argparse.ArgumentParser()
parser.add_argument("--config", type=Path)
parser.add_argument("--output-dir", type=Path)
parser.add_argument("--seed", type=int)
parser.add_argument("--resume-from", type=Path)
args = parser.parse_args()
assert args.config.parent == args.output_dir
barrier = args.output_dir.parents[1]
gpu = os.environ["CUDA_VISIBLE_DEVICES"]
if args.seed in (1, 2) and not args.resume_from:
    (barrier / f"ready-{args.seed}").write_text(gpu)
    deadline = time.monotonic() + 4
    while not all((barrier / f"ready-{seed}").exists() for seed in (1, 2)):
        assert time.monotonic() < deadline, "single-GPU tasks did not overlap"
        time.sleep(0.02)
    assert gpu in {"0", "1"}
    if args.seed == 2:
        (Path(os.environ["TEST_UPLOAD_DIR"]) / ("source_" + "b" * 40 + ".zip")).touch()
    (barrier / f"finished-{args.seed}").touch()
if args.seed == 3:
    assert set(gpu.split(",")) == {"0", "1"}
    assert all((barrier / f"finished-{seed}").exists() for seed in (1, 2))
checkpoint = args.output_dir / "checkpoints" / "last.pt"
checkpoint.parent.mkdir(exist_ok=True)
if args.resume_from:
    assert args.resume_from == checkpoint and checkpoint.read_bytes() == b"checkpoint"
checkpoint.write_bytes(b"checkpoint")
if args.seed == 1 and not args.resume_from:
    raise SystemExit(7)
(args.output_dir / "metrics.json").write_text('{"validation_bacc": 0.75}')
"""
TORCHRUN = """\
import runpy
import sys

assert sys.argv[1:3] == ["--standalone", "--nproc_per_node=2"]
sys.argv = sys.argv[3:]
runpy.run_path(sys.argv[0], run_name="__main__")
"""


class BatchTests(unittest.TestCase):
    def test_two_devices_resume_and_summary(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            code, output = root / "code", root / "output"
            (code / "scripts").mkdir(parents=True)
            shutil.copyfile(ROOT / "scripts/run_batch.py", code / "scripts/run_batch.py")
            files = {
                "trainer.py": TRAINER, "train.yaml": "setting: qa\n",
                "src/torch/__init__.py": "", "src/torch/distributed/__init__.py": "",
                "src/torch/distributed/run.py": TORCHRUN,
            }
            base = {
                "experiment_id": "E01", "entrypoint": "trainer.py", "config_path": "train.yaml",
                "pretrained_weight_version": "test-v1", "dataset": "test-dataset",
                "dataset_version": "test-release", "split_version": "test-subjects",
            }
            files["batch.json"] = json.dumps([
                {**base, "random_seed": seed, "gpus": 2 if seed == 3 else 1}
                for seed in (1, 2, 3)
            ])
            for name, contents in files.items():
                path = code / name
                path.parent.mkdir(parents=True, exist_ok=True)
                path.write_text(contents, encoding="utf-8")
            archive = root / f"source_{'a' * 40}.zip"
            with ZipFile(archive, "w") as release:
                for name in ("scripts/run_batch.py", *files):
                    release.write(code / name, name)
            digest = hashlib.sha256(archive.read_bytes()).hexdigest()
            command = [
                sys.executable, str(code / "scripts/run_batch.py"), "--batch", "batch.json",
                "--source-archive", str(archive), "--member", "member_a",
                "--output-root", str(output), "--source-archive-sha256",
            ]
            env = {**os.environ, "CUDA_VISIBLE_DEVICES": "0,1",
                   "PYTHONDONTWRITEBYTECODE": "1", "TEST_UPLOAD_DIR": str(root)}

            def launch(checksum):
                return subprocess.run(command + [checksum], env=env, capture_output=True,
                                      text=True, timeout=15)

            def receipts():
                return {item["random_seed"]: (path, item)
                        for path in output.glob("E01/*/run.json")
                        for item in [json.loads(path.read_bytes())]}

            rejected = launch("0" * 64)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("source archive SHA-256 mismatch", rejected.stderr)
            self.assertFalse(receipts())

            first = launch(digest)
            self.assertEqual(first.returncode, 1, first.stderr)
            before = receipts()
            self.assertEqual(before[1][1]["failure_reason"], "trainer exited with status 7")
            self.assertEqual({tuple(before[seed][1]["devices"]) for seed in (1, 2)}, {("0",), ("1",)})
            self.assertEqual(before[3][1]["status"], "succeeded")
            probe = next(output.glob("cos_visibility_*.json"))
            observed = json.loads(probe.read_bytes())
            self.assertEqual(observed["new_code_objects"], ["source_" + "b" * 40 + ".zip"])
            snapshot = output / before[2][1]["source_snapshot"]
            self.assertEqual(hashlib.sha256(snapshot.read_bytes()).hexdigest(), digest)

            second = launch(digest)
            self.assertEqual(second.returncode, 0, second.stderr)
            self.assertIn("already succeeded", second.stdout)
            self.assertEqual(json.loads(probe.read_bytes()), observed)
            after = receipts()
            self.assertEqual(after[1][1]["attempt"], 2)
            self.assertEqual(after[1][1]["validation_bacc"], 0.75)
            self.assertTrue((after[1][0].parent / "attempt-1.log").is_file())
            self.assertEqual(after[2], before[2])
            self.assertEqual(after[3], before[3])
            self.assertEqual(len({item["run_id"] for _, item in after.values()}), 3)

            result = subprocess.run(
                [sys.executable, str(ROOT / "scripts/summarize_results.py"), str(output)],
                capture_output=True, text=True, check=True,
            )
            rows = list(csv.DictReader(io.StringIO(result.stdout)))
            self.assertEqual(len(rows), 3)
            self.assertTrue(all(row["validation_bacc"] == "0.75" for row in rows))


if __name__ == "__main__":
    unittest.main()
