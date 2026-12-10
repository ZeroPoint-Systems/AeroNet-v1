# RMIT Bundoora SITL record provenance

This dataset was recovered from the canonical AeroNet working tree. It
contains the retained OpenStreetMap extract, five generated scene revisions,
raw telemetry and camera outputs, nine completed run manifests, two
incomplete attempts, process logs, analyses, and a five-replicate sensor-seed
campaign. Run-level `SHA256SUMS` files cover the files in their respective
run directories. The recorded OSM attribution and ODbL notice are in
[`source/README.md`](source/README.md).

Before publication, workstation-specific absolute paths were converted to
repository-relative paths in manifests and logs. Absolute mesh references
were changed to `model://campus/meshes/...`; matching Gazebo model resource
directories were added beside each retained generated world. Credential-like
values in captured environment logs were redacted. The telemetry CSVs,
camera-frame records, videos and mesh geometry were not altered. The telemetry
header was corrected from `truth_v*_world_mps` to `truth_v*_body_mps`: the
Gazebo Odometry publisher sets `child_frame_id` to `base_link`, so its twist is
body-frame velocity. Numeric samples are unchanged. SHA-256 sidecars were
regenerated after these metadata and credential edits. The original
pre-recovery directory remains preserved in the verified local source archive.

The full campaign has five sensor-seed replicates and approximately 72.5 s of
aggregate simulated time. All recorded processes exited with code zero and
all five runs met their declared profile limits. This is simulated evidence
only. The startup velocity transient is unresolved, building heights are
partly assumed, and neither the model nor the geospatial scene has physical
or survey validation. Two earlier attempts without run manifests remain in
the record and are not counted among the nine completed runs.

The archived runs record ROS 2 Jazzy and Gazebo Sim 8.15.0. The current
execution environment lacks ROS and Gazebo, so the recovered source and the
portable mesh-resource change could not be rebuilt or launched here. The
earlier build and run logs are retained as source evidence, not as a claim that
the current checkout has been independently rerun. The OSM-to-world builder
was rerun from the retained XML extract and the RMIT run analysis was rerun
from the retained telemetry; those new artefacts are in `rebuild_check_20261210/`
and `analysis/` respectively. XML and mesh-path checks passed, but Gazebo
resource loading remains pending.

ASJ

A supplementary bridge log in `campaigns/sensor_noise_seed_sweep_20261210/recovered_process_logs/` differs from the run's recorded bridge log and is retained as separate process evidence. `diagnostics/recovered_frame4.png` is an additional Gazebo camera image; its relation to the archived flight video is unverified and it was not used in the analysis.
