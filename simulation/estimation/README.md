# Simulation estimation

The estimator interface is in `base.py`. `ReferenceKalmanFilter` implements
the local random-walk baseline and deliberately rejects peer estimates.
`CovarianceIntersectionEstimator` implements the same local prediction and
measurement updates, then fuses a peer's Gaussian estimate using covariance
intersection (CI). It is selected with `estimation.method:
covariance_intersection`; set `communication.enable_fusion: true` to route
delivered peer estimates into it.

For local estimate `(x_a, P_a)`, peer estimate `(x_b, P_b)` and weight
`w` in `[0, 1]`, CI computes

```text
P_f^-1 = w P_a^-1 + (1 - w) P_b^-1
x_f    = P_f [w P_a^-1 x_a + (1 - w) P_b^-1 x_b].
```

The implementation searches a fixed grid of 1,001 weights and minimises
`trace(P_f)` by default. The grid search is deterministic and approximate.
The lower-level fusion routine also offers a log-determinant objective.

CI is intended for estimates with unknown cross-correlation; the result is
only as consistent as its input means and covariances. This baseline assumes
equal state definitions and coordinate frames. It does not align delayed
measurements, transform frames, model common process noise explicitly, or
detect inconsistent inputs. The runner has a static target and synchronous
local observations; no flight or time-varying state validation is implied.

The method follows Julier and Uhlmann's covariance-intersection formulation
for unknown correlations: [A non-divergent estimation algorithm in the
presence of unknown correlations](https://doi.org/10.1109/ACC.1997.609105),
American Control Conference, 1997, pp. 2369–2373. The implementation and
scope used here are tested in `tests/estimation/` and
`tests/test_covariance_intersection_core.py`.
