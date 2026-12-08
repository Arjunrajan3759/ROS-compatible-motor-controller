"""Create-only reproducible empty project; validates immediately with KiCad CLI."""
from pathlib import Path
from uuid import uuid5, NAMESPACE_URL
import argparse
import json
import subprocess
from kicad_runner import cli, ROOT
from check_hierarchy import EXPECTED, check


def uid(name):
    return str(uuid5(NAMESPACE_URL, 'rosmc:A1:bootstrap:' + name))


def write(path, text):
    if path.exists():
        raise ValueError(f'Refusing to overwrite {path}')
    path.write_text(text, encoding='utf-8', newline='\n')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--generate', action='store_true')
    args = parser.parse_args()
    if not args.generate:
        check(ROOT)
        print('PASS: existing bootstrap hierarchy checked; no files rewritten')
        return
    binary, _ = cli()
    hw = ROOT / 'hardware'
    # Installed blank template uses this accepted schematic format; own generator ID is truthful.
    def start(name):
        root_note = ' (comment 1 "Ports: none at bootstrap. Power: no rails wired; hierarchical wiring deferred.")' if name == 'root' else ''
        return f'''(kicad_sch (version 20250114) (generator "rosmc_bootstrap")
  (uuid "{uid(name)}") (paper "A4")
  (title_block (title "ROSMC - {name}") (rev "A1"){root_note})
  (lib_symbols)
'''
    ports = {
        'power_input': 'Ports: VMOTOR. Rails/local: GND, VIN_RAW.',
        'logic_power': 'Ports (planned): VMOTOR, VBUS_IN. Rails: GND, 5V_SYS, 3V3; VBUS local.',
        'mcu_comms': 'Ports (planned): M1_PWM, M1_DIR, M2_PWM, M2_DIR, M1_ENCA, M1_ENCB, M2_ENCA, M2_ENCB, M1_ISENSE, M2_ISENSE, M1_nFAULT, M2_nFAULT, MCU_EN, WDI, ESTOP_OK, WDOG_OK, I2C_SDA, I2C_SCL, IMU_INT, VBAT_ADC, EXP_TX, EXP_RX, EXP_IO1..EXP_IO6, VBUS_IN. Rails: 3V3, 5V_SYS, GND; VBUS local.',
        'motor_channel': 'Ports (planned): VMOTOR, PWM, DIR, EN_GATED, ENC_A, ENC_B, ISENSE, nFAULT. Rails: 3V3, 5V_SYS, GND.',
        'sensors': 'Ports (planned): VMOTOR, I2C_SDA, I2C_SCL, IMU_INT, VBAT_ADC. Rails: 3V3, GND.',
        'safety': 'Ports (planned): MCU_EN, WDI, ESTOP_OK, WDOG_OK, EN_GATED. Rails: 3V3, GND.',
        'expansion': 'Ports (planned): I2C_SDA, I2C_SCL, EXP_TX, EXP_RX, EXP_IO1..EXP_IO6. Rails: 3V3, 5V_SYS, GND.',
    }
    for stem, note in ports.items():
        # Split long notes to keep the blank-sheet title frame readable.
        import textwrap
        note = '\\n'.join(textwrap.wrap(note, 95))
        write(hw / 'sheets' / f'{stem}.kicad_sch', start(stem) + f'''  (text "{note}" (at 30 30 0) (effects (font (size 1.27 1.27)) (justify left)) (uuid "{uid(stem + ':note')}"))
  (embedded_fonts no)
)\n''')
    root = start('root')
    for i, (name, (stem, page)) in enumerate(EXPECTED.items()):
        x, y = 25 + (i % 2) * 125, 25 + (i // 2) * 37
        root += f'''  (sheet (at {x} {y}) (size 100 24)
    (stroke (width 0.1524) (type solid)) (fill (color 0 0 0 0))
    (uuid "{uid(name + ':instance')}")
    (property "Sheetname" "{name}" (at {x} {y-2} 0) (effects (font (size 1.27 1.27)) (justify left)))
    (property "Sheetfile" "sheets/{stem}.kicad_sch" (at {x} {y+26} 0) (effects (font (size 1.27 1.27)) (justify left)))
    (instances (project "rosmc" (path "/{uid('root')}" (page "{page}"))))
  )
'''
    root += '  (sheet_instances (path "/" (page "1")))\n  (embedded_fonts no)\n)\n'
    write(hw / 'rosmc.kicad_sch', root)
    write(hw / 'rosmc.kicad_pro', json.dumps({'meta': {'filename': 'rosmc.kicad_pro', 'version': 1}, 'text_variables': {'REVISION': 'A1'}}, indent=2) + '\n')
    bundled_python = Path(binary).parent / ('python.exe' if Path(binary).suffix == '.exe' else 'python3')
    subprocess.run([str(bundled_python), str(ROOT / 'tools/create_empty_pcb.py'), '--output', str(hw / 'rosmc.kicad_pcb')], check=True)
    dest = ROOT / 'out/checks'
    dest.mkdir(parents=True, exist_ok=True)
    for command, output, source in [(['sch', 'erc'], 'bootstrap-erc.rpt', 'rosmc.kicad_sch'), (['sch', 'export', 'pdf'], 'bootstrap.pdf', 'rosmc.kicad_sch'), (['pcb', 'drc'], 'bootstrap-drc.rpt', 'rosmc.kicad_pcb')]:
        subprocess.run([binary, *command, '--help'], check=True, stdout=subprocess.DEVNULL)
        subprocess.run([binary, *command, '--output', str(dest / output), str(hw / source)], check=True)
        if not (dest / output).is_file():
            raise ValueError(f'Missing {output}')
    check(ROOT)
    print('PASS: bootstrap generated; CLI ERC, PDF and PCB DRC load/report checks completed (not release validation)')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'FAIL: bootstrap: {exc}')
        raise SystemExit(1)
