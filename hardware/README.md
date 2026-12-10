# Hardware design records

The repository contains preliminary mechanical and avionics design material
recovered from AeroNet Antigrav. None of it has fabrication, bench-test or
flight-test evidence.

- [`mechanical/aeronet_quad_frame.scad`](mechanical/aeronet_quad_frame.scad)
  describes an X-frame quadrotor with nominal dimensions in millimetres.
- [`pcb/aeronet_flight_companion_pcb.md`](pcb/aeronet_flight_companion_pcb.md)
  records a proposed avionics architecture and stack-up.
- [`pcb/aeronet_companion.kicad_sch`](pcb/aeronet_companion.kicad_sch) is an
  incomplete schematic source; it has no populated symbol library or complete
  pin/net connectivity.
- [`bom/aeronet_bom.csv`](bom/aeronet_bom.csv) lists proposed components but
  is not reconciled with the PCB specification.
- [`system_architecture.md`](system_architecture.md) records the proposed
  separation between flight-critical, research and measurement systems.
- [`RECOVERED_DESIGN_AUDIT.md`](RECOVERED_DESIGN_AUDIT.md) records provenance,
  conflicts and validation limits.

The frame source, BOM, schematic and board specification were copied from
`AeroNet Antigrav/hardware/`. Their SHA-256 digests are in
[`SHA256SUMS`](SHA256SUMS). The source has no Git history. OpenSCAD and KiCad
command-line validation were unavailable during recovery, so no geometry or
electrical-rule check is claimed. These files are not manufacturing data.
