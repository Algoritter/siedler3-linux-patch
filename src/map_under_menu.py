#!/usr/bin/env python3
"""Step 3: draw terrain, figures and effects from x = 0, with the control panel on top.

Inline comments are in German. Run through build.py.
"""
import hashlib
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))      # python3 -I kennt den Ordner nicht
from mouse_clamp import HOEHLE as MAUS_ANFANG, code as maus_code  # noqa: E402

SPIEL = Path(__file__).resolve().parent.parent / 'arbeit' / 'spiel'
# Auflösung -> SHA-256 der Vorlage S3-<Auflösung>-leiste.EXE
VORLAGEN = {
    '1920x1080': 'b55bfb456937ab2e60464f4fed5254a44d5e6e5f8ed2704717b14b548017a5b6',
    '3200x1800': 'ad50049ed6d206d50843419192072a7b835106404dcc4c97ff0c8681d4e955d5',
    '3840x2160': '06d8ff7208871e999ec48a035048a488bba90e59df9f12c746305716ddf5e7a2',
}
GROESSE = sys.argv[1] if len(sys.argv) > 1 else '1920x1080'
if GROESSE not in VORLAGEN:
    sys.exit(f'keine bekannte Vorlage für {GROESSE!r}: {", ".join(VORLAGEN)}')
QUELLE = SPIEL / f'S3-{GROESSE}-leiste.EXE'
ZIEL = SPIEL / f'S3-{GROESSE}-karte.EXE'
SHA256 = VORLAGEN[GROESSE]
BASIS = 0x400000
NEUER_CODE = 0x654890          # freies Ende von .text, hinter mouse_clamp
# mouse_clamp endet mit "ret 8" (C2 08 00): Die letzte 0 sieht frei aus, gehört aber dazu. Deshalb
# zählt die Länge des Blocks, nicht die Nullbytes in der Datei.
MAUS_ENDE = MAUS_ANFANG + len(maus_code()[0])
assert NEUER_CODE >= MAUS_ENDE, f'neuer Code überschneidet mouse_clamp (belegt bis {MAUS_ENDE:#x})'
ENDE_TEXT = 0x655000
# Gleiche Verschiebung beim Malen und beim Kopieren, damit die Lage im Geländepuffer nicht
# negativ wird (Scroll' ist am linken Kartenrand bis -216).
PUFFER_VERSATZ = 0x100

BILDBREITE = struct.pack('<I', 0x730f0c)
OHNE_LEISTE = struct.pack('<I', 0x730f18)
LEISTE = struct.pack('<I', 0x730f24)

daten = bytearray(QUELLE.read_bytes())
if hashlib.sha256(daten).hexdigest() != SHA256:
    sys.exit(f'{QUELLE}: SHA-256 passt nicht zur bekannten Vorlage, nichts geschrieben.')

frei = NEUER_CODE


def ersetze(va, alt, neu):
    assert len(alt) == len(neu), f'Länge bei {va:#x}'
    pos = va - BASIS                              # in .text gilt Dateiversatz = RVA
    assert bytes(daten[pos:pos + len(alt)]) == alt, f'unerwartete Bytes bei {va:#x}'
    daten[pos:pos + len(alt)] = neu


def sprung(von, nach, op=b'\xe9'):
    return op + struct.pack('<i', nach - (von + 5))


class Stueck:
    """Ein Stück neuen Codes hinter dem Programm."""

    def __init__(self):
        global frei
        frei = (frei + 15) & ~15
        self.start = frei
        self.code = bytearray()

    def roh(self, folge):
        self.code += bytes.fromhex(folge) if isinstance(folge, str) else folge
        return self

    def rufe(self, nach):
        self.code += sprung(self.start + len(self.code), nach, b'\xe8')
        return self

    def zurueck(self, nach):
        global frei
        self.code += sprung(self.start + len(self.code), nach)
        frei = self.start + len(self.code)
        assert frei <= ENDE_TEXT, 'kein Platz mehr in .text'
        ersetze(self.start, bytes(len(self.code)), bytes(self.code))


def umleiten(va, alt, stueck):
    """Befehle bei va durch einen Sprung zum neuen Stück ersetzen (Rest mit NOP)."""
    ersetze(va, alt, sprung(va, stueck.start) + b'\x90' * (len(alt) - 5))


# --- Sicht füllen (LogicDraw 0x51f110) -------------------------------------------------------
# vorige Scrollposition: Sicht+0xc = angezeigte - Leiste
s = Stueck()
umleiten(0x51f50d, bytes.fromhex('8b8054d20200' '89430c'), s)
s.roh('8b8054d20200').roh(b'\x2b\x05' + LEISTE).roh('89430c').zurueck(0x51f516)

# Scrollposition: Sicht+4 = Scroll - Leiste (+0x2d254 bleibt für die Klicks unverschoben)
s = Stueck()
umleiten(0x51f548, bytes.fromhex('8b85d0030000' '894804'), s)
s.roh('8b85d0030000').roh(b'\x2b\x0d' + LEISTE).roh('894804').zurueck(0x51f551)

# Breite des Ausschnitts in Spalten: volle Bildbreite
ersetze(0x51f9ae, b'\x8b\x15' + OHNE_LEISTE, b'\x8b\x15' + BILDBREITE)

# erste Spalte aus Scroll - Leiste
s = Stueck()
umleiten(0x51fa09, bytes.fromhex('8d8330ffffff'), s)
s.roh('8d8330ffffff').roh(b'\x2b\x05' + LEISTE).zurueck(0x51fa0f)

# Teilen durch 16 muss abrunden statt zur Null zu runden (Wert wird jetzt öfter negativ)
ersetze(0x51fa1c, bytes.fromhex('99' '83e20f' '03c2'), b'\x90' * 6)

# Feinversatz Sicht+0x1c = (Scroll - Leiste) & 15
s = Stueck()
umleiten(0x51fa63, bytes.fromhex('83e20f' '89531c'), s)
s.roh(b'\x2b\x15' + LEISTE).roh('83e20f').roh('89531c').zurueck(0x51fa69)

# --- Geländepuffer anlegen -------------------------------------------------------------------
ersetze(0x42ef7c, b'\x8b\x0d' + LEISTE, b'\x31\xc9' + b'\x90' * 4)          # Ziel links = 0
ersetze(0x42f04a, b'\xa1' + OHNE_LEISTE, b'\xa1' + BILDBREITE)
ersetze(0x42f1ed, b'\xa1' + OHNE_LEISTE, b'\xa1' + BILDBREITE)

# --- Gelände malen (0x54cbd0) ----------------------------------------------------------------
s = Stueck()                                    # Lage fürs Kopieren (+0x68)
umleiten(0x54cc76, bytes.fromhex('03c3' '894768'), s)
s.roh('03c3').roh(b'\x05' + struct.pack('<I', PUFFER_VERSATZ)).roh('894768').zurueck(0x54cc7b)

s = Stueck()                                    # dieselbe Verschiebung beim Schreiben
umleiten(0x54d4aa, bytes.fromhex('8b7114' '8b4dd0' '03c6'), s)
s.roh('8b7114').roh(b'\x81\xc6' + struct.pack('<I', PUFFER_VERSATZ)).roh('8b4dd0' '03c6').zurueck(0x54d4b2)

for va, kopf in [(0x54cc9b, 'a1'), (0x54ccdc, '8b1d'), (0x54ccf7, '8b1d'), (0x54cd18, '8b3d'),
                 (0x54cdcb, '8b3d')]:
    ersetze(va, bytes.fromhex(kopf) + OHNE_LEISTE, bytes.fromhex(kopf) + BILDBREITE)
# Spaltenzahl: Die volle Bildbreite (640, 800, 1920) ist in jeder Stufe durch 16 teilbar, dann
# ist eine Spalte weniger nötig (bisher nur Stufe 2).
ersetze(0x54ce0e, b'\x75\x06', b'\x90\x90')

# --- Geländepuffer kopieren (0x54c9d0) -------------------------------------------------------
ersetze(0x54ca37, b'\x8b\x0d' + OHNE_LEISTE, b'\x8b\x0d' + BILDBREITE)
ersetze(0x54ca4d, b'\x8b\x2d' + LEISTE, b'\x31\xed' + b'\x90' * 4)          # Ziel-x = 0
ersetze(0x54caed, b'\x8b\x0d' + OHNE_LEISTE, b'\x8b\x0d' + BILDBREITE)
ersetze(0x54cb30, b'\x8b\x35' + OHNE_LEISTE, b'\x8b\x35' + BILDBREITE)

# --- Figuren und Effekte (0x4b26c0): Ursprung und Beschnitt ab x = 0 -------------------------
ersetze(0x4b2dca, b'\xa1' + LEISTE, b'\x31\xc0' + b'\x90' * 3)              # Beschnitt links
ersetze(0x4b2dcf, b'\x8b\x15' + OHNE_LEISTE, b'\x8b\x15' + BILDBREITE)      # Beschnitt rechts
ersetze(0x4b33be, b'\x8b\x15' + LEISTE, b'\x31\xd2' + b'\x90' * 4)          # Effekte
ersetze(0x4b33fe, b'\xa1' + LEISTE, b'\x31\xc0' + b'\x90' * 3)
ersetze(0x4b346a, b'\x8b\x15' + LEISTE, b'\x31\xd2' + b'\x90' * 4)

# --- Reihenfolge: erst Figuren, dann Übersichtskarte und Leiste ------------------------------
# Eingang Übersichtskarte -> zuerst die Figuren (Ursprung x = 0 statt Leistenbreite)
s = Stueck()
umleiten(0x4b2b34, bytes.fromhex('8b473c' 'b901000000'), s)
s.roh('8b4f04' '8b5714' '31c0').zurueck(0x4b2cf0)

# Leiste nicht mehr mitten in den Figuren zeichnen (Aufruf entfernen, Argument vom Stapel)
ersetze(0x4b2dc5, sprung(0x4b2dc5, 0x4b4d00, b'\xe8'), bytes.fromhex('83c404' '9090'))

# Ende der Übersichtskarte -> Leiste, dann weiter beim Rand der Übersichtskarte
s = Stueck()
umleiten(0x4b2ce5, bytes.fromhex('8b4f04' '8b5714'), s)
s.roh('57' '8bcb').rufe(0x4b4d00).roh(b'\xa1' + struct.pack('<I', 0x730f28))
s.roh('31ff' '897d0c').zurueck(0x4b3674)

# Ende der Figuren -> jetzt die Übersichtskarte (edi = Sicht wieder holen)
s = Stueck()
umleiten(0x4b366a, b'\xa1' + struct.pack('<I', 0x730f28), s)
s.roh('8b7d08' '8b473c' 'b901000000').zurueck(0x4b2b3c)

ZIEL.write_bytes(daten)
print(f'{ZIEL}\n  SHA-256 {hashlib.sha256(daten).hexdigest()}\n  neuer Code bis {frei:#x}')
