# Robotics recovery map

`recovery-map.csv` classifies each Python source file recovered from the
canonical robotics tree or Antigrav. It records the original file's SHA-256,
its destination and whether it was retained, improved, recovered or
consolidated. Antigrav has no usable Git history; the original source hashes
provide file-level provenance. The canonical and Antigrav source directories
remain in the verified local preservation archives.

## Canonical AeroNet

The ten Python files under `robotics/` were retained. The campus world builder
and analyses were improved for portable coordinate/resource handling and
correct Odometry frame labels. Motor-response and wind-campaign runners were
retained; their output trees were recovered and re-analysed where possible.
Those campaigns remain separate from the RMIT SITL record.

All of `outputs/rmit_bundoora_twin/` was recovered. This includes the OSM input,
five generated scene revisions, nine completed run folders, two incomplete
attempts, campaign logs and outputs, earlier analyses, and build diagnostics.
The malformed `generated_v4` scene and its failure log were retained. Duplicate
analysis attempts were not used as evidence for the current rerun; the current
analysis is in `outputs/rmit_bundoora_twin/analysis/` and the current campaign
summary is in its `analysis_reverified_20261210_v2/` directory.

## Antigrav

The complete `aeronet_flight_control` ROS package was recovered: CMake and
package metadata, airframe configuration, launch file, environment hook, four
sensor/estimator nodes, SE(3) controller and URDF. The Gazebo bridge configs,
multi-UAV world, detailed model builder, relay runner, telemetry alignment
utility and closed-loop SITL runner were also recovered. The dated Gazebo
backups are preserved under `gazebo/backups/2026-12-09/`.

The Antigrav `gazebo/run_integrity.py` is byte-identical to the canonical
`rmit/run_integrity.py`; the single canonical helper is retained. Redundant
world/config aliases were not copied where the same file is retained in the
`worlds/` or `config/` directory. Generated Python bytecode was excluded. A
workstation-specific controller path in the dated backup was replaced with a
neutral path; its original source hash remains in the CSV.

## Open validation

The ROS sources compile syntactically as Python, but ROS/Gazebo are not
installed in the current execution environment. The retained earlier logs
record a Jazzy package build and Harmonic SITL runs. The newly portable campus
mesh resource layout passed XML and file-reference checks but still needs a
Gazebo launch. The multi-UAV controller and relay remain unexecuted prototypes.

ASJ
