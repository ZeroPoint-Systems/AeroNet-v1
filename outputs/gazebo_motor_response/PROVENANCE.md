# Gazebo motor-response record provenance

This record contains three controlled motor-step and closed-loop capture runs,
their failed attempts and logs, source snapshots, camera/video output, and
analyses. The 9 December 2026 experiment report describes the final run and
successful reproduction. All eleven source-tree checksum sidecars verified
before recovery. Captured executable/build logs contain process-environment
details that were redacted where they exposed credentials, user identity or
machine-local roots. Bytecode caches were excluded from the public source
snapshot. CSV line endings were normalised without changing numeric values;
all SHA-256 sidecars were regenerated after these edits.

The source snapshot is retained to identify the code used for the recorded
runs. Of 44 non-bytecode source files, 33 match current repository files, eight
differ (historical aerospace/controller/test revisions), and three are exact
aliases retained inside the self-contained snapshot. The current `aerospace`
files remain the maintained implementation; they were not replaced by older
snapshot versions. The aliases are omitted from the top-level `robotics/`
tree, while the frozen snapshot keeps its own direct runner dependencies.

The controlled step recorded 541 joint-state samples for four distinct rotor
profiles. The current analysis script was rerun from those records. Its zero
offset model/joint RMSE ranges from 7.92 to 13.42 rad/s. A 2–3 ms offset fitted
on the same traces reduces those residuals; this is a diagnostic fit, not an
independent transport-delay measurement. The closed-loop record contains 6,802
raw joint rows; 6,800 samples per rotor fall in the comparison window, with
4.69–4.74 rad/s model/joint RMSE. These are simulated comparisons, not motor
calibration or physical flight evidence.

Original run-time source hashes remain in the manifests. Paths are normalised
to repository-relative names, and `published_*_sha256` fields identify the
matching public source files where available. External ROS executables remain
identified by their recorded hashes but are not included in the repository.

ASJ
