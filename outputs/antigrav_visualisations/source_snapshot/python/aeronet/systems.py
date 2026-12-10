"""Dynamical systems representations, canonical models, and coordinate transformations."""

from dataclasses import dataclass
import numpy as np
from scipy import linalg


@dataclass
class LinearSystem:
    A: np.ndarray
    B: np.ndarray
    C: np.ndarray | None = None
    D: np.ndarray | None = None

    def __post_init__(self) -> None:
        self.A = np.asarray(self.A, dtype=float)
        self.B = np.asarray(self.B, dtype=float)
        if self.A.ndim != 2 or self.A.shape[0] != self.A.shape[1]:
            raise ValueError("A must be a square 2D matrix.")
        if self.B.ndim != 2 or self.B.shape[0] != self.A.shape[0]:
            raise ValueError("B row count must match A.")
        n = self.A.shape[0]
        if self.C is None:
            self.C = np.eye(n)
        else:
            self.C = np.asarray(self.C, dtype=float)
        if self.D is None:
            self.D = np.zeros((self.C.shape[0], self.B.shape[1]))
        else:
            self.D = np.asarray(self.D, dtype=float)

    @property
    def n_states(self) -> int:
        return self.A.shape[0]

    @property
    def n_inputs(self) -> int:
        return self.B.shape[1]

    def transform(self, T: np.ndarray) -> "LinearSystem":
        """Apply state coordinate transformation z = T x."""
        T_inv = linalg.inv(T)
        return LinearSystem(T @ self.A @ T_inv, T @ self.B, self.C @ T_inv, self.D)


def integrator_chain(r: int) -> LinearSystem:
    if r < 2:
        raise ValueError("Relative degree r must be at least 2.")
    A = np.diag(np.ones(r - 1), 1)
    B = np.zeros((r, 1))
    B[-1, 0] = 1.0
    return LinearSystem(A, B)


def multirotor_lateral_chain(g: float = 9.81) -> LinearSystem:
    """Linearised lateral quadrotor subsystem [x, vx, phi, omega_y]."""
    A = np.array([
        [0.0, 1.0, 0.0, 0.0],
        [0.0, 0.0, -g, 0.0],
        [0.0, 0.0, 0.0, 1.0],
        [0.0, 0.0, 0.0, 0.0],
    ])
    B = np.array([[0.0], [0.0], [0.0], [1.0]])
    return LinearSystem(A, B)


def aeroelastic_two_mode(omega_f: float = 8.0, zeta: float = 0.02,
                         gamma: float = 2.0, beta: float = 0.3) -> LinearSystem:
    """Two-mode aeroelastic wing: rigid plunge [h, h_dot] + bending [q, q_dot]."""
    A = np.array([
        [0.0, 1.0, 0.0, 0.0],
        [0.0, -0.1, gamma, 0.0],
        [0.0, 0.0, 0.0, 1.0],
        [0.0, 0.0, -(omega_f ** 2), -2.0 * zeta * omega_f],
    ])
    B = np.array([[0.0], [1.0], [0.0], [beta]])
    return LinearSystem(A, B)


def rotary_inverted_pendulum(g: float = 9.81, l_p: float = 0.3,
                             b_arm: float = 0.05) -> LinearSystem:
    """Linearised 4-state rotary inverted pendulum around upright equilibrium."""
    A = np.array([
        [0.0, 1.0, 0.0, 0.0],
        [0.0, -b_arm, -0.5 * g, 0.0],
        [0.0, 0.0, 0.0, 1.0],
        [0.0, 0.0, g / l_p, 0.0],
    ])
    B = np.array([[0.0], [1.0], [0.0], [-1.0 / l_p]])
    return LinearSystem(A, B)


def controllability_matrix(A: np.ndarray, B: np.ndarray) -> np.ndarray:
    n = A.shape[0]
    blocks = [B]
    cur = B
    for _ in range(1, n):
        cur = A @ cur
        blocks.append(cur)
    return np.hstack(blocks)
