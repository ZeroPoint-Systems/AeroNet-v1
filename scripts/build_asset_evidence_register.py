#!/usr/bin/env python3
"""Build a provenance and integrity index for retained research artefacts."""

from __future__ import annotations

import argparse
import csv
from functools import lru_cache
import hashlib
import json
import re
import subprocess
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
SCOPES = ("outputs", "experiments")
FIELDS = (
    "path", "kind", "bytes", "sha256", "working_tree_state", "source_branch",
    "source_commit", "run_id", "manifest_path", "run_source_revision",
    "evidence_level", "config_reference", "checksum_status", "verification_status",
)
RUN_ID = re.compile(r"(?:20\d{6}T\d{6,}Z|20\d{6}T\d{4,6}Z)")


def git(*args: str) -> str:
    return subprocess.run(
        ["git", *args], cwd=ROOT, check=True, text=True,
        stdout=subprocess.PIPE, stderr=subprocess.PIPE,
    ).stdout


def sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def artifact_kind(path: Path) -> str:
    suffix = path.suffix.lower()
    if suffix == ".xml" and "openstreetmap" in path.name.lower():
        return "gis_data"
    if suffix in {".geojson", ".gpkg", ".shp", ".tif", ".tiff", ".las", ".laz", ".osm"}:
        return "gis_data"
    if suffix in {".mp4", ".mkv", ".avi", ".webm"}:
        return "video"
    if suffix in {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".svg", ".pdf"}:
        return "figure_or_image"
    if suffix in {".sdf", ".urdf", ".obj", ".dae", ".stl", ".gltf", ".glb"}:
        return "simulation_model"
    if suffix in {".csv", ".jsonl", ".parquet", ".bag", ".db3"}:
        return "data"
    if path.name in {"manifest.json", "world_manifest.json", "SHA256SUMS"}:
        return "manifest_or_integrity"
    if suffix in {".log", ".txt", ".out", ".err"}:
        return "run_log_or_report"
    return "configuration_or_supporting_file"


def history_by_path() -> dict[str, str]:
    output = git("log", "--all", "--format=%H", "--name-only", "--", *SCOPES)
    result: dict[str, str] = {}
    commit = ""
    for line in output.splitlines():
        if re.fullmatch(r"[0-9a-f]{40,64}", line):
            commit = line
        elif line and commit:
            result.setdefault(line, commit)
    return result


def commits_on(ref: str) -> set[str]:
    try:
        return set(git("rev-list", ref).splitlines())
    except subprocess.CalledProcessError:
        return set()


def worktree_paths() -> set[str]:
    output = git("status", "--porcelain=v1", "--untracked-files=all", "--", *SCOPES)
    paths = set()
    for line in output.splitlines():
        value = line[3:]
        if " -> " in value:
            value = value.rsplit(" -> ", 1)[1]
        paths.add(value)
    return paths


def manifest_for(path: Path) -> Path | None:
    for parent in (path.parent, *path.parents):
        if parent == ROOT.parent:
            break
        for name in ("manifest.json", "world_manifest.json"):
            candidate = parent / name
            if candidate.is_file():
                return candidate
    return None


@lru_cache(maxsize=None)
def read_manifest(manifest_name: str) -> dict[str, object]:
    try:
        document = json.loads((ROOT / manifest_name).read_text(encoding="utf-8"))
    except (OSError, UnicodeError, json.JSONDecodeError):
        return {}
    return document if isinstance(document, dict) else {}


@lru_cache(maxsize=None)
def config_reference(manifest_name: str) -> str:
    document = read_manifest(manifest_name)
    candidates = []
    def visit(value: object, key: str = "") -> None:
        if isinstance(value, dict):
            for child_key, child in value.items():
                visit(child, str(child_key))
        elif isinstance(value, list):
            for child in value:
                visit(child, key)
        elif isinstance(value, str) and any(token in key.lower() for token in ("config", "protocol")):
            if Path(value).suffix.lower() in {".yaml", ".yml", ".json", ".toml", ".xml"}:
                candidates.append(value.replace("\\", "/"))
    visit(document)
    return ";".join(dict.fromkeys(candidates))


def checksum_state(path: Path, expected: str) -> str:
    if not expected:
        return "not_listed_in_sidecar"
    actual = sha256(path)
    return "sidecar_match" if actual == expected else "sidecar_mismatch"


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--output", default="docs/execution/ASSET_EVIDENCE_REGISTER.csv",
        help="output CSV path relative to the repository root",
    )
    args = parser.parse_args()

    tracked_history = history_by_path()
    statuses = worktree_paths()
    branch_sets = {
        "main": commits_on("refs/remotes/origin/main"),
        "recovery/cdia-cycle1": commits_on("refs/remotes/origin/recovery/cdia-cycle1"),
        "revamp": commits_on("refs/remotes/origin/revamp"),
    }
    paths = sorted(
        (
            p for scope in SCOPES for p in (ROOT / scope).rglob("*")
            if p.is_file() and "__pycache__" not in p.parts and p.suffix not in {".pyc", ".pyo"}
        ),
        key=lambda p: p.relative_to(ROOT).as_posix(),
    )
    output_path = ROOT / args.output
    output_path.parent.mkdir(parents=True, exist_ok=True)
    with output_path.open("w", newline="", encoding="utf-8") as stream:
        writer = csv.DictWriter(stream, fieldnames=FIELDS, lineterminator="\n")
        writer.writeheader()
        for path in paths:
            rel = path.relative_to(ROOT).as_posix()
            source_commit = tracked_history.get(rel, "")
            if not source_commit:
                branch = "uncommitted_or_untracked"
            else:
                containing = [name for name, commits in branch_sets.items() if source_commit in commits]
                branch = ";".join(containing) or "commit_not_on_known_remote_refs"
            manifest = manifest_for(path)
            manifest_name = manifest.relative_to(ROOT).as_posix() if manifest else ""
            manifest_document = read_manifest(manifest_name) if manifest_name else {}
            run_revision = str(
                manifest_document.get("source_revision")
                or manifest_document.get("source_commit")
                or manifest_document.get("git_commit")
                or ""
            )
            if run_revision:
                source_commit = run_revision
                containing = [name for name, commits in branch_sets.items() if run_revision in commits]
                branch = ";".join(containing) or "commit_not_on_known_remote_refs"
            run_id = ""
            for component in path.relative_to(ROOT).parts:
                match = RUN_ID.search(component)
                if match:
                    run_id = match.group(0)
            sidecar_hash = ""
            if path.name != "SHA256SUMS":
                for parent in (path.parent, *path.parents):
                    if parent == ROOT.parent:
                        break
                    sidecar = parent / "SHA256SUMS"
                    if sidecar.is_file():
                        for row in sidecar.read_text(errors="replace").splitlines():
                            fields = row.strip().split(None, 1)
                            if len(fields) == 2:
                                listed = fields[1].lstrip("* ").replace("\\", "/")
                                relative = path.relative_to(parent).as_posix()
                                if listed in {relative, path.name}:
                                    sidecar_hash = fields[0]
                                    break
                        if sidecar_hash:
                            break
            digest = sha256(path)
            tree_state = "modified_or_untracked" if rel in statuses else "clean_at_scan"
            verification = "not_assessed_by_register"
            if path.name in {"manifest.json", "world_manifest.json"}:
                verification = "provenance_record_present; claims require review"
            writer.writerow({
                "path": rel,
                "kind": artifact_kind(path),
                "bytes": path.stat().st_size,
                "sha256": digest,
                "working_tree_state": tree_state,
                "source_branch": branch,
                "source_commit": source_commit,
                "run_id": run_id,
                "manifest_path": manifest_name,
                "run_source_revision": run_revision,
                "evidence_level": str(manifest_document.get("evidence_level", "")),
                "config_reference": config_reference(manifest_name) if manifest_name else "",
                "checksum_status": checksum_state(path, sidecar_hash),
                "verification_status": verification,
            })
    print(f"indexed {len(paths)} files -> {args.output}")
    print(f"register_sha256 {sha256(output_path)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
