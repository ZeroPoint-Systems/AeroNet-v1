# Multi-aircraft flight-control diagnostic

**Date:** 2026-12-11
**Record:** ASJ
**Evidence level:** simulated; mission failure in all new runs.

## Runs

The fusion-enabled impaired-network run `20261211T122234776285Z` completed
25.024 simulation seconds but all four vehicles reached approximately 0.05 m
altitude by 7 s. It used the ring topology, 10% packet loss, 80 ms latency,
6,000 B/s per link and a 3 s disconnection beginning at 12 s. Four of four
mission success criteria failed.

The CBF ablation `20261211T123101530158Z` used reliable communication and
disabled CBF. It still failed all four mission success criteria; maximum
altitudes were 1.22–1.25 m, followed by ground contact. This rules out the
current CBF feedback as the sole cause of the observed loss of flight.

The integration ablation `20261211T123506073777Z` disabled both CBF and the
relative-sensing/CI nodes, with reliable communication. It also failed the
mission. One vehicle ended at 0.74 m; the remaining vehicles ended near the
ground. The CI processing nodes therefore are not the sole cause of the
flight-control failure. This experiment retained the typed own-state
publisher and network emulator, so it does not isolate all added ROS load.

The two ablation runs each used a 12 s mission and new seeds (4203 and 4204).
Both have raw telemetry, network-event logs, recorded camera frames, MP4
footage, generated PNG/PDF diagnostic figures, metrics and SHA-256 manifests
under `outputs/multi_aircraft_state_fusion/runs/`.

## Observations and next diagnosis

The 4203 logs show attitude rates rising sharply during the transition from
take-off to horizontal translation. For UAV 0, the sampled attitude error
reached approximately 33 degrees at 3.5 s, with measured body rates near
13 rad/s; by 4 s the vehicle had rotated onto the ground. The other vehicles
also show rapid attitude excursions. This is consistent with a flight-control,
actuator mapping, or timing defect; the present data do not distinguish those
causes. The motor-allocation warning alone is not sufficient to identify the
root cause.

A prior run, `outputs/multi_uav/runs/20261210T194431788365Z/`, completed the
same ring-waypoint mission at 14.504 s with all four vehicles within 5 mm of
their goal positions and approximately 1.2 m altitude. Its controller and
estimator source hashes match the verified pre-edit backups for this phase.
The new typed state publisher and expanded ROS graph are among the changed
runtime conditions. A controlled reduction of ROS load and a matched replay
against the prior source set are required before assigning causation.

The newly exposed `enable_remote_fusion` launch argument permits controlled
fusion-node ablations. It defaults to enabled. CBF was disabled only in the
diagnostic ablations above; these runs do not qualify as safety-enabled
mission demonstrations. The complete safety-enabled acceptance test remains
failed. No physical aircraft were flown.
