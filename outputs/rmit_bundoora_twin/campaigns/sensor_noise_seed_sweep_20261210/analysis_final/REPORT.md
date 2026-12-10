# RMIT Bundoora sensor-noise seed campaign

The preregistered campaign completed 5 sensor-seed sets for 72.546 s aggregate simulation time and 322.1 s aggregate wall time. All replicate profile criteria passed: **True**.

Only the MoCap, IMU and barometer random-number seeds changed. Vehicle dynamics, controller, world, mission, wind and 2 ms step were held fixed.

| Metric | Mean | Sample SD | Descriptive 95% t interval | Range |
|---|---:|---:|---:|---:|
| Hover mean altitude (m) | 1.20064 | 0.00177 | [1.19843, 1.20284] | [1.19951, 1.20372] |
| Waypoint East mean (m) | 1.01505 | 0.00101 | [1.01380, 1.01630] | [1.01366, 1.01587] |
| Waypoint North mean (m) | 0.50820 | 0.00069 | [0.50735, 0.50906] | [0.50751, 0.50919] |
| Landing mean altitude (m) | 0.04798 | 0.00238 | [0.04503, 0.05094] | [0.04661, 0.05222] |
| 3D tracking RMSE (m) | 0.02625 | 0.00118 | [0.02479, 0.02771] | [0.02533, 0.02814] |
| Time-aligned estimate RMSE (m) | 0.00293 | 0.00017 | [0.00272, 0.00315] | [0.00272, 0.00318] |
| Maximum truth speed after 100 ms (m/s) | 0.61917 | 0.00423 | [0.61391, 0.62442] | [0.61255, 0.62361] |

The 95% intervals use a Student t multiplier with four degrees of freedom. They are descriptive for five runs and do not establish high-confidence tail guarantees. All runs retain the large initial odometry velocity sample; its cause remains unresolved. The world is still a flat-terrain OSM extrusion with assumed building heights. No campus weather, GNSS reception, obstruction-calibrated sensing or physical flight is represented.

Raw telemetry, joint states, camera videos, per-run logs, seed values and manifests remain in the run folders listed in `campaign_state.json`. The protocol and analysis source are retained with the campaign.
