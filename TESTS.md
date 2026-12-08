# TESTS.md — Pass Criteria per Phase

A phase closes only when **every** test for that phase passes. Run the commands, record the actual output
summary in `docs/test_results/phase<N>.md` (command, date, result, notes). Never record a pass that was not run
(`AGENTS.md §1`). Confirm `kicad-cli` subcommands with `--help`; the names below are the intended operations.

Notation: **Auto** = Codex runs it (script/command). **Review** = Codex completes a checklist and cites evidence
(file + line or net). **Bench** = a human runs it on the fabricated board (not a Codex gate; documented in `bringup.md`).

---

## Phase 1 — Bootstrap and tooling

| ID | Type | Test | Pass criteria |
|---|---|---|---|
| T1.1 | Auto | `tools/check_env.sh` | Reports KiCad CLI 10.0.x, Python 3 present; exits 0 |
| T1.2 | Auto | Repo layout check | All directories/files in `AGENTS.md §3` exist; `firmware/` is empty or absent |
| T1.3 | Auto | Load project: ERC run on the root via `kicad-cli sch erc` | Command executes and produces a report (errors for empty sheets allowed at this phase, but no parse/load failures) |
| T1.4 | Auto | `tools/check_hierarchy.py` | Exactly 7 sheet files + root; `M1` and `M2` both reference `sheets/motor_channel.kicad_sch`; page numbers match `ARCH.md §3`; no components on root; prints PASS |
| T1.5 | Auto | Script smoke test | Every script in `tools/` runs and exits with a clear PASS/FAIL (skeletons may report "not implemented" but must not crash) |

## Phase 2 — Part selection, libraries, pin map

| ID | Type | Test | Pass criteria |
|---|---|---|---|
| T2.1 | Review | Sourcing completeness | `bom/sourcing.csv` has a row per functional part in `BLOCKS.md`, each with MPN, LCSC (or `N/A` with reason), package, ratings, datasheet URL |
| T2.2 | Review | Rating check | For each VM-connected part: abs-max ≥ TVS clamp at the stated surge, or the issue is logged with a mitigation; evidence in `docs/power_budget.md` |
| T2.3 | Auto | `tools/check_bom.py` (sourcing mode) | No missing MPN/package; ≥ 90 % have LCSC numbers; prints PASS |
| T2.4 | Auto | Library load | Library tables resolve; every symbol and footprint referenced in the sourcing table exists in the libraries (script lists missing) |
| T2.5 | Auto | `docs/pinmap.md` check script | Every MCU signal in `ARCH.md §5` mapped; no GPIO used twice; ADC signals (`M1_ISENSE`, `M2_ISENSE`, `VBAT_ADC`) on ADC1; no load on strapping/USB/flash pins beyond the documented safe cases |
| T2.6 | Review | Open items | `SPECS.md §10` items each have a logged decision; no `BLOCKER` entries |

## Phase 3 — Power schematics

| ID | Type | Test | Pass criteria |
|---|---|---|---|
| T3.1 | Auto | ERC on `power_input` and `logic_power` (full-project ERC) | 0 errors; each warning fixed or justified in the results file |
| T3.2 | Review | Power budget | `docs/power_budget.md` shows: `5V_SYS` load ≤ buck rating with ≥ 25 % margin; USB-only mode `5V_SYS` load ≤ 500 mA; 3V3 regulator dissipation computed and within limit |
| T3.3 | Review | Protection | Reverse-polarity FET orientation, gate clamp, TVS stand-off/clamp, and fuse rating are each justified with datasheet references |
| T3.4 | Auto | Net checks (`tools/check_nets.py`) | Nets `VMOTOR`, `5V_SYS`, `3V3`, `GND` exist; `VBUS_IN` connects `mcu_comms`→`logic_power`; no net is shorted to another rail in the netlist |
| T3.5 | Auto | Test points | `TP_VIN_RAW`, `TP_VMOTOR`, `TP_5V`, `TP_3V3`, `TP_GND` exist |

## Phase 4 — MCU and expansion schematics

| ID | Type | Test | Pass criteria |
|---|---|---|---|
| T4.1 | Auto | Full-project ERC | 0 errors; justified warnings only |
| T4.2 | Auto | Pin-map consistency | Netlist GPIO assignments equal `docs/pinmap.md` (script compares) |
| T4.3 | Review | MCU hardware checklist | EN RC, BOOT, decoupling, USB CC resistors, ESD, antenna keep-out note, strapping pin states — each cited against the module/Espressif guidance |
| T4.4 | Auto | Single-owner checks | I2C pull-ups appear exactly once (on `mcu_comms`); no 5 V net reaches any `EXP_IO*`, `EXP_TX/RX`, or MCU pin |
| T4.5 | Auto | Port check | Every port in `BLOCKS.md` for B3 and B7 exists as a hierarchical pin on the sheet symbol |

## Phase 5 — Motor channel

| ID | Type | Test | Pass criteria |
|---|---|---|---|
| T5.1 | Auto | Full-project ERC | 0 errors; justified warnings only |
| T5.2 | Auto | Reuse check | `M1` and `M2` reference the same file; the channel file has no `M1`/`M2` strings in net names or labels; reference designators in 5xx and 6xx ranges |
| T5.3 | Review | Driver datasheet verification | Pin-by-pin table (pin, function, connection, datasheet page) in `docs/decisions.md`; no `VERIFY` left |
| T5.4 | Review | Calculations | ISENSE full-scale at peak current ≤ 3.0 V; filter fc 1–5 kHz; ILIM value ≈ 4 A; thermal estimate for 3 A continuous with the chosen copper area |
| T5.5 | Auto | Encoder path | 5 V on `ENC_VCC` cannot reach the MCU: only through the 5 V-tolerant buffer powered from 3V3 (netlist trace script) |

## Phase 6 — Safety, sensors, root integration

| ID | Type | Test | Pass criteria |
|---|---|---|---|
| T6.1 | Auto | Full ERC | 0 errors; justified warnings only |
| T6.2 | Auto | Safety logic truth table | Netlist-based check (script) confirms `EN_GATED` = AND of `MCU_EN`, `ESTOP_OK`, `WDOG_OK`; the table in `BLOCKS.md` B6 is reproduced by inspection or simple simulation of the gate connections |
| T6.3 | Auto | Default-off | `MCU_EN` has a pull-down; no pull-up path can assert `EN_GATED` without the MCU, in the netlist |
| T6.4 | Review | Watchdog | Timeout computed from the chosen components, documented; `WDOG_OK` low at power-up until stable |
| T6.5 | Auto | Cross-block checks | All items in `BLOCKS.md §B8` pass (script output attached) |
| T6.6 | Auto | `tools/check_hierarchy.py` and `tools/check_nets.py` | PASS; every net in `ARCH.md §5` appears with the exact name |
| T6.7 | Auto | `tools/check_bom.py` (schematic mode) | Every symbol has `Value`, `Footprint`, `MPN`, `LCSC` fields; no empty footprints; DNP items are flagged |
| T6.8 | Review | Schematic review | `docs/review_checklist.md` schematic section complete; no `VERIFY` remains; `ARCH.md`/`BLOCKS.md` updated for any changes |

## Phase 7 — PCB floorplan and placement

| ID | Type | Test | Pass criteria |
|---|---|---|---|
| T7.1 | Auto | PCB update from schematic | No missing footprints; netlist matches the schematic (0 differences by script) |
| T7.2 | Auto | Board setup | 4 layers, 1.6 mm; outline ≤ 90 × 70 mm; 4× M3 holes at specified insets; net classes exist; design rules recorded in `docs/decisions.md` |
| T7.3 | Review | Floorplan | Zones follow `ARCH.md §7.2`: connectors on edges, drivers west, MCU with antenna at an edge, IMU clear of drivers/inductor; screenshot or coordinates cited |
| T7.4 | Auto | Keep-outs | Antenna keep-out zone defined on all layers; no components, tracks or copper inside it |
| T7.5 | Review | Test-point reachability | All test points from `BLOCKS.md` are on accessible side(s) and spaced for probes |

## Phase 8 — Routing, planes, DRC

| ID | Type | Test | Pass criteria |
|---|---|---|---|
| T8.1 | Auto | `kicad-cli pcb drc` (via `tools/run_drc.sh`) | 0 errors, 0 unconnected items; each warning fixed or justified |
| T8.2 | Auto | Netlist vs. PCB | 0 differences (script) |
| T8.3 | Review | Current capacity | Trace/pour widths for `VMOTOR`, motor outputs, and driver returns meet the IPC calculation in `docs/power_budget.md` (≤ 20 °C rise at 6.5 A total, 3 A per motor) |
| T8.4 | Review | USB differential pair | 90 Ω impedance per the fab's stack-up calculator (cite), length mismatch ≤ 0.5 mm, no stubs, ESD at the connector |
| T8.5 | Review | Layout rules | Each rule in `ARCH.md §7.3` is satisfied, with evidence (coordinates or screenshots) |
| T8.6 | Auto | Mechanical | STEP exports; board size/holes match `SPECS.md §5`; tall parts listed; no silk over pads (DRC rule or visual) |
| T8.7 | Review | Silkscreen | Refdes, polarity marks, connector pin names, test point labels, `ROSMC A1`, power-input voltage warning present |

## Phase 9 — Release package and bring-up docs

| ID | Type | Test | Pass criteria |
|---|---|---|---|
| T9.1 | Auto | `tools/export_all.sh` | Produces in `out/release/`: Gerbers, drill (PTH/NPTH), position file, BOM CSV, schematic PDF, PCB PDF, STEP, netlist |
| T9.2 | Auto | Gerber sanity | File count matches the layer set (4 copper, mask, paste, silk, outline); outline closed; drill file present |
| T9.3 | Auto | BOM/CPL consistency | Every placed part in the CPL is in the BOM and vice versa (DNP excluded); ≥ 90 % LCSC coverage |
| T9.4 | Auto | Final ERC/DRC | 0 errors / 0 unconnected; reports stored in `out/release/reports/` |
| T9.5 | Review | Bring-up doc | `docs/bringup.md` covers every Bench test below with steps, expected values, and troubleshooting |
| T9.6 | Review | Release criteria | `AGENTS.md §9` satisfied: no `BLOCKER`, no `VERIFY`, `firmware/` untouched, tag `release-A1` created |

---

## Bench tests (firmware-free; run by a human on the fabricated board; documented in `docs/bringup.md`)

These are not Codex gates, but the design must make each one possible (test points, bring-up bypass links).

| ID | Test | Pass criteria |
|---|---|---|
| BT-01 | Visual/continuity before power: `VMOTOR`↔`GND`, `5V_SYS`↔`GND`, `3V3`↔`GND` | No shorts (> 1 kΩ, typical) |
| BT-02 | USB-only power-up (no battery) | `5V_SYS` ≈ 5.0 V (±5 %), `3V3` ≈ 3.3 V (±3 %), `LED_PWR` on, motors not powered, current ≤ 500 mA |
| BT-03 | Battery power-up on a current-limited supply (12 V, limit 200 mA) | `VMOTOR` ≈ input minus MOSFET drop (< 0.2 V), `5V_SYS`/`3V3` in range, idle current within the budget |
| BT-04 | Reverse-polarity test on a current-limited supply | No rail energizes; supply current near zero |
| BT-05 | USB enumeration | Host sees a USB device when BOOT is held at reset (ROM download mode) |
| BT-06 | Default-off | With power on and no firmware: `EN_GATED` low; driver outputs idle (motor does not move) |
| BT-07 | E-stop path | Jumper `MCU_EN` to `3V3` via test point, `WDI` held per the watchdog test, E-stop closed → `EN_GATED` high; open the E-stop → `EN_GATED` low and `LED_FAULT` on; close again → high only while `MCU_EN` still asserted (documents re-arm behavior) |
| BT-08 | Watchdog | Without `WDI` pulses, `WDOG_OK` low and `EN_GATED` low; with a pulse train from a signal generator at a rate inside the timeout, `WDOG_OK` high; stop pulses → low after the timeout (200–500 ms) |
| BT-09 | Driver test (bypass links) | Apply a 3.3 V logic PWM on `Mx_PWM` and `Mx_DIR` from a bench generator with `EN_GATED` high; a motor (or resistive load) responds in both directions; `Mx_ISENSE` rises with load; `Mx_nFAULT` stays high |
| BT-10 | Fault test | Briefly overload a channel (current-limited supply): `nFAULT` asserts or current regulation engages as per the datasheet; no component damage; recovery after load removal |
| BT-11 | Encoder inputs | Feed 3.3 V and 5 V square waves into `ENC_A/B`: buffered outputs are clean 3.3 V logic; no overvoltage at MCU pins (> 3.6 V never seen) |
| BT-12 | Battery sense | At 12 V and 24 V input, `VBAT_ADC` = Vin × 10/110 within ±2 % |
| BT-13 | IMU/I2C presence | I2C scan with an external tool (or the MCU with minimal test code outside this project) finds the IMU address; `IMU_INT` toggles on configuration |
| BT-14 | Thermal | 3 A continuous per channel for 10 min at 24 V: driver case temperature within datasheet limits; board does not exceed 85 °C at any hot spot (IR thermometer) |

---

## Results log template (`docs/test_results/phase<N>.md`)

```
# Phase N test results
Date:  Tool versions: kicad-cli <ver>, python <ver>
| Test | Command or evidence | Result (PASS/FAIL) | Notes |
Warnings kept (with justification): ...
Open issues: ...
```
