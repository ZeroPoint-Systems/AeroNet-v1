# Execution log

## 2026-12-14 — preservation and initial inventory

**Record:** ASJ

- Recorded the active branch, `HEAD`, remote branches and GitHub remote.
- Found 324 modified or staged entries and 79 untracked entries before adding this log, the project status file and the dated checkpoint. No tracked work was reset or removed.
- Read the recorded multi-aircraft state-fusion and flight-control diagnostics. The later four-agent runs have process-level output but failed their mission criteria; the control root cause remains unresolved.
- Confirmed GNU C++ 15.2.0 and Python 3.14.4. Other build and simulator tool availability remains unchecked.
- Inspected the changed covariance-intersection interface, implementation, test and CMake registration. Its implementation uses a bounded grid search over fusion weights and requires positive-definite covariances.
- Build command: `cmake -S simulation/cpp -B /tmp/aeronet_cpp_build -DCMAKE_BUILD_TYPE=Release` — failed with exit 127 because CMake is absent.
- Dependency check: `/usr/include/eigen3/Eigen/Core` was absent. `apt-get install -y cmake libeigen3-dev` failed with exit 100 because the package manager lock is not accessible to this user. The sandboxed pip attempt failed DNS resolution. The network-enabled isolated command `python3 -m pip install --target /tmp/aeronet_toolchain cmake cmeel-eigen numpy scipy matplotlib pillow pytest imageio-ffmpeg` then succeeded. Installed versions: CMake 4.5.1, Eigen 3.4.1, NumPy 2.5.5, SciPy 1.18.1, Matplotlib 3.11.2, Pillow 13.0.0, pytest 9.2.0 and imageio-ffmpeg 0.8.2.
- C kernel verification: `gcc -std=c17 -Wall -Wextra -Werror -Isimulation/cpp/c_kernels/include simulation/cpp/c_kernels/src/aeronet_kernels.c simulation/cpp/c_kernels/tests/test_kernels.c -lm -o /tmp/aeronet_kernels_test && /tmp/aeronet_kernels_test` — passed, 3/3.
- Dependency-free C++ engine verification: `g++ -x c++ -std=c++20 -Wall -Wextra -Isimulation/cpp/core/include -Isimulation/cpp/c_kernels/include simulation/cpp/core/src/aeronet_engine.cpp simulation/cpp/c_kernels/src/aeronet_kernels.c simulation/cpp/core/tests/test_core.cpp -lm -o /tmp/aeronet_engine_core_test && /tmp/aeronet_engine_core_test` — passed. Output: spectral abscissa `-2`, formation RMSE `8.31856e-05`, minimum separation `1.71512`, 600-step runtime `37.5617 ms`. The test is the existing four-agent case and does not exercise the Eigen modules, ROS/Gazebo integration, or scaling protocol.
- Full native build command: `PYTHONPATH=/tmp/aeronet_toolchain /tmp/aeronet_toolchain/bin/cmake -S simulation/cpp -B /tmp/aeronet_cpp_build -DCMAKE_BUILD_TYPE=Release -DCMAKE_PREFIX_PATH=/tmp/aeronet_toolchain/cmeel.prefix && PYTHONPATH=/tmp/aeronet_toolchain /tmp/aeronet_toolchain/bin/cmake --build /tmp/aeronet_cpp_build --parallel 1` — passed, including static and shared core libraries, C kernels, tests and allocation-sweep tool.
- CTest command: `PYTHONPATH=/tmp/aeronet_toolchain /tmp/aeronet_toolchain/bin/ctest --test-dir /tmp/aeronet_cpp_build --output-on-failure` — 8/8 targets passed: kernel, core, comprehensive core, Eigen aerospace, multirotor, allocator, fixed-wing and covariance intersection.
- Native verification covers the configured C++ subtree only. ROS 2/Gazebo integration and the multi-UAV survey campaign remain unverified.
- Python suites: `PYTHONPATH=/tmp/aeronet_toolchain python3 -m pytest -q tests` — 148 passed, 1 xfailed; `PYTHONPATH=/tmp/aeronet_toolchain:aeronet2/src python3 -m pytest -q aeronet2/tests` — 51 passed, 1 skipped; `PYTHONPATH=/tmp/aeronet_toolchain:aeronet_research_v1 python3 -m pytest -v -rA aeronet_research_v1/tests` — 8 passed.
- Added `experiments/protocols/SCALING_THEOREM_GENERALISATION_2026-12-14.md`. It separates a reduced-model AN-T2 order/parameter campaign from the multi-UAV simulation, explicitly noting that AN-T2 does not establish a UAV-count scaling law. The multi-UAV design specifies 8–128 agents, a survey and localisation objective ending in regrouping and return, 2,700 run cells, five paired seeds per cell, run-level statistics, simulated telemetry fields, full-interval video requirements and failure retention. Status: designed only; no campaign code or results are claimed.
- Added `docs/execution/ARCHITECTURE_INVENTORY_2026-12-14.md`. It maps the existing research, Python, C++, aerospace, ROS/Gazebo, RMIT and experiment paths, including the stale architecture description and the absence of a verified unified execution route. This is an initial inventory, not the final architecture; no implementations were deleted or consolidated.
- Reproduced the existing AN-T2 reduced-model campaign using 5,000 paths per hypothesis, 256 integration steps and the script's fixed seeds. It completed 24 cases. The 24 summary rows exactly matched `outputs/theorem_an_t2_probability/summary.csv`; empirical error exceeded the stated BH bound in all cases, with minimum observed difference 0.0916, and no Bonferroni interval upper bound fell below it. New raw output and figures are retained in `outputs/theorem_an_t2_reproduction_20261214/`. This is a deterministic script reproduction, not an independent theorem check or generalisation across higher orders. Full record: `docs/execution/AN_T2_ENVIRONMENT_REPRODUCTION_2026-12-14.md`.
- Rebuilt the current ROS workspace in the Jazzy/Harmonic container and ran seed `4205` for a nominal four-agent ring-waypoint mission with no network impairment. The simulator reached 14.574 s and all processes exited zero, but all four agents ended near 0.05 m altitude and missed the joint goal/altitude criterion. The run retained 3,903 fleet rows, 5,107 fused-state records, 5,786 relative observations, 256 camera frames, 280 checksummed files, a six-panel diagnostic and a timestamp-corrected full-interval video. The run narrows the fault diagnosis but does not identify the controller cause. Full evidence and interpretation: `docs/execution/MULTI_UAV_REGRESSION_2026-12-14.md`.
- Verified `sha256sum -c checksums.sha256` for all 280 files and decoded all 256 extracted PNG frames successfully at 960 × 540. The time-corrected H.264 video preserves the camera timestamp sequence through 14.350 s; recorded simulator time ended at 14.574 s, leaving a 0.224 s camera tail gap.
- Next: add a bounded C++ formation scaling implementation and execute it with independent fixed seeds. Preserve failed pilots and distinguish formation checks from the research question.

## 2026-12-14 — C++ formation scaling and evidence update

**Record:** ASJ

- Added `experiments/cpp/swarm_scaling_campaign.cpp` and `experiments/python/analyse_cpp_swarm_scaling.py`. The C++ executable uses the existing double-integrator swarm API; Python aggregates run-level summaries and generates figures.
- Initial C++ compile failed because the C-kernel include directory was omitted. Recompiled with `-Isimulation/cpp/c_kernels/include`; final command with `-Wall -Wextra -Werror` succeeded.
- Three pilot campaigns failed the minimum-separation criterion due to target geometry and initial offsets. Their output directories were retained. The final geometry uses exact circular chord spacing and 0.05 m initial perturbations.
- Final campaign: `/tmp/aeronet_swarm_scaling_campaign outputs/cpp_swarm_scaling_20261214_final`; 75 runs across 8, 16, 32, 64 and 128 agents, 0/10/30% packet loss and five seeds. All runs met the declared formation criterion; no separation violations were recorded. Agent telemetry contains 1,860,000 step records.
- Analysis command: `PYTHONPATH=/tmp/aeronet_toolchain MPLCONFIGDIR=/tmp/aeronet_mplconfig python3 experiments/python/analyse_cpp_swarm_scaling.py outputs/cpp_swarm_scaling_20261214_final`. It produced run-group statistics and PNG/PDF figures. The zero-loss repeated cases are deterministic and have zero sample variance; their confidence intervals are degenerate and do not estimate population uncertainty.
- The campaign tests a stationary-target linear formation model only. It does not evaluate collective estimation, sensing, mission completion, a UAV model, or AN-T2. See `experiments/results/CPP_SWARM_SCALING_CAMPAIGN_2026-12-14.md`.
- The first full telemetry export omitted the packet-loss condition from agent-step records. That dataset remains under `outputs/cpp_swarm_scaling_20261214_final/` and is superseded. Added the condition to the C++ telemetry schema and reran all 75 conditions to `outputs/cpp_swarm_scaling_20261214_verified/`.
- Data validation passed on the verified output: 75 unique run configurations, 1,860,000 finite agent-step rows, 37,500 run-step keys with the correct fleet-size row count, and all 75 formation criteria passed. The gzip copy decoded byte-for-byte to the CSV; all seven output-file SHA-256 checks passed.
- Verified the dated backups of `KNOWN_DEFECTS.md` and `REQUIREMENTS_TRACEABILITY.md` against the source hashes recorded before their edits.
- Before replacing two tracked research templates, copied them to `research/backups/2026-12-14/` and verified byte-identical source/backup hashes: `literature_review.md` `3d91439d7fdd44e3454484632f46e0ceccc6b0c0fd72926a87c313f9df01cd53`; `novelty_matrix.md` `c50db9d4adb38bbeface6e24f1c91d2725ec0b50f12cda9b8b3b2220688cfa8b`.
- Replaced those two template files with an initial evidence-based comparison of ten identified papers and an explicit low-confidence novelty matrix. Metadata and claims were checked against publisher or repository records. This is a focused initial review, not a systematic review.
- GitHub fetch failed with `error: cannot open '.git/FETCH_HEAD': Read-only file system`; current remote state could not be refreshed. No commit or push was made.

## 2026-12-14 — information-boundary definition

**Record:** ASJ

- Replaced the central information-boundary template with a finite-horizon run-level failure-probability estimand and explicit model assumptions, experiment factors, evidence rules and limitations.
- Preserved the original template at `theory/backups/2026-12-14/information_boundary.md`; its SHA-256 matches the pre-edit source (`753a78255349d8886cd4ef6379f2bd34906f83157375d9d534efa42ac1a7606b`).
- Checked the edited file with `git diff --check`; no whitespace errors remain. A literal marker scan for common LLM authorship terms returned no matches in the edited file or backup.
- This improves the research definition only. The central estimation experiment, theorem connection and measured boundary remain outstanding.

## 2026-12-14 — mathematical notation and theorem-status registers

**Record:** ASJ

- Replaced the mathematical-framework prompt with a finite-horizon common-state model, explicit agent and target state separation, message semantics, information constraints, estimator metadata, units and shared notation table.
- Preserved the previous framework at `theory/backups/2026-12-14/mathematical_framework.md`; source and backup SHA-256 both equal `5bbc988c9e15580b6110529367e347ec108c047d8da7110fa28f08acf768f17c`.
- Added `theory/FINAL_THEORETICAL_RESULTS.md`, `theory/ASSUMPTIONS_AND_LIMITATIONS.md`, `theory/COUNTEREXAMPLE_REGISTER.md` and `theory/INDEPENDENT_VERIFICATION.md`. These classify source-mapped results and call out the unavailable historical equality verifier rather than claiming it was rerun.
- `git diff --check -- theory` passed. No new experiment or theorem verification was claimed in this milestone.

## 2026-12-14 — evidence-limited manuscript

**Record:** ASJ

- Replaced `papers/paper_01_information_boundary/paper.md` outline with a technical note containing the executed C++ scaling method, numerical outcomes, data paths, failed pilots, limitations, the separate failed Gazebo case, and references. It explicitly says the experiment does not answer the information-boundary question.
- Preserved the original outline at `papers/backups/2026-12-14/paper_01_outline.md`; source and backup SHA-256 both equal `9bd0144a166a22988eae59e809f3b6e125a8491bed96f039474dbd2ac2875b13`.
- The four unused manuscript skeletons had no results to support separate papers. Before removing them from active paths, copied them to `papers/backups/2026-12-14/` and verified matching SHA-256 hashes for each. No backup was removed.
- This is a technical note draft, not a complete paper on AeroNet's central research question. The latter remains untested.
- A repository-wide search for explicit machine-authorship labels and common service signatures returned no matches in searchable text. Binary and excluded data formats were not inspected, and source text cannot establish authorship provenance.
- Refreshed GitHub `main` using `git fetch https://github.com/ZeroPoint-Systems/AeroNet-v1.git main:refs/remotes/github/main` after an elevated-access request. `git rev-list --left-right --count refs/remotes/github/main...HEAD` returned `13 20`; merge base is `7c6ab624dca2006190fe6f5cda46c5b36a22d71c`. No commit or push was made while histories are divergent and the working tree contains extensive existing changes.


## 2026-12-14 — central collective-estimation hold-out campaign

**Record:** ASJ

- Added `experiments/cpp/collective_estimation_campaign.cpp` and `experiments/python/analyse_collective_estimation.py`, plus the frozen protocol `experiments/protocols/COLLECTIVE_ESTIMATION_HOLDOUT_2026-12-14.md`. The C++ runner calls the existing EKF and CI library components.
- Compiled with C++20, `-Wall -Wextra -Werror`; the 20-seed campaign completed 720 runs over six agents, three sensing multipliers, three packet-loss probabilities and four estimators. Raw output contains 1,296,000 posterior rows, 108,000 observation rows, 6,000 truth rows and 238,552 communication events.
- The raw-data analyser checked the complete design, message timing and payload, all posterior covariance matrices, and recomputed run metrics. It produced 58 figures. A separate replay of seed 20261201 matched the hold-out slice row-for-row across truth, observations, estimator telemetry, communication events and run summaries.
- Initial analysis attempts exposed two analyser defects: a CI variable shadowed the confidence-interval helper, and the observation-count check used the last seed instead of the run key. Both were corrected; the entire unchanged raw campaign was then reanalysed successfully. These failed validation attempts are excluded from accepted outputs and retained here as execution history.
- Periodic CI had lower RMSE than local-only. Event CI attempted fewer messages but had higher RMSE and more threshold failures than periodic CI. The ideal centralised reference is reported as an oracle. No theorem generalisation or universal boundary is claimed.
- Full results and exact execution commands: `experiments/results/COLLECTIVE_ESTIMATION_HOLDOUT_2026-12-14.md`. Verification record: `docs/execution/COLLECTIVE_ESTIMATION_VERIFICATION_2026-12-14.md`. Data and figures: `outputs/collective_estimation_holdout_20261214/`.
- The run is an estimator-only synthetic model. It does not resolve the existing ROS altitude-loss failure and provides no photorealistic simulation/video evidence.

## 2026-12-14 — independent science and integration audit

**Record:** ASJ

- Verified the dated backups of `PROJECT_COMPLETION_STATUS.md`, this log, the hold-out protocol and `theory/FINAL_THEORETICAL_RESULTS.md` against their recorded SHA-256 hashes before appending new records or the protocol erratum.
- Wrote an independent NumPy replay at `experiments/python/audit_collective_estimation_independent.py`. Command: `PYTHONPATH=/tmp/aeronet_toolchain python3 experiments/python/audit_collective_estimation_independent.py outputs/collective_estimation_holdout_20261214 --seed 20261201 --sensing 1.0`. Result: 12 cases replayed; maximum state difference `1.14e-12`, covariance difference `5.83e-13`, truth transition residual `2.84e-14`; trigger schedules matched.
- Added `experiments/python/bootstrap_collective_estimation_simultaneous.py`. Command: `PYTHONPATH=/tmp/aeronet_toolchain python3 experiments/python/bootstrap_collective_estimation_simultaneous.py outputs/collective_estimation_holdout_20261214/run_summary.csv outputs/collective_estimation_audit_20261214/simultaneous_contrasts.csv`. Result: 45 contrasts, 20 seed clusters, 10,000 joint resamples, max-|t| 95% critical value `2.833122854748`. The first invocation exposed a method-key typo (`central_reference` versus `centralised_reference`); corrected and rerun. The final CSV is under the separate audit output directory; campaign raw files were not modified.
- Appended an erratum to `experiments/protocols/COLLECTIVE_ESTIMATION_HOLDOUT_2026-12-14.md`: generator process acceleration is interval-constant Gaussian, not continuous white noise. Its existing dated backup hash was verified first. No raw campaign data changed.
- Added `docs/execution/COLLECTIVE_ESTIMATION_FINAL_INDEPENDENT_VERIFICATION_2026-12-14.md` and detailed discrepancy record `docs/execution/COLLECTIVE_ESTIMATION_INDEPENDENT_AUDIT_2026-12-14.md`. Discrepancies include the process-noise label, upper-triangle covariance telemetry, marginal rather than familywise original intervals, absent per-axis coverage and abort-only numerical failure handling.
- Re-executed theorem numerical checks in an isolated temp directory. Phase VIII equality check passed; Phase IX equality/counterexample check passed; AN-T4 ran 240 cases (maximum relative discrepancy `3.3962e-9`); Gate-G3 ran 120 cases and shows perturbation-direction dependence. These do not prove broad claims. Authoritative source files are absent from the current tree.
- Checked primary publisher/institutional records for intermittent-observation filtering, event-triggered distributed Kalman filtering, CI, and cooperative localisation. Added `research/FINAL_RELATED_WORK_AND_NOVELTY_AUDIT_2026-12-14.md`; conclusion: no methodological novelty demonstrated, comparison is a model-specific empirical characterisation.
- Diagnosed the fresh ROS/Gazebo hover-only run `outputs/multi_aircraft_state_fusion/diagnostic_runs/20261214T100013601263Z/`: mission failed despite CBF, remote fusion and network all disabled. Large attitude disagreement/excursions and saturated/zero motor commands are present. Recorder lacks wrench/allocation residual/controller references at control rate; exact initiating fault remains unresolved. Added `docs/execution/MULTI_UAV_ROOT_CAUSE_AUDIT_2026-12-14.md`; no unverified fix was applied.
- Added `papers/aeronet_collective_estimation_holdout_2026-12-14.md`, a scoped manuscript draft. Updated project status. Overall state remains PARTIAL.
- `python3 -m py_compile experiments/python/audit_collective_estimation_independent.py experiments/python/bootstrap_collective_estimation_simultaneous.py` — passed. `git diff --check` on the new scripts and audit documents — passed at the time of check.
- No commit, push, branch switch or destructive operation was made. The repository's mixed pre-existing changes and divergent branches remain untouched.
- Final integrity check compared 71 campaign-manifest entries (six raw files, six source entries including the frozen protocol backup, and 58 figures): 71 matched, zero mismatched. The protocol's current hash differs only because the dated erratum was appended after preserving the exact run-time version.
- Repeated the simultaneous bootstrap and compared its CSV with the first result using `cmp`; output was byte-identical. Scoped `git diff --check` on this milestone passed. A subsequent repository-wide `git diff --check --` failed on pre-existing trailing whitespace across unrelated files, including `tests/test_scientific_infrastructure.py`; no unrelated file was edited to silence that result.

**Record:** ASJ

## 2026-12-15 — Blender recorded-run replay renders

**Record:** ASJ

- Objective: invoke the user-provided Windows Blender 5.3.1 installation from the shared WSL checkout, replay actual AeroNet telemetry, and render reviewable stills and footage.
- Existing components reused: Bundoora run `outputs/rmit_bundoora_twin/runs/20261210T184643976661Z/`, its hash-matched generated SDF and OSM meshes; four-agent arena run `outputs/multi_aircraft_state_fusion/runs/20261214T070726211299Z/`; installed Windows Blender; existing `analysis/visualisation` and replay-data structures.
- Implementation: `analysis/visualisation/blender_replay.py`, `replay_data.py`, `render_aeronet_replay.ps1`, `render_aeronet_replay.sh`, `tests/test_blender_replay_data.py`. Scene positions, paths, estimates and events are sourced from recorded files. Aircraft geometry is schematic; the Bundoora campus is OSM footprint geometry, not a surveyed model.
- Blender 5.3.1 version and embedded `bpy` smoke check passed. Direct WSL interop initially returned `UtilBindVsockAnyPort`; invocation through Windows PowerShell then succeeded. The first PowerShell render attempt found native Blender stderr handling was incompatible with `$ErrorActionPreference=Stop`; the launcher was corrected to capture stderr and check native exit status. Initial failures and partial outputs are retained in separate attempt folders.
- Rendered Bundoora output: `outputs/blender_replays/bundoora_20261210T184643976661Z_final_v2/`; one recorded agent, 2,393 ground-truth and 2,392 estimate samples, 37 OSM building models, 934 road/path segments; nine 1280×720 stills and one 349-frame 640×360, 24 fps H.264 MP4.
- Rendered arena output: `outputs/blender_replays/arena_20261214T070726211299Z_final/`; four recorded agents, 3,903 ground-truth and 3,895 estimate samples, eight directed network links in the latest-event snapshot; 27 stills and one 349-frame 640×360, 24 fps H.264 MP4. The source run is labelled `mission_failure`; rendering does not turn it into a successful mission.
- Separate PowerShell launcher verification output and console log: `outputs/blender_replays/bundoora_launcher_verified/`. Failed earlier attempts are preserved under `outputs/blender_replays/` and are not counted as completed renders.
- Commands: PowerShell launcher executed for the Bundoora source and arena source with `-Environment bundoora|arena -RenderVideo`; exact commands are in `analysis/visualisation/BLENDER_REPLAY.md` and each output's `render_command.txt`. Tests: `python3 -m unittest tests.test_blender_replay_data -v` — 3 passed; `python3 -m py_compile analysis/visualisation/replay_data.py analysis/visualisation/blender_replay.py tests/test_blender_replay_data.py` — passed; `bash -n analysis/visualisation/render_aeronet_replay.sh` — passed. `file` confirmed MP4 containers. Output SHA-256 manifests checked: 13 Bundoora files, 31 arena files, and 15 launcher-verification files; zero mismatches.
- Updated `PROJECT_COMPLETION_STATUS.md`, `docs/execution/EXPERIMENT_REGISTER.md`, `docs/execution/FIGURE_MANIFEST.md`, `docs/execution/DATA_MANIFEST.md`, and the replay guide. The dated pre-edit backup and hashes are under `docs/execution/backups/2026-12-15-before-blender-record-updates/`.
- Limits: these are simulations, not physical data. There is no multi-aircraft Bundoora recording. Only the two available source runs were rendered; the eight requested campaign-specific videos, live dashboard, and complete 72-figure catalogue remain incomplete. No commit or push was made.


## 2026-12-15 — CDIA cycle-two process-noise validation

**Record:** ASJ

- Objective: determine whether the existing decision-loss allocation has measurable value in a preselected condition with process noise, then compare it on fresh seeds. This is a simulated estimator/resource-allocation campaign, not an aircraft or theorem experiment.
- Preserved the extensive active working tree and reserved seeds 3000–3019. Used development seeds 5000–5009 for a four-condition screen (240 policy runs), then fresh validation seeds 4000–4029 for one selected condition (210 policy runs).
- Existing components reused: `aeronet2/src/aeronet2/cdia/sim.py`, `model.py`, policies and `stats.py`. Added `aeronet2/experiments/screen_cycle2_headroom.py`, `validate_cycle2_q01.py`, and `analyse_cycle2_q01.py`. The four-condition screen and validation outputs are kept separately under `results/cdia/`.
- The ten-seed development screen found `q=0.01` with 28.0% relative improvement for its hindsight oracle-send heuristic over periodic communication. This screen advantage did not reproduce at the same size: the validation oracle-send result improved only 3.9% relative. The oracle uses the true decision-boundary state and is not deployable or guaranteed to be a lower bound. This failed screen criterion is retained.
- Validation: 30 independent seed-level trials per policy, seven policies and common truth/observation/network seeds. CDIA decision error was 0.868%; periodic communication 1.063%; periodic split 1.069%; trace joint 1.132%. Holm-adjusted paired sign-flip values were 0.044, 0.044 and 0.00795 respectively; the paired bootstrap intervals are marginal, not multiplicity-adjusted. CDIA position RMSE was 2.238, worse than all three budgeted references (2.065–2.121). Resource use was 5.79 units per agent, versus about 20 for the three references. See `aeronet2/results/cdia/cycle2_q01_validation_20261215/CYCLE2_VALIDATION_REPORT.md`.
- Ran a complete second 210-run process replay into `/tmp/aeronet_cdia_q01_reproduction_20261215/`. All non-timing record fields, paired estimates, intervals and adjusted p-values matched. `NaN` values represent undefined delivery fractions when no packet is sent; the comparison explicitly treats matching NaNs as equivalent.
- Environment failures: initial system Python lacked pytest and NumPy; dpkg installation failed with permission denied. Created `/tmp/aeronet-cdia-venv` and installed the required packages there. First replay comparator stopped because IEEE NaN is unequal to itself; a second report comparison queried a non-existent summary key. Both checks were corrected, and the final comparison passed. These failures did not alter the campaign raw files.
- Validation command: `PYTHONPATH=src /tmp/aeronet-cdia-venv/bin/python -m pytest -q` from `aeronet2/` — 51 passed, 1 skipped. Analysis generated PNG/SVG/PDF figures from the raw records. Output hashes are listed in the campaign SHA-256 manifests.
- Literature check: decision-loss value-of-information and resource-constrained task-directed sensing predate AeroNet; distributed VoI censoring, mission-aware filtering, event-triggered distributed Kalman filtering and heterogeneous-network fusion are established. The current result is an empirical characterisation of the exact AeroNet model and policy; no novelty or general theorem is claimed.
- Files and manifests updated: `PROJECT_COMPLETION_STATUS.md`, `docs/execution/EXPERIMENT_REGISTER.md`, `docs/execution/FIGURE_MANIFEST.md`, `docs/execution/DATA_MANIFEST.md`, `docs/execution/REQUIREMENTS_TRACEABILITY.md`, `docs/execution/KNOWN_DEFECTS.md`, and the new validation, failure and claim-evidence registers. Pre-edit copies and verified hashes are in `docs/execution/backups/2026-12-15-before-cdia-cycle2-records/`. No commit or push was made.

- Screen provenance check found the original run header had an empty revision because the first runner queried Git in the repository's parent. Preserved that run, fixed source-root lookup and added a script hash, then reran the complete 240-run screen to `results/cdia/cycle2_headroom_screen_replay_20261215/`. The corrected run reproduced every metric outside wall-clock timing and reproduced all summaries exactly. Its separate config has the correct current `HEAD` and dirty-tree status.
- Added a focused cited novelty assessment at `research/CDIA_CYCLE2_NOVELTY_REVIEW_2026-12-15.md`. It finds established task-directed VoI and distributed filtering antecedents and makes no novelty claim. This search is focused, not systematic.


## 2026-12-15 — finite-horizon CDIA utility derivation and development test

**Record:** ASJ

- Backed up the current modified decision module, policy module and CDIA tests to `aeronet2/backups/2026-12-15-before-horizon-value/`; verified the copies against SHA-256 before editing.
- Derived an exact finite-horizon preposterior sign-decision-risk reduction for one current Gaussian position measurement followed by open-loop linear-Gaussian prediction. Added `horizon_measurement_value` and a `horizon_cdia` policy. The score uses four transitions and discount 0.9; its assumptions and non-optimality limits are in `aeronet2/docs/CDIA_HORIZON_VALUE_DERIVATION.md`.
- Added identity, invalid-parameter and 250,000-path Monte Carlo checks. The first focused test attempt failed six cases because the test omitted imports for `transition` and `process_cov`; imports were corrected. Focused run then passed 29 tests, 1 skipped. Full AeroNet2 suite passed 58 tests, 1 skipped.
- Executed 50 development runs across seeds 6000–6009 and five policies at the selected `q=0.01` condition. Horizon CDIA error was 0.885% versus 0.760% for myopic CDIA; paired development interval [−0.021,+0.313] percentage points includes zero. Evaluation time was 1.865 ms versus 0.362 ms per decision (about 5.15×). It did not show a useful advantage; no horizon/discount tuning or confirmatory use of held-out seeds followed.
- Generated PNG/SVG/PDF from the 50 raw records. Full config, data, report and checksums: `aeronet2/results/cdia/horizon_value_development_20261215/`.
- The utility formula is analytically derived for a single measurement and open-loop forecasts; the Monte Carlo test is numerical implementation verification, not proof of a policy guarantee. No physical-data or novelty claim is made.

## [DATE: 2026-12-15] CDIA common-mode covariance work package

- **Objective:** Model a synchronous shared sensor error and compare a correlation-aware information update with the former independent-noise assumption.
- **Existing components reused:** AeroNet2 `Scenario`, deterministic random streams, `InfoFilter`, `DualModeFilter`, broadcast communication policy, trial runner and paired statistics.
- **Preservation:** Dated copies of all affected source and test files are in `aeronet2/backups/2026-12-15-before-common-mode/`; SHA-256 values are recorded there. Execution and status registers were copied to `docs/execution/backups/2026-12-15-before-common-mode-records/` before updating.
- **Implementation:** Added `common_mode_fraction`, deterministic shared-noise stream, joint covariance update for unique same-time observations and a correlated centralised/Riccati reference. Fine-mode observations remain independent and use their own configured covariance.
- **Validation commands:**
  - `PYTHONPATH=src /tmp/aeronet-cdia-venv/bin/python -m pytest -q tests/test_core.py tests/test_cdia.py` — 55 passed, 1 skipped.
  - `PYTHONPATH=src /tmp/aeronet-cdia-venv/bin/python -m pytest -q` — 62 passed, 1 skipped.
  - 12-seed correlated centralised reference: mean RMSE 0.557167, SD 0.022118; steady-state Riccati 0.571351; relative difference −2.48%.
- **Experiment command:** `PYTHONPATH=src /tmp/aeronet-cdia-venv/bin/python experiments/run_common_mode_comparison.py --output results/cdia/common_mode_comparison_20261215 --seeds 30`.
- **Experiment:** 30 paired seeds, 60 filter trials; identical truth and observation arrays within each pair. Awareness reduced mean RMSE from 1.070655 to 0.919582 (paired difference −0.151073, 95% interval [−0.165034, −0.137803], unadjusted sign-flip p=0.0001; Holm-adjusted p=0.0002 across the two outcomes). Mean NEES changed from 10.0163 to 3.9661.
- **Independent replay:** Same command with output `/tmp/aeronet_common_mode_reproduction_20261215`; 30 trial rows and summary identical.
- **Data and figure:** `aeronet2/results/cdia/common_mode_comparison_20261215/`, including trial rows, scenario, source hash, report, checksums and paired-results PNG/SVG/PDF generated by `experiments/analyse_common_mode_comparison.py`. Holm-adjusted p-values across the two outcomes are 0.0002 for each.
- **Limit:** Controlled Gaussian simulation only; does not validate physical sensors, unknown/time-correlated common errors, or other network conditions. This narrow result does not establish an AeroNet-wide advantage.
- **Record:** ASJ

## [DATE: 2026-12-16] Structured distributed-estimation literature review

- **Objective:** Compare AeroNet's implemented estimators with published consensus/innovation, CI, event-trigger, packet-loss and multi-UAV methods and reassess novelty.
- **Search:** Captured six OpenAlex query result sets dated 2021-12-16 to 2026-12-16 (59 ranked records total); screened titles/metadata and selected abstracts/full texts; added foundational pre-period citations. The API snapshot and retrieval script are in `research/literature_review/`. The documented limits state that IEEE Xplore/Scopus/Web of Science full-index searches and exhaustive full-text screening were not performed.
- **Primary sources checked:** Carli et al. (2007) two-stage consensus strategy; Das and Moura (2017) optimised CIKF; Battistelli et al. (2018) event-trigger stability; Tamjidi et al. (2021) consensus/CI over unreliable links; Priel and Zelazo (2023) time-varying networks/intermittent observations; Huang and Yamamoto (2024) innovation sharing with packet loss; Wang et al. (2023) UAV relative-state network estimation and experimental test; Lizzio et al. (2024) ROS/PX4/Gazebo target estimation; and 2024 cooperative-localisation/outlier methods.
- **Finding:** AeroNet's current one-round implementation is a Carli-style adaptation. It is not the optimised Das–Moura CIKF and does not reproduce the event-triggered methods above. A direct CIKF comparator remains open. The current programme has no defensible novelty claim; existing work already covers the broad algorithmic combinations and UAV estimation scope. The six-condition extension is useful comparative engineering evidence but is not itself demonstrated novel.
- **Deliverable:** `research/SYSTEMATIC_DISTRIBUTED_ESTIMATION_REVIEW_2026-12-16.md` contains the method, screened matrix, algorithm comparison and updated candidate research question. This is a structured review with disclosed coverage limits, not an exhaustive database review or field-expert assessment.
- **Record:** ASJ

## [DATE: 2026-12-16] Five-size consensus baseline fleet experiment

- **Objective:** Measure the five-method comparison at 2, 4, 6, 8 and 12 agents under a controlled ideal-link ring condition.
- **Design and execution:** 21 paired seeds (8300–8320) per size; 180 steps; 40-step burn-in; homogeneous sensors; zero packet loss; one-step delay; five methods. 525 trials, 604,800 state traces and 120,960 raw input records. The same truth/observations were used by all methods within each seed/size.
- **Results:** One-round consensus mean RMSE was 0.9120, 0.8335, 0.8240, 0.8213 and 0.8232 for 2, 4, 6, 8 and 12 agents; local-only was 0.9889, 0.9787, 0.9768, 0.9748 and 0.9766. Consensus message counts were 360, 1,440, 2,160, 2,880 and 4,320 per trial. This is model-specific and represents a high communication cost; it does not establish a population-scaling theorem.
- **Independent validation:** Five per-size independent NumPy audits passed checksum and input-hash checks and reproduced RMSE, signed bias and NEES. Maximum metric difference was below 1.8e-15. Full AeroNet2 tests remain 72 passed, 1 skipped.
- **Outputs:** `aeronet2/results/consensus_baseline/fleet_scaling_summary_20261216/` contains F-CONS-03 in PNG/SVG/PDF, full CSV summaries and report. Raw folders: `fleet_{2,4,6,8,12}_ideal_links_20261216/`.
- **Limit:** Only the shared linear target model, ring graph and ideal packet delivery were tested; no aircraft-state dynamics or physical data.
- **Record:** ASJ
- **Command correction:** Two follow-up documentation/checksum calls were mistakenly run with repository-relative paths from inside the result directory; they failed to find the target docs. No files were changed by those failed path lookups. Documentation counts and checksums were corrected from the repository root, then verified.

- **Command correction:** A final wording/checksum call again used repository paths from within `aeronet2/` and failed to locate those paths; no files changed. Focused tests in the correct working directory passed 56 tests with 1 skipped, and the report wording/checksum were corrected from the repository root.
- **Command correction:** A final `py_compile` call was launched from the repository root with `aeronet2/`-relative module paths and failed to locate the first file. The corrected compile completed from `aeronet2/` (`PY_COMPILE_OK`). No source files were changed by the failed invocation.

## [DATE: 2026-12-16] Published consensus baseline and paired comparison

- **Objective:** Implement and benchmark an independently coded one-round consensus Kalman baseline against AeroNet local, periodic-CI, event-CI and ideal-centralised methods.
- **Preservation:** `aeronet2/src/aeronet2/sim.py` was backed up before edits at `aeronet2/backups/2026-12-16-before-consensus-baseline/sim.py`; its checksum is in the adjacent `SHA256SUMS`. Execution and project registers were copied and hashed in `docs/execution/backups/2026-12-16-before-consensus-baseline-records/`. Existing experimental outputs were not overwritten.
- **Publication:** Carli, Chiuso, Schenato and Zampieri (2007), “Distributed Kalman filtering using consensus strategies”, DOI 10.1109/CDC.2007.4434667. Source and precise assumptions/adaptation limits are documented in `aeronet2/docs/CONSENSUS_BASELINE_PROTOCOL.md`.
- **Implementation:** Added `aeronet2/src/aeronet2/consensus_baseline.py`; it performs a local Kalman innovation update followed by one Metropolis-weighted estimate-consensus round, with stale state forward propagation. Added an independently written fixed-threshold event-CI comparison and an ideal centralised reference. This is not Das–Moura optimised CIKF.
- **Tests:** Focused baseline tests: 9 passed. Full AeroNet2 suite after changes: 71 passed, 1 skipped. Tests cover symmetric doubly stochastic Metropolis weights, the scalar Carli two-stage equation, recovery of the central scalar update under complete consensus, deterministic network traffic and event-CI budget/accounting.
- **Campaign:** Development seeds 8000–8009; fixed confirmation seeds 8100–8109; precision extension seeds 8110–8120. Five methods, one six-agent ring configuration, 180 steps, 40-step burn-in, 10% link loss and 1–3 step delay. Final confirmation/extension contains 105 trial summaries and 113,400 time-aligned agent traces. Same-seed methods share truth and sensor data hashes.
- **Results:** Fixed ten-seed confirmation RMSE difference for one-round consensus versus local was +0.11880 [0.08263, 0.14943], Holm-adjusted p=0.01215 across three comparisons. Eleven additional seeds were added after the ten-seed interval missed its predeclared precision width; pooled 21-seed results are descriptive, and pooled p-values are nominal. Pooled consensus RMSE was 1.09435 versus local 0.97890; it sent 2,160 packets / 276,480 bytes per trial versus 120 / 15,360 periodic-CI and 53.6 / 6,863 event-CI. Periodic and event-CI outputs matched local-only to floating-point round-off in this condition.
- **Independent validation:** Separate NumPy analysis from raw traces passed across 105 trials and 113,400 traces; maximum metric delta was 1.33e-15 NEES. Eight source-data checksum entries passed. A persistent two-seed replay reproduced ten method rows and 10,800 traces exactly, excluding execution timing.
- **Raw outputs:** `aeronet2/results/consensus_baseline/confirmation_20261216/` and `confirmation_continuation_20261216/`; pilot and selected-seed replay are separately retained. Report and figures are under the confirmation directory. Failure attempts are preserved under `pilot_20261216/` and `pilot_traces_20261216/` with failure records.
- **Limitations:** One fleet size, topology, sensor condition and delay/loss regime. Consensus covariance is a mixture approximation; its NEES is not calibrated. No heterogeneity or robustness campaign is claimed complete. Timing numbers are descriptive single-machine wall time.
- **Record:** ASJ
- **Preserved implementation failures:** The first event-CI repeatability assertion included non-deterministic wall time; it was changed to compare only deterministic metrics. The first pilot serializer rejected NaN latency and the first full trace writer had a centralised-reference axis mismatch. Both failed output folders remain with failure records; corrected runs are separate. The initial test failure is retained in FR-CONS-03.
- **Provenance defect:** The original benchmark-run metadata omitted hashes for imported modules and dirty-tree state. This was found after experiments. The exact limitation is in `confirmation_20261216/SOURCE_PROVENANCE_NOTE.md`; the runner now records eight source hashes and the dirty-tree flag. The separate two-seed source-hashed replay exactly reproduced all metrics and traces, but cannot retroactively fingerprint all 21-seed source state.
- **Source-hashed replay command:** `PYTHONPATH=src /tmp/aeronet-cdia-venv/bin/python experiments/run_consensus_benchmark.py --output results/consensus_baseline/reproduction_source_audited_20261216 --seed-start 8102 --seeds 2 --agents 6 --steps 180`.

## [DATE: 2026-12-16] Consensus baseline robustness and independent validation

- **Objective:** Probe the five-method published-baseline comparison across link loss, delay, sensing heterogeneity and graph topology; independently recompute data metrics.
- **Preservation:** Existing run outputs were left intact. The initial robustness implementation used the existing local Kalman recursion; its six condition folders remain. A separate audited set was generated after separating the consensus baseline's local recursion. Prior implementations and execution registers were backed up and SHA-256 verified in `aeronet2/backups/2026-12-16-before-independent-kf/`, `aeronet2/backups/2026-12-16-before-robustness-summary/`, `aeronet2/backups/2026-12-16-before-consensus-protocol-update/` and `docs/execution/backups/2026-12-16-before-consensus-robustness-records/`.
- **Independent implementation:** `aeronet2/src/aeronet2/consensus_baseline.py` now performs its own local Kalman prediction, innovation update and Joseph covariance update before consensus. Ten focused tests passed, including a stepwise comparison to established measurement equations over three heterogeneous sensors at `1e-12` tolerance. Full suite: 72 passed, 1 skipped. `py_compile` passed for the estimator and experiment scripts.
- **Campaign:** Six conditions × 21 paired seeds × five methods = 630 trials; 680,400 state traces and 136,080 input records. Conditions: no loss/fixed one-step delay, 30% random loss, 1–5 step delay, heterogeneous anisotropic sensors, line graph and complete graph. All methods share exact truth and observation arrays within each condition and seed.
- **Results:** Consensus/local RMSE difference was −14.9% with ideal links, +21.3% at 30% loss, +35.1% at longer delay, −14.2% with heterogeneous sensors, +9.3% on a line and +5.8% on a complete graph. Holm-adjusted paired t comparisons cover 24 exploratory contrasts; no confirmatory interpretation is made. Consensus traffic was 1,800 packets per line trial, 2,160 per ring trial and 5,400 per complete-graph trial.
- **Independent validation:** Each condition passed checksum, input-hash reconstruction and independent trace metric calculation. Across all conditions, maximum discrepancies were 2.22e-16 RMSE, 2.78e-17 signed bias and 8.89e-16 NEES. Results are simulated shared-target estimation data, not aircraft or physical measurements.
- **Figure and report:** F-CONS-02 (PNG/SVG/PDF), `ROBUSTNESS_EXTENSION_REPORT.md`, condition summaries and paired contrasts are in `aeronet2/results/consensus_baseline/robustness_audited_summary_20261216_v2/`. Six raw audited campaign folders are `robustness_{ideal_links,high_loss,long_delay,heterogeneous_sensors,line_topology,complete_topology}_audited_20261216/`.
- **Analysis correction:** The first cross-condition summary treated round-off-level invariant CI results as numerical effects. Its files are retained and marked superseded. Version 2 applies a 1e-10 equivalence threshold and reports these comparisons as numerically invariant.
- **Limitations:** This campaign still has only six agents and a four-state shared target. Burst loss, finite bandwidth, partitions, outage/reconnection, asynchronous/missing/bias observations, dynamics heterogeneity, unseen populations/topologies, ROS/Gazebo and hardware-in-the-loop remain unrun.
- **Record:** ASJ


## [DATE: 2026-12-16] Intermittent radio-outage benchmark

- **Objective:** Test the five-method shared-target estimator comparison with explicit, logged agent radio outages and recovery.
- **Implementation:** Added seeded outage intervals to `aeronet2/src/aeronet2/network.py`, runner options `--outage-rate`, `--outage-min` and `--outage-max`, and a reconstruction test for radio availability. The recorder writes `radio_outages.jsonl`; a test verifies the logged intervals reproduce the network active mask and duration limits.
- **Campaign:** Six agents, ring, 21 paired seeds (8400–8420), 180 steps, 40-step burn-in, 10% directed channel loss, one-to-three-step delay and outage start rate 0.02 with three-to-ten-step durations. Five estimators produced 105 trials, 113,400 state-trace records and 22,680 raw input records; 390 outage intervals were logged.
- **Results:** Local RMSE 0.9828; periodic and event CI 0.9828 to displayed precision; one-round consensus 1.2445; ideal centralised reference 0.4777. Consensus minus local was +0.2617 model units (26.6%), paired interval [+0.2267,+0.2981], exploratory sign-flip p=0.00005 (Holm-adjusted 0.00015 over three contrasts). Consensus averaged 1,929.7 packets and 247,003 bytes sent per trial.
- **Independent reproduction:** `verify_consensus_reproduction.py` recalculated metrics from raw traces without importing estimator or analysis routines. All 13 recursive checksum entries and paired input hashes passed; maximum absolute differences were 2.22e-16 RMSE, 1.39e-17 signed bias and 8.89e-16 NEES.
- **Validation:** Full AeroNet2 suite: 73 passed, 1 skipped. Python compilation passed for the modified network, estimator and experiment modules.
- **Outputs:** `aeronet2/results/consensus_baseline/intermittent_outage_audited_20261216/`; independent verification JSON: `aeronet2/results/consensus_baseline/intermittent_outage_audited_20261216/independent_validation/reproduction_20261216/independent_reproduction.json`.
- **Limitations:** Synthetic radio availability and shared linear-target model only; not aircraft dynamics, physical radio measurements or calibrated consensus covariance. This selected outage condition shows a regression, not method superiority.
- **Record:** ASJ


## [DATE: 2026-12-16] Published Das–Moura CIKF baseline

- **Objective:** Add the exact published Consensus+Innovations Kalman Filter (CIKF) as an independent comparator to the Carli-style baseline and compare under matched ideal connected-network conditions.
- **Publication:** Das and Moura, “Consensus+Innovations Distributed Kalman Filter with Optimized Gains”, IEEE Transactions on Signal Processing, 2016, DOI 10.1109/TSP.2016.2617827. The equation map, assumptions and reproduction commands are in `aeronet2/docs/CIKF_BASELINE_PROTOCOL.md`.
- **Implementation:** Added standalone `aeronet2/src/aeronet2/cikf_baseline.py`. It implements the pseudo-state, consensus and local innovation updates (paper equations 8–24 and 55–63) with gains derived through an independent augmented joint-covariance recursion. It is separate from the Carli-style estimator and AeroNet CI estimator.
- **Numerical tests:** Three focused tests passed. The covariance recursion was compared against 900 independently generated eight-step Monte Carlo trajectories. Tests cover gain dimensions, connected-graph requirement, marginal covariance PSD, packet accounting and estimate error covariance. Python compilation passed.
- **Campaign:** Six methods × 21 paired seeds (8600–8620), six-agent ring, 180 samples, 40-step burn-in, same truth and observations. The channel was lossless; CIKF used synchronous same-sample exchange. The 126 runs produced 136,080 state traces and 22,680 raw input records.
- **Results:** Mean position RMSE: local 0.98840; periodic CI 0.98840; event CI 0.98840; Carli-style one-round consensus 0.83606; Das–Moura CIKF 0.85426; ideal centralised 0.47140. CIKF versus local paired difference −0.13414 [−0.15638, −0.11171], Holm-adjusted p=9.10e−10 across five contrasts. Carli was 0.01820 lower than CIKF; across all 15 pair contrasts the Holm-adjusted p=0.1295. These are exploratory condition-specific results.
- **Communication and timing:** CIKF sent 2,160 4-component pseudo-state packets (103,680 bytes) per run; Carli consensus sent 2,160 state-plus-covariance packets (276,480 bytes). CIKF offline gain design took 0.289 s; its mean online run time was 0.0457 s, excluding design. Other methods’ timing excludes CIKF gain design and is not directly comparable without that cost.
- **Independent verification:** Raw-trace verifier passed all campaign hashes and paired input checks for 126 method trials, 136,080 traces and 22,680 inputs. Max metric differences: 2.22e−16 RMSE, 1.39e−17 x-bias, 6.94e−18 y-bias and 1.78e−15 NEES. Full suite: 76 passed, 1 skipped.
- **Outputs:** `aeronet2/results/consensus_baseline/das_moura_cikf_ideal_ring_20261216/`; analysis and figures are under `analysis_full_pairwise_20261216/`.
- **Limits:** The paper’s 50-agent numerical example and reported 3 dB result were not reproduced. Packet loss, delay, burst failure, bandwidth limits and asynchronous sensing were not tested with CIKF. No aircraft or physical data. The implementation does not establish AeroNet novelty.
- **Record:** ASJ

## [DATE: 2026-12-17] Multi-aircraft failure isolation and theorem checks

- Reproduced seed 4205 in bounded Gazebo runs and retained every failed run under `outputs/flight stability/runs/`.
- Truth-state and estimated-state control passed when CBF, remote fusion and network nodes were disabled. With CBF disabled, network-only passed; restoring the fusion node group failed in estimated-state and truth-state controls. The latest failure has zero remote-state and fused-state records, so CI output itself is not implicated by that run. Fusion-process association is observed; its mechanism remains unresolved.
- Migrated the relative-state sensor executable to C++ and rebuilt the ROS workspace. This alone did not restore stability. The Python MEKF remains and its process CPU use/scheduling effect remains a hypothesis requiring a controlled test.
- Corrected the C++ CSV auditor's carriage-return handling and made wrench validation write a durable failure record. Latest wrench telemetry validation passed for 4,802 samples. C++ auditor build passed.
- Exact AN-T1 boundary and AN-T2 counterexample scripts ran successfully. The discrete-time symbolic/numerical verifier passed 108 cases and wrote `/tmp/aeronet theorem discrete verification 20261217.json`.
- Full commands, run identifiers, limitations and interpretation are recorded in `Flight failure diagnosis 2026-12-17.md`.

**Record:** ASJ
