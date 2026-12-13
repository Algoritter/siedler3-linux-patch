#!/usr/bin/env python3
"""Build the patched exe with build.py and write the differences into patch_siedler3.py.

    python3 src/make_table.py /path/to/original/S3.EXE
"""
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import build  # noqa: E402

old = Path(sys.argv[1]).read_bytes()
new = build(Path(sys.argv[1]))
assert len(old) == len(new)

lines, i = [], 0
while i < len(old):
    if old[i] == new[i]:
        i += 1
        continue
    end = i
    while end < len(old) and old[end] != new[end] and end - i < 32:
        end += 1
    lines.append(f'{i:06x} {new[i:end].hex()}')
    i = end

patcher = Path(__file__).resolve().parent.parent / 'patch_siedler3.py'
text = re.sub(r'(TABLE = """\n).*?(""")', lambda m: m[1] + ''.join(f'{x}\n' for x in lines) + m[2],
              patcher.read_text(), flags=re.DOTALL)
patcher.write_text(text)
print(f'{len(lines)} entries written')
