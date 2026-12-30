#!/usr/bin/env python3
"""Copy each Location's code into ``<out>/<PID>/``, with a provenance manifest.

The copies are build output, not source: the repository keeps one copy of each
file, and a bundle is what gets pushed to that Location's own repository.

    export_location_bundles.py --out DIR [--sources DIR]
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path
from typing import Callable, Iterable, Iterator

import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.entities.platform import PLATFORM_ENTITIES  # noqa: E402

CONFIG = ROOT / "config" / "estate" / "harvest_sources.yaml"
SECRET_NAME = re.compile(
    r"(^|/)(\.env(?!.*\.(example|template|sample)$)(\..*)?|id_rsa|.*\.(pem|key|p12))$"
)
SECRET_BODY = re.compile(rb"-----BEGIN [A-Z ]*PRIVATE KEY-----")


def tracked_files(repo: Path) -> list[str]:
    out = subprocess.run(
        ["git", "-C", str(repo), "ls-files", "-z"], capture_output=True, check=True
    )
    return [name for name in out.stdout.decode().split("\0") if name]


def commit_of(repo: Path) -> str:
    out = subprocess.run(
        ["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, check=True
    )
    return out.stdout.decode().strip()


def estate_resolver() -> Callable:
    """The widest ownership resolver this checkout has."""
    try:
        from src.cmdb.path_owner import resolve_path
    except ModuleNotFoundError:
        from src.dvms.surface_owner import resolve_surface as resolve_path
    return resolve_path


def estate_files() -> Iterator[tuple[str, str]]:
    """``(location, path)`` for this repository."""
    resolve = estate_resolver()
    for path in tracked_files(ROOT):
        owner = resolve(path)
        if owner.kind == "location":
            yield owner.location, path


def source_files(config: dict, checkouts: Path) -> Iterator[tuple[str, str, Path, str]]:
    """``(location, repo, checkout, path)`` for every copyable external file."""
    for repo, spec in config["sources"].items():
        if not (spec.get("public") is True and spec.get("first_party") is True):
            continue
        checkout = checkouts / repo.lower()
        if not (checkout / ".git").exists():
            continue
        for path in tracked_files(checkout):
            for prefix, locations in spec["paths"].items():
                if not prefix or path == prefix or path.startswith(prefix + "/"):
                    for location in locations:
                        yield location, repo, checkout, path


def copy_file(root: Path, path: str, target: Path) -> str | None:
    """Copy one tracked file and return its digest, or ``None`` if refused."""
    source = root / path
    # A symlink in another repository can point anywhere on this machine.
    if source.is_symlink() or not source.is_file():
        return None
    if not source.resolve().is_relative_to(root.resolve()) or SECRET_NAME.search(path):
        return None
    try:
        data = source.read_bytes()
        if SECRET_BODY.search(data):
            return None
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy(source, target)  # keeps the executable bit
    except OSError as exc:
        # One unreadable file is reported in the manifest, not fatal to the run.
        print(f"cannot copy {path}: {exc}", file=sys.stderr)
        return None
    return hashlib.sha256(data).hexdigest()


def export(out: Path, items: Iterable[tuple[str, str, Path, str]]) -> dict:
    manifest: dict = {"files": [], "refused": []}
    commits: dict[Path, str] = {}
    for location, repo, root, path in items:
        pid = PLATFORM_ENTITIES[location].pid
        digest = copy_file(root, path, out / pid / repo / path)
        if digest is None:
            manifest["refused"].append({"repo": repo, "path": path})
            continue
        if root not in commits:
            commits[root] = commit_of(root)
        manifest["files"].append(
            {"pid": pid, "repo": repo, "path": path, "commit": commits[root], "sha256": digest}
        )
    out.mkdir(parents=True, exist_ok=True)
    (out / "manifest.json").write_text(json.dumps(manifest, indent=1), encoding="utf-8")
    return manifest


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--out", type=Path, required=True)
    parser.add_argument("--sources", type=Path, help="directory of cloned source repositories")
    args = parser.parse_args(argv)
    try:
        occupied = args.out.exists() and any(args.out.iterdir())
    except OSError as exc:
        parser.error(f"cannot use {args.out}: {exc}")
    if occupied:
        parser.error(f"{args.out} is not empty; export never overwrites")

    try:
        items = [(loc, "Tranc3", ROOT, path) for loc, path in estate_files()]
        if args.sources:
            config = yaml.safe_load(CONFIG.read_text(encoding="utf-8"))
            items += list(source_files(config, args.sources))
        manifest = export(args.out, items)
    except (OSError, subprocess.CalledProcessError, yaml.YAMLError) as exc:
        print(f"export failed, bundle is incomplete: {exc}", file=sys.stderr)
        return 1
    print(
        f"copied {len(manifest['files'])} files into "
        f"{len({f['pid'] for f in manifest['files']})} Locations; "
        f"refused {len(manifest['refused'])}"
    )
    return 0


if __name__ == "__main__":
    sys.exit(main())
