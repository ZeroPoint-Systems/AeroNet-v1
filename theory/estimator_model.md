# Estimator model

## Implemented baseline

The runner offers a local random-walk Kalman filter and a peer-fusing variant.
Both use state `x ∈ R²`, identity state transition and direct observations
`z = x + v`. Prediction adds `Q dt` to the covariance. Measurement updates
use the observation covariance supplied with each record.

The peer-fusing variant applies covariance intersection (CI) to the local and
received Gaussian estimates. For `w ∈ [0, 1]`,

```text
P_f^-1 = w P_local^-1 + (1 - w) P_peer^-1
x_f    = P_f [w P_local^-1 x_local + (1 - w) P_peer^-1 x_peer].
```

The default weight minimises `trace(P_f)` over a deterministic 1,001-point
grid. This is a numerical approximation to the scalar weight optimisation.
The formulation follows Julier and Uhlmann (1997),
[doi:10.1109/ACC.1997.609105](https://doi.org/10.1109/ACC.1997.609105).

## Assumptions and limits

CI addresses unknown cross-correlation when the input estimates and
covariances are consistent. The code cannot establish that property from
data. The current experiment runner has a static target, shared state
coordinates and zero communication latency in the tested smoke configuration.
It does not reconcile delayed estimates, coordinate transforms, inconsistent
covariances, sensor bias or moving-target dynamics. No physical sensor or UAV
validation is recorded.

The estimator interface is in `simulation/estimation/base.py`. Tests cover
scalar analytical updates, prediction, covariance validation, fusion bounds
and runner integration. Repeat-seed experiments and an empirical consistency
coverage study remain outstanding.
