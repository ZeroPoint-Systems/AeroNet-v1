"""
Genuine Stochastic Trajectory Identification Experiments (Corrects DEF-01).
Simulates continuous-time Euler-Maruyama SDE trajectories:
  dx = (A(theta) x + B0 u) dt + sigma_w dW
and estimates theta using OLS, SVD-Ridge, and RLS from observed state increments.
"""

from datetime import datetime, timezone
import json
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "python"))

from aeronet import (
    integrator_chain,
    ols_fit,
    ridge_fit,
    rls_update,
    place_poles_gain,
    spectral_abscissa,
    minimax_horizon_lower_bound,
)

OUT_DIR = os.path.join(ROOT, "experiments", "identification")
FIG_DIR = os.path.join(ROOT, "figures", "information")
os.makedirs(OUT_DIR, exist_ok=True)
os.makedirs(FIG_DIR, exist_ok=True)


def simulate_and_estimate(r: int, k: int, theta_true: float, T: float,
                          sigma_w: float, dt: float, seed: int) -> dict:
    rng = np.random.default_rng(seed)
    sys_r = integrator_chain(r)
    A0, B0 = sys_r.A, sys_r.B
    A_true = A0.copy()
    A_true[k, r - 1] -= theta_true

    # Baseline stabilising controller at omega_base = 1.5 rad/s
    K_base = place_poles_gain(A0, B0, -1.5 * np.array([1.0, 1.2, 1.4, 1.6][:r]))
    A_cl_b = A_true - B0 @ K_base

    # Sinusoidal reference tuned so x_{r-1} has ~O(1) RMS excitation
    N = int(round(T / dt))
    x = np.zeros(r)
    X_reg = np.zeros((N, 1))
    Y_obs = np.zeros(N)
    w_rls = 0.0
    P_rls = np.array([[100.0]])

    for step in range(N):
        t = step * dt
        u_ref = float(K_base[0, 0]) * (1.2 * np.sin(1.8 * t) + 0.8 * np.cos(2.7 * t))
        noise = rng.normal(0.0, sigma_w * np.sqrt(dt), size=r)
        dx = (A_cl_b @ x + B0[:, 0] * u_ref) * dt + noise
        # Observed increment in row k: (dx_k / dt) - x_{k+1} = -theta * x_{r-1} + noise_k / dt
        y_k = (dx[k] / dt) - x[k + 1]
        X_reg[step, 0] = -x[r - 1]
        Y_obs[step] = y_k
        w_arr, P_rls = rls_update(np.array([w_rls]), P_rls, np.array([-x[r - 1]]), y_k)
        w_rls = float(w_arr[0])
        x = x + dx

    theta_ols = float(ols_fit(X_reg, Y_obs)[0])
    theta_ridge = float(ridge_fit(X_reg, Y_obs, lam=1.0)[0])
    v_r1_sq = float(np.mean(X_reg[:, 0] ** 2))
    return {
        "theta_ols": theta_ols,
        "theta_ridge": theta_ridge,
        "theta_rls": w_rls,
        "v_r1_sq": v_r1_sq,
        "A_true": A_true,
    }


def run_identification_campaign() -> dict:
    r = 4
    dt = 0.01
    sigma_w = 0.05
    theta_true = 0.05
    wcs = [2.0, 4.0, 6.0, 8.0]
    T_grid = [2.0, 5.0, 12.0, 30.0, 80.0, 200.0]
    n_seeds = 25

    sys_r = integrator_chain(r)
    A0, B0 = sys_r.A, sys_r.B

    summary = {"r": r, "sigma_w": sigma_w, "dt": dt, "n_seeds": n_seeds, "cases": {}}
    for k in [0, 1]:
        case_data = {"wcs": wcs, "T_grid": T_grid, "empirical_T_min_ols": [], "lower_bound_T": [], "details": {}}
        for wc in wcs:
            poles_nom = -wc * np.array([1.5, 2.0, 2.5, 3.0])
            fail_rates_ols = []
            rmse_ols = []
            rmse_ridge = []
            rmse_rls = []
            v_r1_list = []

            for T_val in T_grid:
                fails = 0
                errs_o, errs_rg, errs_rl = [], [], []
                for s in range(n_seeds):
                    est = simulate_and_estimate(r, k, theta_true, T_val, sigma_w, dt, seed=1000 * k + 100 * int(wc) + s)
                    v_r1_list.append(est["v_r1_sq"])
                    errs_o.append(est["theta_ols"] - theta_true)
                    errs_rg.append(est["theta_ridge"] - theta_true)
                    errs_rl.append(est["theta_rls"] - theta_true)

                    A_hat = A0.copy()
                    A_hat[k, r - 1] -= est["theta_ols"]
                    K_hat = place_poles_gain(A_hat, B0, poles_nom)
                    absc = spectral_abscissa(est["A_true"] - B0 @ K_hat)
                    if absc > -wc:
                        fails += 1

                fail_rates_ols.append(fails / n_seeds)
                rmse_ols.append(float(np.sqrt(np.mean(np.array(errs_o) ** 2))))
                rmse_ridge.append(float(np.sqrt(np.mean(np.array(errs_rg) ** 2))))
                rmse_rls.append(float(np.sqrt(np.mean(np.array(errs_rl) ** 2))))

            # Smallest T in T_grid where failure rate <= 0.08
            T_star = T_grid[-1]
            for T_val, fr in zip(T_grid, fail_rates_ols):
                if fr <= 0.08:
                    T_star = T_val
                    break
            v_r1_eff = float(np.sqrt(np.mean(v_r1_list)))
            lb = minimax_horizon_lower_bound(r, k, wc, sigma_w, v_r1_eff, 0.05)

            case_data["empirical_T_min_ols"].append(T_star)
            case_data["lower_bound_T"].append(lb)
            case_data["details"][str(wc)] = {
                "fail_rates_ols": fail_rates_ols,
                "rmse_ols": rmse_ols,
                "rmse_ridge": rmse_ridge,
                "rmse_rls": rmse_rls,
                "v_r1_rms": v_r1_eff,
            }
            print(f"Real SDE ID (r=4, k={k}, wc={wc:4.1f}): fail_rates={fail_rates_ols} | T_min_ols={T_star} | LB={lb:.3f}")
        summary["cases"][f"k={k}"] = case_data

    out_path = os.path.join(OUT_DIR, "real_identification_results.json")
    with open(out_path, "w") as f:
        json.dump(summary, f, indent=2)

    # Generate Figure: Real SDE Identification RMSE & Empirical T_min vs Lower Bound
    plt.rcParams.update({"font.size": 10, "figure.dpi": 160})
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2))
    d0 = summary["cases"]["k=0"]["details"]["8.0"]
    ax1.loglog(T_grid, d0["rmse_ols"], "-o", label="OLS (trajectory)")
    ax1.loglog(T_grid, d0["rmse_ridge"], "--s", label="SVD-Ridge (lam=1)")
    ax1.loglog(T_grid, d0["rmse_rls"], ":^", label="RLS (online)")
    ax1.set_xlabel("Observation duration $T$ (s)")
    ax1.set_ylabel(r"Parameter estimation RMSE $|\hat{\theta} - \theta|$")
    ax1.set_title("A. Real SDE Trajectory Identification ($r=4, k=0$)")
    ax1.grid(True, which="both", alpha=0.3)
    ax1.legend()

    ax2.loglog(wcs, summary["cases"]["k=0"]["empirical_T_min_ols"], "-o", color="#d62728", label="Empirical OLS $T_{\\min}$ ($k=0$)")
    ax2.loglog(wcs, summary["cases"]["k=1"]["empirical_T_min_ols"], "-s", color="#2ca02c", label="Empirical OLS $T_{\\min}$ ($k=1$)")
    ax2.loglog(wcs, summary["cases"]["k=0"]["lower_bound_T"], "--o", color="#d62728", alpha=0.5, label="Minimax LB ($k=0$)")
    ax2.loglog(wcs, summary["cases"]["k=1"]["lower_bound_T"], "--s", color="#2ca02c", alpha=0.5, label="Minimax LB ($k=1$)")
    ax2.set_xlabel(r"Target bandwidth $\omega_c$ (rad/s)")
    ax2.set_ylabel("Required horizon $T$ (s)")
    ax2.set_title("B. Empirical Sample Complexity vs. Minimax Lower Bound")
    ax2.grid(True, which="both", alpha=0.3)
    ax2.legend(fontsize=8)
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig_real_sde_identification.png"))
    plt.savefig(os.path.join(FIG_DIR, "fig_real_sde_identification.pdf"))
    plt.savefig(os.path.join(FIG_DIR, "fig_real_sde_identification.svg"))
    plt.close()
    return summary


if __name__ == "__main__":
    run_identification_campaign()
