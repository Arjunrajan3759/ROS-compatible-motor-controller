# BLOCKS.md — ROSMC Block Specifications

One section per schematic sheet. For each: purpose, ports, contents, design notes, test points, layout notes,
acceptance. Part numbers are recommendations; verify every item (`AGENTS.md §1`).
Port names are normative and match `ARCH.md §5`.

Legend: **IN/OUT** are from the viewpoint of the block. `VERIFY` = confirm from datasheet before closing.

---

## B1. `power_input.kicad_sch`  (ref range 2xx)

**Purpose:** accept the battery, protect against reverse polarity, overcurrent, and surges, and provide `VMOTOR`.

| Port | Dir | Note |
|---|---|---|
| `VMOTOR` | OUT (hier. pin) | Protected battery rail |
| `GND` | power | |

**Contents**
- J_PWR: XT60PW-M (or screw terminal footprint alternative, one populated), pin labels `+`/`−` on silkscreen.
- F: resettable PTC or SMD fuse, 10 A max, ≥ 32 V rated; hold current ≥ 7 A (verify derating at 40 °C).
- Reverse-polarity: P-channel MOSFET in the positive line (source toward load), gate resistor + zener clamp (Vgs limit),
  Vds ≥ 40 V, low Rds(on) (target ≤ 15 mΩ). Verify body-diode direction and Vgs rating.
- TVS across the input after the fuse: working voltage ≥ 28 V. **Verify** the clamping voltage stays below the lowest
  absolute-max rating among VM-connected parts (driver VM, buck input). If not, log the issue and choose a lower-clamp TVS
  and a reduced operating range.
- Bulk: ≥ 220 µF/≥ 35 V electrolytic; 2× 10 µF/≥ 50 V ceramic (the driver-local ceramics live in `motor_channel`).
- Test points: `TP_VIN_RAW`, `TP_VMOTOR`, `TP_GND` (×2).

**Layout:** wide pours, short fuse→MOSFET→bulk path, bulk cap near the connector. XT60 at SW edge.
**Acceptance:** `TESTS.md` T3.x; reverse-connect (simulated by netlist inspection) cannot energize `VMOTOR`.

---

## B2. `logic_power.kicad_sch`  (ref range 3xx)

**Purpose:** generate `5V_SYS` and `3V3`; allow USB-only operation; power indicator.

| Port | Dir | Note |
|---|---|---|
| `VMOTOR` | IN (hier. pin) | Buck input |
| `5V_SYS`, `3V3`, `GND` | global power | Outputs |
| `VBUS` | local | From USB connector on `mcu_comms` via a hierarchical pin `VBUS_IN` (see note) |

> Note: `VBUS` is generated on `mcu_comms` (USB-C). Add one hierarchical pin `VBUS_IN` from `mcu_comms` to
> `logic_power` for the OR-ing. This is the single exception to the port list in `ARCH.md §5`; record it in
> `docs/decisions.md` and `ARCH.md`.

**Contents**
- 5 V buck from `VMOTOR`: ≥ 32 V input, ≥ 2 A (recommended AP63205 or equivalent). Inductor, input/output capacitors and
  feedback network sized from the datasheet; compute and record in `docs/power_budget.md`. Verify input abs-max versus the TVS clamp.
- OR-ing of buck 5 V and `VBUS` into `5V_SYS`: Schottky diodes or an ideal-diode controller. No back-feed to either source.
- `3V3` regulator from `5V_SYS`: ≥ 1 A (LDO only if worst-case dissipation ≤ 0.6 W; otherwise a small buck).
- Decoupling per datasheets; `LED_PWR` + series resistor on `3V3`.
- Test points: `TP_5V`, `TP_3V3`.

**Layout:** buck switching loop tight (input cap–IC–inductor), kept away from the IMU and USB; feedback traces short and away from the inductor.
**Acceptance:** T3.x power budget; 5 V = 5.0 ±5 %, 3V3 = 3.3 ±3 % (bench).

---

## B3. `mcu_comms.kicad_sch`  (ref range 4xx)

**Purpose:** host the ESP32-S3, USB-C connection, boot/reset, and the shared I2C pull-ups.

| Port | Dir | Note |
|---|---|---|
| `M1_PWM`, `M1_DIR`, `M2_PWM`, `M2_DIR` | OUT | To channels |
| `M1_ENCA`, `M1_ENCB`, `M2_ENCA`, `M2_ENCB` | IN | From channels |
| `M1_ISENSE`, `M2_ISENSE` | IN (ADC1) | |
| `M1_nFAULT`, `M2_nFAULT` | IN | |
| `MCU_EN`, `WDI` | OUT | To safety |
| `ESTOP_OK`, `WDOG_OK` | IN | From safety |
| `I2C_SDA`, `I2C_SCL` | I/O | Shared bus, pull-ups here |
| `IMU_INT`, `VBAT_ADC` | IN | |
| `EXP_TX`, `EXP_RX`, `EXP_IO1`…`EXP_IO6` | I/O | |
| `VBUS_IN` | OUT | To `logic_power` |
| `3V3`, `5V_SYS`, `GND` | power | |

**Contents**
- U_MCU: ESP32-S3-WROOM-1-N8. Decoupling per Espressif hardware guidelines. EN pin RC (≈ 10 kΩ + 1 µF, verify), BOOT/EN buttons.
- USB-C receptacle (USB 2.0): CC1/CC2 5.1 kΩ to GND, ESD array on D+/D−, `VBUS` TVS/ferrite as per good practice, shield to `GND` via RC/ferrite option.
- I2C pull-ups 4.7 kΩ to `3V3` (once).
- `LED_STATUS` + resistor (user LED).
- Pull-down on `MCU_EN` is owned by `safety` (not here).
- Test points: `TP_I2C_SDA`, `TP_I2C_SCL`, `TP_USB_DP`, `TP_USB_DM` (optional), `TP_EN`, `TP_BOOT`.
- Optional bring-up bypass: 0 Ω links in series with `Mx_PWM`, `Mx_DIR`, `MCU_EN` (DNP-by-default pad pairs or solder-jumpers) enabling firmware-free tests (REQ-IF-004).

**Constraints:** analog pins on ADC1; avoid strapping/USB/flash pins for loads; document in `docs/pinmap.md`. Antenna keep-out on all layers.
**Layout:** module at north edge with antenna overhang; decoupling at the module pins; USB-C at south edge; D+/D− 90 Ω differential.
**Acceptance:** T4.x ERC; pin-map checks (T4.x script).

---

## B4. `motor_channel.kicad_sch`  (instantiated twice: M1 = 5xx, M2 = 6xx)

**Purpose:** drive one brushed DC motor; sense current; condition encoder signals. **One file, two instances.**

| Port | Dir | Note |
|---|---|---|
| `VMOTOR` | IN (hier. pin) | |
| `PWM`, `DIR` | IN | From MCU |
| `EN_GATED` | IN | From safety |
| `ENC_A`, `ENC_B` | OUT | Buffered, 3.3 V logic |
| `ISENSE` | OUT | Filtered voltage |
| `nFAULT` | OUT | Open-drain with 3V3 pull-up |
| `3V3`, `5V_SYS`, `GND` | power | |

**Contents**
- Driver U: recommended DRV8874 (verify operating VM range and VM absolute maximum, continuous/peak current, control modes, nSLEEP polarity,
  IPROPI scaling, ILIM, nFAULT, thermal pad). Use a mode strap that selects direction/PWM inputs matching `PWM`/`DIR` (VERIFY).
- Driver-local decoupling: ≥ 2× 10 µF/50 V ceramic + 0.1 µF close to VM/GND; optional DNP bulk footprint.
- Current sense: `R_ISENSE` from IPROPI to GND, value computed so peak current → ≤ 3.0 V at the MCU pin; RC filter (fc ≈ 1–5 kHz). Compute in `docs/power_budget.md`.
- ILIM resistor footprint with a selectable value (≈ 4 A default; DNP footprint for adjustment).
- `nFAULT` pull-up (10 kΩ to `3V3`) — **owned here**.
- Motor terminal: 2-pos 5.08 mm screw terminal (≥ 8 A); DNP footprints for motor-terminal ceramic suppression capacitors (0.1 µF across terminals).
- Encoder connector: JST-XH-style 4-pin: `1 GND`, `2 ENC_VCC`, `3 ENC_A`, `4 ENC_B`.
  `ENC_VCC` select: 3-pad solder jumper (`3V3` — center — `5V_SYS`), default `3V3`.
  Inputs: 1 kΩ series + 100 pF to GND (finalize), then dual Schmitt buffer (e.g., 74LVC2G17-class, powered from 3V3, 5 V-tolerant inputs — VERIFY) → `ENC_A`/`ENC_B`.
  DNP pull-up footprints (10 kΩ) from the encoder input node to `ENC_VCC`.
- Test points: `TP_PWM`, `TP_DIR`, `TP_ISENSE`, `TP_nFAULT`, `TP_OUT1`, `TP_OUT2` (motor output nodes) per instance, so each channel can be probed.

**Layout:** driver near the west edge by the motor terminal; thermal pad via array to L2/L4; sense resistor + filter immediately at the driver pins; VM loop small; encoder buffer near the encoder connector.
**Acceptance:** T5.x; both instances are the same sheet file (script check), nets mapped at the root.

---

## B5. `sensors.kicad_sch`  (ref range 7xx)

**Purpose:** body motion and battery voltage sensing.

| Port | Dir | Note |
|---|---|---|
| `VMOTOR` | IN (hier. pin) | Divider top |
| `I2C_SDA`, `I2C_SCL` | I/O | |
| `IMU_INT` | OUT | |
| `VBAT_ADC` | OUT | |
| `3V3`, `GND` | power | |

**Contents**
- IMU: ICM-42688-P preferred (verify availability and I2C mode/address pin strap; LGA footprint). Fallback BMI270 requires a different symbol/footprint but the same ports.
- IMU decoupling per datasheet; `INT` routed to `IMU_INT`; address strap resistor/jumper.
- Battery divider: 100 kΩ (top) / 10 kΩ (bottom) 1 %, 100 nF at the ADC node; clamp diode optional. 28 V → ≈ 2.55 V.
- Test points: `TP_VBAT_ADC`.

**Layout:** IMU away from drivers and the buck inductor, near the board center or mounting hole, with a quiet `GND` plane beneath.
**Acceptance:** T6.x; divider math in `docs/power_budget.md`.

---

## B6. `safety.kicad_sch`  (ref range 8xx)

**Purpose:** hardware enable gating independent of firmware.

| Port | Dir | Note |
|---|---|---|
| `MCU_EN` | IN | Pull-down here |
| `WDI` | IN | Watchdog kick |
| `ESTOP_OK`, `WDOG_OK` | OUT | To MCU and to the AND gate |
| `EN_GATED` | OUT | To both channels |
| `3V3`, `GND` | power | |

**Contents**
- E-stop connector: 2-pos screw terminal `ESTOP_P`/`ESTOP_N`; series resistor, pull-up, RC filter, clamp for ±30 V tolerance; wiring: external NC contact closed to `GND` = OK (verify polarity).
  Result: `ESTOP_OK` high only when the loop is closed.
- Watchdog supervisor with `WDI` input and open-drain output `WDOG_OK` (recommended TI TPS343x-family — VERIFY exact part, pinout, timeout-setting components). Default timeout 200–500 ms. Power-up delay holds `WDOG_OK` low until `3V3` is stable.
- 3-input AND gate (e.g., 74LVC1G11-class, VERIFY): `EN_GATED = MCU_EN & ESTOP_OK & WDOG_OK`.
- 100 kΩ pull-down on `MCU_EN`.
- `LED_FAULT`: lit when `ESTOP_OK` or `WDOG_OK` is low (hardware-derived, not MCU-driven).
- Test points: `TP_MCU_EN`, `TP_WDI`, `TP_ESTOP_OK`, `TP_WDOG_OK`, `TP_EN_GATED`.

**Behavior table**
| MCU_EN | ESTOP_OK | WDOG_OK | EN_GATED |
|---|---|---|---|
| 0 | x | x | 0 |
| 1 | 0 | x | 0 |
| 1 | 1 | 0 | 0 |
| 1 | 1 | 1 | 1 |

**Acceptance:** T6.x (logic truth-table check on the netlist; bench BT tests after fabrication).

---

## B7. `expansion.kicad_sch`  (ref range 9xx)

**Purpose:** user expansion and board-level hardware.

| Port | Dir | Note |
|---|---|---|
| `I2C_SDA`, `I2C_SCL` | I/O | |
| `EXP_TX`, `EXP_RX` | I/O | |
| `EXP_IO1`…`EXP_IO6` | I/O | |
| `3V3`, `5V_SYS`, `GND` | power | |

**Contents**
- Qwiic-style 4-pin JST-SH (GND, 3V3, SDA, SCL) — **no pull-ups here** (they live in `mcu_comms`).
- UART header 4-pin: `3V3`, `GND`, `TX`, `RX` (series 330 Ω on the data lines).
- GPIO header 2×4: `EXP_IO1…6`, `3V3`, `GND`; series 330 Ω resistors; no 5 V pins on this header.
- Board hardware: 4× M3 mounting holes, 2–3 fiducials, silkscreen/branding.
- Test points not owned by other sheets (`TP_GND`).

**Acceptance:** T6.x; no 5 V on any GPIO net (script check).

---

## B8. Cross-block interface checks (Codex scripts must verify)

1. Every hierarchical pin on a sheet symbol appears as a label inside the sheet and as a port in the tables above.
2. `EN_GATED` reaches both channels' enable pin and nothing else.
3. I2C pull-ups appear exactly once in the design.
4. `nFAULT` pull-ups appear exactly once per channel.
5. No component is placed on the root sheet.
6. `M1` and `M2` reference the same `motor_channel.kicad_sch` file.
7. `ENC_VCC` options reach the encoder connector only (never a GPIO).
8. All test points listed here exist and are labeled.
