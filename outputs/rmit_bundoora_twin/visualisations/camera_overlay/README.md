# Instrumented single-camera simulation recording

This package is derived from the retained Gazebo run
`20261210T175933500706Z`. The original recording and telemetry are unchanged.

`gazebo_flight_instrumented.mp4` has 288 frames at the original 20 frames/s.
`frame_telemetry.csv` has one record for each frame, using the recorded camera
simulation time. Independently timestamped truth, estimate and motor streams
are linearly interpolated; duplicate telemetry timestamps are averaged first.
The first frame precedes the first estimator sample, so its estimator fields
are empty and the overlay marks the state unavailable.

The frame screenshots are selected from the generated recording. `manifest.json`
records source and output SHA-256 values, timestamp handling, collapsed sample
counts and limitations. The run is a short simulated quadrotor flight with one
fixed camera. Distant building silhouettes do not establish campus-scale
navigation; this is not physical flight evidence and contains no network
telemetry. The `figures/` subdirectory contains altitude tracking, horizontal
trajectory, position error, estimated speed and rotor-speed plots in PNG and
SVG. Its `figure_manifest.json` hashes the source CSV, generator and exports.

Regenerate with:

```sh
python3 analysis/render_sitl_overlay.py \
  outputs/rmit_bundoora_twin/runs/20261210T175933500706Z \
  outputs/rmit_bundoora_twin/visualisations/camera_overlay
```
