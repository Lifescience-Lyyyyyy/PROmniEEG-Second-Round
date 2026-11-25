"""A fixed batch preserves each run's inputs, outcome, and output directory."""

import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
TRAINER = """\
import argparse
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--config", type=Path, required=True)
parser.add_argument("--output-dir", type=Path, required=True)
parser.add_argument("--seed", type=int, required=True)
args = parser.parse_args()
assert args.config.parent == args.output_dir
print(f"seed={args.seed}")
if args.seed == 1:
    raise SystemExit(7)
(args.output_dir / "metrics.json").write_bytes(args.config.read_bytes())
(args.output_dir / "checkpoints").mkdir()
"""


class BatchTests(unittest.TestCase):
    def test_batch_records_failure_and_success_without_overwriting(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "scripts").mkdir()
            shutil.copyfile(ROOT / "scripts/run_batch.py", root / "scripts/run_batch.py")
            (root / "trainer.py").write_text(TRAINER, encoding="utf-8")
            (root / "train.yaml").write_bytes(b"mode: synthetic\n")
            config = b'{"mode":"synthetic"}\n'
            (root / "train.json").write_bytes(config)

            base = {
                "experiment_id": "E01", "entrypoint": "trainer.py",
                "pretrained_weight_version": "mock-v1", "dataset": "toy",
                "dataset_version": "toy-v1", "split_version": "subject-v1",
            }
            planned = [
                {**base, "run_id": "failed-run", "config_path": "train.yaml", "random_seed": 1},
                {**base, "run_id": "success-run", "config_path": "train.json", "random_seed": 2},
            ]
            batch = root / "batch.json"
            batch.write_text(json.dumps(planned), encoding="utf-8")
            digest = hashlib.sha256(batch.read_bytes()).hexdigest()
            output = root / "output"
            commit, archive_sha = "a" * 40, "b" * 64
            command = [
                sys.executable, str(root / "scripts/run_batch.py"), "--batch", str(batch),
                "--git-commit", commit, "--source-archive-sha256", archive_sha,
                "--output-root", str(output), "--batch-sha256",
            ]
            rejected = subprocess.run(command + ["0" * 64], capture_output=True, text=True)
            self.assertNotEqual(rejected.returncode, 0)
            self.assertIn("SHA-256 mismatch", rejected.stderr)
            self.assertFalse(output.exists())

            completed = subprocess.run(command + [digest], capture_output=True, text=True)
            self.assertEqual(completed.returncode, 1)
            self.assertIn("Finished 2 runs, 1 failed", completed.stdout)
            failed = output / "E01" / "failed-run"
            success = output / "E01" / "success-run"
            failed_receipt = json.loads((failed / "run.json").read_bytes())
            success_receipt = json.loads((success / "run.json").read_bytes())
            self.assertEqual(failed_receipt["status"], "failed")
            self.assertEqual(failed_receipt["returncode"], 7)
            self.assertIsNone(failed_receipt["metrics_path"])
            self.assertEqual((failed / "config.yaml").read_bytes(), b"mode: synthetic\n")

            self.assertEqual(success_receipt["status"], "succeeded")
            self.assertEqual(success_receipt["output_dir"], str(success))
            self.assertEqual(success_receipt["git_commit"], commit)
            self.assertEqual(success_receipt["source_archive_sha256"], archive_sha)
            self.assertEqual(success_receipt["batch_sha256"], digest)
            self.assertEqual(success_receipt["metrics_path"], "metrics.json")
            self.assertEqual(success_receipt["checkpoint_path"], "checkpoints/")
            self.assertIn("seed=2", (success / "run.log").read_text(encoding="utf-8"))
            self.assertEqual((success / "config.json").read_bytes(), config)

            before = (success / "run.json").read_bytes()
            repeated = subprocess.run(command + [digest], capture_output=True, text=True)
            self.assertNotEqual(repeated.returncode, 0)
            self.assertIn("output already exists", repeated.stderr)
            self.assertEqual((success / "run.json").read_bytes(), before)


if __name__ == "__main__":
    unittest.main()
