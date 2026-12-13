#!/usr/bin/env python3
"""Rebuild the patched S3.EXE from your original with the readable patch scripts.

    python3 src/build.py /path/to/original/S3.EXE -o S3-patched.EXE

Works in a temporary folder; the original is only read.
"""
import argparse
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

STEPS = [
    ('resolution.py', '3840', '2160'),
    ('sidebar_redraw.py', '3840x2160'),
    ('map_under_menu.py', '3840x2160'),
    ('sort_lists.py', 'karte', '3840x2160'),
    ('hotkeys.py',),
]


def build(original: Path) -> bytes:
    with tempfile.TemporaryDirectory() as tmp:
        src, work = Path(tmp) / 'src', Path(tmp) / 'arbeit' / 'spiel'
        shutil.copytree(Path(__file__).resolve().parent, src)
        work.mkdir(parents=True)
        shutil.copyfile(original, work / 'S3.EXE')
        for script, *args in STEPS:
            subprocess.run([sys.executable, '-I', str(src / script), *args],
                           check=True, stdout=subprocess.DEVNULL)
        return (work / 'S3-tasten.EXE').read_bytes()


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('original', type=Path)
    ap.add_argument('-o', '--output', type=Path, required=True)
    args = ap.parse_args()
    if args.output.exists():
        sys.exit(f'{args.output} exists already.')
    args.output.write_bytes(build(args.original))
    print(f'Written: {args.output}')


if __name__ == '__main__':
    main()
