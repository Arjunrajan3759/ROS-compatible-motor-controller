"""Cross-platform implementation behind the PowerShell and bash entry points."""
from pathlib import Path
import argparse
import os
import re
import shutil
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]


def cli():
    path = shutil.which('kicad-cli')
    fallback = Path('C:/Program Files/KiCad/10.0/bin/kicad-cli.exe')
    if not path and fallback.is_file():
        path = str(fallback)
    if not path:
        raise RuntimeError('KiCad CLI missing from PATH and Windows 10.0 install path')
    result = subprocess.run([path, '--version'], capture_output=True, text=True, check=True)
    version = result.stdout.strip()
    if not re.fullmatch(r'10\.0\.\d+(?:[-+].*)?', version):
        raise RuntimeError(f'Expected KiCad 10.0.x; found {version} at {path}')
    return path, version


def run(args):
    result = subprocess.run(args, cwd=ROOT, capture_output=True, text=True)
    print(result.stdout, end='')
    print(result.stderr, end='', file=sys.stderr)
    return result.returncode


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['check_env', 'run_erc', 'run_drc', 'export_all'])
    parser.add_argument('--load-only', action='store_true', help='Check parsing/report generation; allow rule violations (Phase 1 only)')
    args = parser.parse_args()
    if args.action == 'export_all':
        print('FAIL: full manufacturing export not implemented; scheduled for Phase 9')
        return 1
    path, version = cli()
    if args.action == 'check_env':
        git = subprocess.run(['git', '--version'], capture_output=True, text=True, check=True).stdout.strip()
        print(f'PASS: KiCad {version} ({path}); Python {sys.version.split()[0]} ({sys.executable}); {git}; standard library only')
        return 0
    kind = 'sch' if args.action == 'run_erc' else 'pcb'
    operation = 'erc' if kind == 'sch' else 'drc'
    filename = ROOT / 'hardware' / f'rosmc.kicad_{"sch" if kind == "sch" else "pcb"}'
    dest = ROOT / 'out' / 'checks'
    dest.mkdir(parents=True, exist_ok=True)
    report = dest / f'{operation}.rpt'
    # Remove the previous report so it cannot mask a failed command.
    report.unlink(missing_ok=True)
    if run([path, kind, operation, '--help']):
        raise RuntimeError('Cannot confirm command flags')
    command = [path, kind, operation, '--output', str(report)]
    if not args.load_only:
        command.append('--exit-code-violations')
    command.append(str(filename))
    status = run(command)
    if status or not report.is_file():
        print(f'FAIL: {operation.upper()} exit {status}, report exists={report.is_file()}')
        return status or 1
    print(f'PASS: {operation.upper()} {"load/report check only (violations allowed)" if args.load_only else "strict rule check"}; {report}')
    return 0


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError, subprocess.SubprocessError) as exc:
        print(f'FAIL: {exc}')
        raise SystemExit(1)
