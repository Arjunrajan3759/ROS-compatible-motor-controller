# Decisions

## D001 — 2026-12-08 — Toolchain
Decision: use KiCad CLI `C:\Program Files\KiCad\10.0\bin\kicad-cli.exe`, version **10.0.7**.
Reason: PATH lookup returned no KiCad CLI; the explicitly requested fallback exists and `--version` returned 10.0.7.
Alternatives: add to PATH (unnecessary; scripts locate the executable without changing user settings).
Source: session commands `Get-Command kicad-cli -ErrorAction SilentlyContinue`, `Test-Path`, and explicit executable `--version`.
Deviation: project prose names 10.0.0; user and AGENTS environment gate explicitly permit 10.0.x. Validation uses installed 10.0.7.
Python launcher: `py -3 --version` returned **Python 3.13.7**. Git: `git --version` returned **2.55.0.windows.3**.

## D002 — 2026-12-08 — Dependencies and reproducibility
Decision: use the Python standard library only; no third-party packages and therefore no package pins in `tools/requirements.txt`.
Reason: strict, small S-expression reader plus name indexing suffice for Phase 1; no unverified KiCad parser dependency.
Alternatives: kiutils (not needed; KiCad 10 compatibility has not been established).
Source: `tools/requirements.txt`, `tools/sexpr.py`, `tools/check_libs.py`.
Created ignored `.venv` with `py -3 -m venv .venv`. Checks use that interpreter; no pip installation performed.
KiCad's bundled Python **3.11** and its bundled `pcbnew` module are used only by the create-only PCB generator to invoke KiCad's own serializer; these are installed KiCad tooling, not venv dependencies. Actual build version checked: 10.0.7.

## D003 — 2026-12-08 — Windows entry points
Decision: primary check/export entry points are PowerShell `.ps1`, with required `.sh` wrappers sharing `tools/kicad_runner.py`.
Reason: user explicitly requested native Windows operation and stable line endings.
Alternatives: bash-only tooling from AGENTS/PHASES (awkward on this host).
Source: user task §6; `.gitattributes`; `tools/*.ps1` and `tools/*.sh`.
Deviation: additional PowerShell scripts supplement the named shell entry points. Shell smoke checks use `C:\Program Files\Git\bin\bash.exe`; PATH's System32 bash is not assumed to be a usable Linux environment.
Strict ERC/DRC wrappers fail on violations. Explicit `--load-only` is for bootstrap load/report checks and does not certify rule cleanliness.
Unimplemented BOM/net/manufacturing-export checks deliberately print FAIL and exit 1, as permitted by T1.5; smoke checks recognize this expected outcome.

## D004 — 2026-12-08 — Empty project format and hierarchy
Decision: create only empty child sheets and eight root sheet instances, using deterministic UUIDs and one motor-channel file.
Reason: ARCH §3 has seven distinct child files but eight instances because M1/M2 reuse one file.
Alternatives: seven instances (would omit a required block); duplicated motor file (prohibited).
Source: ARCH §3; `tools/bootstrap_project.py`; installed blank template `share/kicad/template/EuroCard160mmX100mm/EuroCard160mmX100mm.kicad_sch`.
Deviation/correction: PHASES Phase 1 task 3 says “seven sheet symbols”; follow higher-precedence ARCH and create eight, logged as OQ001.
Schematic format `20250114` is taken from that installed template and accepted by installed KiCad 10.0.7; generator is truthfully `rosmc_bootstrap`. No existing schematic UUID or format header was overwritten.
PCB was serialized by native KiCad 10.0.7 `pcbnew`: format `20260206`, four copper layers, 1.6 mm, revision A1. Board outline and design rules remain Phase 7 work.
No circuit components, ports or wiring have been drawn. Child notes describe planned interfaces; title blocks are A1. Root metadata lists the bootstrap scope.
Minimal project JSON supplies filename/version and revision variable; no electrical-rule exclusions configured.

## D005 — 2026-12-08 — Installed and local libraries
Decision: keep standard libraries in existing global tables; register only `rosmc` in project-level tables with `${KIPRJMOD}/libs/...` URIs.
Reason: avoid vendor-library copies and machine-specific absolute paths in project registrations.
Alternatives: copying standard libraries or adding them individually to project tables (unnecessary).
Source: actual installed `share/kicad/template/sym-lib-table`, `fp-lib-table`, and footprint model references; existing `%APPDATA%/kicad/10.0/{sym-lib-table,fp-lib-table}`.
Verified paths/variables:

| Variable | Installed directory |
|---|---|
| `KICAD10_SYMBOL_DIR` | `C:/Program Files/KiCad/10.0/share/kicad/symbols` |
| `KICAD10_FOOTPRINT_DIR` | `C:/Program Files/KiCad/10.0/share/kicad/footprints` |
| `KICAD10_3DMODEL_DIR` | `C:/Program Files/KiCad/10.0/share/kicad/3dmodels` |

These are KiCad built-in path variables; they need not appear as process environment variables. User `kicad_common.json` environment overrides are empty. Global tables already include the installed template tables through a `KiCad` Table entry; they were not changed.
Local empty symbol library uses installed KiCad 10 symbol-library format `20251024`; CLI SVG export loads it. Empty footprint directory is retained with `.gitkeep`; no custom assets created/downloaded.
Inventory reports actual names only. Generic symbols/packages and assigned footprints are candidates, not final choices, pinout verification or sourcing approval. Missing defaults are distinguished from missing exact symbols. No external assets proposed, so no external license assumptions made.

## D006 — 2026-12-08 — Authorized scope and directory persistence
Decision: include only Phase 1 plus the user-authorized local library initialization and installed-name gap inventory; leave Phase 2 status TODO.
Reason: user explicitly limits work to bootstrap and Phase 2 task 5, and requests empty local libraries now.
Alternatives: defer all local registration until Phase 2 (would omit requested work).
Source: user task §§4–6 and final-report instruction.
Deviations: empty local libraries are initialized before custom parts are needed (explicit user override of Phase 2 task 3's “only when needed” wording); full Phase 2 selection, source verification, pin map and custom library creation remain deferred. Only this narrow Phase 2 exception is authorized.
Use `.gitkeep` in otherwise empty tracked directories. `out/` exists locally and is ignored except the allowed `out/release/` path; generated reports/PDFs are not committed. No empty firmware directory or firmware files created; LICENSE remains untouched.

## D007 — 2026-12-08 — Existing specification tensions
Decision: log evident document conflicts for the phase that implements each affected block, without choosing circuitry in bootstrap.
Reason: AGENTS prohibits silent conflict resolution and the user prohibits final part selection/design now.
Alternatives: silently relax requirements (prohibited).
Source: `docs/open_questions.md` OQ002–OQ005; higher-precedence SPECS governs eventual implementation.
