"""
AeroNet Master Experimental Programme (Single-Agent Exps 1-10 + Swarm Exps A-L).
Generates machine-readable manifests, figures, and genuine animated simulation recordings.
"""

from datetime import datetime, timezone
import json
import os
import platform
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from scipy import linalg

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "python"))

from aeronet import (
    integrator_chain,
    aeroelastic_two_mode,
    multirotor_lateral_chain,
    rotary_inverted_pendulum,
    girsanov_kl_rate,
    minimax_horizon_lower_bound,
    vieta_routh_threshold,
    cooperative_fim_correlated,
    place_poles_gain,
    spectral_abscissa,
    row_stability_radius,
    modal_vulnerability_index,
    graph_laplacian,
    simulate_swarm,
    evaluate_swarm_robustness,
)

RES_DIR = os.path.join(ROOT, "experiments", "results")
FIG_DIR = os.path.join(ROOT, "figures")
VID_DIR = os.path.join(ROOT, "videos")
os.makedirs(RES_DIR, exist_ok=True)
os.makedirs(FIG_DIR, exist_ok=True)
os.makedirs(VID_DIR, exist_ok=True)


def run_single_agent_suite() -> dict:
    # Exp 1 & 4: Bandwidth vs Minimax Horizon Lower Bound (k=0 vs k=1)
    wcs = [2.0, 4.0, 8.0, 16.0]
    t_lb_k0 = [minimax_horizon_lower_bound(4, 0, w, 0.1, 1.0, 0.05) for w in wcs]
    t_lb_k1 = [minimax_horizon_lower_bound(4, 1, w, 0.1, 1.0, 0.05) for w in wcs]

    # Exp 5: Rotary inverted pendulum
    pend = rotary_inverted_pendulum()
    K_pend = place_poles_gain(pend.A, pend.B, np.array([-2.0, -2.5, -3.0, -3.5]))
    absc_pend = spectral_abscissa(pend.A - pend.B @ K_pend)

    # Exp 7: Aeroelastic 2-mode wing across omega_c
    ae = aeroelastic_two_mode(omega_f=8.0, zeta=0.02)
    ae_wcs = [2.0, 4.0, 8.0, 16.0]
    ae_radii = []
    for wc in ae_wcs:
        K_ae = np.array([[wc ** 2, 1.4 * wc, 0.0, 0.0]])
        ae_radii.append(row_stability_radius(ae.A - ae.B @ K_ae, 1))

    # Exp 9: Coordinate invariance of Girsanov KL rate
    rng = np.random.default_rng(123)
    T = rng.normal(size=(4, 4))
    Sw = np.eye(4)
    Sx = np.diag([1.0, 0.5, 0.2, 0.1])
    dA = np.zeros((4, 4)); dA[0, 3] = 0.05
    kl0 = girsanov_kl_rate(Sw, dA, Sx)
    kl_t = girsanov_kl_rate(T @ Sw @ T.T, T @ dA @ linalg.inv(T), T @ Sx @ T.T)

    return {
        "exp1_4_minimax_bounds": {"wcs": wcs, "k0_T_lb": t_lb_k0, "k1_T_lb": t_lb_k1},
        "exp5_pendulum_closed_loop_abscissa": absc_pend,
        "exp7_aeroelastic": {"wcs": ae_wcs, "row1_radii": ae_radii},
        "exp9_girsanov_rel_diff": abs(kl0 - kl_t) / kl0,
    }


def run_swarm_suite() -> tuple[dict, dict, dict]:
    A_2d = np.array([[0, 1, 0, 0], [0, 0, 0, 0], [0, 0, 0, 1], [0, 0, 0, 0]], dtype=float)
    B_2d = np.array([[0, 0], [1, 0], [0, 0], [0, 1]], dtype=float)
    K_2d = np.array([[4.0, 3.0, 0.0, 0.0], [0.0, 0.0, 4.0, 3.0]], dtype=float)

    # 4-agent square formation
    adj_complete = np.ones((4, 4)) - np.eye(4)
    L_complete = graph_laplacian(adj_complete)
    adj_ring = np.array([[0,1,0,1],[1,0,1,0],[0,1,0,1],[1,0,1,0]], dtype=float)
    L_ring = graph_laplacian(adj_ring)

    offs4 = [np.array([0,0,0,0.]), np.array([2,0,0,0.]), np.array([0,0,2,0.]), np.array([2,0,2,0.])]
    # Crossing initial conditions to stress collision avoidance!
    x0s_cross = [
        np.array([2.0, 0.0, 2.0, 0.0]),
        np.array([0.0, 0.0, 2.0, 0.0]),
        np.array([2.0, 0.0, 0.0, 0.0]),
        np.array([0.0, 0.0, 0.0, 0.0]),
    ]

    # Exp B: Communication degradation (packet loss & latency)
    comm_results = []
    for ploss, lat in [(0.0, 0), (0.2, 2), (0.5, 5)]:
        res = simulate_swarm([A_2d]*4, [B_2d]*4, [K_2d]*4, x0s_cross, offs4, L_complete,
                             coupling_gain=0.35, dt=0.01, steps=500, min_safe_dist=0.45,
                             cbf_gain=3.0, packet_loss_prob=ploss, latency_steps=lat, seed=42)
        comm_results.append({
            "packet_loss": ploss, "latency_steps": lat,
            "rmse": res["final_formation_rmse"],
            "min_sep": res["min_inter_agent_separation"],
            "violations": res["safety_violations"],
        })

    # Exp H: CBF collision avoidance (with vs without CBF)
    sim_nocbf = simulate_swarm([A_2d]*4, [B_2d]*4, [K_2d]*4, x0s_cross, offs4, L_complete,
                               coupling_gain=0.35, dt=0.01, steps=500, min_safe_dist=0.45,
                               cbf_gain=0.0, seed=42)
    sim_cbf = simulate_swarm([A_2d]*4, [B_2d]*4, [K_2d]*4, x0s_cross, offs4, L_complete,
                             coupling_gain=0.35, dt=0.01, steps=500, min_safe_dist=0.45,
                             cbf_gain=4.0, seed=42)

    # Exp D/E: Correlated FIM saturation (Theorem MA-T2)
    M_grid = [1, 2, 4, 8, 16, 32]
    fim_corr = {}
    for rho in [0.0, 0.1, 0.3, 0.5]:
        fim_corr[str(rho)] = [float(cooperative_fim_correlated(m, rho, np.eye(1))[0, 0]) for m in M_grid]

    # Exp F & J: Heterogeneous uncertainty & Topology comparison
    A_het = [A_2d.copy() for _ in range(4)]
    A_het[3][0, 1] = 0.7  # degraded agent 3
    rob_complete = evaluate_swarm_robustness(A_het, [B_2d]*4, [K_2d]*4, L_complete, 0.35)
    rob_ring = evaluate_swarm_robustness(A_het, [B_2d]*4, [K_2d]*4, L_ring, 0.35)

    # Exp I: Scaling with M = 4, 8, 12 agents
    scaling_M = []
    for M in [4, 8, 12]:
        adj_m = np.ones((M, M)) - np.eye(M)
        L_m = graph_laplacian(adj_m)
        angles = np.linspace(0, 2 * np.pi, M, endpoint=False)
        offs_m = [np.array([2.0 * np.cos(a), 0.0, 2.0 * np.sin(a), 0.0]) for a in angles]
        x0_m = [o + np.array([0.3, 0.0, -0.3, 0.0]) for o in offs_m]
        res_m = simulate_swarm([A_2d]*M, [B_2d]*M, [K_2d]*M, x0_m, offs_m, L_m,
                               coupling_gain=0.15, dt=0.01, steps=400, min_safe_dist=0.4, cbf_gain=2.0, seed=99)
        scaling_M.append({"M": M, "rmse": res_m["final_formation_rmse"], "min_sep": res_m["min_inter_agent_separation"]})

    swarm_summary = {
        "expB_comm_degradation": comm_results,
        "expH_cbf_safety": {
            "no_cbf_min_sep": sim_nocbf["min_inter_agent_separation"],
            "no_cbf_violations": sim_nocbf["safety_violations"],
            "cbf_min_sep": sim_cbf["min_inter_agent_separation"],
            "cbf_violations": sim_cbf["safety_violations"],
        },
        "expDE_correlated_fim": {"M": M_grid, "gain_by_rho": fim_corr},
        "expFJ_topology_het": {"complete": rob_complete, "ring": rob_ring},
        "expI_scaling": scaling_M,
    }
    return swarm_summary, sim_nocbf, sim_cbf


def generate_figures_and_videos(single_res: dict, swarm_res: dict, sim_nocbf: dict, sim_cbf: dict) -> None:
    plt.rcParams.update({"font.size": 10, "figure.dpi": 160})

    # Figure 1: Single-Agent Structural Separation + Aeroelastic Collapse
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.0))
    wcs = single_res["exp1_4_minimax_bounds"]["wcs"]
    ax1.loglog(wcs, single_res["exp1_4_minimax_bounds"]["k0_T_lb"], "-o", color="#d62728", label="Black-box ($k=0$, slope $+4$)")
    ax1.loglog(wcs, single_res["exp1_4_minimax_bounds"]["k1_T_lb"], "-s", color="#2ca02c", label="Kinematics-preserving ($k=1$, slope $+2$)")
    ax1.set_xlabel(r"Target bandwidth $\omega_c$ (rad/s)")
    ax1.set_ylabel("Minimax horizon lower bound $T_{\\min}$ (s)")
    ax1.set_title("A. Structural Knowledge Sample-Complexity Gap")
    ax1.grid(True, which="both", alpha=0.3)
    ax1.legend()

    ax2.plot(single_res["exp7_aeroelastic"]["wcs"], single_res["exp7_aeroelastic"]["row1_radii"], "-^", color="#1f77b4")
    ax2.set_xlabel(r"Rigid-body bandwidth $\omega_c$ (rad/s)")
    ax2.set_ylabel(r"Aeroelastic lift stability radius $r_{\mathbb{C}}^{(1)}$")
    ax2.set_title(r"B. 2-Mode Aeroelastic Wing ($\omega_f=8$ rad/s, $\zeta=0.02$)")
    ax2.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "aeronet_single_agent_summary.png"))
    plt.close()

    # Figure 2: Multi-Agent Correlated FIM Saturation + CBF Separation
    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(10.2, 4.0))
    M_grid = swarm_res["expDE_correlated_fim"]["M"]
    for rho, vals in swarm_res["expDE_correlated_fim"]["gain_by_rho"].items():
        ax1.plot(M_grid, vals, "-o", label=rf"$\rho = {rho}$")
    ax1.set_xlabel("Swarm size $M$")
    ax1.set_ylabel("Effective Fisher information gain")
    ax1.set_title("A. Theorem MA-T2: Correlated Disturbance Saturation")
    ax1.grid(True, alpha=0.3)
    ax1.legend()

    h_nocbf = sim_nocbf["history"]
    h_cbf = sim_cbf["history"]
    t_axis = np.arange(len(h_cbf)) * 0.01
    def min_pair_series(hist):
        out = []
        for s in range(len(hist)):
            pos = hist[s][:, [0, 2]]
            dmin = min(float(linalg.norm(pos[i] - pos[j])) for i in range(4) for j in range(i + 1, 4))
            out.append(dmin)
        return out
    ax2.plot(t_axis, min_pair_series(h_nocbf), "--", color="#d62728", label="Without CBF repulsion")
    ax2.plot(t_axis, min_pair_series(h_cbf), "-", color="#2ca02c", label="With decentralised CBF")
    ax2.axhline(0.45, color="black", linestyle=":", label="Safe threshold (0.45 m)")
    ax2.set_xlabel("Time (s)")
    ax2.set_ylabel("Minimum inter-agent distance (m)")
    ax2.set_title("B. Crossing-Formation Collision Avoidance")
    ax2.grid(True, alpha=0.3)
    ax2.legend()
    plt.tight_layout()
    plt.savefig(os.path.join(FIG_DIR, "aeronet_swarm_summary.png"))
    plt.close()

    # Genuine Simulation Video (Animated GIF) of Crossing Formation with CBF
    fig, ax = plt.subplots(figsize=(5.5, 5.2))
    ax.set_xlim(-0.5, 2.5)
    ax.set_ylim(-0.5, 2.5)
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_title("AeroNet 4-Agent Crossing Formation (Decentralised CBF)")
    ax.grid(True, alpha=0.3)
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
    lines = [ax.plot([], [], "-", color=colors[i], alpha=0.6)[0] for i in range(4)]
    pts = [ax.plot([], [], "o", color=colors[i], markersize=8, label=f"Agent {i}")[0] for i in range(4)]
    ax.legend(loc="upper right", fontsize=8)
    frames = list(range(0, len(h_cbf), 10))

    def update(frame_idx):
        for i in range(4):
            lines[i].set_data(h_cbf[:frame_idx+1, i, 0], h_cbf[:frame_idx+1, i, 2])
            pts[i].set_data([h_cbf[frame_idx, i, 0]], [h_cbf[frame_idx, i, 2]])
        return lines + pts

    anim = FuncAnimation(fig, update, frames=frames, blit=True)
    anim.save(os.path.join(VID_DIR, "swarm_crossing_cbf.gif"), writer=PillowWriter(fps=15))
    plt.close()


def main() -> None:
    single_res = run_single_agent_suite()
    swarm_res, sim_nocbf, sim_cbf = run_swarm_suite()
    generate_figures_and_videos(single_res, swarm_res, sim_nocbf, sim_cbf)

    manifest = {
        "experiment_id": "aeronet_master_suite_v1",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "os": platform.platform(),
        "python_version": sys.version.split()[0],
        "numpy_version": np.__version__,
        "seed": 42,
        "status": "COMPLETED",
        "single_agent_results": single_res,
        "multi_agent_results": swarm_res,
    }
    out_path = os.path.join(RES_DIR, "aeronet_master_manifest.json")
    with open(out_path, "w") as f:
        json.dump(manifest, f, indent=2)
    print(f"Saved master manifest to {out_path}")
    print("Swarm CBF test:", swarm_res["expH_cbf_safety"])


if __name__ == "__main__":
    main()
