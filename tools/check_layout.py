"""Phase 1 repository layout check, excluding out-of-scope firmware content."""
from pathlib import Path
import json
from check_hierarchy import check

ROOT = Path(__file__).resolve().parents[1]
DIRS = ['hardware', 'hardware/sheets', 'hardware/libs', 'hardware/libs/rosmc.pretty',
        'hardware/libs/3dmodels', 'bom', 'docs', 'docs/datasheets', 'docs/test_results', 'tools', 'out']
FILES = ['AGENTS.md', 'SPECS.md', 'ARCH.md', 'BLOCKS.md', 'PHASES.md', 'TESTS.md', 'LICENSE',
         '.gitignore', '.gitattributes', 'hardware/rosmc.kicad_pro', 'hardware/rosmc.kicad_pcb',
         'hardware/libs/rosmc.kicad_sym', 'hardware/sym-lib-table', 'hardware/fp-lib-table',
         'docs/pinmap.md', 'docs/power_budget.md', 'docs/decisions.md', 'docs/open_questions.md',
         'docs/bringup.md', 'docs/review_checklist.md', 'docs/datasheets/INDEX.md', 'tools/requirements.txt']


def main():
    missing = [name for name in DIRS if not (ROOT/name).is_dir()] + [name for name in FILES if not (ROOT/name).is_file()]
    if missing:
        raise ValueError('Missing paths: ' + ', '.join(missing))
    firmware = ROOT/'firmware'
    if firmware.exists() and any(firmware.iterdir()):
        raise ValueError('Phase 1 requires firmware absent or empty')
    json.loads((ROOT/'hardware/rosmc.kicad_pro').read_text(encoding='utf-8'))
    check(ROOT)
    print('PASS: required repository directories/files exist; project JSON parses; firmware absent or empty')


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError) as exc:
        print(f'FAIL: layout: {exc}')
        raise SystemExit(1)
