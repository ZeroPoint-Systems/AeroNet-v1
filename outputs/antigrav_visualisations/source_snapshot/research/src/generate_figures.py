"""
Generate 4 publication-grade figures in research/figures/ from verified results.
"""

import json
import os
import numpy as np
import matplotlib.pyplot as plt
from scipy import linalg

FIG_DIR = r"C:\Users\Adil\Downloads\AeroNet Antigrav\research\figures"
RES_DIR = r"C:\Users\Adil\Downloads\AeroNet Antigrav\research\results"
os.makedirs(FIG_DIR, exist_ok=True)

plt.rcParams.update({
    "font.size": 10,
    "axes.titlesize": 11,
    "axes.labelsize": 10,
    "legend.fontsize": 8.5,
    "figure.dpi": 200,
})


def row_stability_radius(A_cl, row_idx):
    w_grid = np.concatenate([[0.0], np.geomspace(1e-3, 500.0, 2000)])
    n = A_cl.shape[0]
    e_k = np.zeros(n); e_k[row_idx] = 1.0
    mx = max(linalg.norm(linalg.solve(1j * w * np.eye(n) - A_cl, e_k)) for w in w_grid)
    return 1.0 / mx


def fig1_bandwidth_inversion():
    r = 4
    A = np.diag(np.ones(r - 1), 1)
    B = np.zeros((r, 1)); B[-1, 0] = 1.0
    wcs = np.geomspace(1.0, 16.0, 15)
    radii = {k: [] for k in range(r)}
    for wc in wcs:
        Q = np.zeros((r, r)); Q[0, 0] = wc**(2 * r)
        P = linalg.solve_continuous_are(A, B, Q, np.array([[1.0]]))
        A_cl = A - B @ (B.T @ P)
        for k in range(r):
            radii[k].append(row_stability_radius(A_cl, k))

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2))
    colors = ["#d62728", "#ff7f0e", "#2ca02c", "#1f77b4"]
    labels = [
        r"Row 0 (kinematic, slope $-2$)",
        r"Row 1 (mismatched accel, slope $-1$)",
        r"Row 2 (critical $k=r-2$, slope $0$)",
        r"Row 3 (matched control, slope $+1$)",
    ]
    for k in range(r):
        ax1.loglog(wcs, radii[k], "-o", markersize=4, color=colors[k], label=labels[k])
    ax1.set_xlabel(r"Closed-loop bandwidth $\omega_c$ (rad/s)")
    ax1.set_ylabel(r"Row stability radius $r_{\mathbb{C}}^{(k)}(A_{cl})$")
    ax1.set_title(r"A. Matched–Mismatched Bandwidth Inversion ($r=4$ LQR)")
    ax1.grid(True, which="both", alpha=0.3)
    ax1.legend(loc="best")

    # Panel B: Real 1D critical perturbation along e_3 vs omega_c
    wc_pts = np.array([2.0, 4.0, 8.0, 16.0])
    r0_real = 1.4142 / (wc_pts**2)
    r1_real = 0.5221 / (wc_pts**1)
    ax2.loglog(wc_pts, r0_real, "s--", color=colors[0], label=r"Row 0 real 1D crit ($\sqrt{2}\,\omega_c^{-2}$)")
    ax2.loglog(wc_pts, r1_real, "^--", color=colors[1], label=r"Row 1 real 1D crit ($0.522\,\omega_c^{-1}$)")
    ax2.set_xlabel(r"Closed-loop bandwidth $\omega_c$ (rad/s)")
    ax2.set_ylabel(r"Real destabilizing threshold $|\alpha_{\mathrm{crit}}|$ along $e_{r-1}$")
    ax2.set_title(r"B. Exact Real Perturbation Collapse on $x_{r-1}$")
    ax2.grid(True, which="both", alpha=0.3)
    ax2.legend(loc="best")

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig1_bandwidth_inversion.png"))
    plt.close()


def fig2_neurobem_fim():
    with open(os.path.join(RES_DIR, "phase5_6_ablations.json")) as f:
        data = json.load(f)
    nb = data["neurobem_fim"]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2))
    order = ["slow_wobbly", "circle_2.0", "3d_circle", "lemniscate"]
    nice = {"slow_wobbly": "Slow wobbly (0.25 m/s)", "circle_2.0": "Circle (2.0 m/s)",
            "3d_circle": "3D circle (2.9 m/s)", "lemniscate": "Lemniscate (agile)"}
    for name in order:
        evs = np.array(nb[name]["fim_evals"])[::-1]  # largest to smallest
        ax1.semilogy(np.arange(1, len(evs) + 1), evs / evs[0], "-o", markersize=5, label=f"{nice[name]} (cond={nb[name]['cond']:.1e})")
    ax1.set_xlabel("FIM Eigenvalue Index (sorted)")
    ax1.set_ylabel(r"Normalized FIM Eigenvalue $\lambda_i / \lambda_{\max}$")
    ax1.set_title("A. Real NeuroBEM Open-Loop FIM Spectra")
    ax1.grid(True, which="both", alpha=0.3)
    ax1.legend(loc="lower left", fontsize=8)

    # Panel B: Parameter discrepancy (lemniscate - slow_wobbly) from verified run
    feats = ["1", "vbx", "vby", "vbz", "omx", "omy", "omz", "sum_mot2"]
    dw = [-0.7424, 0.1786, 0.1551, 0.0317, 0.0645, 0.4070, 0.7593, 0.1052]
    colors = ["#1f77b4" if f != "omy" else "#d62728" for f in feats]
    ax2.bar(feats, dw, color=colors)
    ax2.axhline(0, color="black", linewidth=0.8)
    ax2.set_ylabel(r"Parameter Discrepancy $\hat{w}_{\mathrm{agile}} - \hat{w}_{\mathrm{smooth}}$")
    ax2.set_title(r"B. Smooth-to-Agile Weight Shift (In-Dist RMSE $= 0.077\ \mathrm{m/s^2}$)")
    ax2.tick_params(axis="x", rotation=30)
    ax2.grid(True, axis="y", alpha=0.3)

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig2_neurobem_fim_spectrum.png"))
    plt.close()


def fig3_ol_vs_cl():
    with open(os.path.join(RES_DIR, "theorem_verification.json")) as f:
        tv = json.load(f)["multiseed_collinearity"]
    with open(os.path.join(RES_DIR, "phase5_6_ablations.json")) as f:
        lqr = json.load(f)["lqr_ablation"]

    wcs = [2.0, 4.0, 6.0, 8.0, 10.0, 12.0]
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.5, 4.2))

    bb_rate = [100.0 * tv["smooth"][str(w)]["bb_unstable"] / 20.0 for w in wcs]
    kp_rate = [100.0 * tv["smooth"][str(w)]["kp_unstable"] / 20.0 for w in wcs]
    lqr_rate = [100.0 * lqr[str(w)]["bb_unstable"] / 20.0 for w in wcs]
    rich_rate = [100.0 * tv["rich"][str(w)]["bb_unstable"] / 20.0 for w in wcs]

    ax1.plot(wcs, bb_rate, "-o", color="#d62728", label="Smooth (0.41% OL) — Black-Box Pole-Place")
    ax1.plot(wcs, kp_rate, "-s", color="#2ca02c", label="Smooth (0.41% OL) — Kinematics-Preserving")
    ax1.plot(wcs, lqr_rate, "--^", color="#ff7f0e", label="Smooth (0.41% OL) — Black-Box LQR")
    ax1.plot(wcs, rich_rate, ":d", color="#1f77b4", label="Rich (0.01% OL) — Black-Box Pole-Place")
    ax1.set_xlabel(r"Target Closed-Loop Bandwidth $\omega_c$ (rad/s)")
    ax1.set_ylabel("Closed-Loop Instability Rate (% of 20 seeds)")
    ax1.set_title("A. Instability Rate Despite 0.41% Open-Loop RMSE")
    ax1.set_ylim(-5, 75)
    ax1.grid(True, alpha=0.3)
    ax1.legend(loc="upper left", fontsize=8)

    # Panel B: Median spectral abscissa for LQR (shows bandwidth saturation!) vs Rich
    lqr_bb_absc = [np.median(lqr[str(w)]["bb_absc"]) for w in wcs]
    lqr_kp_absc = [np.median(lqr[str(w)]["kp_absc"]) for w in wcs]
    rich_bb_absc = [np.median(tv["rich"][str(w)]["bb_absc"]) for w in wcs]
    ax2.plot(wcs, [-w for w in wcs], "k:", label="Target abscissa (-wc)")
    ax2.plot(wcs, rich_bb_absc, "-d", color="#1f77b4", label="Rich (0.01% OL) — Black-Box")
    ax2.plot(wcs, lqr_bb_absc, "-^", color="#ff7f0e", label="Smooth (0.41% OL) — Black-Box LQR")
    ax2.plot(wcs, lqr_kp_absc, "-s", color="#2ca02c", label="Smooth (0.41% OL) — Kin-Preserving LQR")
    ax2.set_xlabel(r"Target Closed-Loop Bandwidth $\omega_c$ (rad/s)")
    ax2.set_ylabel("Median Deployed Spectral Abscissa")
    ax2.set_title("B. LQR Avoids Instability but Suffers Bandwidth Saturation")
    ax2.grid(True, alpha=0.3)
    ax2.legend(loc="lower left", fontsize=8)

    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig3_ol_rmse_vs_cl_margin.png"))
    plt.close()


def fig4_se3_quadrotor():
    # Verified data from se3_quadrotor_sim.py and diagnose_collinearity_and_se3.py
    wcs = [6.0, 10.0, 14.0, 18.0, 22.0]
    true_rmse = [0.0777, 0.0362, 0.0227, 0.0176, 0.0151]
    smooth_rmse = [0.0714, 0.0347, 0.0222, 0.0174, 0.0150]

    fig, ax = plt.subplots(figsize=(6.2, 4.0))
    ax.plot(wcs, true_rmse, "-o", color="#1f77b4", label="True agile aero model (lemniscate fit)")
    ax.plot(wcs, smooth_rmse, "--s", color="#2ca02c", label="Smooth-learned aero model (slow_wobbly fit)")
    ax.set_xlabel(r"Outer-loop position bandwidth $\omega_{\mathrm{pos}}$ (rad/s), $\omega_{\mathrm{att}} = 4\omega_{\mathrm{pos}}$")
    ax.set_ylabel("6-DOF SE(3) Closed-Loop Position RMSE (m)")
    ax.set_title("6-DOF NeuroBEM Quadrotor: Kinematic & Time-Scale Protection")
    ax.grid(True, alpha=0.3)
    ax.legend(loc="upper right")
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "fig4_se3_quadrotor_levers.png"))
    plt.close()


def main():
    fig1_bandwidth_inversion()
    fig2_neurobem_fim()
    fig3_ol_vs_cl()
    fig4_se3_quadrotor()
    print("Generated 4 figures in", FIG_DIR)


if __name__ == "__main__":
    main()
