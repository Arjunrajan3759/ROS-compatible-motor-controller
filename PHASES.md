# PHASES.md — ROSMC Build Plan (N = 9 phases)

After Phase 9, the entire project **excluding firmware** is built: verified schematics, routed and DRC-clean PCB,
BOM, manufacturing package, and bring-up documentation. Work phases in order. A phase closes only when all of its
tests in `TESTS.md` pass and results are logged in `docs/test_results/phase<N>.md`.

## Status table (Codex updates this)

| # | Phase | Status | Tests | Closed on |
|---|---|---|---|---|
| 1 | Bootstrap and tooling | DONE | T1.1–T1.5 PASS; docs/test_results/phase1.md | 2026-12-08 |
| 2 | Part selection, libraries, pin map | TODO | T2.* | |
| 3 | Power schematics (`power_input`, `logic_power`) | TODO | T3.* | |
| 4 | MCU and expansion schematics | TODO | T4.* | |
| 5 | Motor channel (reusable) | TODO | T5.* | |
| 6 | Safety, sensors, root integration | TODO | T6.* | |
| 7 | PCB floorplan and placement | TODO | T7.* | |
| 8 | Routing, planes, DRC | TODO | T8.* | |
| 9 | Release package and bring-up docs | TODO | T9.* | |

Status values: `TODO`, `IN PROGRESS`, `BLOCKED` (write why in `docs/open_questions.md`), `DONE`.

Dependency chain: 1 → 2 → {3, 4, 5} → 6 → 7 → 8 → 9. Phases 3–5 may be done in any order after Phase 2.

---

## Phase 1 — Bootstrap and tooling

**Goal:** a clean repo, a working KiCad 10.0.0 project skeleton, and reliable check scripts.

**Tasks**
1. Create the repository layout in `AGENTS.md §3` (empty sheets allowed). Add `.gitignore` (ignore `out/`, KiCad backups, autosaves).
2. Verify the environment: `tools/check_env.sh` prints `kicad-cli --version`, Python version, and required modules; fails if not 10.0.x.
3. Create the KiCad project `hardware/rosmc.kicad_pro` with root sheet and the seven sheet symbols (`M1` and `M2` both pointing to `sheets/motor_channel.kicad_sch`).
   Set page numbers per `ARCH.md §3`. Add sheet titles, revision `A1`.
4. Write scripts: `tools/run_erc.sh`, `tools/run_drc.sh`, `tools/check_hierarchy.py`, `tools/check_nets.py` (skeleton),
   `tools/check_bom.py` (skeleton), `tools/export_all.sh` (skeleton). Each prints `PASS`/`FAIL` with reasons.
5. Create empty docs: `docs/pinmap.md`, `power_budget.md`, `decisions.md`, `open_questions.md`, `bringup.md`, `review_checklist.md`, `datasheets/INDEX.md`, `test_results/`.

**Deliverables:** repo skeleton, project opens via `kicad-cli`, scripts runnable.
**Exit:** T1.1–T1.5.

---

## Phase 2 — Part selection, libraries, pin map

**Goal:** every part chosen, verified, and available as symbol + footprint; MCU pins assigned.

**Tasks**
1. For each block in `BLOCKS.md`, choose and verify parts (datasheet, stock, voltage/current ratings). Record in `docs/decisions.md`
   and `bom/sourcing.csv` (columns: ref-group, MPN, manufacturer, LCSC, package, key ratings, datasheet URL, alternates).
2. Resolve open items in `SPECS.md §10` (driver mode, watchdog IC, 3V3 topology, IMU, connectors), with calculations
   in `docs/power_budget.md` (buck passives, 3V3 dissipation, ISENSE scaling, divider, trace widths, thermal estimate).
3. Create/choose symbols and footprints. Use KiCad standard libraries first; create `hardware/libs/rosmc.kicad_sym` and `rosmc.pretty`
   only when needed, with a documented source for each custom footprint.
4. Write `docs/pinmap.md`: every MCU signal from `ARCH.md §5` mapped to a GPIO, noting strapping/USB/flash constraints and
   ADC1 requirement; no conflicts.
5. Register library tables (`sym-lib-table`, `fp-lib-table`) with project-relative paths.

**Deliverables:** sourcing table, decisions, power budget, libraries, pin map.
**Exit:** T2.1–T2.6.

---

## Phase 3 — Power schematics

**Goal:** `power_input` and `logic_power` complete per `B1`, `B2`.

**Tasks**
1. Draw `power_input.kicad_sch` (connector, fuse, reverse-polarity MOSFET, TVS, bulk caps, test points).
2. Draw `logic_power.kicad_sch` (buck, OR-ing, 3V3 regulator, power LED, test points); add hierarchical pin `VBUS_IN`; update `ARCH.md`/`decisions.md` for it.
3. Fill all symbol fields (`MPN`, `LCSC`, `Datasheet`, etc.). Flag `VERIFY` items.
4. Connect both sheets at the root with `VMOTOR`; add power flags where ERC requires.
5. Run ERC and fix.

**Deliverables:** two sheets, updated power budget with final values.
**Exit:** T3.1–T3.5.

---

## Phase 4 — MCU and expansion schematics

**Goal:** `mcu_comms` and `expansion` complete per `B3`, `B7`.

**Tasks**
1. Draw `mcu_comms.kicad_sch`: module, decoupling, EN/BOOT, USB-C, ESD, I2C pull-ups, status LED, test points, `VBUS_IN`.
2. Wire all ports listed in `B3` to the GPIOs from `docs/pinmap.md` (net labels at the MCU; sheet ports as hierarchical labels).
3. Optional bring-up bypass links on `Mx_PWM`, `Mx_DIR`, `MCU_EN` (DNP footprints).
4. Draw `expansion.kicad_sch` (Qwiic, UART, GPIO header, mounting holes, fiducials, test points).
5. Run ERC and fix.

**Deliverables:** two sheets; pin map matches the schematic exactly.
**Exit:** T4.1–T4.5.

---

## Phase 5 — Motor channel (reusable)

**Goal:** `motor_channel.kicad_sch` complete per `B4` and instantiated twice.

**Tasks**
1. Draw the channel: driver, decoupling, ILIM option, current sense + filter, `nFAULT` pull-up, motor terminal with DNP suppression footprints,
   encoder connector, `ENC_VCC` jumper, input conditioning and Schmitt buffer, DNP pull-ups, test points.
2. Ensure there are no references to `M1`/`M2` inside the file (generic names only).
3. Instantiate as `M1` and `M2` from the root sheet; confirm annotation gives 5xx and 6xx.
4. Run ERC and fix. Verify driver calculations in `docs/power_budget.md` (ISENSE full-scale, thermal estimate).

**Deliverables:** one channel sheet, two instances.
**Exit:** T5.1–T5.5.

---

## Phase 6 — Safety, sensors, root integration

**Goal:** `safety` and `sensors` complete; the root sheet wired; whole-design ERC clean.

**Tasks**
1. Draw `safety.kicad_sch` per `B6` (E-stop input, watchdog, AND gate, pull-down, fault LED, test points).
2. Draw `sensors.kicad_sch` per `B5` (IMU, divider, test point).
3. Wire the root sheet: all signals in `ARCH.md §5` between sheet pins; `EN_GATED` to both channels.
4. Run full ERC; run `tools/check_hierarchy.py`, `tools/check_nets.py`, `tools/check_bom.py`.
5. Export a netlist and run the cross-block checks in `BLOCKS.md §B8`.
6. Schematic design review using `docs/review_checklist.md` (create the checklist now; it covers each block).

**Deliverables:** complete schematic set; checklist filled in.
**Exit:** T6.1–T6.8. **Schematic freeze**: tag `schematic-A1-rc1`.

---

## Phase 7 — PCB floorplan and placement

**Goal:** footprints assigned, board outlined, parts placed per the floorplan and rules.

**Tasks**
1. Update the PCB from the schematic; resolve footprint assignment issues.
2. Board setup: 4-layer stack-up, design rules (target fab), net classes (`POWER_HI`, `POWER_LO`, `USB_DIFF`, `SIGNAL`, `ANALOG`), outline 90 × 70 mm max, M3 holes, fiducials.
3. Place connectors on the edges (`ARCH.md §7.2`), then power section, drivers, MCU with antenna keep-out, sensors, expansion.
4. Define copper zones (L2 `GND`, L3 power regions) and keep-outs.
5. Verify placement rules with a script or checklist: IMU distance from drivers/inductor, caps next to pins, test point reachability.

**Deliverables:** placed, unrouted PCB with zones defined.
**Exit:** T7.1–T7.5.

---

## Phase 8 — Routing, planes, DRC

**Goal:** fully routed, DRC-clean board.

**Tasks**
1. Route power first (widths from `docs/power_budget.md`), then USB differential pair, then analog/sensing, then remaining signals.
2. Add thermal vias under driver pads, stitching vias for `GND`, zone fills.
3. Silkscreen cleanup: refdes, pin names, polarity, test point labels, board name/rev.
4. Run DRC (0 errors, 0 unconnected) and fix. Run an electrical-rules cross-check (netlist vs. PCB).
5. Generate 3D view and STEP; mechanical check against `SPECS.md §5`.
6. Layout review with `docs/review_checklist.md`.

**Deliverables:** routed PCB, DRC report, review notes.
**Exit:** T8.1–T8.7. **Layout freeze**: tag `pcb-A1-rc1`.

---

## Phase 9 — Release package and bring-up docs

**Goal:** everything needed to fabricate, assemble, and bring up the board.

**Tasks**
1. Run `tools/export_all.sh` to produce into `out/release/`: Gerbers, drill, position file (CPL), BOM CSV (with LCSC), schematic PDF, PCB PDF, STEP, netlist.
2. Run all structural checks and a final ERC/DRC; store reports in `out/release/reports/`.
3. Write `docs/bringup.md`: firmware-free bench procedure (power checks, USB enumeration, safety gating test, driver tests with a function generator,
   encoder and sensor checks), expected values, and failure troubleshooting. Matches `TESTS.md` section "Bench tests".
4. Finalize `docs/review_checklist.md`, `docs/decisions.md`, `docs/open_questions.md` (no `BLOCKER`), and a short `README` in `out/release/` with revision and file list.
5. Tag `release-A1`.

**Deliverables:** `out/release/` package; documentation set.
**Exit:** T9.1–T9.6.

---

## Rules for all phases
- Follow `AGENTS.md` for process, honesty, and repo rules.
- Every phase ends with: tests run → results logged → status table updated → commit `P<N>: close phase`.
- Do not touch `firmware/`.
- If blocked, mark the phase `BLOCKED`, write the question with options and a recommendation, and continue with unblocked work.
