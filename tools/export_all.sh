#!/usr/bin/env bash
set -u
script_dir="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)" || { echo 'FAIL: cannot locate tools'; exit 1; }
if [[ -x "$script_dir/../.venv/Scripts/python.exe" ]]; then
  python_cmd=("$script_dir/../.venv/Scripts/python.exe")
elif [[ -x "$script_dir/../.venv/bin/python" ]]; then
  python_cmd=("$script_dir/../.venv/bin/python")
elif command -v python3 >/dev/null 2>&1; then
  python_cmd=(python3)
elif command -v py >/dev/null 2>&1; then
  python_cmd=(py -3)
else
  echo 'FAIL: Python 3 not found'; exit 1
fi
"${python_cmd[@]}" "$script_dir/kicad_runner.py" export_all "$@"
exit $?
