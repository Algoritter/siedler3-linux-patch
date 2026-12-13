#!/usr/bin/env python3
"""Step 2: redraw the control panel and the minimap every frame
(needed because the map is now drawn underneath them).

Inline comments are in German. Run through build.py.
"""
import hashlib, pathlib, sys

SPIEL = pathlib.Path(__file__).resolve().parent.parent / 'arbeit' / 'spiel'
# Auflösung -> SHA-256 der Vorlage S3-<Auflösung>.EXE
VORLAGEN = {
    '1920x1080': 'e5183f4e7b6e11970b082de321bbd008d460ad37b66e2bf524e002e10097b2d1',
    '3200x1800': 'c5fe51b37624c641e2f2a2e4379eb47e27c086d4ba618457538b4b8777df689c',
    '3840x2160': 'dff8a4baa9ae870e5e41617ede3a75f090a36b3666a2bea49377945ecfdcfd21',
}
GROESSE = sys.argv[1] if len(sys.argv) > 1 else '1920x1080'
if GROESSE not in VORLAGEN:
    sys.exit(f'keine bekannte Vorlage für {GROESSE!r}: {", ".join(VORLAGEN)}')
VORLAGE = SPIEL / f'S3-{GROESSE}.EXE'
SHA = VORLAGEN[GROESSE]
ZIEL = SPIEL / f'S3-{GROESSE}-leiste.EXE'

# (Adresse, alte Bytes, neue Bytes)
STELLEN = [
    (0x51f531, 'bb01000000', 'bb01000000'),   # nur geprueft: mov ebx,1
    (0x51f581, '89483c', '89583c'),           # mov [eax+0x3c],ecx -> ebx
    (0x51f5a2, '895140', '895940'),           # mov [ecx+0x40],edx -> ebx
]

daten = bytearray(VORLAGE.read_bytes())
if hashlib.sha256(daten).hexdigest() != SHA:
    sys.exit('Vorlage hat eine andere SHA-256, nichts geschrieben.')
for va, alt, neu in STELLEN:
    pos = va - 0x400000                       # in .text gilt Dateiversatz = RVA
    alt, neu = bytes.fromhex(alt), bytes.fromhex(neu)
    if bytes(daten[pos:pos + len(alt)]) != alt:
        sys.exit(f'Unerwartete Bytes bei {va:#x}, nichts geschrieben.')
    daten[pos:pos + len(neu)] = neu
ZIEL.write_bytes(daten)
print(f'{ZIEL}\n  SHA-256 {hashlib.sha256(daten).hexdigest()}')
