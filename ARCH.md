# ARCH.md — ROSMC Architecture

Scope: PCB architecture and the hardware/software boundary. Firmware itself is out of scope.

---

## 1. System context

```
ROS 2 host (Raspberry Pi / PC): Nav2, ros2_control, odometry
        │  DDS
micro-ROS agent
        │  USB-CDC serial  or  Wi-Fi UDP
ROSMC board (ESP32-S3, micro-ROS client)
        ├─ 2× brushed DC motors + 2× quadrature encoders
        ├─ IMU, battery voltage, motor current
        └─ hardware safety interlock (E-stop + watchdog + enable)
```

Software split (informational, drives hardware needs):
- MCU: 1 kHz-class per-wheel velocity loop, PWM, encoder counting, sensor sampling, micro-ROS client.
- Host: odometry, `ros2_control`, navigation.
- Expected ROS interface: wheel-velocity commands in; wheel ticks, `imu/data_raw`, `battery_state`,
  `motor_status` (current, faults) out.

## 2. Block diagram

```mermaid
flowchart LR
  BAT[/Battery 12-24 V/] --> PIN[power_input]
  PIN -- VMOTOR --> M1[motor_channel M1]
  PIN -- VMOTOR --> M2[motor_channel M2]
  PIN -- VMOTOR --> LP[logic_power]
  USB[/USB-C VBUS/] --> LP
  LP -- 5V_SYS, 3V3 --> MCU[mcu_comms]
  LP -- 3V3 --> SEN[sensors]
  LP -- 3V3 --> SAF[safety]
  HOST[/Host computer/] <-- USB or Wi-Fi --> MCU
  MCU <-- PWM DIR ENC ISENSE nFAULT --> M1
  MCU <-- PWM DIR ENC ISENSE nFAULT --> M2
  MCU <-- I2C IMU_INT VBAT_ADC --> SEN
  MCU <-- GPIO UART I2C --> EXP[expansion]
  MCU <-- MCU_EN WDI ESTOP_OK WDOG_OK --> SAF
  ES[/E-stop NC/] --> SAF
  SAF -- EN_GATED --> M1
  SAF -- EN_GATED --> M2
```

## 3. Hierarchical schematic structure (KiCad 10.0.0)

| Sheet file | Instance(s) | Page # | Ref-des range | Owns (single owner) |
|---|---|---|---|---|
| `rosmc.kicad_sch` (root) | — | 1 | none | Sheet symbols and wiring only |
| `power_input.kicad_sch` | `PWR_IN` | 2 | 2xx | Input connector, fuse, reverse-polarity, TVS, `VMOTOR` bulk caps (the battery-voltage divider is owned by `sensors`) |
| `logic_power.kicad_sch` | `LOGIC_PWR` | 3 | 3xx | 5 V buck, 3V3 regulator, USB/buck OR-ing, power LED |
| `mcu_comms.kicad_sch` | `MCU` | 4 | 4xx | ESP32-S3 module, USB-C, ESD, EN/BOOT, decoupling, I2C pull-ups, status LED |
| `motor_channel.kicad_sch` | `M1` | 5 | 5xx | Driver, current sense, `nFAULT` pull-up, motor terminal, encoder connector + input buffer |
| `motor_channel.kicad_sch` | `M2` | 6 | 6xx | (same file as M1) |
| `sensors.kicad_sch` | `SENSORS` | 7 | 7xx | IMU, battery-voltage divider and filter |
| `safety.kicad_sch` | `SAFETY` | 8 | 8xx | E-stop input, watchdog, AND gate, fault LED |
| `expansion.kicad_sch` | `EXPANSION` | 9 | 9xx | Qwiic I2C connector, UART header, GPIO header, mounting holes, fiducials, test points not owned elsewhere |

Ownership rule: **a function exists in exactly one sheet.** Examples: motor current sensing is only in
`motor_channel`; battery sensing only in `sensors`; I2C pull-ups only in `mcu_comms`; the E-stop only in `safety`.

## 4. Power tree

```
VIN_RAW (XT60) → fuse → reverse-polarity MOSFET → TVS/bulk → VMOTOR (9–28 V)
VMOTOR ─┬─ motor_channel M1 (VM)
        ├─ motor_channel M2 (VM)
        ├─ buck → 5V_SYS
        └─ sensors divider → VBAT_ADC
VBUS (USB) ─ OR-ing ─┐
buck output ─ OR-ing ─┴→ 5V_SYS ─┬─ 3V3 regulator → 3V3
                                  ├─ encoder VCC (jumper-selectable 5V_SYS)
                                  └─ expansion 5V (if populated)
3V3 → ESP32-S3, IMU, safety logic, encoder buffers, pull-ups, LEDs
```

Rules: `GND` is a single net on all layers (one plane, no split). Motor-return and logic currents are kept
apart by **placement and pour shapes**, not by splitting the plane (see §7).

## 5. Interface contract (signal names are normative)

Names at the **root sheet**. Inside `motor_channel` the `M1_`/`M2_` prefix is removed.

### 5.1 Power
| Net | Type | Source → Loads |
|---|---|---|
| `GND` | global power | all |
| `3V3` | global power | `logic_power` → all logic |
| `5V_SYS` | global power | `logic_power` → 3V3 reg, encoder VCC option, expansion |
| `VMOTOR` | hierarchical pin | `power_input` → `motor_channel`×2, `logic_power`, `sensors` |

### 5.2 MCU ↔ motor channel (per channel x = 1, 2)
| Root net | Dir (from MCU) | Description |
|---|---|---|
| `Mx_PWM` | out | PWM / enable input to driver (mode per datasheet) |
| `Mx_DIR` | out | Direction / phase input |
| `Mx_ENCA`, `Mx_ENCB` | in | Buffered encoder A/B, 3.3 V logic |
| `Mx_ISENSE` | in (ADC1) | Filtered current-sense voltage |
| `Mx_nFAULT` | in | Driver fault, open-drain, active low |

### 5.3 Safety
| Net | Dir | Description |
|---|---|---|
| `MCU_EN` | MCU → safety | Firmware enable (pull-down on this net) |
| `WDI` | MCU → safety | Watchdog kick |
| `ESTOP_OK` | safety → MCU | High = E-stop closed |
| `WDOG_OK` | safety → MCU | High = watchdog healthy |
| `EN_GATED` | safety → `motor_channel`×2 | Driver enable (to nSLEEP or equivalent) |
| `ESTOP_P`, `ESTOP_N` | connector | External NC contact (local to `safety`) |

### 5.4 Sensors and expansion
| Net | Dir | Description |
|---|---|---|
| `I2C_SDA`, `I2C_SCL` | MCU ↔ sensors, expansion | Shared bus, pull-ups in `mcu_comms` |
| `IMU_INT` | sensors → MCU | IMU interrupt |
| `VBAT_ADC` | sensors → MCU (ADC1) | Scaled battery voltage |
| `EXP_TX`, `EXP_RX` | MCU ↔ expansion | UART |
| `EXP_IO1`…`EXP_IO6` | MCU ↔ expansion | Spare GPIO/ADC |
| `LED_STATUS` | MCU → LED | User/status LED (in `mcu_comms`) |
| `LED_PWR`, `LED_FAULT` | local | Hardware-driven LEDs (`logic_power`, `safety`) |

MCU pin assignments are documented in `docs/pinmap.md` (a Phase 2 deliverable).

## 6. Safety interlock logic

```
EN_GATED = MCU_EN AND ESTOP_OK AND WDOG_OK
```
- Power-up: `MCU_EN` low (pull-down) → drivers disabled.
- E-stop opens or cable breaks → `ESTOP_OK` low → disabled within one logic delay.
- Watchdog not kicked within timeout → `WDOG_OK` low → disabled.
- Recovery: signals must all be high **and** firmware re-asserts `MCU_EN`.
- Not safety-rated. The drivers are disabled, VM is not disconnected.

## 7. PCB architecture

### 7.1 Stack-up (4-layer, 1.6 mm)
| Layer | Use |
|---|---|
| L1 Top | Components; signals; motor power pours and short high-current routes |
| L2 | Solid `GND` plane (no splits) |
| L3 | Power: `VMOTOR` pour (west side), `5V_SYS` and `3V3` pours (center/east) |
| L4 Bottom | Signals, `GND` pour, a few low-profile parts only if needed |

### 7.2 Floorplan (landscape 90 × 70 mm; target, adjust with reasoning)
```
 N edge:        [ ESP32 antenna overhang / keep-out ]
 W edge: M1/M2 motor terminals + encoder connectors     E edge: expansion headers, Qwiic
 SW:     XT60 power in, bulk caps, buck                 
 S edge: USB-C (center), E-stop terminal (SW/S)
 Center: MCU            West-center: M1/M2 drivers      East-center: IMU (away from drivers)
```
Zones, left to right: **power & motors → logic & MCU → sensors & expansion**.

### 7.3 Layout rules (normative summary)
1. Driver power copper (`VMOTOR`, motor outputs) stays on the west zone; logic ground return does not run through it.
2. Bulk and ceramic caps sit within a few mm of each driver's VM/GND pins, with short wide loops.
3. Current-sense resistor and filter close to the driver; `ISENSE` routed as a short, quiet trace over L2 `GND`.
4. Encoder lines are routed away from motor outputs and PWM, referenced to L2 `GND`.
5. Antenna keep-out on all layers; no `GND` pour under or near the antenna region as the module datasheet requires.
6. USB D+/D−: 90 Ω differential, matched length, short, no stubs; ESD device at the connector.
7. IMU: near the board center / a mounting hole, not under or beside driver power copper, no high-current traces nearby.
8. Thermal vias under driver exposed pads, stitched to L2 and L4.
9. Test points on a grid or edge reachable with probes, labeled on silkscreen.

## 8. Modularity and reuse
- `motor_channel` is reused twice; adding a third channel (future) means a third sheet symbol and MCU pins.
- Each sheet's ports are listed in its title block and in `BLOCKS.md`; changes to ports need a `docs/decisions.md` entry.
- Optional: store `motor_channel` and the power sheets as KiCad design blocks for reuse (verify the feature in 10.0.0).

## 9. Build and verification architecture

```
hardware/*.kicad_*  ──kicad-cli──► ERC / DRC reports ─► docs/test_results
                    ──kicad-cli──► Gerber, drill, pos, BOM, PDF, STEP ─► out/release
tools/*.py          ──► structural checks (hierarchy, nets, BOM, ref-des)
```
All checks run from the repo root and are scripted (`AGENTS.md §7`, `TESTS.md`).
