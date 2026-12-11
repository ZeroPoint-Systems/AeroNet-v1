# Multi-aircraft implementation checklist

**Date:** 2026-12-11  
**Record:** ASJ

- [x] Read the complete master mandate and inspect both authorised repositories.
- [x] Verify the pushed ROS 2 Jazzy/Gazebo Harmonic environment milestone.
- [x] Define typed state semantics and message-level invariants.
- [x] Implement same-target remote state tracking and asynchronous CI fusion.
- [x] Wire and execute own-state, relative-observation, remote-state and same-target fusion pathways in a ROS/Gazebo mission; preserve the mission failure.
- [ ] Execute degraded-network multi-aircraft missions with repeat seeds and preserve raw records.
- [ ] Resolve the flight-control/actuator instability before the safety-enabled mission acceptance test.
- [ ] Assess aircraft dynamics, theorem applicability and mission-level statistical evidence.

The current source architecture broadcasts each vehicle's own state. Such
packets remain remote-vehicle states at the receiver; they are not estimates of
the receiver's own state. The CI pathway under implementation therefore keys
all inputs by target vehicle and rejects incompatible frames or time stamps.
