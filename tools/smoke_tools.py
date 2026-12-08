"""Execute every tool entry point and verify clear, expected PASS/FAIL results."""
from pathlib import Path
import json
import os
import shutil
import subprocess
import sys
from kicad_runner import ROOT


def main():
    if '--self-check' in sys.argv:
        print('PASS: smoke harness self-invocation; full run excludes recursion')
        return 0
    tools_dir = ROOT/'tools'
    bash = Path('C:/Program Files/Git/bin/bash.exe') if os.name == 'nt' else shutil.which('bash')
    if not bash or not Path(bash).is_file():
        raise RuntimeError('bash required to smoke-test the .sh entry points')
    records = []
    for file in sorted(tools_dir.iterdir()):
        if file.suffix not in {'.py', '.ps1', '.sh'}:
            continue
        extra = []
        expected = 1 if file.stem in {'check_bom', 'check_nets', 'export_all'} else 0
        if file.stem == 'kicad_runner':
            extra = ['check_env']
        elif file.stem == 'smoke_tools':
            extra = ['--self-check']
        elif file.stem == 'run_drc':
            extra = ['--load-only']
        if file.suffix == '.py':
            command = [sys.executable, str(file), *extra]
        elif file.suffix == '.ps1':
            command = ['powershell', '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', str(file), *extra]
        else:
            command = [str(bash), str(file), *extra]
        print('RUN: ' + file.name, flush=True)
        try:
            result = subprocess.run(command, cwd=ROOT, capture_output=True, text=True, encoding='utf-8', errors='replace', timeout=240)
            output = result.stdout + result.stderr
            clear = any(line.startswith('PASS:') if expected == 0 else line.startswith('FAIL:') for line in output.splitlines())
            ok = result.returncode == expected and clear and 'Traceback (most recent call last)' not in output
            record = {'script': file.name, 'command': command, 'expected_exit': expected, 'exit': result.returncode, 'ok': ok, 'output': output}
        except (OSError, subprocess.TimeoutExpired) as exc:
            ok = False
            record = {'script': file.name, 'command': command, 'ok': False, 'error': str(exc)}
        records.append(record)
        print(f'{"PASS" if ok else "FAIL"}: {file.name}; expected exit {expected}, got {record.get("exit", "exception")}', flush=True)
    dest = ROOT/'out/checks/smoke.json'
    dest.parent.mkdir(parents=True, exist_ok=True)
    dest.write_text(json.dumps(records, indent=2), encoding='utf-8')
    failures = [record['script'] for record in records if not record['ok']]
    print(f'{"FAIL" if failures else "PASS"}: {len(records)} entry points; {len(failures)} unexpected failures; evidence {dest}')
    return int(bool(failures))


if __name__ == '__main__':
    try:
        raise SystemExit(main())
    except (OSError, RuntimeError) as exc:
        print(f'FAIL: smoke harness: {exc}')
        raise SystemExit(1)
