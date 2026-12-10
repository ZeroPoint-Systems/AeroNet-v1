"""AeroNet Assurance Engine: Information-Limited Control and Multi-Agent Research Platform."""

from .systems import (
    LinearSystem,
    integrator_chain,
    aeroelastic_two_mode,
    multirotor_lateral_chain,
    rotary_inverted_pendulum,
    controllability_matrix,
)
from .identification import ols_fit, ridge_fit, rls_update
from .information import (
    fisher_information_matrix,
    girsanov_kl_rate,
    minimax_horizon_lower_bound,
    vieta_routh_threshold,
    cooperative_fim_correlated,
)
from .control import place_poles_gain, lqr_gain, spectral_abscissa
from .robustness import (
    row_stability_radius,
    unstructured_stability_radius,
    modal_vulnerability_index,
    resolvent_vulnerability_index,
)
from .swarm import (
    graph_laplacian,
    simulate_swarm,
    evaluate_swarm_robustness,
)

__all__ = [
    "LinearSystem",
    "integrator_chain",
    "aeroelastic_two_mode",
    "multirotor_lateral_chain",
    "rotary_inverted_pendulum",
    "controllability_matrix",
    "ols_fit",
    "ridge_fit",
    "rls_update",
    "fisher_information_matrix",
    "girsanov_kl_rate",
    "minimax_horizon_lower_bound",
    "vieta_routh_threshold",
    "cooperative_fim_correlated",
    "place_poles_gain",
    "lqr_gain",
    "spectral_abscissa",
    "row_stability_radius",
    "unstructured_stability_radius",
    "modal_vulnerability_index",
    "resolvent_vulnerability_index",
    "graph_laplacian",
    "simulate_swarm",
    "evaluate_swarm_robustness",
]
