"""Phase 0 checks. Fixtures and temporary Git snapshots contain synthetic data only."""

import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest
from xml.etree import ElementTree
from zipfile import ZipFile

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from deploy import OPTIONAL_RELEASE_FILES, RELEASE_FILES
from generate_data_overview import ALIASES, META_COLUMNS, TRACKS


def command(*args, cwd=ROOT, succeeds=True):
    result = subprocess.run(args, cwd=cwd, capture_output=True, text=True, encoding="utf-8")
    if succeeds != (result.returncode == 0):
        raise AssertionError(f"{args}:\n{result.stdout}\n{result.stderr}")
    return result


def synthetic_inputs():
    profile, tasks, index, files = {}, {}, [], []
    index.append({"line": 3, "text": "This package covers the public training split."})
    for index_number, alias in enumerate(ALIASES, 1):
        track = alias.rsplit("_", 1)[0]
        part = f"public_train_window_metadata/{alias}/part-001.jsonl"
        count = index_number * 2
        data_field = "fixed_size_list<item: float>[400]"
        mask_field = "fixed_size_list<item: bool>[2]"
        if alias == "reliability_02":
            mask_field = "list<item: bool>"
        if alias == "stimulus_02":
            data_field, mask_field = "list<item: float>", "list<item: bool>"
        profile[alias] = {
            "columns": ["data", "channel_mask"],
            "schema": f"data: {data_field}\nchannel_mask: {mask_field}",
            "rows_total": count,
        }
        tasks[alias] = {
            "dataset": alias, "task": TRACKS[track][0], "sampling_rate_hz": 200,
            "signal_unit": None, "label_values": [4, 2],
        }
        index.append({
            "line": index_number + 4, "text": f"| {alias} | [part-001.jsonl]({part}) | {count} |",
        })
        files.append({"format": ".jsonl", "task_aliases": [alias], "record_columns": sorted(META_COLUMNS)})
    formats = {".jsonl": len(files)}
    review = {
        "documents": {
            "task_manifest.json": {"task_fields": {alias: [task] for alias, task in tasks.items()}},
            "manifest.json": {"task_fields": {alias: [{"dataset": alias}] for alias in tasks}},
            "index.md": {"relevant_lines_truncated": False, "relevant_lines": index},
            "electrode_vocab.json": {"root_type": "dict", "root_count": 3},
        },
        "window_metadata": {"exists": True, "files": files, "format_counts": formats},
    }
    return {"tasks": profile, "window_metadata_format_counts": formats}, review


class PhaseZeroTests(unittest.TestCase):
    def test_data_overview(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            profile, review = synthetic_inputs()
            p, m = base / "profile.json", base / "metadata_review.json"
            p.write_text(json.dumps(profile), encoding="utf-8")
            m.write_text(json.dumps(review), encoding="utf-8")
            report_dir = base / "docs"
            args = (sys.executable, "scripts/generate_data_overview.py",
                    "--profile", str(p), "--metadata-review", str(m))
            checked = command(*args, "--check-only")
            self.assertIn("datasets=14 windows=210 shards=14 vocabulary_entries=3", checked.stdout)
            blocked = command(*args, "--output-dir", str(ROOT / "docs"), succeeds=False)
            self.assertIn("approved output location", blocked.stderr)
            command(*args, "--output-dir", str(report_dir))
            report = (report_dir / "data_overview.md").read_text(encoding="utf-8")
            self.assertIn("4, 2", report)
            for alias in ALIASES:
                self.assertEqual(report.count(f"| {alias} |"), 1)
            for alias in ("reliability_02", "stimulus_02"):
                row = next(line for line in report.splitlines() if line.startswith(f"| {alias} |"))
                self.assertIn("| 未知 | 未知 | 未知 |", row)
            for name in ("training_windows", "track_windows", "channel_duration", "class_counts"):
                svg = report_dir / "figures" / f"{name}.svg"
                self.assertTrue(ElementTree.parse(svg).getroot().tag.endswith("}svg"))
                self.assertIn(f"figures/{name}.svg", report)
            profile["tasks"]["disease_01"]["rows_total"] += 1
            p.write_text(json.dumps(profile), encoding="utf-8")
            failed = command(*args, "--check-only", succeeds=False)
            self.assertIn("disease_01: Lance rows", failed.stderr)

    def test_git_release(self):
        with tempfile.TemporaryDirectory() as directory:
            base = Path(directory)
            repo, release = base / "repo", base / "sync directory"
            repo.mkdir()
            command("git", "init", "-q", cwd=repo)
            command("git", "config", "user.name", "Phase 0 test", cwd=repo)
            command("git", "config", "user.email", "phase0@example.invalid", cwd=repo)
            command("git", "config", "core.autocrlf", "false", cwd=repo)
            command("git", "config", "commit.gpgsign", "false", cwd=repo)
            files = RELEASE_FILES + OPTIONAL_RELEASE_FILES
            for name in (*files, ".gitignore", "scripts/deploy.py"):
                target = repo / name
                target.parent.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(ROOT / name, target)

            restricted = (
                "data/dataset.lance/1.lance", "local_resources/official/handbook.pdf",
                "metadata/public_train_window_metadata/test/part-001.jsonl", "profile.json",
                "metadata_review (1).json", "docs/figures/real.svg", "weights/model.pt",
                "results/run.log", ".env", "deployment/archive.zip", "ignored.pem",
                "review/data_overview.md", "review/figures/training_windows.svg",
            )
            for name in (*restricted, "configs/models/toy.json", "tests/fixtures/toy.jsonl", "draft.txt"):
                target = repo / name
                target.parent.mkdir(parents=True, exist_ok=True)
                target.write_text("synthetic test marker\n", encoding="utf-8")
            ignored = command("git", "check-ignore", "--", *restricted, cwd=repo)
            self.assertEqual(set(ignored.stdout.splitlines()), set(restricted))
            checked = command("git", "check-ignore", "configs/models/toy.json",
                              "tests/fixtures/toy.jsonl", cwd=repo, succeeds=False)
            self.assertEqual(checked.returncode, 1)
            demo = repo / "configs/batches/example.json"
            demo.parent.mkdir(parents=True, exist_ok=True)
            demo.write_text("[]\n", encoding="utf-8")
            command("git", "add", "--all", cwd=repo)
            command("git", "commit", "-qm", "Test snapshot", cwd=repo)
            head = command("git", "rev-parse", "HEAD", cwd=repo).stdout.strip()
            deploy = (sys.executable, "scripts/deploy.py", "--deploy-dir", str(release))
            result = command(*deploy, "--member", "member_a",
                             "--batch", "configs/batches/example.json", cwd=repo)
            self.assertIn(f"version={head}", result.stdout)
            self.assertIn(f"/opt/ml/code/source_{head}.zip", result.stdout)
            self.assertIn("--member member_a --batch configs/batches/example.json", result.stdout)
            archive = release / f"source_{head}.zip"
            before = archive.read_bytes()
            with ZipFile(archive) as package:
                self.assertEqual(tuple(package.namelist()), files + (
                    "configs/batches/example.json", "configs/models/toy.json",
                ))
                self.assertIsNone(package.testzip())
                self.assertEqual(package.read("scripts/check_env.py"), (repo / "scripts/check_env.py").read_bytes())
            command(*deploy, cwd=repo)
            self.assertEqual(archive.read_bytes(), before)

            file = repo / "scripts/check_env.py"
            file.write_text("def broken(\n", encoding="utf-8")
            failed = command(*deploy, cwd=repo, succeeds=False)
            self.assertIn("worktree changes", failed.stderr)
            command(*deploy, "--allow-dirty", "--commit", head, cwd=repo)
            self.assertEqual(archive.read_bytes(), before)
            command("git", "add", "scripts/check_env.py", cwd=repo)
            command("git", "commit", "-qm", "Invalid Python test", cwd=repo)
            command(*deploy, cwd=repo, succeeds=False)
            self.assertEqual(list(release.iterdir()), [archive])
            archive.write_bytes(b"other content")
            failed = command(*deploy, "--commit", head, cwd=repo, succeeds=False)
            self.assertIn("Refusing to overwrite", failed.stderr)
            self.assertEqual(archive.read_bytes(), b"other content")
            self.assertFalse(list(base.glob(".omnieeg-stage-*")))


if __name__ == "__main__":
    unittest.main()
