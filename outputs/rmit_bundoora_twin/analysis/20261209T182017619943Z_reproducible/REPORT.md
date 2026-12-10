# RMIT Bundoora campus SITL analysis

**Run:** `20261209T182017619943Z`<br>
**Evidence level:** simulated<br>
**Gazebo:** Sim 8.15.0<br>
**ROS:** Jazzy

The run completed 14.502 s of simulated flight in 74.1 s wall time. Gazebo recorded 2,398 truth rows, 8,237 estimated-state samples, 7,077 rotor-joint samples and 290 camera frames. All seven simulator, bridge and flight-stack processes exited with code zero.

The controller tracked a defined short mission: vertical take-off, a 1.0 m East / 0.5 m North waypoint manoeuvre, then landing. Three-dimensional position tracking RMSE against the controller's smooth reference was 0.026 m. The sensor-fused state estimate had 0.003 m three-dimensional RMSE against linearly time-aligned Gazebo truth. Mean altitude was 1.199 m during 4–6 s; mean waypoint coordinates were (1.015, 0.507) m; mean landing altitude after 13.5 s was 0.054 m.

The scene uses 37 OpenStreetMap building footprints across the mapped East and West campus polygons and 934 road or path visual segments. The ENU origin is the OSM Sports Oval coordinate (-37.679765°, 145.067868°), transformed to EPSG:7855. Terrain is flat; 24 building heights are assumed at 9 m where no mapped height or level count was present.

The first truth-velocity samples contain a large startup transient: 19.94 m/s at t=0, falling below 0.21 m/s by 24 ms; the cause is unresolved. The maximum speed after the first 100 ms is 0.620 m/s. This transient is retained in raw telemetry and should be understood before using startup derivatives.

This is a first geospatial SITL integration, not a high-detail or survey-validated digital twin. It does not include DEM elevation, facade detail, vegetation reconstruction, GNSS reception, a campus surveying mission, a statistically repeated campaign or physical flight validation. OSM feature completeness, building heights without tags and relative geospatial accuracy remain unverified.

## Reproduction

From the project root, choose a new output directory, build the scene, rebuild the archived ROS package, and run the flight:

```bash
python3 robotics/rmit/build_campus_world.py --output outputs/rmit_bundoora_twin/reproduction_world_001
source /opt/ros/jazzy/setup.bash
colcon --log-base /tmp/aeronet_rmit_ros_build/log build --base-paths robotics/aeronet_ros2_ws/src --build-base /tmp/aeronet_rmit_ros_build/build --install-base /tmp/aeronet_rmit_ros_build/install
source /tmp/aeronet_rmit_ros_build/install/setup.bash
AERONET_CAMPUS_WORLD=outputs/rmit_bundoora_twin/reproduction_world_001/rmit_bundoora.sdf AERONET_CONTROLLER=/tmp/aeronet_rmit_ros_build/install/aeronet_flight_control/lib/aeronet_flight_control/se3_flight_controller_node ROS_DOMAIN_ID=92 ROS_LOG_DIR=/tmp/aeronet_rmit_reproduction_logs AERONET_SITL_WALL_TIMEOUT_S=180 python3 robotics/rmit/run_rmit_sitl.py
```

Analyse a completed run with a fresh output directory:

```bash
python3 robotics/rmit/analyse_rmit_sitl.py --run outputs/rmit_bundoora_twin/runs/20261209T182017619943Z --scene outputs/rmit_bundoora_twin/reproduction_world_001 --output outputs/rmit_bundoora_twin/analysis/reproduction_20261209T182017619943Z_001
```

The build script and analysis script refuse to replace a non-empty output directory. Use new output and build/install paths for later reproductions. The raw OpenStreetMap XML extract, generated world, GeoJSON features, mesh assets, raw telemetry, ROS/Gazebo logs, camera recording, manifests, figures and checksum sidecars are retained alongside this report.
