"""Publish a verified Git snapshot into a separate COSBrowser sync folder."""

import argparse
import hashlib
import os
from pathlib import Path
import shlex
import subprocess
import tempfile
from zipfile import ZIP_STORED, ZipFile, ZipInfo


ROOT = Path(__file__).resolve().parents[1]

# Review each new executable or config before including it in a release.
RELEASE_FILES = (
    "pyproject.toml",
    "scripts/check_env.py",
    "scripts/generate_data_overview.py",
    "scripts/inspect_omnieeg.py",
    "src/omnieeg/__init__.py",
)
# Additional members are included once present, preserving byte-identical older releases.
OPTIONAL_RELEASE_FILES = (
    "scripts/run_batch.py",
    "scripts/summarize_results.py",
    "benchmark/__init__.py",
    "benchmark/__main__.py",
    "benchmark/checkpoints.py",
    "benchmark/evaluator.py",
    "benchmark/features.py",
    "benchmark/linear_probe.py",
    "benchmark/loader.py",
    "benchmark/logger.py",
    "benchmark/metrics.py",
    "benchmark/qc.py",
    "benchmark/smoke_test.py",
    "benchmark/split.py",
)


def git(*args):
    return subprocess.check_output(("git", "-C", str(ROOT), *args))


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def build_zip(commit, destination):
    tree = {}
    paths = (*RELEASE_FILES, *OPTIONAL_RELEASE_FILES, "scripts/train.py", "src/omnieeg", "configs")
    for entry in git("ls-tree", "-rz", commit, "--", *paths).split(b"\0"):
        if entry:
            header, name = entry.split(b"\t", 1)
            mode, kind, object_id = header.decode("ascii").split()
            tree[name.decode("utf-8")] = (mode, kind, object_id)

    members = RELEASE_FILES + tuple(name for name in OPTIONAL_RELEASE_FILES if name in tree)
    if "scripts/summarize_results.py" in tree:
        excluded = {"local", "private", "secrets", "credentials", "metadata", "__pycache__"}
        configs = {"batches", "datasets", "models", "experiments"}
        for name in sorted(tree.keys() - set(members)):
            path = Path(name)
            if any(part.startswith(".") or part.lower() in excluded for part in path.parts):
                continue
            if name == "scripts/train.py" or (name.startswith("src/omnieeg/") and path.suffix == ".py"):
                members += (name,)
            elif (len(path.parts) > 2 and path.parts[0] == "configs" and path.parts[1] in configs
                  and path.suffix in {".json", ".yaml", ".yml"}
                  and not path.stem.lower().startswith(("profile", "metadata_review", "credential", "secret", "token", "private"))
                  and not path.stem.endswith(".local")):
                members += (name,)
    with ZipFile(destination, "w", compression=ZIP_STORED) as archive:
        for name in members:
            mode, kind, object_id = tree.get(name, ("", "", ""))
            if kind != "blob" or mode not in {"100644", "100755"}:
                raise ValueError(f"{commit}: missing or non-regular release file: {name}")
            payload = git("cat-file", "blob", object_id)
            if not payload.strip() and (name in RELEASE_FILES + OPTIONAL_RELEASE_FILES or not name.endswith(".py")):
                raise ValueError(f"{commit}: empty release file: {name}")
            if name.endswith(".py"):
                compile(payload, name, "exec")
            member = ZipInfo(name)
            member.create_system = 3
            member.external_attr = int(mode, 8) << 16
            archive.writestr(member, payload)

    with ZipFile(destination) as archive:
        if tuple(archive.namelist()) != members or archive.testzip() is not None:
            raise ValueError("Release ZIP failed the member or CRC check")
    return members


def publish(commit, deploy_dir, batch=None):
    deploy_dir = deploy_dir.resolve()
    if deploy_dir.is_relative_to(ROOT) or ROOT.is_relative_to(deploy_dir):
        raise ValueError("Choose a deployment directory separate from the Git worktree")
    deploy_dir.mkdir(parents=True, exist_ok=True)
    name = f"source_{commit}.zip"
    target = deploy_dir / name

    # A sibling directory keeps staging outside sync and on the same filesystem.
    with tempfile.TemporaryDirectory(prefix=".omnieeg-stage-", dir=deploy_dir.parent) as staging:
        source = Path(staging) / name
        members = build_zip(commit, source)
        if batch and (batch not in members or not batch.startswith("configs/batches/") or not batch.endswith(".json")):
            raise ValueError("--batch must name an included configs/batches/*.json file")
        digest = sha256(source)
        size = source.stat().st_size
        try:
            # Atomic creation without replacing an archive published by another process.
            os.link(source, target)
        except FileExistsError:
            if target.is_symlink() or not target.is_file() or sha256(target) != digest:
                raise ValueError(f"Refusing to overwrite a different file: {target}") from None
    return target, digest, size


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--commit", default="HEAD", help="Git commit or ref (default: HEAD)")
    parser.add_argument("--deploy-dir", type=Path, required=True)
    parser.add_argument("--member", choices=("member_a", "member_b", "member_c"))
    parser.add_argument("--batch", help="Select an included batch for the printed TI-ONE launch command")
    parser.add_argument("--allow-dirty", action="store_true", help="Still package only the named commit")
    args = parser.parse_args()
    if args.batch and not args.member:
        parser.error("--batch requires --member")
    try:
        if not args.allow_dirty and git("status", "--porcelain=v1", "--untracked-files=all"):
            raise ValueError("Commit or set aside worktree changes before publishing")
        commit = git("rev-parse", "--verify", "--end-of-options", f"{args.commit}^{{commit}}")
        commit = commit.decode("ascii").strip()
        target, digest, size = publish(commit, args.deploy_dir, args.batch)
    except (OSError, ValueError, SyntaxError, subprocess.CalledProcessError) as exc:
        parser.exit(1, f"Deployment failed: {exc}\n")

    print(f"version={commit}\nfile={target}\nbytes={size}\nsha256={digest}")
    launch = "python scripts/check_env.py --tione"
    if args.batch:
        launch = (f'python scripts/run_batch.py --source-archive "$archive" '
                  f'--source-archive-sha256 {digest} --member {args.member} --batch {shlex.quote(args.batch)}')
    print("TI-ONE launch command:")
    print(f"""set -eu
archive=/opt/ml/code/{target.name}
printf '%s  %s\\n' {digest} "$archive" | sha256sum -c -
workdir=$(mktemp -d)
python -m zipfile -e "$archive" "$workdir"
cd "$workdir"
{launch}""")


if __name__ == "__main__":
    main()
