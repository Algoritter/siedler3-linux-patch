#!/usr/bin/env python3
"""Step 5: F1, F2, F3 switch between 1920x1080, 3200x1800 and 3840x2160 during a game.

Inline comments are in German. Run through build.py.
"""
import hashlib
import struct
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))      # python3 -I kennt den Ordner nicht
from mouse_clamp import HOEHLE as MAUS_ANFANG, code as maus_code  # noqa: E402

SPIEL = Path(__file__).resolve().parent.parent / 'arbeit' / 'spiel'
QUELLE = SPIEL / 'S3-3840x2160-karte-listen.EXE'
ZIEL = SPIEL / 'S3-tasten.EXE'
SHA256 = '77869a2f14918e8d3d6700fa0dca6a45a59f11b27cf12ef964b696fc81c6cd70'
BASIS = 0x400000                     # in .text gilt Dateiversatz = RVA
GROESSEN = [(1920, 1080), (3200, 1800), (3840, 2160)]        # F1, F2, F3

NEUER_CODE = 0x654a00                # hinter mouse_clamp und map_under_menu
ENDE_TEXT = 0x655000
assert NEUER_CODE >= MAUS_ANFANG + len(maus_code()[0])

BREITE, HOEHE, HOEHE2 = 0x730f0c, 0x730f10, 0x730f1c
OHNE_LEISTE, HOEHE_71 = 0x730f18, 0x730f20
ANFORDERUNG = 0x7dfd44               # von F1-F3 gesetzt (1, 2, 3); 0xfa = gerade umgeschaltet
STUFE3 = 0x4c6ebf                    # setzt alle Werte der Grafikstufe 3, endet mit "ret 4"
CHANGERESOLUTION = 0x42ce90

daten = bytearray(QUELLE.read_bytes())
if hashlib.sha256(daten).hexdigest() != SHA256:
    sys.exit(f'{QUELLE}: SHA-256 passt nicht zur bekannten Vorlage, nichts geschrieben.')


def ersetze(va, alt, neu):
    assert len(alt) == len(neu), f'Länge bei {va:#x}'
    pos = va - BASIS
    assert bytes(daten[pos:pos + len(alt)]) == alt, f'unerwartete Bytes bei {va:#x}'
    daten[pos:pos + len(alt)] = neu


def wort(w):
    return struct.pack('<I', w)


def sprung(von, nach, op=b'\xe9'):
    return op + struct.pack('<i', nach - (von + 5))


class Stueck:
    """Ein Stück neuen Codes hinter dem Programm."""
    frei = NEUER_CODE

    def __init__(self):
        self.start = (Stueck.frei + 15) & ~15
        self.code = bytearray()

    def roh(self, folge):
        self.code += bytes.fromhex(folge) if isinstance(folge, str) else folge
        return self

    def rufe(self, nach, op=b'\xe8'):
        self.code += sprung(self.start + len(self.code), nach, op)
        return self

    def springe(self, nach):
        return self.rufe(nach, b'\xe9')

    def fertig(self):
        Stueck.frei = self.start + len(self.code)
        assert Stueck.frei <= ENDE_TEXT, 'kein Platz mehr in .text'
        ersetze(self.start, bytes(len(self.code)), bytes(self.code))
        return self.start


def umleiten(va, alt, ziel):
    """Befehle bei va durch einen Sprung ersetzen (Rest mit NOP)."""
    ersetze(va, alt, sprung(va, ziel) + b'\x90' * (len(alt) - 5))


# --- Tabelle der Größen -----------------------------------------------------------------------
s = Stueck()
for breite, _ in GROESSEN:
    s.roh(wort(breite))
for _, hoehe in GROESSEN:
    s.roh(wort(hoehe))
TAB_BREITE = s.fertig()
TAB_HOEHE = TAB_BREITE + 12

# --- setze(eax = 0..2): Breite, Höhe und die abgeleiteten Werte -------------------------------
s = Stueck()
s.roh(b'\x8b\x0c\x85' + wort(TAB_BREITE))                   # mov ecx,[eax*4+TAB_BREITE]
s.roh(b'\x8b\x14\x85' + wort(TAB_HOEHE))                    # mov edx,[eax*4+TAB_HOEHE]
s.roh(b'\x89\x0d' + wort(BREITE))
s.roh(b'\x89\x15' + wort(HOEHE)).roh(b'\x89\x15' + wort(HOEHE2))
s.roh(b'\x81\xe9' + wort(216)).roh(b'\x89\x0d' + wort(OHNE_LEISTE))
s.roh('83ea47').roh(b'\x89\x15' + wort(HOEHE_71))           # sub edx,71
s.roh('c3')
SETZE = s.fertig()

# --- stufe3(eax = 0..2): Werte der Grafikstufe 3, dann die Größe ------------------------------
s = Stueck()
s.roh('50' '6a02' '31c9')                                   # push eax; push 2 (für "ret 4"); ecx = 0
s.rufe(STUFE3)
s.roh('58').rufe(SETZE).roh('c3')
STUFE = s.fertig()

# --- Partiestart (0x4c6d70, Argument = Einstellung 0..2) --------------------------------------
s = Stueck()
s.roh('8b442404' '83f802' '7705')                           # mov eax,[esp+4]; cmp eax,2; ja Ende
s.rufe(STUFE)
s.roh('c20400')                                             # ret 4
umleiten(0x4c6d70, bytes.fromhex('8b442404' '33c9'), s.fertig())

# --- Umschalten in der Partie (in 0x4c7490; ecx = Anforderung, esi = Spielansicht) ------------
kern = bytearray()
kern += b'\x6a\x00\x6a\x00\x6a\x10'                         # push 0; push 0; push 16
kern += b'\xff\x35' + wort(HOEHE) + b'\xff\x35' + wort(BREITE)
kern += b'\x89\xf1'                                         # mov ecx,esi
s = Stueck()
s.roh('8d41ff' '83f802')                                    # eax = Anforderung - 1; über 2: nichts tun
stelle_ja = len(s.code)
s.roh('7700')
s.roh(b'\x8b\x0c\x85' + wort(TAB_BREITE)).roh(b'\x3b\x0d' + wort(BREITE))
stelle_je = len(s.code)
s.roh('7400')                                               # Größe schon aktiv
s.rufe(STUFE)
s.roh(bytes(kern)).rufe(CHANGERESOLUTION)
s.roh(b'\xc7\x05' + wort(ANFORDERUNG) + wort(0xfa))
for stelle in (stelle_ja, stelle_je):
    s.code[stelle + 1] = len(s.code) - (stelle + 2)
s.springe(0x4c7725)
umleiten(0x4c74c4, bytes.fromhex('3bca' 'bf08000000' '0f85bc000000'), s.fertig())

# --- Tasten: "schon aktiv?" an der Breite erkennen --------------------------------------------
pruefe = []
for breite, _ in GROESSEN:
    s = Stueck()
    s.roh(b'\x81\x3d' + wort(BREITE) + wort(breite)).roh('c3')       # cmp [Breite],imm; ret
    pruefe.append(s.fertig())
for va, ziel, nummer in ((0x525a83, pruefe[0], 1), (0x525c07, pruefe[2], 3)):
    mov_ebx = b'\xbb' + wort(nummer)                        # ebx wird danach noch gebraucht
    ersetze(va, b'\xa1' + wort(0x730f08) + mov_ebx + b'\x3b\xc3',
            mov_ebx + sprung(va + 5, ziel, b'\xe8') + b'\x90\x90')
ersetze(0x525b42, b'\x83\x3d' + wort(0x730f08) + b'\x02', sprung(0x525b42, pruefe[1], b'\xe8') + b'\x90\x90')

# --- ChangeResolution: ab Breite 1024 Index 2 -------------------------------------------------
ersetze(0x42cea0, b'\x81\xff' + wort(3840), b'\x81\xff' + wort(1024))
ersetze(0x42cea9, b'\x75\x07', b'\x7c\x07')                 # jne -> jl

# --- SetDisplayMode, Index 2: Größe aus den Variablen -----------------------------------------
s = Stueck()
s.roh('8b7158' '6a00' '6a00' '6a10' '8b4604')
s.roh(b'\xff\x35' + wort(HOEHE)).roh(b'\xff\x35' + wort(BREITE))
s.roh('8b08').springe(0x405cf1)
ziel = s.fertig()
alt = bytes.fromhex('8b7158' '6a00' '6a00' '6a10' '8b4604' '68') + wort(2160) + b'\x68' + wort(3840) \
    + bytes.fromhex('8b08' 'eb47')
umleiten(0x405c90, alt, ziel)

ZIEL.write_bytes(daten)
print(f'{ZIEL}\n  SHA-256 {hashlib.sha256(daten).hexdigest()}\n  neuer Code bis {Stueck.frei:#x}')
