#!/usr/bin/env python3
"""Step used by resolution.py: widen the highest game mode and grow the draw table.

Inline comments are in German. Run through build.py.
"""
import hashlib
import struct
import sys
from pathlib import Path

SPIEL = Path(__file__).resolve().parent.parent / 'arbeit' / 'spiel'
QUELLE = SPIEL / 'S3.EXE'
SHA256 = '00a925cfdcfc3349b5d0f3b8a4c312f01b813e363b4464f6f3d6de17804d950b'
BASIS = 0x400000
LEISTE = 216
HOEHE = 768
EINTRAG, ZEILEN, SPALTEN_ALT, SPALTEN_NEU = 48, 130, 130, 256
ZUWACHS = (SPALTEN_NEU - SPALTEN_ALT) * ZEILEN * EINTRAG

# (Adresse des 4-Byte-Werts, alter Wert): Feldabstände hinter der Tabelle sowie die
# Objektgröße 0xc7720; 0xc636c ist Feld 0xc65c0, relativ zu +0x254 gerechnet.
TABELLE_FELDER = [
    (0x405a76, 0xc66d8), (0x405a8c, 0xc66c4), (0x405ab4, 0xc66c4), (0x405abe, 0xc66c8),
    (0x405ac8, 0xc66cc), (0x405ad9, 0xc65c0), (0x4b3316, 0xc771c), (0x4b332b, 0xc6928),
    (0x4b333a, 0xc691c), (0x4b3370, 0xc691c), (0x4b3389, 0xc6920), (0x4b33a6, 0xc6910),
    (0x4b33b4, 0xc690c), (0x4b33c8, 0xc6918), (0x4b33e0, 0xc6928), (0x4b33e7, 0xc6910),
    (0x4b33f4, 0xc690c), (0x4b3407, 0xc6918), (0x4b342c, 0xc6920), (0x4b3448, 0xc6910),
    (0x4b3450, 0xc6928), (0x4b3460, 0xc690c), (0x4b3474, 0xc6918), (0x4b348c, 0xc692c),
    (0x4b34a4, 0xc692c), (0x4c2460, 0xc65d4), (0x4d82fe, 0xc66d4), (0x4d831a, 0xc66c0),
    (0x4d833f, 0xc66e8), (0x4d8476, 0xc66d4), (0x4d8499, 0xc66c8), (0x4d84a9, 0xc66c4),
    (0x4d8521, 0xc66d0), (0x4d85b4, 0xc66ec), (0x51f16c, 0xc7720), (0x51f1f9, 0xc636c),
    (0x51f88e, 0xc66c0), (0x51f8a5, 0xc66d4), (0x51f8b8, 0xc66d0), (0x51f8fa, 0xc66d0),
    (0x51f92e, 0xc66d8), (0x51f95c, 0xc690c), (0x51f98c, 0xc771c), (0x5234ac, 0xc65c0),
    (0x5234c8, 0xc66c0), (0x5234ce, 0xc66c4), (0x5234d4, 0xc66c8), (0x5234da, 0xc66cc),
    (0x5234ec, 0xc66d8), (0x523504, 0xc690c), (0x62f43d, 0xc65c0), (0x62f44d, 0xc66c0),
    (0x642cdd, 0xc65c0), (0x642ced, 0xc66c0), (0x642d03, 0xc66d8),
]

# Dasselbe Feld als Dword-Index (Feldabstand / 4): 0x4b3347 liest so das Feld 0xc6924
# (Spielerfarbe der Farbschicht, 0xff = keine). Ohne diese Stelle Absturz bei Pfeilschüssen.
TABELLE_INDEXE = [
    (0x4b334a, 0x31a49),
]

# (Adresse des Befehls, Bytes vor dem Wert, alter Wert, ist Breite ohne Leiste)
STELLEN = [
    (0x405ca1, '68', 1024, False),            # SetDisplayMode: push Breite
    (0x42cea0, '81ff', 1024, False),          # ChangeResolution: Breite -> Index 2
    (0x4c6edd, 'c7050c0f7300', 1024, False),  # erster Setzer: Bildbreite
    (0x4c6ef1, 'c705180f7300', 808, True),    # erster Setzer: Breite ohne Leiste
    (0x4c768b, '68', 1024, False),            # zweiter Setzer: push an ChangeResolution
    (0x4c7692, 'c7050c0f7300', 1024, False),  # zweiter Setzer: Bildbreite
    (0x4c76ab, 'c705180f7300', 808, True),    # zweiter Setzer: Breite ohne Leiste
]


def main():
    breite = int(sys.argv[1]) if len(sys.argv) > 1 else 1368
    if not (1024 <= breite <= 5120 and breite % 8 == 0):
        sys.exit('Breite muss zwischen 1024 und 5120 liegen und durch 8 teilbar sein.')
    zeilen = (HOEHE + 255) // 9 + 11
    spalten = zeilen // 2 + (breite - LEISTE + 23) // 16 + 10 + 1
    if zeilen >= ZEILEN or spalten > SPALTEN_NEU:
        sys.exit(f'Ausschnitt-Tabelle zu klein: {zeilen} Zeilen, {spalten} Spalten.')

    daten = bytearray(QUELLE.read_bytes())
    if hashlib.sha256(daten).hexdigest() != SHA256:
        sys.exit(f'{QUELLE}: SHA-256 passt nicht zur bekannten Vorlage, nichts geschrieben.')

    for va, vorne, alt, ohne_leiste in STELLEN:
        pos = va - BASIS                      # in .text gilt Dateiversatz = RVA
        befehl = bytes.fromhex(vorne) + struct.pack('<I', alt)
        assert bytes(daten[pos:pos + len(befehl)]) == befehl, f'unerwartete Bytes bei {va:#x}'
        neu = breite - LEISTE if ohne_leiste else breite
        struct.pack_into('<I', daten, pos + len(befehl) - 4, neu)

    for va, alt in TABELLE_FELDER:
        pos = va - BASIS
        assert bytes(daten[pos:pos + 4]) == struct.pack('<I', alt), f'unerwartete Bytes bei {va:#x}'
        struct.pack_into('<I', daten, pos, alt + ZUWACHS)
    for va, alt in TABELLE_INDEXE:
        pos = va - BASIS
        assert bytes(daten[pos:pos + 4]) == struct.pack('<I', alt), f'unerwartete Bytes bei {va:#x}'
        struct.pack_into('<I', daten, pos, alt + ZUWACHS // 4)

    ziel = SPIEL / f'S3-{breite}.EXE'
    ziel.write_bytes(daten)
    print(f'{ziel}\n  SHA-256 {hashlib.sha256(daten).hexdigest()}')


if __name__ == '__main__':
    main()
