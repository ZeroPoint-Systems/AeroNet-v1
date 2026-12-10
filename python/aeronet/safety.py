"""Safety research module: relative-degree-2 CBF safety filter with explicit feasibility reporting."""

import numpy as np


def analytical_cbf_filter(
    x_pos: np.ndarray,
    x_vel: np.ndarray,
    u_nom: np.ndarray,
    obs_pos: np.ndarray,
    r_safe: float,
    alpha1: float = 2.0,
    alpha2: float = 3.0,
    u_max: float | None = None,
    return_info: bool = False,
):
    """
    Relative-degree-2 CBF filter for h(p) = ||p - p_obs||^2 - r_safe^2 >= 0.
    Reports feasibility explicitly if gradient vanishes or actuator limit u_max is exceeded.
    """
    diff = x_pos - obs_pos
    h = float(np.dot(diff, diff) - r_safe ** 2)
    h_dot = 2.0 * float(np.dot(diff, x_vel))
    psi = h_dot + alpha1 * h
    rhs = -2.0 * float(np.dot(x_vel, x_vel)) - alpha1 * h_dot - alpha2 * psi
    a = 2.0 * diff
    val = float(np.dot(a, u_nom))
    denom = float(np.dot(a, a))

    feasible = True
    if val >= rhs:
        u_out = u_nom.copy()
    elif denom < 1e-12:
        feasible = False
        u_out = u_nom.copy()
    else:
        u_out = u_nom + ((rhs - val) / denom) * a

    if u_max is not None:
        norm_u = float(np.linalg.norm(u_out))
        if norm_u > u_max:
            u_out = u_out * (u_max / norm_u)
            if float(np.dot(a, u_out)) < rhs - 1e-9:
                feasible = False

    if return_info:
        return u_out, {"feasible": feasible, "h": h, "h_dot": h_dot}
    return u_out
