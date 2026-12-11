# AN-T2 probability campaign

**Date:** 2026-12-11
**Status:** Simulated numerical illustration; not a theorem proof.
**Record:** ASJ

## Question

Does a likelihood-ratio test in a reduced continuous-time two-point model show
lower classification error as the observation horizon grows, and are its
empirical errors compatible with the Bretagnolle–Huber lower bound used in
AN-T2?

## Model and scope

The two candidate drifts differ by `epsilon * e_k * e_(r-1)^T`. The last state
follows the same Ornstein–Uhlenbeck policy under both candidates,
`dx_last = -lambda (x_last - centre) dt + sigma dW`, with `lambda=1`,
`centre=10`, and `sigma=1`. Its expected second moment is bounded by
`centre^2 + sigma^2/(2 lambda) = 100.5`. Conditional on this state path, the
log likelihood ratio is Gaussian with means `+I` and `-I` under the two
hypotheses and variance `2I`, where
`I = epsilon^2/(2 sigma^2) * integral(x_last^2 dt)`.

The horizon denominator is the sufficient AN-T2 bound using this expected
energy bound. `epsilon` is set to 1.2 times the threshold
`binom(r,m) * omega_c^(-m)`, where `m=r-2-k`. The experiment uses an exact OU
transition and trapezoidal integral, not an aircraft simulator. The hypothesis
test has equal priors and threshold zero. This setup tests only one fixed
policy and the conditional likelihood calculation; it does not establish the
source theorem's unrestricted policy claim, Girsanov regularity, an aerospace
model, or a physical probability guarantee.

## Executed design and outputs

Four `(r,k,omega_c)` settings, two target `delta` values (`0.05`, `0.10`),
and three horizon multipliers (`0.5`, `1`, `2`) give 24 cases. Each case uses
5,000 Monte Carlo paths per hypothesis and 256 time steps. Seeds are generated
deterministically and recorded in `outputs/theorem_an_t2_probability/summary.csv`.

Command (successful):

```text
/mnt/c/Python314/python.exe -B research/theorem_verification/an_t2_probability_campaign.py --replicates 5000 --steps 256
```

Observed mean equal-prior error across cases was 0.2157. Averaging the eight
cases at each horizon factor gave errors 0.2906, 0.2192, and 0.1374 for
factors 0.5, 1, and 2, respectively. For each of the 24 cases, the
Bonferroni-adjusted 95% confidence interval for equal-prior error had a lower
endpoint at or above the evaluated Bretagnolle–Huber bound; no point estimate
fell below it. This finite Monte Carlo compatibility check is not proof of the
inequality. The largest replicate time-average state energy was 1.061 times
the expected-energy bound; this is not a violation because the theorem uses
expected integrated energy, not a pathwise cap.

Raw observations, configuration, summaries, hashes, and PNG/PDF figure are in
`outputs/theorem_an_t2_probability/`. The chart depicts horizon/error trends;
underlying observations are retained in `raw_likelihoods.npz`. The Anaconda
Python attempt failed before simulation because its NumPy native DLL could not
load; that attempt is recorded in `failed_attempts.txt`. The successful Python
3.14 invocation used NumPy and SciPy already installed in that environment.

## Interpretation and open checks

The trend and bound compatibility are consistent with the reduced model's
likelihood calculation. They do not independently establish AN-T2. Remaining
mathematical work includes policy-class restrictions, change-of-measure
conditions for the original SDE, and review of the proof's stopping and
non-explosion conditions. Numerical checks still needed include time-step
convergence, a second independent implementation, and broader energy/policy
families. There is no connection here to AeroNet ROS/Gazebo execution or
quadrotor flight.

## Reproducibility files

- Generator: `research/theorem_verification/an_t2_probability_campaign.py`
- Configuration: `outputs/theorem_an_t2_probability/config.json`
- Raw observations: `outputs/theorem_an_t2_probability/raw_likelihoods.npz`
- Summary: `outputs/theorem_an_t2_probability/summary.csv`
- Visualisation: `outputs/theorem_an_t2_probability/error_vs_horizon.png` and `.pdf`
- Checksums: `outputs/theorem_an_t2_probability/SHA256SUMS.json`
- Failed environment attempt: `outputs/theorem_an_t2_probability/failed_attempts.txt`
