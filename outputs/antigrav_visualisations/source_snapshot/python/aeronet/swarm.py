"""Multi-agent swarm control, graph topologies, and distributed estimation."""

import numpy as np
from scipy import linalg


def graph_laplacian(adjacency: np.ndarray) -> np.ndarray:
    deg = np.diag(np.sum(adjacency, axis=1))
    return deg - adjacency


def simulate_swarm(
    A_list: list[np.ndarray],
    B_list: list[np.ndarray],
    K_list: list[np.ndarray],
    x0_list: list[np.ndarray],
    offsets: list[np.ndarray],
    L: np.ndarray,
    coupling_gain: float = 0.3,
    dt: float = 0.01,
    steps: int = 600,
    min_safe_dist: float = 0.5,
    cbf_gain: float = 0.0,
    packet_loss_prob: float = 0.0,
    latency_steps: int = 0,
    seed: int = 42,
) -> dict:
    """Simulate M heterogeneous agents over graph Laplacian L with optional packet loss and latency."""
    rng = np.random.default_rng(seed)
    M = len(A_list)
    n = A_list[0].shape[0]
    X = np.array(x0_list, dtype=float)
    off = np.array(offsets, dtype=float)
    history = np.zeros((steps, M, n))
    min_sep = np.inf
    violations = 0
    comm_msgs = 0

    for step in range(steps):
        history[step] = X
        # Pairwise separation on (x, y) = (state[0], state[2]) if n >= 3 else (state[0], 0)
        pos = X[:, [0, 2]] if n >= 3 else np.column_stack([X[:, 0], np.zeros(M)])
        for i in range(M):
            for j in range(i + 1, M):
                d = float(linalg.norm(pos[i] - pos[j]))
                min_sep = min(min_sep, d)
                if d < min_safe_dist:
                    violations += 1

        X_delayed = history[max(0, step - latency_steps)]
        U = []
        for i in range(M):
            u_i = -K_list[i] @ (X[i] - off[i])
            for j in range(M):
                if i != j and L[i, j] < 0.0:
                    if rng.random() < packet_loss_prob:
                        continue
                    comm_msgs += 1
                    w_ij = -L[i, j]
                    u_i = u_i - coupling_gain * w_ij * (K_list[i] @ ((X[i] - off[i]) - (X_delayed[j] - off[j])))
            if cbf_gain > 0.0 and len(u_i) >= 2:
                from .safety import analytical_cbf_filter
                vel_i = np.array([X[i][1], X[i][3]]) if n >= 4 else np.zeros(2)
                for j in range(M):
                    if i == j:
                        continue
                    diff = pos[i] - pos[j]
                    dist = float(linalg.norm(diff))
                    if dist < 2.5 * min_safe_dist:
                        vel_j = np.array([X[j][1], X[j][3]]) if n >= 4 else np.zeros(2)
                        u_safe = analytical_cbf_filter(pos[i], vel_i - vel_j, u_i[:2], pos[j],
                                                       r_safe=min_safe_dist * 1.15, alpha1=cbf_gain, alpha2=cbf_gain * 1.5)
                        # Small tangential symmetry-breaker when nearly collinear.
                        tang = np.array([-diff[1], diff[0]]) / max(dist, 1e-6)
                        u_i[:2] = u_safe + 0.5 * tang
            U.append(u_i)

        for i in range(M):
            Bu = B_list[i] @ U[i]
            k1 = A_list[i] @ X[i] + Bu
            k2 = A_list[i] @ (X[i] + 0.5 * dt * k1) + Bu
            k3 = A_list[i] @ (X[i] + 0.5 * dt * k2) + Bu
            k4 = A_list[i] @ (X[i] + dt * k3) + Bu
            X[i] = X[i] + (dt / 6.0) * (k1 + 2.0 * k2 + 2.0 * k3 + k4)

    rmse = float(np.sqrt(np.mean((X - off) ** 2)))
    return {
        "history": history,
        "final_formation_rmse": rmse,
        "min_inter_agent_separation": float(min_sep),
        "safety_violations": int(violations),
        "comm_messages": int(comm_msgs),
    }


def evaluate_swarm_robustness(A_list: list[np.ndarray], B_list: list[np.ndarray],
                              K_list: list[np.ndarray], L: np.ndarray,
                              coupling_gain: float) -> dict:
    """Evaluate collective spectral abscissa and bottleneck agent stability radius."""
    M = len(A_list)
    n = A_list[0].shape[0]
    A_coll = np.zeros((M * n, M * n))
    for i in range(M):
        A_coll[i*n:(i+1)*n, i*n:(i+1)*n] = A_list[i] - B_list[i] @ K_list[i]
        for j in range(M):
            if L[i, j] != 0.0:
                A_coll[i*n:(i+1)*n, j*n:(j+1)*n] -= coupling_gain * L[i, j] * (B_list[i] @ K_list[i])
    absc = float(np.max(np.real(linalg.eigvals(A_coll))))
    return {"collective_abscissa": absc}
