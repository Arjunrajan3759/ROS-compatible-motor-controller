"""Validate ARCH section 3 hierarchy, including instance paths and pages."""
from pathlib import Path
import argparse
from sexpr import parse, children, one

EXPECTED = {
    'PWR_IN': ('power_input', '2'), 'LOGIC_PWR': ('logic_power', '3'),
    'MCU': ('mcu_comms', '4'), 'M1': ('motor_channel', '5'),
    'M2': ('motor_channel', '6'), 'SENSORS': ('sensors', '7'),
    'SAFETY': ('safety', '8'), 'EXPANSION': ('expansion', '9'),
}


def check(root):
    hw = root / 'hardware'
    expected_files = {f'{item[0]}.kicad_sch' for item in EXPECTED.values()}
    actual = {p.name for p in (hw / 'sheets').glob('*.kicad_sch')}
    if actual != expected_files:
        raise ValueError(f'Sheet files differ: missing={expected_files-actual}, extra={actual-expected_files}')
    if {p.name for p in hw.glob('*.kicad_sch')} != {'rosmc.kicad_sch'}:
        raise ValueError('Expected exactly one root schematic')
    data = parse((hw / 'rosmc.kicad_sch').read_text(encoding='utf-8'))
    if data[0] != 'kicad_sch' or children(data, 'symbol') or children(data, 'lib_symbols') != [['lib_symbols']]:
        raise ValueError('Root must be a schematic with no components or cached symbols')
    root_path = one(one(data, 'sheet_instances'), 'path')
    if root_path[1] != '/' or one(root_path, 'page')[1] != '1':
        raise ValueError('Root page must be 1')
    uid = one(data, 'uuid')[1]
    sheets = children(data, 'sheet')
    if len(sheets) != 8:
        raise ValueError(f'Expected 8 sheet instances, found {len(sheets)}')
    seen, ids = set(), set()
    for sheet in sheets:
        props = {p[1]: p[2] for p in children(sheet, 'property')}
        name = props.get('Sheetname')
        if name not in EXPECTED or name in seen:
            raise ValueError(f'Unexpected or duplicate instance {name}')
        seen.add(name)
        stem, page = EXPECTED[name]
        if props.get('Sheetfile') != f'sheets/{stem}.kicad_sch':
            raise ValueError(f'{name}: wrong referenced file')
        sheet_uid = one(sheet, 'uuid')[1]
        if sheet_uid in ids:
            raise ValueError('Duplicate sheet UUID')
        ids.add(sheet_uid)
        project = one(one(sheet, 'instances'), 'project')
        path = one(project, 'path')
        if project[1] != 'rosmc' or path[1] != f'/{uid}' or one(path, 'page')[1] != page:
            raise ValueError(f'{name}: incorrect project, instance path or page (expected {page})')
    for file in [hw / 'rosmc.kicad_sch', *sorted((hw / 'sheets').glob('*.kicad_sch'))]:
        sch = parse(file.read_text(encoding='utf-8'))
        if sch[0] != 'kicad_sch' or one(one(sch, 'title_block'), 'rev')[1] != 'A1':
            raise ValueError(f'{file}: missing schematic or revision A1')
    print('PASS: 7 child files + root; 8 instances; shared M1/M2 file; pages 1-9; no root components; revision A1')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--root', type=Path, default=Path(__file__).resolve().parents[1])
    args = parser.parse_args()
    try:
        check(args.root)
    except (OSError, ValueError, IndexError) as exc:
        print(f'FAIL: hierarchy: {exc}')
        raise SystemExit(1)
