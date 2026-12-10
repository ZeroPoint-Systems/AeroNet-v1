"""Reproducible, resumable campaign runner with trial-level provenance.

* A campaign is a frozen config (JSON-serialisable) plus a list of cells. The config hash
  is stored on every record, so results can never be silently attributed to a different design.
* Records are appended to JSONL (one line per cell) and are never rewritten or filtered.
  Re-running resumes: cells whose (config_hash, cell_id) already exist are skipped.
* A manifest records interpreter, numpy/scipy/sympy versions, platform and git commit
  (if available) so a figure can be traced to the code and data that produced it.
"""

from __future__ import annotations

import hashlib
import json
import os
import platform
import subprocess
import sys
import time
from multiprocessing import Pool
from typing import Callable, Dict, Iterable, List


def canonical_json(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), default=_default)


def _default(o):
    if hasattr(o, "tolist"):
        return o.tolist()
    if hasattr(o, "__dict__"):
        return o.__dict__
    raise TypeError(f"not JSON serialisable: {type(o)}")


def config_hash(config: Dict) -> str:
    return hashlib.sha256(canonical_json(config).encode("utf-8")).hexdigest()[:16]


def _git_commit(cwd: str) -> str:
    try:
        out = subprocess.run(["git", "rev-parse", "HEAD"], cwd=cwd, capture_output=True, text=True, timeout=5)
        return out.stdout.strip() if out.returncode == 0 else "unavailable"
    except Exception:
        return "unavailable"


def manifest(config: Dict, cwd: str = ".") -> Dict:
    import numpy, scipy, sympy
    return {
        "config": config, "config_hash": config_hash(config),
        "python": sys.version, "platform": platform.platform(),
        "numpy": numpy.__version__, "scipy": scipy.__version__, "sympy": sympy.__version__,
        "git_commit": _git_commit(cwd), "created_unix": time.time(),
    }


def _load_done(path: str, chash: str) -> set:
    done = set()
    if os.path.exists(path):
        with open(path, "r", encoding="utf-8") as fh:
            for line in fh:
                line = line.strip()
                if not line:
                    continue
                rec = json.loads(line)
                if rec.get("config_hash") == chash:
                    done.add(rec["cell_id"])
    return done


def _work(args):
    fn, cell_id, cell, config = args
    t0 = time.time()
    result = fn(cell, config)
    return {"config_hash": config_hash(config), "cell_id": cell_id, "wall_s": time.time() - t0, "result": result}


def run_campaign(fn: Callable[[dict, dict], dict], cells: Iterable[dict], config: Dict, out_dir: str,
                 workers: int = 1) -> List[dict]:
    """Run fn(cell, config) over cells, appending each record to out_dir/records.jsonl. Returns new records.

    fn must be a module-level function (picklable). Failures are recorded, not dropped.
    """
    os.makedirs(out_dir, exist_ok=True)
    chash = config_hash(config)
    mpath = os.path.join(out_dir, f"manifest_{chash}.json")
    if not os.path.exists(mpath):
        with open(mpath, "w", encoding="utf-8") as fh:
            json.dump(manifest(config, cwd=out_dir), fh, indent=2, default=_default)
    rpath = os.path.join(out_dir, "records.jsonl")
    done = _load_done(rpath, chash)
    todo = []
    for cell in cells:
        cid = hashlib.sha256(canonical_json(cell).encode("utf-8")).hexdigest()[:16]
        if cid not in done:
            todo.append((fn, cid, cell, config))
    new = []

    if workers > 1 and todo:
        with Pool(workers) as pool:
            for rec in pool.imap_unordered(_work_safe, todo):
                new.append(rec)
                _append(rpath, rec)
    else:
        for a in todo:
            rec = _work_safe(a)
            new.append(rec)
            _append(rpath, rec)
    return new


def _work_safe(a):
    """Run one cell; failures are recorded as error records, never silently dropped."""
    try:
        return _work(a)
    except Exception as exc:
        return {"config_hash": config_hash(a[3]), "cell_id": a[1], "wall_s": 0.0, "error": repr(exc)}


def _append(path: str, rec: dict) -> None:
    with open(path, "a", encoding="utf-8") as fh:
        fh.write(canonical_json(rec) + "\n")
