"""SHA-256 sidecar support for preserved experiment run folders."""

from __future__ import annotations

import hashlib
from pathlib import Path


SIDECAR = "SHA256SUMS"


def _digest(path: Path) -> str:
    hasher = hashlib.sha256()
    with path.open("rb") as source:
        for block in iter(lambda: source.read(1024 * 1024), b""):
            hasher.update(block)
    return hasher.hexdigest()


def write_checksum_sidecar(run_directory: Path) -> Path:
    """Write hashes for every file in a run directory without replacing data."""
    root = Path(run_directory).resolve()
    sidecar = root / SIDECAR
    if sidecar.exists():
        raise FileExistsError(sidecar)
    files = sorted(path for path in root.rglob("*") if path.is_file() and path != sidecar)
    contents = "".join(f"{_digest(path)}  {path.relative_to(root).as_posix()}\n" for path in files)
    with sidecar.open("x", encoding="utf-8", newline="\n") as destination:
        destination.write(contents)
    return sidecar


def verify_checksum_sidecar(run_directory: Path) -> tuple[bool, list[str]]:
    root = Path(run_directory).resolve()
    sidecar = root / SIDECAR
    if not sidecar.is_file():
        return False, [f"Missing {SIDECAR}"]
    expected: dict[str, str] = {}
    errors: list[str] = []
    for line_number, line in enumerate(sidecar.read_text(encoding="utf-8").splitlines(), start=1):
        parts = line.split("  ", 1)
        if len(parts) != 2 or len(parts[0]) != 64:
            errors.append(f"Malformed checksum line {line_number}")
            continue
        path = (root / parts[1]).resolve()
        if root not in path.parents:
            errors.append(f"Path escapes run directory on line {line_number}")
            continue
        name = path.relative_to(root).as_posix()
        if name in expected:
            errors.append(f"Duplicate checksum path: {name}")
        expected[name] = parts[0]
        if not path.is_file() or _digest(path) != parts[0]:
            errors.append(f"Checksum mismatch: {name}")
    actual = {path.relative_to(root).as_posix() for path in root.rglob("*")
              if path.is_file() and path != sidecar}
    for name in sorted(actual - expected.keys()):
        errors.append(f"Unlisted file: {name}")
    for name in sorted(expected.keys() - actual):
        errors.append(f"Missing file: {name}")
    return not errors, errors
