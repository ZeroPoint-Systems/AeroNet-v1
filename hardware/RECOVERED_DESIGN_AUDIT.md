# Recovered hardware design audit

## Provenance

Four files absent from the published hardware tree were recovered from
`AeroNet Antigrav/hardware/` on 2026-12-10. Antigrav has no usable Git history.
The recovered files are retained at their functional locations and match the
source bytes; SHA-256 digests are in `hardware/SHA256SUMS`.

## Review findings

| Artifact | Recovered content | Finding |
|---|---|---|
| `mechanical/aeronet_quad_frame.scad` | Parametric four-arm frame, plates, motor and propeller markers, skids | Source geometry only. OpenSCAD rendering, dimensions, assembly, materials and structural properties were not validated. |
| `pcb/aeronet_flight_companion_pcb.md` | Proposed 4-layer, 45 mm avionics board and subsystem list | Calls the specification complete, but the recovered schematic does not implement the listed architecture. Treat as a concept note. |
| `pcb/aeronet_companion.kicad_sch` | KiCad S-expression with six symbol instances and four wire segments | `lib_symbols` is empty; there are no pin numbers, labels, power symbols, nets or complete design rules. Not a fabrication-ready schematic. KiCad CLI validation was unavailable. |
| `bom/aeronet_bom.csv` | MCU, sensors, regulators, motors, ESC, battery and harness entries | Proposed list only. It conflicts with the board note and schematic on regulator parts, reference designators and omitted wireless/CAN components. |

## Reconciliation defects

- The board note specifies a TPS54302 buck and TPS7A2033 LDO. The BOM lists
  TPS54331 and MIC5504-3.3YM5. The schematic contains a TPS54331 symbol but no
  LDO symbol.
- The board note assigns U4/U5/U6 to wireless, CAN and power roles; the BOM
  assigns U4 to the buck and U5 to the LDO, with no ESP32-S3 or CAN transceiver
  entry. The schematic has no wireless or CAN device.
- Board connectors J1/J2 are described as ESC and companion links in the BOM,
  but the schematic labels them as a four-channel DShot connector and UART.
- No PCB layout file, routed traces, stack-up calculation, power budget,
  thermal analysis, signal-integrity analysis, assembly drawing or fabrication
  outputs were present.

## Status and next validation

These are recovered, unvalidated design records. No PCB or frame is recorded
as fabricated; no bench or flight test is recorded. Before using them for
hardware, reconcile the architecture, schematic and BOM, complete the
electrical design, run ERC/DRC and mechanical checks, review component data
sheets, then document bench tests. No component has been silently selected to
resolve the conflicting source documents.
