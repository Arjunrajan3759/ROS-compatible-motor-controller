# SPECS.md — ROSMC Requirements

Project: ROSMC — ROS-compatible dual brushed-DC motor controller (micro-ROS target)
Board revision: A1 · EDA: KiCad 10.0.0 · Scope: hardware only (firmware excluded)

Requirement IDs are stable. `[M]` = mandatory, `[S]` = should (deviate only with a logged reason).
Part numbers are **recommended**; Codex must verify them (see `AGENTS.md §1`).

---

## 1. Purpose

A single PCB that acts as the real-time hardware layer of a ROS 2 robot. A micro-ROS client on an ESP32-S3 receives
wheel commands from a host computer, runs closed-loop motor control, and publishes encoder, IMU, battery and fault
data. The board must protect itself and the motors from firmware failure, link loss, and an opened E-stop,
without relying on firmware.

## 2. Functional requirements

| ID | Req | Pri |
|---|---|---|
| REQ-FUN-001 | Drive **2 independent brushed DC motors** with PWM speed and direction control. | M |
| REQ-FUN-002 | Read **2 quadrature encoders** (A/B), one per motor. | M |
| REQ-FUN-003 | Measure **motor current** per channel and report it to the MCU ADC. | M |
| REQ-FUN-004 | Report per-channel **driver fault** (`nFAULT`) to the MCU. | M |
| REQ-FUN-005 | Measure **battery voltage** (`VBAT_ADC`). | M |
| REQ-FUN-006 | Provide a **6-axis IMU** (accelerometer + gyro) on I2C with an interrupt line. | M |
| REQ-FUN-007 | Connect to a host over **USB-C** (native ESP32-S3 USB) and support Wi-Fi (module antenna). | M |
| REQ-FUN-008 | Flash and debug the MCU over USB only (no external programmer needed). | M |
| REQ-FUN-009 | A **hardware enable-gating path** disables both motor drivers when any of: E-stop open, watchdog timeout, firmware enable low. Independent of firmware. | M |
| REQ-FUN-010 | MCU can read E-stop state and watchdog state. | M |
| REQ-FUN-011 | Board must be **operable from USB alone** (logic powered, motors unpowered) for programming and bench work. | M |
| REQ-FUN-012 | Provide an **expansion** I2C connector (Qwiic/STEMMA-QT style, 3V3), a UART header, and spare GPIO/ADC pins. | M |
| REQ-FUN-013 | Provide status LEDs: power, user/status, and hardware fault (E-stop/watchdog). | M |
| REQ-FUN-014 | Motors must remain disabled at power-up until the firmware explicitly enables them (default-off). | M |

## 3. Electrical requirements

### 3.1 Power input
| ID | Req | Pri |
|---|---|---|
| REQ-ELE-001 | Nominal input **12–24 V DC** (3S–6S LiPo, lead-acid, bench supply). Operating range **9–28 V**. | M |
| REQ-ELE-002 | Reverse-polarity protection on `VIN_RAW` (P-MOSFET ideal-diode style recommended). | M |
| REQ-ELE-003 | Overcurrent protection: resettable fuse or fuse sized for ≥ 6.5 A continuous total load, ≤ 10 A. | M |
| REQ-ELE-004 | Transient protection: TVS with working voltage ≥ 28 V (e.g., SMBJ28A-class, verify clamp vs. driver 37 V rating). | M |
| REQ-ELE-005 | Bulk capacitance on `VMOTOR`: ≥ 220 µF electrolytic (rated ≥ 35 V) plus ≥ 2× 10 µF ceramic (rated ≥ 50 V) near each driver. | M |
| REQ-ELE-006 | Power input connector: PCB-mount XT60 (or footprint-compatible screw terminal option, one populated). | S |

### 3.2 Logic power
| ID | Req | Pri |
|---|---|---|
| REQ-ELE-010 | `5V_SYS` from a wide-input buck (≥ 32 V input, ≥ 2 A), 5.0 V ±5 %. Recommended: AP63205 or equivalent. | M |
| REQ-ELE-011 | `3V3` regulator from `5V_SYS`, 3.3 V ±3 %, ≥ 1 A capability (peak Wi-Fi bursts). LDO allowed only if worst-case dissipation ≤ 0.6 W (calculation in `docs/power_budget.md`); otherwise a small buck. | M |
| REQ-ELE-012 | USB `VBUS` and the buck output are OR-ed into `5V_SYS` with no back-feed into either source. | M |
| REQ-ELE-013 | In USB-only mode the total `5V_SYS` load budget is ≤ 500 mA (USB 2.0 default). The power budget must show this holds with encoders unplugged and expansion unloaded. | M |
| REQ-ELE-014 | Power-good / power LED: `LED_PWR` lit when `3V3` is present. | M |

### 3.3 Motor channels (×2, identical)
| ID | Req | Pri |
|---|---|---|
| REQ-ELE-020 | Integrated H-bridge driver per channel. Recommended **DRV8874** (verify: VM range, continuous/peak current, control modes, IPROPI scaling, ILIM, nFAULT behavior). | M |
| REQ-ELE-021 | Target **3 A continuous, 6 A peak** per channel, subject to thermal design. Document the thermal estimate. | M |
| REQ-ELE-022 | PWM frequency range supported by hardware: 1–50 kHz (target 20 kHz). | M |
| REQ-ELE-023 | Driver current-regulation limit (ILIM) set by resistor to ≈ 4 A (adjustable by footprint option). | S |
| REQ-ELE-024 | Current-sense output (IPROPI) converted by a resistor to a voltage with full-scale (peak current) ≤ 3.0 V at the MCU pin, plus RC filter (fc ≈ 1–5 kHz). | M |
| REQ-ELE-025 | `nFAULT` is open-drain with a 3V3 pull-up in the channel block. | M |
| REQ-ELE-026 | Driver sleep/enable pin driven by `EN_GATED` (from Safety). Pin polarity and thresholds verified in the datasheet. | M |
| REQ-ELE-027 | Motor terminal: 2-pos screw terminal, ≥ 8 A rated, 5.08 mm pitch (or equivalent). Optional DNP footprints for motor-terminal suppression caps (ceramic across motor, per datasheet advice). | M |

### 3.4 Encoders (×2)
| ID | Req | Pri |
|---|---|---|
| REQ-ELE-030 | 4-pin encoder connector per channel (2.50 mm pitch, JST-XH style): `GND`, `ENC_VCC`, `ENC_A`, `ENC_B` — final pin-out in `BLOCKS.md`. | M |
| REQ-ELE-031 | `ENC_VCC` selectable between `3V3` and `5V_SYS` by a **solder jumper / 3-pad bridge**; default `3V3`. | M |
| REQ-ELE-032 | Encoder inputs tolerate 5 V push-pull outputs: input via 5 V-tolerant Schmitt buffer (e.g., 74LVC2G17-class powered from 3V3) with series resistor and RC filter. | M |
| REQ-ELE-033 | Optional pull-up resistor footprints (DNP) to `ENC_VCC` for open-collector encoders. | S |

### 3.5 Safety interlock
| ID | Req | Pri |
|---|---|---|
| REQ-ELE-040 | `EN_GATED = MCU_EN AND ESTOP_OK AND WDOG_OK` in hardware (combinational logic, no firmware). | M |
| REQ-ELE-041 | `MCU_EN` has a pull-down so drivers are off when the MCU is in reset, unprogrammed, or booting. | M |
| REQ-ELE-042 | Watchdog supervisor with an input kicked by the MCU (`WDI`). Timeout programmable by component values; default **≈ 200–500 ms** (documented). Recommended family: TI TPS343x (verify exact part and pinout). | M |
| REQ-ELE-043 | E-stop input: normally-closed external contact; open circuit or cable break = **stop**. Input filtered (RC) and protected (series R, clamp) for ±30 V tolerance. | M |
| REQ-ELE-044 | After the E-stop closes again, motors stay disabled until the MCU re-asserts `MCU_EN` (firmware re-arm). Behaviour documented. | M |
| REQ-ELE-045 | `ESTOP_OK` and `WDOG_OK` are readable by the MCU (`ESTOP_OK`, `WDOG_OK`). Fault LED (`LED_FAULT`) lights when either is false. | M |

### 3.6 Sensors
| ID | Req | Pri |
|---|---|---|
| REQ-ELE-050 | Battery sense divider: input range up to 28 V maps to ≤ 3.0 V at the ADC pin (suggested 100 kΩ / 10 kΩ, 1 % + 100 nF at the ADC pin). | M |
| REQ-ELE-051 | IMU default: **ICM-42688-P** (verify stock/availability); acceptable fallback BMI270. I2C address selectable, `IMU_INT` to MCU. Placed away from motor-driver power copper. | M |

### 3.7 MCU and comms
| ID | Req | Pri |
|---|---|---|
| REQ-ELE-060 | MCU module: **ESP32-S3-WROOM-1-N8** (8 MB flash, no PSRAM, to keep GPIO35–37 free). Verify against the module datasheet. | M |
| REQ-ELE-061 | USB-C receptacle (USB 2.0 device only) with 5.1 kΩ CC pulldowns, ESD protection on D+/D− (USBLC6-2-class) and `VBUS`. | M |
| REQ-ELE-062 | `EN`/reset and `BOOT` (GPIO0) buttons with RC on `EN` per Espressif hardware design guidelines. Native-USB flashing: no auto-reset transistor circuit required. | M |
| REQ-ELE-063 | Strapping pins (GPIO0, GPIO3, GPIO45, GPIO46), USB pins (GPIO19/20), flash pins and any pin reserved by the module must not be loaded in a way that breaks boot. | M |
| REQ-ELE-064 | Analog signals `M1_ISENSE`, `M2_ISENSE`, `VBAT_ADC` must be on **ADC1** channels. | M |
| REQ-ELE-065 | I2C bus pull-ups (4.7 kΩ default) exist **once**, on the MCU sheet, for the shared bus `I2C_SDA/I2C_SCL`. | M |
| REQ-ELE-066 | Each MCU signal in `ARCH.md §5` has an assigned GPIO in `docs/pinmap.md`, with a column for strapping/boot behavior. | M |

## 4. Interface requirements

| ID | Req | Pri |
|---|---|---|
| REQ-IF-001 | Inter-block signals and names exactly as in `ARCH.md §5`. | M |
| REQ-IF-002 | Expansion connectors: Qwiic-style 4-pin JST-SH (3V3, GND, SDA, SCL); 4-pin UART header (3V3, GND, TX, RX); 2×4 header with 6 spare GPIO/ADC + `3V3` + `GND`; no unprotected 5 V on any GPIO header. | M |
| REQ-IF-003 | Test points per `BLOCKS.md` (all rails, `EN_GATED`, `MCU_EN`, `WDI`, `ESTOP_OK`, `WDOG_OK`, PWM/DIR per channel, `ISENSE`, `nFAULT`, I2C). | M |
| REQ-IF-004 | Test points allow **firmware-free bring-up**: a bench can force `MCU_EN`, `M1_PWM`, `M1_DIR` and see the result. A documented "bring-up bypass" jumper option isolates MCU pins from those nets (DNP-by-default footprint or 0 Ω links). | S |

## 5. Mechanical requirements

| ID | Req | Pri |
|---|---|---|
| REQ-MECH-001 | Board size **≤ 90 × 70 mm**, rectangular, corner radius 2 mm. | M |
| REQ-MECH-002 | 4× M3 mounting holes (3.2 mm drill) inset 4 mm from corners, with keep-out for screw heads. | M |
| REQ-MECH-003 | Heavy connectors (power, motors, E-stop) on board edges; USB-C accessible on an edge; ESP32 antenna at/overhanging a board edge with a copper keep-out on all layers. | M |
| REQ-MECH-004 | Max component height ≤ 15 mm (XT60 and electrolytic excluded). Document tall parts. | S |
| REQ-MECH-005 | Board/revision name (`ROSMC A1`) and a polarity/voltage warning at the power input on silkscreen. | M |

## 6. PCB / manufacturing requirements

| ID | Req | Pri |
|---|---|---|
| REQ-PCB-001 | 4-layer, 1.6 mm. Stack-up: L1 signal/components, L2 solid `GND`, L3 power (`VMOTOR`, `5V_SYS`, `3V3` pours), L4 signal + `GND`. | M |
| REQ-PCB-002 | Design rules compatible with a standard 4-layer low-cost fab (target JLCPCB). Track/space ≥ 0.127 mm (5 mil) is acceptable, prefer ≥ 0.15 mm. Via 0.3 mm drill / 0.6 mm pad or larger as allowed by the target. | M |
| REQ-PCB-003 | Motor-current traces/pours sized by IPC calculation for ≤ 20 °C rise at 6.5 A total input and 3 A per motor. | M |
| REQ-PCB-004 | Driver thermal pads tied to copper with a via array to L2/L4; thermal estimate in `docs/power_budget.md`. | M |
| REQ-PCB-005 | Assembly-ready: ≥ 90 % of BOM lines with LCSC numbers; BOM + CPL (pick and place) exportable; fiducials present. | S |
| REQ-PCB-006 | DRC clean (0 errors, 0 unconnected). ERC clean (0 errors). | M |
| REQ-PCB-007 | Output set: Gerbers, drill, position file, BOM (CSV), schematic PDF, PCB PDF, STEP model. | M |

## 7. Environmental and safety statements

- Indoor, 0–40 °C ambient, non-condensing. No conformal-coating requirement.
- Not a safety-rated design. The E-stop gating is for hobby/education; the documentation must say so.
- No formal EMC certification target; follow good practice (see `ARCH.md §7`).

## 8. Out of scope

Firmware (micro-ROS client, PID, drivers), ROS 2 packages and launch files, host software, enclosure, cables,
motor/encoder selection, wireless certification, regulatory testing.

## 9. Assumptions

1. Motors are small/medium brushed DC (≤ 3 A continuous each), with quadrature encoders at 3.3 V or 5 V logic.
2. Differential-drive robots are the primary use; each channel is independent.
3. Wi-Fi/USB is the only host link; CAN/RS-485 are not required in revision A1.
4. All parts are available in the target fab's assembly library, or are hand-solderable alternates.

## 10. Open items Codex must resolve (log in `docs/open_questions.md`)

1. Final DRV8874 control mode (PH/EN vs PWM) and strap resistor choices — verify against the datasheet.
2. Final watchdog IC and timeout components.
3. 3V3 regulator topology (LDO vs buck) from the thermal calculation.
4. IMU part availability; fallback selection.
5. Connector choices after sourcing check.
