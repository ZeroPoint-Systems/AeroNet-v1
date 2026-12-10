# Simulation records

New runs belong in `outputs/<campaign>/<run-id>/`. Keep the configuration and manifest with each run; place unchanged telemetry in `data/`, derived tables in `analysis/`, images in `figures/`, video in `video/`, and captured process output in `logs/`. `SHA256SUMS` files cover retained files in their run directory. Do not replace an existing run.

## Recovered campaign sets

- `gazebo_single_uav/` — 23 dated directories: 17 runs with manifests, telemetry and recordings, and six earlier incomplete attempts retained as logs. The manifests label completed runs as simulated. Two source snapshots preserve the runner and world whose hashes match the final two run manifests; earlier runner revisions are not all available.
- `gazebo_multi_uav_4agent/` — four agent traces, a rendered frame, a recording and summary metrics from a Gazebo simulation.
- `campaign_c_heterogeneous_4agent/` and `campaign_d_blackout_degradation/` — configuration, telemetry, plots and recordings from software simulations.
- `campaign_e_track_c_boundary/`, `campaign_f_population_scaling/` and `cross_sim_validation/` — retained summary JSON only. Their raw trial data and exact generating source were not present in the recovered directory.
- `antigrav_visualisations/` — recovered PDF, PNG, SVG and GIF outputs, result summaries and the historical Python source snapshot; see its `PROVENANCE.md`.
- `rmit_bundoora_twin/` — campus SITL runs and sensor-seed campaign; see its `PROVENANCE.md`.
- `gazebo_motor_response/` and `quadrotor_physics_campaign/` — controlled rotor response and wind/timestep campaigns.
- `motor_characterisation/` — Python comparison of the actuator update against the same first-order filter equation; it did not launch Gazebo.
- `theorem_verification/` — symbolic, numerical and archived theorem-code checks.

The Antigrav run manifests originally contained workstation paths. Those were replaced with repository-relative paths or build-prefix markers; telemetry and recordings were not changed. Build executables are not included. Check each campaign report for unresolved issues and the evidence level.
