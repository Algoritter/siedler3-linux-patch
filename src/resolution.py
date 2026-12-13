#!/usr/bin/env python3
"""Step 1: turn the 1024x768 game mode into WIDTH x HEIGHT (e.g. 3840 2160):
mode switch, scroll limit, mouse clamp and the map draw table (130 -> 514 columns).

Inline comments are in German. Run through build.py.
"""
import hashlib
import importlib.util
import struct
import sys
from pathlib import Path

_spec = importlib.util.spec_from_file_location('width', Path(__file__).resolve().with_name('width.py'))
breit = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(breit)
_spec = importlib.util.spec_from_file_location('mouse_clamp', Path(__file__).resolve().with_name('mouse_clamp.py'))
maus = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(maus)

ALT, NEU, EINTRAG = 130, 514, 48
ZUWACHS = (NEU * NEU - ALT * ALT) * EINTRAG      # so weit rücken die Felder hinter der Tabelle

# "shl reg,6" direkt vor "add reg,reg" (x65): Schiebeweite 6 -> 8 (x257)
# Nicht ändern: 0x4a9e6e, 0x4a9ff2, 0x4aa0aa, 0x4aa2d2 sehen gleich aus (x131), rechnen aber einen
# Animationsfortschritt (Byte x 262 bzw. x 524), keinen Tabellenindex.
MAL = [0x4a99c5, 0x4b2e7a, 0x4b2fa3, 0x4c8603, 0x4d309a, 0x4d5a95, 0x52240f, 0x522f66, 0x54ce80, 0x54cef8]

# (Adresse des 4-Byte-Werts, alter Wert, neuer Wert): feste Schrittweiten in 0x4b26c0
SCHRITTE = [
    (0x4b275e, 3 * ALT, 3 * NEU),                # Startindex: Spalte 3
    (0x4b27a0, ALT * EINTRAG, NEU * EINTRAG),    # eine Spalte weiter (Byte)
    (0x4b27b2, ALT, NEU),                        # eine Spalte weiter (Felder)
]

# (Adresse des 4-Byte-Abstands, alter Wert, Spaltenversatz): Zugriffe auf Nachbarspalten
NACHBARN = [
    (0x4b2ff8, 0x4eb2, 3), (0x4b3005, 0x4e22, 3),
    (0x4c88b6, -0x1360, -1), (0x4c88df, -0x1390, -1), (0x4c8937, 0x1d60, 1), (0x4c8960, 0x1d90, 1),
    (0x4c92c9, -0x1360, -1), (0x4c92f2, -0x1390, -1), (0x4c934a, 0x1d60, 1), (0x4c9373, 0x1d90, 1),
    (0x4d0719, -0x1360, -1), (0x4d0746, -0x1390, -1), (0x4d079e, 0x1d60, 1), (0x4d07c7, 0x1d90, 1),
    (0x54ce98, 0x1d90, 1), (0x54ceb1, 0x1d60, 1), (0x54ceca, 0x1d95, 1), (0x54ced3, 0x1d65, 1),
    (0x54cf1d, 0x1d90, 1), (0x54cf44, 0x1d95, 1), (0x54d066, 0x1d92, 1), (0x54d07d, 0x1d62, 1),
    (0x54d099, 0x1d95, 1), (0x54d105, 0x1d91, 1), (0x54d139, 0x1d65, 1), (0x54d151, 0x1d61, 1),
    (0x54d27e, 0x1d92, 1), (0x54d331, 0x1d95, 1), (0x54d349, 0x1d91, 1),
]


def main():
    breite, hoehe = (int(a) for a in sys.argv[1:3]) if len(sys.argv) > 2 else (1920, 1080)
    if not (1024 <= breite <= 4096 and 768 <= hoehe <= 2304 and breite % 8 == 0):
        sys.exit('Breite 1024..4096 (durch 8 teilbar), Höhe 768..2304.')
    zeilen = (hoehe + 255) // 9 + 11
    spalten = zeilen // 2 + (breite - breit.LEISTE + 23) // 16 + 10 + 1
    if zeilen >= NEU or spalten > NEU:
        sys.exit(f'Ausschnitt-Tabelle zu klein: {zeilen} Zeilen, {spalten} Spalten.')

    daten = bytearray(breit.QUELLE.read_bytes())
    if hashlib.sha256(daten).hexdigest() != breit.SHA256:
        sys.exit(f'{breit.QUELLE}: SHA-256 passt nicht zur bekannten Vorlage, nichts geschrieben.')

    def ersetze(va, alt, neu):
        pos = va - breit.BASIS                    # in .text gilt Dateiversatz = RVA
        assert bytes(daten[pos:pos + len(alt)]) == alt, f'unerwartete Bytes bei {va:#x}'
        daten[pos:pos + len(alt)] = neu

    wort = lambda w: struct.pack('<i', w)

    # Breite
    for va, vorne, alt, ohne_leiste in breit.STELLEN:
        kopf = bytes.fromhex(vorne)
        neu = breite - breit.LEISTE if ohne_leiste else breite
        ersetze(va, kopf + wort(alt), kopf + wort(neu))
    # Höhe
    for va, vorne, alt, neu in [
        (0x405c9c, '68', 768, hoehe),                          # SetDisplayMode
        (0x4c6ebf, 'b8', 768, hoehe),                          # erster Setzer
        (0x4c7681, 'b8', 768, hoehe),                          # zweiter Setzer
        (0x4c6efb, 'c705200f7300', 768 - 71, hoehe - 71),
        (0x4c76ba, 'c705200f7300', 768 - 71, hoehe - 71),
    ]:
        kopf = bytes.fromhex(vorne)
        ersetze(va, kopf + wort(alt), kopf + wort(neu))
    # Tabelle
    for va, alt in breit.TABELLE_FELDER:
        ersetze(va, wort(alt), wort(alt + ZUWACHS))
    for va, alt in breit.TABELLE_INDEXE:
        ersetze(va, wort(alt), wort(alt + ZUWACHS // 4))
    for va in MAL:
        pos = va - breit.BASIS
        kopf = bytes(daten[pos:pos + 2])
        assert kopf[0] == 0xc1 and 0xe0 <= kopf[1] <= 0xe7, f'kein shl bei {va:#x}'
        ersetze(va, kopf + b'\x06', kopf + b'\x08')
    for va, alt, neu in SCHRITTE:
        ersetze(va, wort(alt), wort(neu))
    for va, alt, spaltenversatz in NACHBARN:
        ersetze(va, wort(alt), wort(alt + spaltenversatz * (NEU - ALT) * EINTRAG))

    # Untere Scrollgrenze (0x51b4d0): das Original rechnet 9*Karte + 374 - Breite_ohne_Leiste, was nur
    # bei 4:3 passt. Neu: 9*Karte + 334 - Höhe (bei 1024x768 derselbe Wert wie im Original).
    for va, vorne, alt, neu in [
        (0x51b528, '8b3d', 0x730f18, 0x730f1c),                # mov edi,[Breite] -> [Höhe]
        (0x51b53a, '8d90', 0x177, 0x177 - 40),                 # lea edx,[eax+..]
        (0x51b546, '05', 0x176, 0x176 - 40),                   # add eax,..
    ]:
        kopf = bytes.fromhex(vorne)
        ersetze(va, kopf + wort(alt), kopf + wort(neu))
    maus.begrenze(daten)

    ziel = breit.SPIEL / f'S3-{breite}x{hoehe}.EXE'
    ziel.write_bytes(daten)
    print(f'{ziel}\n  SHA-256 {hashlib.sha256(daten).hexdigest()}')


if __name__ == '__main__':
    main()
