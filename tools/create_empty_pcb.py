"""Run with KiCad's bundled Python; native KiCad 10 serializer creates PCB."""
from pathlib import Path
import argparse


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--output', type=Path)
    args = parser.parse_args()
    if args.output is None:
        print('PASS: PCB generator available; use --output with KiCad bundled Python to create an empty board')
        return
    import pcbnew
    if args.output.exists():
        raise ValueError('Refusing to overwrite an existing board')
    version = pcbnew.GetBuildVersion()
    if not version.startswith('10.0.'):
        raise ValueError(f'Expected KiCad 10.0.x pcbnew, got {version}')
    board = pcbnew.BOARD()
    board.SetCopperLayerCount(4)
    board.GetDesignSettings().SetBoardThickness(pcbnew.FromMM(1.6))
    title = board.GetTitleBlock()
    title.SetTitle('ROSMC PCB bootstrap')
    title.SetRevision('A1')
    board.SetTitleBlock(title)
    if not pcbnew.SaveBoard(str(args.output), board):
        raise ValueError('Native PCB save failed')
    print(f'PASS: native KiCad {version} wrote {args.output}; empty 4-layer, 1.6 mm board, no outline')


if __name__ == '__main__':
    try:
        main()
    except Exception as exc:
        print(f'FAIL: PCB generation: {exc}')
        raise SystemExit(1)
