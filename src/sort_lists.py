#!/usr/bin/env python3
"""Step 4: enlarge the per-row sort lists for figures, buildings and trees from 250 to 600
entries; without this, everything below row 125 is silently not drawn.

Inline comments are in German. Run through build.py.
"""
import hashlib
import struct
import sys
from pathlib import Path

SPIEL = Path(__file__).resolve().parent.parent / 'arbeit' / 'spiel'
# (Auflösung, Aufrufwort) -> SHA-256 der Vorlage
VORLAGEN = {
    ('1920x1080', ''): 'e5183f4e7b6e11970b082de321bbd008d460ad37b66e2bf524e002e10097b2d1',
    ('1920x1080', 'karte'): 'f68105fe3f7b78e8bfbeab3991fd9b211e85d7a2419b397d82dcb9a09b640457',
    ('3200x1800', ''): 'c5fe51b37624c641e2f2a2e4379eb47e27c086d4ba618457538b4b8777df689c',
    ('3840x2160', ''): 'dff8a4baa9ae870e5e41617ede3a75f090a36b3666a2bea49377945ecfdcfd21',
    ('3200x1800', 'karte'): 'dc74df26aa8559a3ca77cddb04875dab44966465e54e5085e30ba538983aed9e',
    ('3840x2160', 'karte'): '5cf110fb33b0256aa06c543cd934176c02e8b46c9514c43045c75c0d53489cff',
}
BASIS = 0x400000                     # in .text gilt Dateiversatz = RVA
PLAETZE = 600

# (Adresse des 4-Byte-Werts, alter Wert, neuer Wert)
STELLEN = [
    # Objekt der Spielansicht anlegen: 0x5f700 + 6 x 600 x 4
    (0x42c6ba, 0x5f700, 0x62f40),     # 0x42c6b9: push 0x5f700
    # Bildablauf: Listen leeren und zeichnen (0x4b26c0)
    (0x4b2d6d, 0xfa, 0x258),          # 0x4b2d6c: cmp eax,0xfa
    (0x4b2d76, 0x13a8c, 0x5f700),     # 0x4b2d73: mov [ebx+eax*4+0x13a8c],eax
    (0x4b2d7d, 0x13e74, 0x60060),     # 0x4b2d7a: mov [ebx+eax*4+0x13e74],esi
    (0x4b2d84, 0x4ad60, 0x609c0),     # 0x4b2d81: mov [ebx+eax*4+0x4ad60],eax
    (0x4b2d8e, 0x4b148, 0x61320),     # 0x4b2d8b: mov [ebx+eax*4+0x4b148],esi
    (0x4b2d95, 0x5edb4, 0x61c80),     # 0x4b2d92: mov [ebx+eax*4+0x5edb4],ecx
    (0x4b2d9c, 0x5f19c, 0x625e0),     # 0x4b2d99: mov [ebx+eax*4+0x5f19c],esi
    (0x4b2dad, 0xfa, 0x258),          # 0x4b2da7: mov [ebx+0x1425c],0xfa
    (0x4b2db7, 0xfa, 0x258),          # 0x4b2db1: mov [ebx+0x4b530],0xfa
    (0x4b2dc1, 0xfb, 0x259),          # 0x4b2dbb: mov [ebx+0x5f584],0xfb
    (0x4b34d5, 0xfa, 0x258),          # 0x4b34d3: cmp ecx,0xfa
    (0x4b34e5, 0x13e74, 0x60060),     # 0x4b34e2: mov eax,[ebx+ecx*4+0x13e74]
    (0x4b3567, 0xfa, 0x258),          # 0x4b3565: cmp ecx,0xfa
    (0x4b3577, 0x4b148, 0x61320),     # 0x4b3574: mov eax,[ebx+ecx*4+0x4b148]
    # Einfügen in Liste A (0x4d7c90)
    (0x4d7c9d, 0xfa, 0x258),          # 0x4d7c9c: cmp eax,0xfa
    (0x4d7cba, 0x13a8c, 0x5f700),     # 0x4d7cb7: mov edx,[ecx+eax*4+0x13a8c]
    (0x4d7cd0, 0x13a8c, 0x5f700),     # 0x4d7ccd: mov edx,[ecx+eax*4+0x13a8c]
    (0x4d7ce5, 0x13a8c, 0x5f700),     # 0x4d7ce2: mov edx,[ecx+eax*4+0x13a8c]
    (0x4d7cf9, 0x13a8c, 0x5f700),     # 0x4d7cf6: mov edx,[ecx+eax*4+0x13a8c]
    (0x4d7d0e, 0x13a8c, 0x5f700),     # 0x4d7d0b: mov edx,[ecx+eax*4+0x13a8c]
    (0x4d7d2b, 0x13a8c, 0x5f700),     # 0x4d7d28: mov [ecx+eax*4+0x13a8c],edx
    (0x4d7d3f, 0x13e74, 0x60060),     # 0x4d7d3c: mov edx,[ecx+eax*4+0x13e74]
    (0x4d7d48, 0x13e74, 0x60060),     # 0x4d7d45: mov [ecx+eax*4+0x13e74],edx
    # Einfügen in Liste A (zweite Art) (0x4d7d50)
    (0x4d7d5d, 0xfa, 0x258),          # 0x4d7d5c: cmp eax,0xfa
    (0x4d7d7a, 0x13a8c, 0x5f700),     # 0x4d7d77: mov edx,[ecx+eax*4+0x13a8c]
    (0x4d7d90, 0x13a8c, 0x5f700),     # 0x4d7d8d: mov edx,[ecx+eax*4+0x13a8c]
    (0x4d7da5, 0x13a8c, 0x5f700),     # 0x4d7da2: mov edx,[ecx+eax*4+0x13a8c]
    (0x4d7db9, 0x13a8c, 0x5f700),     # 0x4d7db6: mov edx,[ecx+eax*4+0x13a8c]
    (0x4d7dce, 0x13a8c, 0x5f700),     # 0x4d7dcb: mov edx,[ecx+eax*4+0x13a8c]
    (0x4d7deb, 0x13a8c, 0x5f700),     # 0x4d7de8: mov [ecx+eax*4+0x13a8c],edx
    (0x4d7dff, 0x13e74, 0x60060),     # 0x4d7dfc: mov edx,[ecx+eax*4+0x13e74]
    (0x4d7e08, 0x13e74, 0x60060),     # 0x4d7e05: mov [ecx+eax*4+0x13e74],edx
    # Einfügen in Liste B (0x4d7e10)
    (0x4d7e1d, 0xfa, 0x258),          # 0x4d7e1c: cmp eax,0xfa
    (0x4d7e3a, 0x4ad60, 0x609c0),     # 0x4d7e37: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d7e56, 0x4ad60, 0x609c0),     # 0x4d7e53: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d7e71, 0x4ad60, 0x609c0),     # 0x4d7e6e: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d7e8c, 0x4ad60, 0x609c0),     # 0x4d7e89: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d7ea7, 0x4ad60, 0x609c0),     # 0x4d7ea4: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d7ec4, 0x4ad60, 0x609c0),     # 0x4d7ec1: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d7edf, 0x4ad60, 0x609c0),     # 0x4d7edc: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d7f02, 0x4ad60, 0x609c0),     # 0x4d7eff: mov [ecx+eax*4+0x4ad60],edx
    (0x4d7f16, 0x4b148, 0x61320),     # 0x4d7f13: mov edx,[ecx+eax*4+0x4b148]
    (0x4d7f1f, 0x4b148, 0x61320),     # 0x4d7f1c: mov [ecx+eax*4+0x4b148],edx
    # Einfügen in Liste B (zweite Art) (0x4d7f30)
    (0x4d7f3d, 0xfa, 0x258),          # 0x4d7f3c: cmp eax,0xfa
    (0x4d7f5a, 0x4ad60, 0x609c0),     # 0x4d7f57: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d7f76, 0x4ad60, 0x609c0),     # 0x4d7f73: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d7f91, 0x4ad60, 0x609c0),     # 0x4d7f8e: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d7fac, 0x4ad60, 0x609c0),     # 0x4d7fa9: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d7fc7, 0x4ad60, 0x609c0),     # 0x4d7fc4: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d7fe4, 0x4ad60, 0x609c0),     # 0x4d7fe1: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d7fff, 0x4ad60, 0x609c0),     # 0x4d7ffc: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d8022, 0x4ad60, 0x609c0),     # 0x4d801f: mov [ecx+eax*4+0x4ad60],edx
    (0x4d8036, 0x4b148, 0x61320),     # 0x4d8033: mov edx,[ecx+eax*4+0x4b148]
    (0x4d803f, 0x4b148, 0x61320),     # 0x4d803c: mov [ecx+eax*4+0x4b148],edx
    # Einfügen in Liste B (dritte Art) (0x4d8050)
    (0x4d805d, 0xfa, 0x258),          # 0x4d805c: cmp eax,0xfa
    (0x4d807a, 0x4ad60, 0x609c0),     # 0x4d8077: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d8096, 0x4ad60, 0x609c0),     # 0x4d8093: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d80b1, 0x4ad60, 0x609c0),     # 0x4d80ae: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d80cc, 0x4ad60, 0x609c0),     # 0x4d80c9: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d80e7, 0x4ad60, 0x609c0),     # 0x4d80e4: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d8104, 0x4ad60, 0x609c0),     # 0x4d8101: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d811f, 0x4ad60, 0x609c0),     # 0x4d811c: mov edx,[ecx+eax*4+0x4ad60]
    (0x4d8142, 0x4ad60, 0x609c0),     # 0x4d813f: mov [ecx+eax*4+0x4ad60],edx
    (0x4d8156, 0x4b148, 0x61320),     # 0x4d8153: mov edx,[ecx+eax*4+0x4b148]
    (0x4d815f, 0x4b148, 0x61320),     # 0x4d815c: mov [ecx+eax*4+0x4b148],edx
    # Einfügen in Liste C (0x4d8170)
    (0x4d817a, 0x5edb4, 0x61c80),     # 0x4d8177: mov eax,[ecx+edx*4+0x5edb4]
    (0x4d8186, 0xfa, 0x258),          # 0x4d8184: cmp edx,0xfa
    (0x4d81b2, 0x5edb4, 0x61c80),     # 0x4d81af: mov esi,[ecx+edx*4+0x5edb4]
    (0x4d81c9, 0x5edb4, 0x61c80),     # 0x4d81c6: mov esi,[ecx+edx*4+0x5edb4]
    (0x4d81de, 0x5edb4, 0x61c80),     # 0x4d81db: mov esi,[ecx+edx*4+0x5edb4]
    (0x4d81f3, 0x5edb4, 0x61c80),     # 0x4d81f0: mov esi,[ecx+edx*4+0x5edb4]
    (0x4d8210, 0x5edb4, 0x61c80),     # 0x4d820d: mov [ecx+edx*4+0x5edb4],esi
    (0x4d8224, 0x5f19c, 0x625e0),     # 0x4d8221: mov esi,[ecx+edx*4+0x5f19c]
    (0x4d822d, 0x5f19c, 0x625e0),     # 0x4d822a: mov [ecx+edx*4+0x5f19c],esi
]

angaben = sys.argv[1:]
wahl = 'karte' if 'karte' in angaben else ''
rest = [a for a in angaben if a != 'karte']
groesse = rest[0] if rest else '1920x1080'
if len(rest) > 1 or (groesse, wahl) not in VORLAGEN:
    sys.exit(f'unbekannte Angaben {angaben}; möglich: [karte] [1920x1080|3200x1800|3840x2160]')
stamm = f'S3-{groesse}' + ('-karte' if wahl else '')
QUELLE, ZIEL = SPIEL / f'{stamm}.EXE', SPIEL / f'{stamm}-listen.EXE'
SHA256 = VORLAGEN[groesse, wahl]

daten = bytearray(QUELLE.read_bytes())
if hashlib.sha256(daten).hexdigest() != SHA256:
    sys.exit(f'{QUELLE}: SHA-256 passt nicht zur bekannten Vorlage, nichts geschrieben.')

for va, alt, neu in STELLEN:
    pos = va - BASIS
    assert daten[pos:pos + 4] == struct.pack('<I', alt), f'unerwarteter Wert bei {va:#x}'
    daten[pos:pos + 4] = struct.pack('<I', neu)

ZIEL.write_bytes(daten)
print(f'{ZIEL}\n  SHA-256 {hashlib.sha256(daten).hexdigest()}\n  {len(STELLEN)} Werte geändert')
