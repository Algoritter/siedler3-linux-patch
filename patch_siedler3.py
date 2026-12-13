#!/usr/bin/env python3
"""Widescreen fix for The Settlers III (GOG, S3.EXE).

    python3 patch_siedler3.py "/path/to/game folder"            patch (original is saved first)
    python3 patch_siedler3.py --check "/path/to/game folder"    only report the state
    python3 patch_siedler3.py --restore "/path/to/game folder"  put the original back

The path may be the game folder or S3.EXE itself. Only the Python standard library is used.
"""
import argparse
import hashlib
import os
import shutil
import subprocess
import sys
from pathlib import Path

ORIGINAL_SHA256 = '00a925cfdcfc3349b5d0f3b8a4c312f01b813e363b4464f6f3d6de17804d950b'
PATCHED_SHA256 = 'bd41fb26ddce9977c5770bd6f356cd9204b84d71d8ca5fc604111d26d41ae5b0'

# BEGIN PATCH TABLE (written by src/make_table.py): file offset, new bytes
TABLE = """
0001f8 0040
005a77 86c1
005a8d 86c1
005ab5 86c1
005abf 86c1
005ac9 86c1
005ada 85c1
005c90 e98bee24
005c95 909090909090909090909090909090909090909090
02c6ba 402f06
02cea9 7c
02ef7c 31c990909090
02f04b 0c
02f1ee 0c
05b3de e85a941f0090
05b488 e8b0931f0090
05b4e3 e855931f0090
05b59f e899921f0090
05b692 e8c2911f0090
05b898 e8bc8f1f0090
05baa8 e8ac8d1f0090
05bcb8 e89c8b1f0090
05bebf e895891f0090
05c7ab e88d801f0090
0a99c7 08
0b275e 0606
0b27a1 60
0b27b2 0202
0b2b34 e9071e1a00909090
0b2ce5 e9661c1a0090
0b2d6d 5802
0b2d76 00f705
0b2d7d 600006
0b2d84 c00906
0b2d8e 201306
0b2d95 801c06
0b2d9c e02506
0b2dad 5802
0b2db7 5802
0b2dc1 5902
0b2dc5 83c404909031c0909090
0b2dd1 0c
0b2e7c 08
0b2fa5 08
0b2ff9 2601
0b3006 2601
0b3317 97c1
0b332c 89c1
0b333b 89c1
0b334b 6230
0b3371 89c1
0b338a 89c1
0b33a7 89c1
0b33b5 89c1
0b33be 31d290909090
0b33c9 89c1
0b33e1 89c1
0b33e8 89c1
0b33f5 89c1
0b33fe 31c0909090
0b3408 89c1
0b342d 89c1
0b3449 89c1
0b3451 89c1
0b3461 89c1
0b346a 31d290909090
0b3475 89c1
0b348d 89c1
0b34a5 89c1
0b34d5 5802
0b34e5 600006
0b3567 5802
0b3577 201306
0b366a e901131a
0c2461 85c1
0c6d70 e90bdd180090
0c6ec0 7008
0c6ee4 0f
0c6ef8 0e
0c6f01 2908
0c74c4 e9d7d518
0c74c9 9090909090909090
0c7682 7008
0c768d 0f
0c7699 0f
0c76b2 0e
0c76c0 2908
0c8605 08
0c88b7 a4
0c88e0 a4
0c8938 65
0c8961 65
0c92ca a4
0c92f3 a4
0c934b 65
0c9374 65
0d071a a4
0d0747 a4
0d079f 65
0d07c8 65
0d309c 08
0d5a97 08
0d7c9d 5802
0d7cba 00f705
0d7cd0 00f705
0d7ce5 00f705
0d7cf9 00f705
0d7d0e 00f705
0d7d2b 00f705
0d7d3f 600006
0d7d48 600006
0d7d5d 5802
0d7d7a 00f705
0d7d90 00f705
0d7da5 00f705
0d7db9 00f705
0d7dce 00f705
0d7deb 00f705
0d7dff 600006
0d7e08 600006
0d7e1d 5802
0d7e3a c00906
0d7e56 c00906
0d7e71 c00906
0d7e8c c00906
0d7ea7 c00906
0d7ec4 c00906
0d7edf c00906
0d7f02 c00906
0d7f16 201306
0d7f1f 201306
0d7f3d 5802
0d7f5a c00906
0d7f76 c00906
0d7f91 c00906
0d7fac c00906
0d7fc7 c00906
0d7fe4 c00906
0d7fff c00906
0d8022 c00906
0d8036 201306
0d803f 201306
0d805d 5802
0d807a c00906
0d8096 c00906
0d80b1 c00906
0d80cc c00906
0d80e7 c00906
0d8104 c00906
0d811f c00906
0d8142 c00906
0d8156 201306
0d815f 201306
0d817a 801c06
0d8186 5802
0d81b2 801c06
0d81c9 801c06
0d81de 801c06
0d81f3 801c06
0d8210 801c06
0d8224 e02506
0d822d e02506
0d82ff 86c1
0d831b 86c1
0d8340 86c1
0d8477 86c1
0d849a 86c1
0d84aa 86c1
0d8522 86c1
0d85b5 86c1
11b52a 1c
11b53c 4f
11b547 4e
11f16d 97c1
11f1fa 83c1
11f50d e97e53130090909090
11f548 e9635313
11f54d 90909090
11f582 58
11f5a3 59
11f88f 86c1
11f8a6 86c1
11f8b9 86c1
11f8fb 86c1
11f92f 86c1
11f95d 89c1
11f98d 97c1
11f9b0 0c
11fa09 e9c24e130090
11fa1c 909090909090
11fa63 e9884e130090
122411 08
122f68 08
1234ad 85c1
1234c9 86c1
1234cf 86c1
1234d5 86c1
1234db 86c1
1234ed 86c1
123505 89c1
125a83 bb010000
125a88 e863f012
125a8d 9090
125b42 e8b9ef12009090
125c07 bb030000
125c0c e8ffee12
125c11 9090
14ca39 0c
14ca4d 31ed90909090
14caef 0c
14cb32 0c
14cc76 e9957c1000
14cc9c 0c
14ccde 0c
14ccf9 0c
14cd1a 0c
14cdcd 0c
14ce0e 9090
14ce82 08
14ce99 65
14ceb2 65
14cecb 65
14ced4 65
14cefa 08
14cf1e 65
14cf45 65
14d067 65
14d07e 65
14d09a 65
14d106 65
14d13a 65
14d152 65
14d27f 65
14d332 65
14d34a 65
14d4aa e9
14d4ac 741000909090
22f43e 85c1
22f44e 86c1
242cde 85c1
242cee 86c1
242d04 86c1
254800 a10c0f73
254805 3d2003
25480a 7d05b82003
254811 4839c17e0289c185c9790231c9a1100f73
254823 3d5802
254828 7d05b85802
25482f 4839c27e0289c285d2790231d2c3ff15b05265
254843 0fbfc8c1f81089c2e8b0ffffff89d0c1e0106689c8c3ff742408ff742408ff15
254863 bc5265
254867 508b44240c508b088b5004e889ffffff58890889500458c208
254890 8b8054d202
254896 2b05240f73
25489c 89430ce972acecff
2548b0 8b85d003
2548b6 2b0d240f73
2548bc 894804e98dacecff
2548d0 8d8330ffffff2b05240f73
2548dc e92eb1ecff
2548f0 2b15240f73
2548f6 83e20f89531ce968b1ecff
254910 03c305
254914 01
254917 894768e95c83efff
254920 8b711481c6
254926 01
254929 8b4dd003c6e97f8befff
254940 8b4f048b571431c0e9a3e3e5ff
254950 578bcbe8a803e6ffa1280f73
25495d 31ff897d0ce90dede5ff
254970 8b7d088b473cb901
25497b e9bce1e5ff
254a00 8007
254a04 800c
254a09 0f
254a0c 3804
254a10 0807
254a14 7008
254a20 8b0c85
254a24 4a65
254a27 8b14850c4a65
254a2e 890d0c0f73
254a34 8915100f73
254a3a 89151c0f73
254a40 81e9d8
254a46 890d180f73
254a4c 83ea478915200f73
254a55 c3
254a60 506a0231c9e85524e7ff58e8b0ffffffc3
254a80 8b44240483f8027705e8d2ffffffc204
254aa0 8d41ff83f80277378b0c85
254aac 4a65
254aaf 3b0d0c0f73
254ab5 7428e8a4ffffff6a
254abe 6a
254ac0 6a10ff35100f73
254ac8 ff350c0f73
254ace 89f1e8bb83ddffc70544fd7d
254adb fa
254adf e9412ce7ff
254af0 813d0c0f73
254af6 8007
254afa c3
254b00 813d0c0f73
254b06 800c
254b0a c3
254b10 813d0c0f73
254b17 0f
254b1a c3
254b20 8b71586a
254b25 6a
254b27 6a108b4604ff35100f73
254b32 ff350c0f73
254b38 8b08e9b211dbff
"""
# END PATCH TABLE


def digest(data):
    return hashlib.sha256(data).hexdigest()


def find_exe(path):
    if path.is_dir():
        hits = [p for p in path.iterdir() if p.name.lower() == 's3.exe']
        if len(hits) != 1:
            sys.exit(f'No S3.EXE found in {path}')
        return hits[0]
    if not path.is_file():
        sys.exit(f'Not found: {path}')
    return path


def apply(original):
    data = bytearray(original)
    for line in TABLE.split('\n'):
        if line:
            offset, new = line.split()
            start, new = int(offset, 16), bytes.fromhex(new)
            data[start:start + len(new)] = new
    if digest(data) != PATCHED_SHA256:
        sys.exit('Internal error: the result has the wrong checksum. Nothing changed.')
    return bytes(data)


def game_running():
    try:
        return subprocess.run(['pgrep', '-xi', r's3\.exe'], capture_output=True).returncode == 0
    except FileNotFoundError:
        return False


def replace(target, data):
    tmp = target.with_name(target.name + '.tmp')
    tmp.write_bytes(data)
    shutil.copymode(target, tmp)
    os.replace(tmp, target)


def main():
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('path', type=Path, help='game folder or S3.EXE')
    group = ap.add_mutually_exclusive_group()
    group.add_argument('--check', action='store_true')
    group.add_argument('--restore', action='store_true')
    args = ap.parse_args()

    exe = find_exe(args.path)
    backup = exe.with_name(exe.name + '.original')
    current = exe.read_bytes()
    state = {ORIGINAL_SHA256: 'original', PATCHED_SHA256: 'patched'}.get(digest(current), 'unknown')
    print(f'{exe}: {state}')
    if args.check:
        return
    if state == 'unknown':
        sys.exit('This is not the supported GOG version. Nothing changed.')
    if state == ('original' if args.restore else 'patched'):
        print('Nothing to do.')
        return
    if game_running():
        sys.exit('The game is still running. Close it first.')

    if args.restore:
        if not backup.is_file() or digest(backup.read_bytes()) != ORIGINAL_SHA256:
            sys.exit(f'No valid backup at {backup}. Nothing changed.')
        replace(exe, backup.read_bytes())
        print('Original restored.')
    else:
        if not backup.exists():
            shutil.copy2(exe, backup)
        if digest(backup.read_bytes()) != ORIGINAL_SHA256:
            sys.exit(f'{backup} is not the original. Nothing changed.')
        replace(exe, apply(current))
        print(f'Patched. Original saved as {backup.name}.')


if __name__ == '__main__':
    main()
