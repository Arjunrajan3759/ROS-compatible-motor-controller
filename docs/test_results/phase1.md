# Phase 1 test results
Date: 2026-12-08
Tool versions: kicad-cli 10.0.7; Python 3.13.7 (venv/launcher); Git 2.55.0.windows.3.
Native PCB generator only: KiCad bundled Python 3.11.5 / pcbnew 10.0.7.
Shell: Windows PowerShell; shell equivalents exercised with Git for Windows bash.

All commands below ran from the repository root in this session. `KICAD` below abbreviates the exact executable `C:\Program Files\KiCad\10.0\bin\kicad-cli.exe`; it is not an assumed environment variable. Reports and PDFs are ignored local outputs, not release artifacts.

| Test | Command or evidence | Result (PASS/FAIL) | Notes |
|---|---|---|---|
| T1.1 | `powershell -NoProfile -ExecutionPolicy Bypass -File tools/check_env.ps1`; `"C:/Program Files/Git/bin/bash.exe" tools/check_env.sh` (both exercised by smoke harness) | PASS | Both exit 0 and report KiCad 10.0.7 at explicit fallback path, Python 3.13.7, Git 2.55.0.windows.3; standard library only. |
| T1.2 | `.venv\Scripts\python.exe tools/check_layout.py` | PASS | All required directories/files exist; project JSON parses; firmware absent or empty (absent here). Seven unique child files plus root and eight instances checked. `.gitkeep` retains empty tracked directories. |
| T1.3 | `powershell -NoProfile -ExecutionPolicy Bypass -File tools/run_erc.ps1` → `KICAD sch erc --output out/checks/erc.rpt --exit-code-violations hardware/rosmc.kicad_sch` (wrapper passes absolute paths) | PASS | Exit 0; “Found 0 violations”; report produced; no parse/load/library errors. Both shell wrappers also execute successfully in smoke run. |
| T1.4 | `.venv\Scripts\python.exe tools/check_hierarchy.py` | PASS | Exit 0; prints PASS for 7 children + root, shared M1/M2 file, eight instances, project/root paths and pages 1–9, no components/cached symbols on root, revision A1. |
| T1.5 | `.venv\Scripts\python.exe tools/smoke_tools.py` | PASS | All 19 `.py`, `.ps1`, `.sh` entry points execute; zero unexpected failures or tracebacks. Detailed command/stdout/stderr/exit evidence: `out/checks/smoke.json`. Expected placeholder failures below. |

Additional commands and observed results:

| Command or evidence | Observed result |
|---|---|
| `Get-Command kicad-cli -ErrorAction SilentlyContinue`; `Test-Path 'C:\Program Files\KiCad\10.0\bin\kicad-cli.exe'`; `& 'C:\Program Files\KiCad\10.0\bin\kicad-cli.exe' --version` | PATH lookup empty; fallback exists; executable reports 10.0.7. |
| `py -3 --version`; `git --version`; `py -3 -m venv .venv` | Python 3.13.7; Git 2.55.0.windows.3; venv created and used successfully. |
| `KICAD sch erc --help`; `KICAD sch export pdf --help`; `KICAD pcb drc --help`; `KICAD sym export svg --help`; `KICAD fp export svg --help` | All returned help for the flags actually used. Wrappers also confirm rule-check help before invocation. |
| `.venv\Scripts\python.exe tools/bootstrap_project.py --generate` | Exit 0. Native PCB writer reported KiCad 10.0.7; hierarchy PASS; ERC 0 violations; schematic PDF generated; PCB DRC loaded and produced report with one missing-outline error, 0 unconnected items. Subsequent default generator invocation only checks hierarchy and does not rewrite files. |
| `KICAD sch export pdf --output out/checks/rosmc.pdf hardware/rosmc.kicad_sch` | Exit 0, “Plotted” and “Done”; standard-library byte scan found 9 PDF `/Type /Page` objects. This validates export/page count; no visual design acceptance claimed for empty pages. |
| `.venv\Scripts\python.exe tools/init_libraries.py --initialize`; later default invocation | Exit 0, project-local symbol/footprint registrations resolve via `${KIPRJMOD}`. Existing global tables unchanged. |
| `KICAD sym export svg --output out/checks/local-symbols hardware/libs/rosmc.kicad_sym` | Exit 0; stdout/stderr empty, expected for an empty valid library. No artwork expected. |
| `KICAD fp export svg --output out/checks/local-footprints hardware/libs/rosmc.pretty` | Exit 0; stdout/stderr empty, expected for an empty footprint library. No artwork expected. |
| `.venv\Scripts\python.exe tools/check_libs.py` | Exit 0: PASS inventory of 22,905 top-level symbols and 15,464 footprint files. 28 search items; symbols found 24/missing 4; footprints found 22/unresolved 6; complete pairs 22; six items need follow-up. Report: `docs/library_gap_report.md`. |
| `.venv\Scripts\python.exe tools/check_bom.py`; `.venv\Scripts\python.exe tools/check_nets.py`; `tools/export_all.ps1` and `tools/export_all.sh` through smoke harness | Each prints explicit FAIL: not implemented and exits 1. These are allowed skeletons in T1.5, not passing BOM/net/export validation. |
| `tools/run_drc.ps1 --load-only`; `tools/run_drc.sh --load-only` through smoke harness | Both exit 0 for explicit load/report mode; native DRC reports one invalid_outline violation and 0 unconnected items. Strict default remains configured to fail on violations. |
| `git check-ignore .venv/pyvenv.cfg out/checks/rosmc.pdf`; `git diff -- LICENSE` | Both generated/venv paths ignored; LICENSE diff empty. Firmware absent. |

Warnings kept (with justification): ERC has no reported violations. Empty-board DRC reports `invalid_outline`: no edges on Edge.Cuts; outline intentionally deferred to Phase 7. This is a Phase 1 load check, not a Phase 8 DRC pass. KiCad's native report lists some ignored default checks; no blanket exclusions or project suppressions were introduced.

Corrected execution issue: the first inline PowerShell-to-Python `-c` PCB creation attempt failed with SyntaxError from Windows argument quoting. It produced no board. Replaced it with file-based `tools/create_empty_pcb.py`, reran successfully, then validated the resulting board through native DRC. No failed attempt is counted as a pass.

Open issues: OQ002–OQ008 in `docs/open_questions.md` are later-phase work, including the safety re-arm requirement conflict (BLOCKER before Phase 6 closure). No unresolved item blocks Phase 1. No final parts, circuitry, GPIO assignments or firmware created. Phase 2 as a whole remains TODO; only user-authorized library initialization/inventory completed.
