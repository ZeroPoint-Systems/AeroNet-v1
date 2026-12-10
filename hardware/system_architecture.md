# Proposed hardware architecture

The recovered records propose three separated system roles:

```text
Flight controller ── actuators and flight sensors
        │ telemetry link
Companion computer ── AeroNet estimation and research communications
        │ time-stamped records
Ground-truth system ── independent reference measurements
```

The block diagram is a proposal, not an integrated aircraft. The recovered
avionics specification names an STM32H743 controller, an IMU, a barometer,
wireless and CAN interfaces, and a companion-computer link. The schematic
does not yet show all of those parts or their pin-level connections. See the
[hardware recovery audit](RECOVERED_DESIGN_AUDIT.md) for the BOM/specification
disagreements.

Any eventual flight-critical configuration needs an independently validated
flight controller and failsafe. AeroNet's research estimator and telemetry
must not be required to keep the aircraft airborne. Ground truth must be
measured independently of the swarm estimates. These are design requirements;
they have not been verified on hardware.
