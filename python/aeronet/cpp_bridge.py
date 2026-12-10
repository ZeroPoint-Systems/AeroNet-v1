"""Cross-language ctypes bridge to the compiled C++20 core (libaeronet_core.so).

On POSIX/WSL hosts this loads ``core/libaeronet_core.so`` directly via
``ctypes.CDLL``. On Windows hosts where the ELF shared library is compiled
inside WSL2, calls are marshalled cleanly to WSL2 ``python3`` so the Python
platform executes the exact compiled C++20 kernels.
"""

from __future__ import annotations

import ctypes
import json
import os
import shutil
import subprocess
from pathlib import Path
from typing import Optional

import numpy as np


_REPO_ROOT = Path(__file__).resolve().parents[2]
_SO_PATH = _REPO_ROOT / "core" / "libaeronet_core.so"


def _to_wsl_path(win_path: Path) -> str:
    drive = win_path.drive.rstrip(":").lower()
    rest = win_path.as_posix().split(":", 1)[-1]
    return f"/mnt/{drive}{rest}"


def _load_posix_lib(so_path: Path) -> ctypes.CDLL:
    lib = ctypes.CDLL(str(so_path))
    dbl_ptr = ctypes.POINTER(ctypes.c_double)

    lib.an_cpp_spectral_abscissa.argtypes = [dbl_ptr, ctypes.c_int, dbl_ptr]
    lib.an_cpp_spectral_abscissa.restype = ctypes.c_int

    lib.an_cpp_row_stability_radius.argtypes = [
        dbl_ptr,
        ctypes.c_int,
        ctypes.c_int,
        dbl_ptr,
    ]
    lib.an_cpp_row_stability_radius.restype = ctypes.c_int

    lib.an_cpp_girsanov_kl_rate.argtypes = [
        dbl_ptr,
        dbl_ptr,
        dbl_ptr,
        ctypes.c_int,
        dbl_ptr,
    ]
    lib.an_cpp_girsanov_kl_rate.restype = ctypes.c_int
    return lib


def cpp_core_available(so_path: Optional[Path] = None) -> bool:
    """Return True if libaeronet_core.so is present and callable."""
    path = so_path or _SO_PATH
    if not path.exists():
        return False
    if os.name == "posix":
        return True
    return shutil.which("wsl") is not None


def _run_wsl_bridge(op: str, payload: dict, so_path: Path) -> float:
    wsl_so = _to_wsl_path(so_path)
    script = (
        "import ctypes, json, sys\n"
        "data = json.loads(sys.stdin.read())\n"
        f"lib = ctypes.CDLL({wsl_so!r})\n"
        "dbl_ptr = ctypes.POINTER(ctypes.c_double)\n"
        "lib.an_cpp_spectral_abscissa.argtypes = [dbl_ptr, ctypes.c_int, dbl_ptr]\n"
        "lib.an_cpp_spectral_abscissa.restype = ctypes.c_int\n"
        "lib.an_cpp_row_stability_radius.argtypes = [dbl_ptr, ctypes.c_int, ctypes.c_int, dbl_ptr]\n"
        "lib.an_cpp_row_stability_radius.restype = ctypes.c_int\n"
        "lib.an_cpp_girsanov_kl_rate.argtypes = [dbl_ptr, dbl_ptr, dbl_ptr, ctypes.c_int, dbl_ptr]\n"
        "lib.an_cpp_girsanov_kl_rate.restype = ctypes.c_int\n"
        "out = ctypes.c_double(0.0)\n"
        "op = data['op']\n"
        "n = int(data['n'])\n"
        "if op == 'spectral_abscissa':\n"
        "    arr = (ctypes.c_double * len(data['A']))(*data['A'])\n"
        "    rc = lib.an_cpp_spectral_abscissa(arr, n, ctypes.byref(out))\n"
        "elif op == 'row_stability_radius':\n"
        "    arr = (ctypes.c_double * len(data['A']))(*data['A'])\n"
        "    rc = lib.an_cpp_row_stability_radius(arr, n, int(data['row_idx']), ctypes.byref(out))\n"
        "elif op == 'girsanov_kl_rate':\n"
        "    sw = (ctypes.c_double * len(data['Sw']))(*data['Sw'])\n"
        "    da = (ctypes.c_double * len(data['dA']))(*data['dA'])\n"
        "    sx = (ctypes.c_double * len(data['Sx']))(*data['Sx'])\n"
        "    rc = lib.an_cpp_girsanov_kl_rate(sw, da, sx, n, ctypes.byref(out))\n"
        "else:\n"
        "    raise ValueError(op)\n"
        "if rc != 0:\n"
        "    raise RuntimeError(f'C++ kernel returned status {rc}')\n"
        "print(json.dumps({'value': out.value}))\n"
    )
    proc = subprocess.run(
        ["wsl", "python3", "-c", script],
        input=json.dumps({"op": op, **payload}),
        text=True,
        capture_output=True,
        check=True,
        timeout=30,
    )
    return float(json.loads(proc.stdout.strip())["value"])


def cpp_spectral_abscissa(A: np.ndarray, so_path: Optional[Path] = None) -> float:
    """Compute spectral abscissa via the compiled C++20 QR eigenvalue kernel."""
    A_arr = np.asarray(A, dtype=np.float64, order="C")
    if A_arr.ndim != 2 or A_arr.shape[0] != A_arr.shape[1]:
        raise ValueError("A must be a square matrix")
    n = A_arr.shape[0]
    path = so_path or _SO_PATH
    if os.name == "posix":
        lib = _load_posix_lib(path)
        out = ctypes.c_double(0.0)
        rc = lib.an_cpp_spectral_abscissa(
            A_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            ctypes.c_int(n),
            ctypes.byref(out),
        )
        if rc != 0:
            raise RuntimeError(f"an_cpp_spectral_abscissa failed with code {rc}")
        return float(out.value)
    return _run_wsl_bridge("spectral_abscissa", {"n": n, "A": A_arr.ravel().tolist()}, path)


def cpp_row_stability_radius(
    A: np.ndarray, row_idx: int, so_path: Optional[Path] = None
) -> float:
    """Compute structured row stability radius via the compiled C++20 kernel."""
    A_arr = np.asarray(A, dtype=np.float64, order="C")
    if A_arr.ndim != 2 or A_arr.shape[0] != A_arr.shape[1]:
        raise ValueError("A must be a square matrix")
    n = A_arr.shape[0]
    path = so_path or _SO_PATH
    if os.name == "posix":
        lib = _load_posix_lib(path)
        out = ctypes.c_double(0.0)
        rc = lib.an_cpp_row_stability_radius(
            A_arr.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            ctypes.c_int(n),
            ctypes.c_int(row_idx),
            ctypes.byref(out),
        )
        if rc != 0:
            raise RuntimeError(f"an_cpp_row_stability_radius failed with code {rc}")
        return float(out.value)
    return _run_wsl_bridge(
        "row_stability_radius",
        {"n": n, "row_idx": int(row_idx), "A": A_arr.ravel().tolist()},
        path,
    )


def cpp_girsanov_kl_rate(
    Sigma_w: np.ndarray,
    Delta_A: np.ndarray,
    Sigma_x: np.ndarray,
    so_path: Optional[Path] = None,
) -> float:
    """Compute Girsanov KL divergence rate via the compiled C++20 kernel."""
    Sw = np.asarray(Sigma_w, dtype=np.float64, order="C")
    dA = np.asarray(Delta_A, dtype=np.float64, order="C")
    Sx = np.asarray(Sigma_x, dtype=np.float64, order="C")
    n = Sw.shape[0]
    if Sw.shape != (n, n) or dA.shape != (n, n) or Sx.shape != (n, n):
        raise ValueError("All matrices must be square with matching dimension")
    path = so_path or _SO_PATH
    if os.name == "posix":
        lib = _load_posix_lib(path)
        out = ctypes.c_double(0.0)
        rc = lib.an_cpp_girsanov_kl_rate(
            Sw.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            dA.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            Sx.ctypes.data_as(ctypes.POINTER(ctypes.c_double)),
            ctypes.c_int(n),
            ctypes.byref(out),
        )
        if rc != 0:
            raise RuntimeError(f"an_cpp_girsanov_kl_rate failed with code {rc}")
        return float(out.value)
    return _run_wsl_bridge(
        "girsanov_kl_rate",
        {
            "n": n,
            "Sw": Sw.ravel().tolist(),
            "dA": dA.ravel().tolist(),
            "Sx": Sx.ravel().tolist(),
        },
        path,
    )
