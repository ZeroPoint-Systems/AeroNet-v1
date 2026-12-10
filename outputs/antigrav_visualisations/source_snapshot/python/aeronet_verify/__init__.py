"""aeronet_verify: verification infrastructure for the AeroNet theorems.

Modules
-------
hurwitz   exact symbolic destabilisation thresholds (no eigenvalues, no censoring)
sde       exact discretisation, covariance propagation, sampled-data and Girsanov KL
lrt       empirical optimal-test error vs Bretagnolle-Huber / Le Cam bounds (AN-T2)
stats     exact binomial intervals, power, bootstrap, Holm
seeding   independent reproducible random streams
campaign  resumable JSONL campaign runner with manifests
campaigns concrete campaign cell functions
"""

__version__ = "0.1.0"
