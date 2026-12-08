# Open questions

No BLOCKER prevents closing Phase 1. Later-phase blockers below must be resolved before their affected phase closes.

| ID | Status / affected phase | Issue, options and recommendation |
|---|---|---|
| OQ001 | RESOLVED — Phase 1 | PHASES task 3 says seven sheet symbols, but ARCH §3 specifies eight instances of seven child files. Follow higher-precedence ARCH: eight instances, shared motor file. See D004. |
| OQ002 | OPEN — Phase 3 | AGENTS passive rule requests capacitor rating ≥2× rail and ≥50 V on VMOTOR; SPECS REQ-ELE-005 permits ≥35 V electrolytic. Do not silently assume 35 V satisfies all rules. Prefer a rating satisfying both if available; verify against 28 V operating rail and actual transient analysis during Phase 2/3. No value selected now. |
| OQ003 | BLOCKER — before Phase 6 safety closure | SPECS REQ-ELE-044 says recovery requires MCU re-assertion; combinational AND in REQ-ELE-040 / BLOCKS B6 automatically re-enables if MCU_EN stays high. TESTS BT-07 also permits that high-held recovery. Options: define and enforce firmware re-arm assumptions, or propose added stateful inhibition with explicit scope approval. Recommendation: resolve the enforceable interpretation against higher-precedence SPECS before drawing safety circuitry; do not weaken either requirement. |
| OQ004 | OPEN — Phase 3/4 | BLOCKS B2/B3 explicitly require VBUS_IN, which ARCH §5 omits; BLOCKS authorizes this exception. Recommendation: add/document the contract in ARCH during Phase 3 as PHASES task 3.2 requires. Notes mention planned VBUS_IN only; no port drawn now. |
| OQ005 | OPEN — Phase 4 expansion | ARCH §4 mentions optional expansion 5 V; SPECS REQ-IF-002 and BLOCKS B7 list only 3V3/GND/data pins. Follow SPECS: do not add an expansion 5 V connector/pin. Recommendation: reconcile the ARCH optional phrase before implementing expansion. |
| OQ006 | OPEN — Phase 2 | Resolve SPECS §10: driver mode/straps, watchdog/timeout, 3V3 topology, IMU availability and connectors. No final choices, datasheet verification, sourcing or GPIO assignments are authorized in this task. |
| OQ007 | OPEN — Phase 2 | Library gaps: DRV8874, ICM-42688-P, BMI270, TPS3431 exact symbols absent; 74LVC2G17 and 74LVC1G11 symbols lack assigned default footprints. Verify manufacturer packages before selecting installed generic footprints or creating custom assets. See library_gap_report.md; no downloads/custom parts now. |
| OQ008 | DEFERRED — Phase 7/9 | Empty PCB has no Edge.Cuts outline: native DRC reports invalid_outline, zero unconnected items. This is expected Phase 1 scaffolding, not a DRC-clean board. BOM, net checks and full exports remain explicit failing placeholders for their applicable phases. |
