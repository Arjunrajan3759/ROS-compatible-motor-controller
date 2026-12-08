# AGENTS.md — Rules for Codex

Project: **ROSMC** — ROS-compatible dual brushed-DC motor controller PCB (micro-ROS target).
Tool: **KiCad 10.0.0**. Board revision: **A1**.

You (Codex) implement the **hardware design only**: schematics, PCB layout, BOM, library parts,
manufacturing outputs, and hardware documentation. **Firmware is out of scope.**

Read these files before doing anything, in this order:

1. `AGENTS.md` (this file) — how you must work
2. `SPECS.md` — what must be true (requirements, IDs `REQ-*`)
3. `ARCH.md` — how the design is structured
4. `BLOCKS.md` — per-block detail and interface contracts
5. `PHASES.md` — the order of work
6. `TESTS.md` — pass criteria you must meet before a phase is closed

**Precedence on conflict:** `SPECS.md` > `BLOCKS.md` > `ARCH.md` > `PHASES.md` > `TESTS.md`.
Never silently resolve a conflict. Log it in `docs/open_questions.md` and follow the higher-precedence file.

---

## 1. Honesty and verification rules (most important)

1. **Never fabricate results.** Do not claim ERC/DRC passed, a file loads, or a test passed unless you ran the
   command in this session and saw the output. Paste the command and the summarized result into
   `docs/test_results/phase<N>.md`.
2. **Never guess pinouts, footprints, or electrical values.** Every IC pin function, absolute-maximum rating,
   and package dimension must come from the manufacturer datasheet. If the datasheet is not accessible,
   mark the item `VERIFY` in the schematic field `Comment`, add it to `docs/open_questions.md`, and continue
   with the safest placeholder. Do not close a phase that still has unresolved `VERIFY` items on its own blocks.
3. **Part numbers in `SPECS.md`/`BLOCKS.md` are recommendations, not facts.** Confirm that each exists, is in
   stock (target LCSC/JLCPCB assembly), and meets the voltage/current/package needs. Record the decision
   in `docs/decisions.md` with the reason.
4. **Check the toolchain first.** Run `kicad-cli --version`. It must report 10.0.x. If `kicad-cli` is missing or
   the wrong version, stop, record it in `docs/open_questions.md`, and do not generate "verified" artifacts.
   Confirm exact subcommands with `kicad-cli <cmd> --help`; do not assume flags from memory.
5. If a requirement cannot be met, say so and explain. Do not weaken a requirement to make a test pass.

## 2. Scope rules

- **In scope:** KiCad project, custom symbols/footprints/3D links, BOM, pin map, power budget, layout,
  fabrication/assembly outputs, bring-up and review documents, helper scripts in `tools/`.
- **Out of scope:** firmware, ROS packages, host software. Do **not** create or edit anything under `firmware/`.
  Provide hardware hooks only (test points, pin map, headers) so that firmware can be written later.
- **No scope creep.** Do not add features, blocks, or connectors that are not in `SPECS.md`.
  Propose additions in `docs/open_questions.md` instead.
- **No safety-certification claims.** The E-stop path is a firmware-independent enable-gating function for
  hobby/education use. It is not a safety-rated (e.g., ISO 13849) design, and no document may say it is.

## 3. Repository layout (create exactly this)

```
/
├─ AGENTS.md SPECS.md ARCH.md BLOCKS.md PHASES.md TESTS.md
├─ hardware/
│  ├─ rosmc.kicad_pro
│  ├─ rosmc.kicad_sch            # root sheet: sheet symbols + hierarchical wiring ONLY
│  ├─ rosmc.kicad_pcb
│  ├─ sheets/
│  │  ├─ power_input.kicad_sch
│  │  ├─ logic_power.kicad_sch
│  │  ├─ mcu_comms.kicad_sch
│  │  ├─ motor_channel.kicad_sch  # ONE file, instantiated TWICE (M1, M2)
│  │  ├─ sensors.kicad_sch
│  │  ├─ safety.kicad_sch
│  │  └─ expansion.kicad_sch
│  ├─ libs/
│  │  ├─ rosmc.kicad_sym
│  │  ├─ rosmc.pretty/
│  │  └─ 3dmodels/
│  ├─ sym-lib-table
│  └─ fp-lib-table
├─ bom/                          # BOM exports and sourcing table
├─ docs/
│  ├─ pinmap.md  power_budget.md  decisions.md  open_questions.md
│  ├─ bringup.md  review_checklist.md  datasheets/  test_results/
├─ tools/                        # scripts you write (Python 3 / bash)
├─ out/                          # generated outputs (git-ignored except out/release/)
└─ firmware/                     # OUT OF SCOPE — never touch
```

## 4. Hierarchy and modularity rules

1. The root sheet contains **sheet symbols and wires/labels between them only**. No components on the root sheet
   (except none; mounting holes and fiducials live on the sheet `expansion` or on the PCB only).
2. One functional block = one sheet file, exactly as listed in `ARCH.md` / `BLOCKS.md`.
3. `motor_channel.kicad_sch` is **one file referenced by two sheet symbols** (`M1`, `M2`). Never copy it.
   A fix to the channel is made once.
4. **No duplicated functions.** Each function lives in exactly one block (see the ownership table in `ARCH.md`).
   If you are about to place a second pull-up bank, a second divider, or a second regulator for the same job, stop.
5. Inter-sheet signals use **hierarchical labels/pins** with the exact names in `ARCH.md §5`.
   Do not use global labels to cross sheets, except power rails below.
6. Power: `GND`, `3V3`, `5V_SYS` use global power symbols. `VMOTOR` crosses sheets as a **hierarchical pin**
   (high-current dependency stays visible). `VIN_RAW`, `VBUS` stay local to their sheets.
7. Every sheet has a title block with sheet name, revision `A1`, and a text note listing its ports and power rails.

## 5. Schematic conventions

- Reference designators are assigned by page number ×100. Use KiCad annotation
  "first free number after sheet number X 100" (verify the option in 10.0.0). Page numbers:
  root 1, power_input 2, logic_power 3, mcu_comms 4, M1 5, M2 6, sensors 7, safety 8, expansion 9.
- Net names: UPPER_SNAKE_CASE, active-low signals prefixed `n` (e.g., `nFAULT`). Per-channel names at the root
  use prefixes `M1_` / `M2_` (e.g., `M1_PWM`). Inside the channel sheet they are unprefixed (`PWM`).
- Every symbol must have fields: `Value`, `Footprint`, `Datasheet`, `MPN`, `Manufacturer`, `LCSC`
  (LCSC part number or `N/A`), `DNP` handled via KiCad's native DNP flag, and `Comment` (use `VERIFY` when needed).
- Prefer KiCad standard libraries. Create a custom symbol/footprint in `hardware/libs/` only if no suitable one
  exists, and record the datasheet page and land-pattern source in `docs/decisions.md`.
- Passive defaults: 0603 for resistors and capacitors unless power or voltage requires larger (use ≥ 1206 or
  rated parts where needed). Capacitor voltage rating must be ≥ 2× the rail it sits on (≥ 50 V on `VMOTOR`).
- Every IC has decoupling per its datasheet, placed in the schematic next to the pin it serves.
- Every power rail has a test point. Every active-low or open-drain signal has its pull-up defined once.
- ERC: zero errors. Every remaining warning is either fixed or listed with justification in
  `docs/test_results/phase<N>.md`. Do not blanket-exclude ERC rules.
- Do not edit `*.kicad_sch` by hand if a script can do it reproducibly (see §7).

## 6. PCB conventions

- Board: 4-layer, 1.6 mm, outline per `SPECS.md` (`REQ-MECH-*`). Stack-up and rules in `ARCH.md §7`.
- Design rules: set in the project's custom rules and board setup to the target fab's capabilities
  (default target: JLCPCB 4-layer). Record the chosen values in `docs/decisions.md`.
- DRC: zero errors, zero unconnected items. Warnings must be fixed or justified.
- Current-carrying copper: compute widths with the IPC-2221/2152 method and store the calculation in
  `docs/power_budget.md`. Do not rely on rules of thumb.
- Keep-outs: ESP32 antenna keep-out (no copper, no components, no traces on any layer under/around the antenna),
  IMU away from motor-driver power copper, encoder and I2C traces not routed in parallel with motor traces.
- Silkscreen: reference designators readable, polarity marks, connector pin names, board name/rev, test point labels.
  No silkscreen over pads.
- Every test point listed in `BLOCKS.md` must exist, be reachable, and be labeled.

## 7. Tooling rules

- Prefer **reproducible generation**: write scripts in `tools/` (Python 3 or bash) for repeated tasks
  (BOM checks, export, netlist comparison, rule checks). Scripts must be runnable from the repo root with no
  hidden setup, and must print `PASS`/`FAIL` plus reasons.
- Any file you generate or edit must load in KiCad 10.0.0. Prove it with `kicad-cli` (e.g., schematic ERC or PDF
  export; PCB DRC or Gerber export). If a generated file fails to load, fix it before moving on.
- Do not hand-edit the KiCad S-expression files unless you also run the relevant `kicad-cli` check immediately.
  Preserve UUIDs and the file-format version header written by KiCad 10.
- Required helper scripts (see `PHASES.md`): `tools/check_env.sh`, `tools/run_erc.sh`, `tools/run_drc.sh`,
  `tools/check_bom.py`, `tools/check_hierarchy.py`, `tools/check_nets.py`, `tools/export_all.sh`.
- Do not commit generated outputs outside `out/release/`. Do not commit large vendor PDFs; commit a
  `docs/datasheets/INDEX.md` with part number, source URL, and version/date instead.

## 8. Workflow rules

1. Work **one phase at a time**, in order (`PHASES.md`). Do not start phase N+1 until all tests for phase N pass
   and results are logged.
2. At the start of each phase: re-read the phase section, the relevant `BLOCKS.md` sections, and the tests.
3. At the end of each phase: run every test in `TESTS.md` for that phase, write
   `docs/test_results/phase<N>.md`, update the status table in `PHASES.md`, and commit.
4. Commits: small and focused. Message format: `P<N>: <imperative summary>` (e.g., `P4: add MCU sheet`).
5. If a spec seems wrong or impossible, stop and write the issue to `docs/open_questions.md` with options and a
   recommendation. Continue with the other work you can do safely.
6. Record every non-trivial choice (part selection, resistor values, calculations) in `docs/decisions.md`
   as: ID, date, decision, reason, alternatives, source.
7. Do not rename files, nets, or sheets defined in these documents without updating all documents and logging it.

## 9. Definition of done (whole project)

All nine phases closed; `TESTS.md` sections for phases 1–9 pass; `out/release/` contains the full release package
(`PHASES.md` Phase 9); `docs/open_questions.md` has no open item marked `BLOCKER`; no `VERIFY` markers remain
in released schematics; firmware directory untouched.
