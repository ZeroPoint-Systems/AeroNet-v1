# AeroNet Flight Companion & Swarm Telemetry PCB Specification

**Board:** `AeroNet-FC-Rev1` (4-layer FR-4, 45 mm x 45 mm, 30.5 mm x 30.5 mm M3 mounting pattern)
**Status:** Design specification complete (unfabricated; intended for future hardware validation).

## 1. Subsystem Architecture & Bill of Materials (BOM)
1. **Flight MCU (`U1`):** `STM32H743VIT6` (480 MHz Cortex-M7, 2 MB Flash, 1 MB RAM, hardware FPU) for 1 kHz $SE(3)$ geometric control and RLS parameter estimation.
2. **Inertial Measurement Unit (`U2`):** `TDK InvenSense ICM-42688-P` (SPI @ 24 MHz, low-noise 6-axis gyro/accel, hardware anti-aliasing filter) mounted at board centre with keep-out isolation.
3. **Barometer (`U3`):** `Bosch BMP390` (I2C) for altitude hold redundancy.
4. **Swarm Mesh & Companion Link (`J1`, `U4`):** `ESP32-S3-WROOM-1` (UART/SPI @ 4 Mbps) for IEEE 802.11s / ESP-NOW inter-agent state broadcast + `TI SN65HVD230` CAN-FD transceiver (`J2`) for companion computer (`Jetson/RPi`).
5. **Actuator Outputs (`J3`–`J6`):** 4x DShot600 / 400 Hz PWM ESC signal headers with 100 ohm series damping resistors and TVS ESD protection (`PRTR5V0U2X`).
6. **Power Tree (`U5`, `U6`):** 4S–6S LiPo VBAT input $\to$ `TI TPS54302` 5.0 V 3 A synchronous buck $\to$ `TI TPS7A2033` ultra-low-noise 3.3 V LDO dedicated to `ICM-42688-P` analog/core rails.

## 2. Layer Stackup & Design Rules
- **L1 (Top):** High-speed SPI/DShot signals, MCU, IMU, RF keep-out.
- **L2 (Inner 1):** Solid uninterrupted GND plane.
- **L3 (Inner 2):** Split 3.3 V_ANA, 3.3 V_DIG, and 5 V power planes.
- **L4 (Bottom):** Power regulation (`U5`), CAN transceiver, bulk decoupling (`100 uF` + `0.1 uF` X7R).
- **Trace Geometry:** 50 ohm single-ended impedance, 6 mil min trace/space, 0.3 mm vias.
