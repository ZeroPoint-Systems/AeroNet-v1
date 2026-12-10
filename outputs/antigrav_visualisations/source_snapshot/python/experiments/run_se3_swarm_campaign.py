"""
6-DoF SE(3) Multi-Agent Quadrotor Swarm Campaign (Corrects DEF-11).
Simulates 4 heterogeneous 6-DoF quadrotors with gravity, inertia, motor lag,
aerodynamic drag, wind gusts, packet loss, communication delay, and 3D pairwise CBF.
"""

from datetime import datetime, timezone
import json
import os
import sys
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.animation import FuncAnimation, PillowWriter
from scipy import linalg

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "python"))

from aeronet.multirotor_se3 import MultirotorParams, step_se3_multirotor, se3_geometric_control
from aeronet.safety import analytical_cbf_filter

RES_DIR = os.path.join(ROOT, "experiments", "results")
FIG_DIR = os.path.join(ROOT, "figures", "aerospace")
VID_DIR = os.path.join(ROOT, "videos")
os.makedirs(RES_DIR, exist_ok=True)
os.makedirs(FIG_DIR, exist_ok=True)
os.makedirs(VID_DIR, exist_ok=True)


def run_se3_swarm(T: float = 6.0, dt: float = 0.004, packet_loss: float = 0.15,
                  delay_steps: int = 3, seed: int = 42) -> dict:
    rng = np.random.default_rng(seed)
    M = 4
    params_list = [
        MultirotorParams(mass=0.772 * (1.0 + 0.05 * (i - 1.5)), drag_lin=0.08 + 0.02 * i)
        for i in range(M)
    ]
    # Formation offsets in 3D (square at z=1.5m -> helical ascent)
    offsets = np.array([
        [-1.0, -1.0, 0.0],
        [ 1.0, -1.0, 0.0],
        [ 1.0,  1.0, 0.0],
        [-1.0,  1.0, 0.0],
    ])
    # Initial positions swapped diagonally so agents must cross safely
    p0s = np.array([
        [ 1.5,  1.5, 1.0],
        [-1.5,  1.5, 1.0],
        [-1.5, -1.5, 1.0],
        [ 1.5, -1.5, 1.0],
    ])
    states = [
        {"p": p0s[i].copy(), "v": np.zeros(3), "R": np.eye(3), "om": np.zeros(3),
         "f_act": params_list[i].mass * params_list[i].g}
        for i in range(M)
    ]

    steps = int(round(T / dt))
    p_hist = np.zeros((steps, M, 3))
    f_hist = np.zeros((steps, M))
    err_hist = np.zeros((steps, M))
    min_sep_series = np.zeros(steps)
    r_safe = 0.55

    for step in range(steps):
        t = step * dt
        # Reference leader trajectory: gentle helical ascent
        p_lead = np.array([0.8 * np.sin(0.6 * t), 0.8 * (1.0 - np.cos(0.6 * t)), 1.0 + 0.25 * t])
        v_lead = np.array([0.48 * np.cos(0.6 * t), 0.48 * np.sin(0.6 * t), 0.25])
        a_lead = np.array([-0.288 * np.sin(0.6 * t), 0.288 * np.cos(0.6 * t), 0.0])

        for i in range(M):
            p_hist[step, i] = states[i]["p"]
            f_hist[step, i] = states[i]["f_act"]
            err_hist[step, i] = float(linalg.norm(states[i]["p"] - (p_lead + offsets[i])))

        dmin = min(float(linalg.norm(states[i]["p"] - states[j]["p"])) for i in range(M) for j in range(i + 1, M))
        min_sep_series[step] = dmin

        # Delayed/lossy consensus + 3D pairwise CBF on desired acceleration
        src_step = max(0, step - delay_steps)
        p_meas = p_hist[src_step] + rng.normal(0.0, 0.003, size=(M, 3))

        for i in range(M):
            p_d = p_lead + offsets[i]
            # Consensus correction from neighbours (subject to packet loss)
            cons = np.zeros(3)
            for j in range(M):
                if i != j and rng.random() >= packet_loss:
                    cons += 0.25 * ((p_meas[j] - offsets[j]) - (states[i]["p"] - offsets[i]))
            # Total nominal acceleration command (feedback + feedforward + consensus)
            wc_p = 2.0
            kx = wc_p ** 2
            kv = 1.6 * wc_p
            a_nom = -kx * (states[i]["p"] - p_d) - kv * (states[i]["v"] - v_lead) + a_lead + cons
            a_safe_tot = a_nom.copy()
            for j in range(M):
                if i == j:
                    continue
                if linalg.norm(states[i]["p"] - states[j]["p"]) < 3.5 * r_safe:
                    a_safe_tot = analytical_cbf_filter(
                        states[i]["p"], states[i]["v"] - states[j]["v"], a_safe_tot,
                        states[j]["p"], r_safe=r_safe * 1.4, alpha1=5.0, alpha2=7.0
                    )
                    diff_xy = states[i]["p"][:2] - states[j]["p"][:2]
                    d_xy = max(float(linalg.norm(diff_xy)), 1e-4)
                    a_safe_tot = a_safe_tot + np.array([-diff_xy[1], diff_xy[0], 0.0]) * (1.8 / d_xy)

            # Pass filtered total acceleration as a_d with p_d=p, v_d=v so geometric loop tracks F_des directly
            f_cmd, tau_cmd = se3_geometric_control(
                states[i], states[i]["p"], states[i]["v"], a_safe_tot, params_list[i], wc_pos=wc_p, alpha_att=6.0
            )
            wind = np.array([0.15 * np.sin(1.2 * t + i), 0.1 * np.cos(0.9 * t), 0.0])
            states[i] = step_se3_multirotor(states[i], f_cmd, tau_cmd, params_list[i], wind, dt)

    min_sep_overall = float(np.min(min_sep_series))
    final_rmse = float(np.sqrt(np.mean(err_hist[-100:] ** 2)))
    print(f"6-DoF SE(3) 4-drone swarm COMPLETE | final_rmse={final_rmse:.4f} m | min_sep={min_sep_overall:.4f} m")

    # Save telemetry JSON (downsampled 10x for compact storage)
    tele = {
        "experiment_id": "se3_multirotor_swarm_4agents",
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "dt": dt, "T": T, "packet_loss": packet_loss, "delay_steps": delay_steps, "seed": seed,
        "final_rmse_m": final_rmse,
        "min_inter_agent_sep_m": min_sep_overall,
        "r_safe_m": r_safe,
        "t_sample": [round(float(k * dt), 4) for k in range(0, steps, 10)],
        "p_sample": p_hist[::10].tolist(),
        "f_sample": f_hist[::10].tolist(),
        "min_sep_sample": min_sep_series[::10].tolist(),
    }
    with open(os.path.join(RES_DIR, "se3_swarm_telemetry.json"), "w") as f:
        json.dump(tele, f, indent=2)

    # Generate multi-format figure (PNG, PDF, SVG)
    plt.rcParams.update({"font.size": 10, "figure.dpi": 160})
    fig = plt.figure(figsize=(11.0, 4.4))
    ax1 = fig.add_subplot(121, projection="3d")
    colors = ["#1f77b4", "#ff7f0e", "#2ca02c", "#d62728"]
    for i in range(M):
        ax1.plot(p_hist[:, i, 0], p_hist[:, i, 1], p_hist[:, i, 2], color=colors[i], label=f"UAV {i}")
        ax1.scatter(p_hist[-1, i, 0], p_hist[-1, i, 1], p_hist[-1, i, 2], color=colors[i], s=30)
    ax1.set_xlabel("X (m)"); ax1.set_ylabel("Y (m)"); ax1.set_zlabel("Z (m)")
    ax1.set_title("A. 6-DoF SE(3) Crossing & Helical Ascent")
    ax1.legend(fontsize=8)

    ax2 = fig.add_subplot(122)
    t_ax = np.arange(steps) * dt
    ax2.plot(t_ax, min_sep_series, color="#2ca02c", label="Min inter-UAV separation (m)")
    ax2.axhline(r_safe, color="#d62728", linestyle="--", label=f"Safety threshold ({r_safe} m)")
    ax2.set_xlabel("Time (s)"); ax2.set_ylabel("Distance (m)")
    ax2.set_title("B. 6-DoF Separation Under 15% Loss & 12 ms Delay")
    ax2.grid(True, alpha=0.3); ax2.legend()
    plt.tight_layout()
    for ext in ("png", "pdf", "svg"):
        plt.savefig(os.path.join(FIG_DIR, f"fig_se3_swarm_3d.{ext}"))
    plt.close()

    # Genuine animated 3D + separation video (GIF)
    fig = plt.figure(figsize=(10.0, 4.4))
    ax3d = fig.add_subplot(121, projection="3d")
    ax3d.set_xlim(-1.6, 2.2); ax3d.set_ylim(-1.6, 2.4); ax3d.set_zlim(0.8, 2.7)
    ax3d.set_xlabel("X (m)"); ax3d.set_ylabel("Y (m)"); ax3d.set_zlabel("Z (m)")
    ax3d.set_title("6-DoF SE(3) Heterogeneous Swarm (dt=4 ms)")
    lines = [ax3d.plot([], [], [], "-", color=colors[i], alpha=0.7)[0] for i in range(M)]
    pts = [ax3d.plot([], [], [], "o", color=colors[i], markersize=6)[0] for i in range(M)]

    ax_sep = fig.add_subplot(122)
    ax_sep.set_xlim(0, T); ax_sep.set_ylim(0, 3.2)
    ax_sep.axhline(r_safe, color="#d62728", linestyle="--", label="Safe bound")
    sep_line, = ax_sep.plot([], [], color="#2ca02c", label="Min separation")
    ax_sep.set_xlabel("Time (s)"); ax_sep.set_ylabel("Min separation (m)")
    ax_sep.set_title("Live Safety Telemetry"); ax_sep.grid(True, alpha=0.3); ax_sep.legend()

    frames = list(range(0, steps, 25))
    def update(idx):
        for i in range(M):
            lines[i].set_data(p_hist[:idx+1, i, 0], p_hist[:idx+1, i, 1])
            lines[i].set_3d_properties(p_hist[:idx+1, i, 2])
            pts[i].set_data([p_hist[idx, i, 0]], [p_hist[idx, i, 1]])
            pts[i].set_3d_properties([p_hist[idx, i, 2]])
        sep_line.set_data(t_ax[:idx+1], min_sep_series[:idx+1])
        return lines + pts + [sep_line]

    anim = FuncAnimation(fig, update, frames=frames, blit=False)
    anim.save(os.path.join(VID_DIR, "se3_multirotor_swarm.gif"), writer=PillowWriter(fps=15))
    plt.close()
    return tele


if __name__ == "__main__":
    run_se3_swarm()
