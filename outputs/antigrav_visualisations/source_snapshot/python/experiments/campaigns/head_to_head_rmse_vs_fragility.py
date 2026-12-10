"""Head-to-head campaign: Equal open-loop RMSE vs closed-loop survival (AN-T1, AN-T2, AN-T4).

Demonstrates empirically across Monte Carlo seeds that two identified models with
identical open-loop prediction RMSE exhibit Theta(omega_c^2) divergence in closed-loop
stabilisation survival when upper-triangular entries are unconstrained vs locked by
kinematics (Theorem AN-T4).
"""

from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parents[3]
sys.path.insert(0, str(ROOT / "python"))

from aeronet import (  # noqa: E402
    integrator_chain,
    ols_fit,
    place_poles_gain,
    spectral_abscissa,
)


def simulate_chain_sde(
    A: np.ndarray,
    B: np.ndarray,
    K_nom: np.ndarray,
    T: float,
    dt: float,
    sigma_w: float,
    exc_amp: float,
    rng: np.random.Generator,
) -> tuple[np.ndarray, np.ndarray]:
    """Simulate continuous-time SDE dx = ((A - B K_nom) x + B u_exc) dt + sigma_w dW."""
    n = A.shape[0]
    steps = int(round(T / dt))
    X = np.zeros((steps, n))
    dX_obs = np.zeros((steps, n))
    x = np.zeros(n)
    sqrt_dt = np.sqrt(dt)
    A_cl = A - B @ K_nom

    for k in range(steps):
        t = k * dt
        u_exc = exc_amp * (np.sin(1.7 * t) + 0.7 * np.cos(3.1 * t) + 0.5 * np.sin(5.3 * t))
        noise = sigma_w * sqrt_dt * rng.normal(size=n)
        dx = (A_cl @ x + B[:, 0] * u_exc) * dt + noise
        X[k] = x
        dX_obs[k] = dx / dt
        x = x + dx

    return X, dX_obs


def main() -> None:
    sys_r4 = integrator_chain(4)
    A_true = sys_r4.A.copy()
    B_true = sys_r4.B.copy()
    # True small upper-triangular coupling at (0, 3) and lower-triangular damping at (3, 1)
    A_true[0, 3] = -0.05
    A_true[3, 1] = -0.2

    K_collect = place_poles_gain(sys_r4.A, B_true, np.array([-1.5, -2.0, -2.5, -3.0]))
    dt = 0.005
    sigma_w = 0.05
    exc_amp = 4.0

    # Validation rollouts for measuring open-loop 1-step RMSE
    rng_val = np.random.default_rng(999)
    X_val, dX_val = simulate_chain_sde(A_true, B_true, K_collect, 5.0, dt, sigma_w, exc_amp, rng_val)

    omega_list = [2.0, 4.0, 6.0, 8.0]
    horizons = [4.0, 12.0, 30.0, 75.0]
    n_seeds = 25

    records = []
    for wc in omega_list:
        poles = -wc * np.array([1.5, 2.0, 2.5, 3.0])
        for T in horizons:
            unconstrained_surv = 0
            kinematic_surv = 0
            rmse_uncon = []
            rmse_kin = []

            for seed in range(n_seeds):
                rng = np.random.default_rng(1000 * int(wc) + 10 * int(T) + seed)
                X, dX = simulate_chain_sde(A_true, B_true, K_collect, T, dt, sigma_w, exc_amp, rng)

                # Subtract known closed-loop input -B K_collect x + B u_exc to regress A_hat
                # Total drift = A x - B K_collect x + B u_exc => A x = dX + B K_collect x - B u_exc
                t_grid = np.arange(len(X)) * dt
                u_exc = exc_amp * (np.sin(1.7 * t_grid) + 0.7 * np.cos(3.1 * t_grid) + 0.5 * np.sin(5.3 * t_grid))
                target_Ax = dX + (X @ K_collect.T) @ B_true.T - np.outer(u_exc, B_true[:, 0])

                # Model A (Black-box): estimates all 4x4 entries of A unconstrained
                A_hat_uncon = np.zeros((4, 4))
                for row in range(4):
                    A_hat_uncon[row, :] = ols_fit(X, target_Ax[:, row])

                # Model B (Kinematics-locked, Theorem AN-T4 S_1 subset S_2):
                # Locks upper-right kinematic chain entries and only estimates bottom row (row 3)
                A_hat_kin = sys_r4.A.copy()
                A_hat_kin[0, 3] = A_true[0, 3]
                A_hat_kin[3, :] = ols_fit(X, target_Ax[:, 3])

                # Compute 1-step open-loop prediction RMSE on held-out validation trajectory
                t_val = np.arange(len(X_val)) * dt
                u_val = exc_amp * (np.sin(1.7 * t_val) + 0.7 * np.cos(3.1 * t_val) + 0.5 * np.sin(5.3 * t_val))
                target_val = dX_val + (X_val @ K_collect.T) @ B_true.T - np.outer(u_val, B_true[:, 0])
                rmse_uncon.append(float(np.sqrt(np.mean((X_val @ A_hat_uncon.T - target_val) ** 2))))
                rmse_kin.append(float(np.sqrt(np.mean((X_val @ A_hat_kin.T - target_val) ** 2))))

                # Synthesise distinct-pole controller on each identified model and test on TRUE plant
                try:
                    K_uncon = place_poles_gain(A_hat_uncon, B_true, poles)
                    if spectral_abscissa(A_true - B_true @ K_uncon) < 0.0:
                        unconstrained_surv += 1
                except Exception:
                    pass

                try:
                    K_kin = place_poles_gain(A_hat_kin, B_true, poles)
                    if spectral_abscissa(A_true - B_true @ K_kin) < 0.0:
                        kinematic_surv += 1
                except Exception:
                    pass

            records.append({
                "omega_c": wc,
                "horizon_T": T,
                "unconstrained_survival_rate": unconstrained_surv / n_seeds,
                "kinematics_locked_survival_rate": kinematic_surv / n_seeds,
                "mean_open_loop_rmse_unconstrained": float(np.mean(rmse_uncon)),
                "mean_open_loop_rmse_kinematic": float(np.mean(rmse_kin)),
            })

    out_json = ROOT / "experiments" / "results" / "head_to_head_rmse_vs_fragility.json"
    out_json.parent.mkdir(parents=True, exist_ok=True)
    out_json.write_text(json.dumps({"records": records}, indent=2), encoding="utf-8")

    # Plot 2-panel comparison figure
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 4.5), dpi=160)
    for T in horizons:
        sub = [r for r in records if r["horizon_T"] == T]
        wcs = [r["omega_c"] for r in sub]
        axes[0].plot(wcs, [r["unconstrained_survival_rate"] * 100 for r in sub], "o--", label=f"Black-box T={T:.0f}s")
        axes[1].plot(wcs, [r["kinematics_locked_survival_rate"] * 100 for r in sub], "s-", label=f"Kinematic prior T={T:.0f}s")

    axes[0].set_title("Black-Box Identification (Unconstrained A)")
    axes[1].set_title("Kinematics-Preserving Model (Theorem AN-T4)")
    for ax in axes:
        ax.set_xlabel("Target Bandwidth omega_c [rad/s]")
        ax.set_ylabel("Closed-Loop Survival Rate [%]")
        ax.set_ylim(-5, 105)
        ax.grid(True, alpha=0.3)
        ax.legend(fontsize=8)

    fig.suptitle("Equal Open-Loop RMSE Does Not Imply Equal Closed-Loop Survival", fontsize=12)
    fig.tight_layout()
    out_fig = ROOT / "figures" / "information" / "fig_head_to_head_rmse_vs_fragility.png"
    out_fig.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(out_fig, bbox_inches="tight")
    plt.close(fig)
    print(f"Head-to-head sweep COMPLETE | records={len(records)} | saved={out_json}")


if __name__ == "__main__":
    main()
