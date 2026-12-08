"""Initialize and validate project-relative empty local library registrations."""
from pathlib import Path
import argparse
from sexpr import parse, one, children
from kicad_runner import ROOT


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--initialize', action='store_true', help='Create missing empty libraries/tables; never overwrite')
    args = parser.parse_args()
    hw = ROOT/'hardware'
    if args.initialize:
        files = {'libs/rosmc.kicad_sym': '(kicad_symbol_lib (version 20251024) (generator "rosmc_bootstrap"))\n'}
        for table, kind, library in [('sym-lib-table', 'sym', 'libs/rosmc.kicad_sym'), ('fp-lib-table', 'fp', 'libs/rosmc.pretty')]:
            files[table] = f'({kind}_lib_table (version 7)\n  (lib (name "rosmc") (type "KiCad") (uri "${{KIPRJMOD}}/{library}") (options "") (descr "ROSMC project-local library"))\n)\n'
        for filename, text in files.items():
            dest = hw/filename
            if dest.exists():
                raise ValueError(f'Refusing to overwrite {dest}')
            dest.write_text(text, encoding='utf-8', newline='\n')
    for table, kind, relative, directory in [('sym-lib-table', 'sym', 'libs/rosmc.kicad_sym', False), ('fp-lib-table', 'fp', 'libs/rosmc.pretty', True)]:
        data = parse((hw/table).read_text(encoding='utf-8'))
        if data[0] != f'{kind}_lib_table' or len(children(data, 'lib')) != 1:
            raise ValueError(f'{table}: expected one local registration only')
        lib = one(data, 'lib')
        if one(lib, 'name')[1] != 'rosmc' or one(lib, 'type')[1] != 'KiCad':
            raise ValueError(f'{table}: invalid name/type')
        uri = one(lib, 'uri')[1]
        if uri != '${KIPRJMOD}/' + relative:
            raise ValueError(f'{table}: incorrect project-relative path')
        resolved = Path(uri.replace('${KIPRJMOD}', str(hw)))
        if not (resolved.is_dir() if directory else resolved.is_file()):
            raise ValueError(f'{table}: unresolved URI {uri}')
    if parse((hw/'libs/rosmc.kicad_sym').read_text(encoding='utf-8'))[0] != 'kicad_symbol_lib':
        raise ValueError('Invalid local symbol library')
    print('PASS: local symbol/footprint registrations resolve via ${KIPRJMOD}; standard libraries remain in existing global tables')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        print(f'FAIL: library registration: {exc}')
        raise SystemExit(1)
