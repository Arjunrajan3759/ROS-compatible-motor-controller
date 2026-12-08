"""Inventory installed standard-library names; presence is not part approval."""
from pathlib import Path
import argparse
from datetime import date
import os
import re
from kicad_runner import cli, ROOT

# label, symbol-name regex (qualified library:name), footprint-name regex.
# For ICs, None means use existing symbol Footprint metadata (including inheritance).
REQUIRED = [
    ('ESP32-S3-WROOM-1', r'RF_Module:ESP32-S3-WROOM-1$', None),
    ('DRV8874', r':DRV8874[^:]*$', None),
    ('ICM-42688-P', r':ICM-42688-P[^:]*$', None),
    ('BMI270', r':BMI270[^:]*$', None),
    ('TPS3431', r':TPS3431[^:]*$', None),
    ('TPS343x family', r':TPS343\d[^:]*$', None),
    ('74LVC2G17', r':74LVC2G17$', None),
    ('74LVC1G11', r':74LVC1G11$', None),
    ('AP63205', r':AP63205[^:]*$', None),
    ('USBLC6-2', r':USBLC6-2[^:]*$', None),
    ('USB_C_Receptacle', r':USB_C_Receptacle', r'Connector_USB:USB_C_Receptacle'),
    ('XT60', r'Connector_Generic:Conn_01x02$', r':.*XT60'),
    ('JST_XH 4-pin', r'Connector_Generic:Conn_01x04$', r'Connector_JST:JST_XH_.*1x04.*P2\.50mm'),
    ('JST_SH 4-pin (Qwiic)', r'Connector_Generic:Conn_01x04$', r'Connector_JST:JST_SH_.*1x04.*P1\.00mm'),
    ('Screw terminal 5.08 mm 2-pos', r'Connector_Generic:Conn_01x02$', r'TerminalBlock[^:]*:.*1x02.*P5\.08mm'),
    ('Pin header 2x04 2.54 mm', r'Connector_Generic:Conn_02x04_Odd_Even$', r'Connector_PinHeader_2\.54mm:PinHeader_2x04_P2\.54mm_Vertical$'),
    ('Pin header 1x04 2.54 mm', r'Connector_Generic:Conn_01x04$', r'Connector_PinHeader_2\.54mm:PinHeader_1x04_P2\.54mm_Vertical$'),
    ('SMBJ TVS diode', r'Device:D_TVS$', r'Diode_SMD:D_SMB$'),
    ('PTC/fuse 1812', r'Device:(Polyfuse|Fuse)$', r'Fuse:Fuse_1812_4532Metric$'),
    ('SMD fuse', r'Device:Fuse$', r'Fuse:Fuse_.*(SMD|Metric)'),
    ('P-channel MOSFET SOT-23', r'Device:Q_PMOS$', r'Package_TO_SOT_SMD:SOT-23$'),
    ('P-channel MOSFET power package', r'Device:Q_PMOS$', r'Package_TO_SOT_SMD:TO-252-2$'),
    ('Schottky SMA', r'Device:D_Schottky$', r'Diode_SMD:D_SMA$'),
    ('Schottky SOD-123', r'Device:D_Schottky$', r'Diode_SMD:D_SOD-123$'),
    ('Inductor 4-6 mm power', r'Device:L$', r'Inductor_SMD:L_.*[456]\.\d+x[456]\.\d+mm'),
    ('M3 mounting hole', r'Mechanical:MountingHole$', r'MountingHole:MountingHole_3\.2mm_M3$'),
    ('Fiducial', r'Mechanical:Fiducial$', r'Fiducial:Fiducial_1mm_Mask2mm$'),
    ('Test point round pad', r'Connector:TestPoint$', r'TestPoint:TestPoint_Pad_D1\.0mm$'),
]


def inventory(symbol_dir, footprint_dir):
    symbols = {}
    # Name indexing uses the installed standard libraries' one-tab top-level form.
    # Nested graphical symbol units use two tabs and are deliberately excluded.
    start = re.compile(r'^\t\(symbol "([^"\n]+)"', re.M)
    for file in sorted(symbol_dir.glob('*.kicad_sym')):
        content = file.read_text(encoding='utf-8')
        found = list(start.finditer(content))
        if '(symbol ' in content and not found:
            raise ValueError(f'Unsupported symbol indentation in {file}; refusing incomplete inventory')
        for i, match in enumerate(found):
            block = content[match.end():found[i+1].start() if i+1 < len(found) else len(content)]
            fp = re.search(r'\(property "Footprint" "([^"\n]*)"', block)
            parent = re.search(r'\(extends "([^"\n]+)"', block)
            symbols[f'{file.stem}:{match[1]}'] = (fp[1] if fp else '', f'{file.stem}:{parent[1]}' if parent else '')
    footprints = {f'{folder.stem}:{p.stem}' for folder in footprint_dir.glob('*.pretty') for p in folder.glob('*.kicad_mod')}
    if not symbols or not footprints:
        raise ValueError('Standard symbol or footprint inventory is empty')
    return symbols, footprints


def resolve_fp(name, symbols, seen=None):
    seen = set() if seen is None else seen
    if name in seen:
        raise ValueError(f'Cyclic symbol inheritance: {name}')
    seen.add(name)
    footprint, parent = symbols[name]
    if footprint:
        return footprint
    return resolve_fp(parent, symbols, seen) if parent in symbols else ''


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('parts', nargs='*', help='Default-item labels or literal name fragments; omit for full required list')
    parser.add_argument('--symbol-dir', type=Path)
    parser.add_argument('--footprint-dir', type=Path)
    parser.add_argument('--report', type=Path, default=ROOT / 'docs/library_gap_report.md')
    parser.add_argument('--strict', action='store_true', help='Return FAIL if any item has a gap')
    args = parser.parse_args()
    binary, version = cli()
    share = Path(binary).resolve().parents[1] / 'share/kicad'
    symdir = args.symbol_dir or Path(os.environ.get('KICAD10_SYMBOL_DIR', share / 'symbols'))
    fpdir = args.footprint_dir or Path(os.environ.get('KICAD10_FOOTPRINT_DIR', share / 'footprints'))
    if not symdir.is_dir() or not fpdir.is_dir():
        raise ValueError(f'Standard library directories missing: {symdir}, {fpdir}; pass explicit directory options')
    symbols, footprints = inventory(symdir, fpdir)
    selected = REQUIRED
    if args.parts:
        known = {row[0].casefold(): row for row in REQUIRED}
        selected = [known.get(part.casefold(), (part, re.escape(part), re.escape(part))) for part in args.parts]
    rows, gaps = [], []
    nsym = nfp = 0
    for label, sympattern, fppattern in selected:
        matches = sorted(name for name in symbols if re.search(sympattern, name, re.I))
        if fppattern is None:
            candidates = {resolve_fp(name, symbols) for name in matches}
            fps = sorted(name for name in candidates if name in footprints)
            note = 'Footprints from found symbol metadata, checked against installed files.'
            if matches and not fps:
                note = 'Symbol exists but has no installed default footprint assignment; package verification/assignment is Phase 2 work. This does not prove a suitable generic footprint is absent.'
            if not matches:
                note = 'Exact symbol absent; footprint not inferred without a verified package. Phase 2 follow-up.'
        else:
            fps = sorted(name for name in footprints if re.search(fppattern, name, re.I))
            note = 'Generic symbol/package candidates only; pin mapping, geometry and ratings require Phase 2 verification.'
        nsym += bool(matches)
        nfp += bool(fps)
        if not matches or not fps:
            gaps.append(label)
        def cell(items):
            return ('Y: ' + '<br>'.join(f'`{x}`' for x in items[:5]) + (f'<br>({len(items)} total; first 5 shown)' if len(items)>5 else '')) if items else 'N'
        rows.append(f'| {label} | {cell(matches)} | {cell(fps)} | {note} |')
    content = f'''# Library gap report
Date: {date.today().isoformat()} | KiCad CLI: {version}

Generated by `tools/check_libs.py` from actual installed names.
Symbols: `{symdir}` ({len(symbols)} top-level names).
Footprints: `{fpdir}` ({len(footprints)} files).

Presence is an inventory result, not approval of electrical suitability, pinout, sourcing, package compatibility or license for copied assets. No assets copied/downloaded.
IC footprints come only from found symbol metadata; missing IC packages are not guessed.

| Required item | Symbol found (library:name) | Footprint found (library:name) | Notes |
|---|---|---|---|
''' + '\n'.join(rows) + f'\n\nItems: {len(selected)}; symbol found {nsym}, missing {len(selected)-nsym}; footprint found {nfp}, missing {len(selected)-nfp}; complete pairs {len(selected)-len(gaps)}; items with gaps {len(gaps)}.\n\nPhase 2 follow-up: ' + (', '.join(gaps) or 'None from name inventory.') + '.\n'
    args.report.parent.mkdir(parents=True, exist_ok=True)
    args.report.write_text(content, encoding='utf-8', newline='\n')
    print(f'{"FAIL" if args.strict and gaps else "PASS"}: inventory completed; {len(selected)} items, symbols {nsym}/{len(selected)}, footprints {nfp}/{len(selected)}, {len(gaps)} items with gaps; report {args.report}')
    if gaps:
        print('Phase 2 gaps: ' + ', '.join(gaps))
    return int(bool(args.strict and gaps))


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, ValueError, RuntimeError) as exc:
        print(f'FAIL: library inventory: {exc}')
        raise SystemExit(1)
