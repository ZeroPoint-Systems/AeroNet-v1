# Theorem and validation status

**Date:** 2026-12-17
**Record:** ASJ

## Scope

This register states what the current repository evidence supports. It does not replace a complete specialist proof review. The original Phase VIII and Phase IX theorem collection is not present in this checkout; the source map and dated audits describe the statements previously inspected. References to those results below are therefore limited to the audited statements and retained derivations.

Numerical checks can find counterexamples and verify selected calculations. They do not establish a general theorem. Simulated flights assess the recorded model and implementation only; they do not validate a mathematical theorem or establish physical aircraft performance.

## Mathematical results

| Result | Current statement | Evidence and limits |
|---|---|---|
| AN-T1, continuous-time deterministic boundary | For the audited integrator-chain family, a perturbation strictly above the derived threshold gives a positive spectral abscissa. At equality, the boundary row `k = r - 2` is marginal with spectral abscissa zero; equality at the other audited rows gives strict instability. The earlier all-row, equality-inclusive claim of strict instability is false. | The boundary factorisation and coefficient argument are recorded in `docs/execution/THEOREM_SOURCE_MAP.md`. Exact rational checks cover selected families, including orders 2–20 for one repeated-pole family. The general `m >= 1` coefficient lemma still requires specialist review. This statement is not about a quadrotor. |
| AN-T1, continuous-time information bound | The path relative-entropy step is supported when both models share an initial law and policy, their stopped weak solutions are unique, the full systems are non-explosive, and the stated expected excitation energy is finite. | The localisation derivation is in `research/theorem_verification/continuous_time_information_localisation.md`. It does not support the original unrestricted phrase “any adapted policy”. |
| AN-T1, forward-Euler model | A continuous-time decay-rate condition alone does not ensure forward-Euler stability. A separate sufficient threshold is derived under the sampled spectral-radius condition `rho(F0) <= q`, with `0 < q < 1` and the stated integrator-chain structure. | `research/theorem_verification/discrete_time_euler_correction.md` gives the derivation. The retained verifier covers 108 exact identity and cancellation cases and 108 numerical spectral-radius cases. These checks are finite; the general conclusion rests on the derivation. |
| AN-T2, reduced stochastic model | The retained numerical campaigns support selected excitation and moment identities for specified forced integrator-chain configurations. A policy-uniform finite-sample testing bound has not been established. | The recorded campaigns are model-specific. Finite expected excitation does not by itself provide a lower-tail probability bound. The unrestricted policy class and the smooth-excitation corollary remain unresolved. No result transfers to aircraft without a separate model and proof. |
| AN-T4, coordinate transformation | The trace information expression is invariant under an invertible state-coordinate change when the drift perturbation and both state-input and diffusion covariances are transformed consistently. | The dimensionally explicit derivation is in `docs/execution/AN_T4_INDEPENDENT_AUDIT_2026-12-11.md`. A 240-case numerical check reported a maximum relative discrepancy of `3.11e-9`. This supports the implementation identity; it is not the proof. |
| AN-T4, structural advantage | Strict ordering of nested perturbation-set infima gives at most a non-strict ordering of the corresponding lower-bound proxies under fixed model and excitation quantities. It does not imply a polynomial or `Theta` scaling advantage. | The audit gives a counterexample to that inference. A general scaling result and a matching upper bound are not established. |
| Gate-G3, eigenvalue sensitivity | A closing perturbation of a size-`r` Jordan block gives an `epsilon^(1/r)` root shift; other directions on the same defective matrix can give linear shifts. Simple eigenvalues have first-order sensitivity under the usual non-degeneracy assumptions. | Exact matrix identities and finite numerical fits are documented in `docs/execution/GATE_G3_INDEPENDENT_AUDIT_2026-12-11.md`. Gate-G3 is an exploratory collection, not a uniform robustness theorem or an aircraft result. |
| General B theorem | No complete statement and proof are established in the current evidence. | Do not describe it as a theorem or use it to support a research claim. |

## Validation classes

Use these descriptions consistently in reports and figure captions:

1. **Analytically derived:** a proof is provided with explicit assumptions and checked for completeness. Numerical work is supplementary.
2. **Numerically checked:** selected identities, roots, bounds or finite parameter sets were evaluated. The tested range must be stated.
3. **Software verified:** an implementation passed named tests or an independent recomputation. This verifies code behaviour on those cases.
4. **Simulated:** a model execution completed and its outputs are retained. State the model, run identity, duration and failures.
5. **Physically measured:** requires recorded measurements from a real vehicle and calibrated instrumentation. No physical flight evidence is identified in this register.

Do not combine these classes into a general claim of “validated”. Identify the exact claim and evidence class each time.

## Relation to published estimation methods

The existing distributed-estimation work is an empirical comparison of published families and repository adaptations. Implementation of an existing method is not itself a contribution. In particular:

- Carli, Chiuso, Schenato and Zampieri describe a local measurement update followed by consensus fusion for distributed Kalman filtering (CDC, 2007, [DOI 10.1109/CDC.2007.4434667](https://doi.org/10.1109/CDC.2007.4434667)).
- Das and Moura formulate the consensus-plus-innovations Kalman filter and optimise its gains for linear time-invariant field estimation (IEEE Transactions on Signal Processing, 2016, [DOI 10.1109/TSP.2016.2617827](https://doi.org/10.1109/TSP.2016.2617827)).
- Covariance intersection addresses fusion when cross-correlation is unknown; it is an established rule, not an AeroNet contribution ([IEEE Xplore record](https://ieeexplore.ieee.org/document/1021196)).
- Event-triggered estimation and consistency-preserving communication have prior formulations, including Molin, Sandberg and Johansson (CDC, 2015, [DOI 10.1109/CDC.2015.7403403](https://doi.org/10.1109/CDC.2015.7403403)) and distributed Kalman filtering with event-triggered communication and guaranteed stability ([Automatica record](https://www.sciencedirect.com/science/article/pii/S0005109818300852)).

The repository's existing related-work review reports that no methodological novelty has been demonstrated. Any later contribution claim must compare a precisely specified method with these and other directly relevant baselines under matched assumptions.

## Next validation work

1. Recover and version the authoritative theorem statements and proofs in this repository before changing or citing them.
2. Obtain specialist review of the `m >= 1` coefficient lemma and the stopped-path argument's regularity assumptions.
3. Resolve the remaining AN-T2 excitation-probability and two-sided robustness arguments analytically or withdraw the upper-bound claim.
4. Keep the scalar integrator-chain results separate from nonlinear, underactuated vehicle claims until an explicit mapping and proof exist.
5. Preserve counterexamples, failed runs and negative comparisons alongside successful results.


## Re-execution record — 2026-12-17

The repository checks were rerun after recovering the current theorem files. The AN-T1 rational boundary script passed its equality and beyond-boundary checks. The AN-T2 exact polynomial check reproduced the positive-real-root counterexample at the documented order and index; this refutes that coefficient assertion in that case. The discrete-time verifier passed 108 exact characteristic-identity checks, 108 threshold-cancellation checks and 108 finite numerical above-threshold checks. It also recorded the Euler example with continuous poles at −10, step 0.3 and sampled spectral radius 2.0. These are checks of the stated cases and derivations, not a complete proof of every theorem in the register.

Commands and output path are recorded in `docs/execution/Flight failure diagnosis 2026-12-17.md` and `docs/execution/VALIDATION_REGISTER.md`.

**Record:** ASJ
