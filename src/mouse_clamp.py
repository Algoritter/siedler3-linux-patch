"""Used by resolution.py: clamp every mouse position that reaches the game to the picture,
so that a selection frame cannot be drawn outside the screen buffer.

Inline comments are in German. Run through build.py.
"""
import struct

BASIS = 0x400000
HOEHLE = 0x654800                  # freie Nullbytes am Ende von .text
GETMESSAGEPOS, CLIENTTOSCREEN = 0x6552b0, 0x6552bc             # Einträge der Importtabelle
AUFRUFE_POS = [0x45b3de, 0x45b488, 0x45b4e3, 0x45b59f, 0x45c7ab]
AUFRUFE_CLIENT = [0x45b692, 0x45b898, 0x45baa8, 0x45bcb8, 0x45bebf]


def _rel(von_ende, nach):
    return struct.pack('<i', nach - von_ende)


def code():
    """Liefert (Bytes, Adresse Ersatz für GetMessagePos, Adresse Ersatz für ClientToScreen)."""
    # klemme: ecx = x, edx = y; verändert eax
    k = bytes.fromhex(
        'a10c0f7300' '3d20030000' '7d05' 'b820030000' '48'
        '39c1' '7e02' '89c1' '85c9' '7902' '31c9'
        'a1100f7300' '3d58020000' '7d05' 'b858020000' '48'
        '39c2' '7e02' '89c2' '85d2' '7902' '31d2'
        'c3')
    klemme = HOEHLE
    b = bytearray(k)

    # Ersatz für GetMessagePos(): Ergebnis ist x im unteren, y im oberen Wort
    pos = HOEHLE + len(b)
    b += b'\xff\x15' + struct.pack('<I', GETMESSAGEPOS)
    b += bytes.fromhex('0fbfc8' 'c1f810' '89c2')
    b += b'\xe8' + _rel(HOEHLE + len(b) + 5, klemme)
    b += bytes.fromhex('89d0' 'c1e010' '6689c8' 'c3')

    # Ersatz für ClientToScreen(hwnd, punkt)
    client = HOEHLE + len(b)
    b += bytes.fromhex('ff742408' 'ff742408')
    b += b'\xff\x15' + struct.pack('<I', CLIENTTOSCREEN)
    b += bytes.fromhex('50' '8b44240c' '50' '8b08' '8b5004')
    b += b'\xe8' + _rel(HOEHLE + len(b) + 5, klemme)
    b += bytes.fromhex('58' '8908' '895004' '58' 'c20800')
    return bytes(b), pos, client


def begrenze(daten):
    """Baut die Begrenzung in die (schon gelesene) EXE ein."""
    block, pos, client = code()

    def ersetze(va, alt, neu):
        o = va - BASIS
        assert len(alt) == len(neu) and bytes(daten[o:o + len(alt)]) == alt, f'unerwartete Bytes bei {va:#x}'
        daten[o:o + len(alt)] = neu

    ersetze(HOEHLE, bytes(len(block)), block)
    for stellen, eintrag, ziel in ((AUFRUFE_POS, GETMESSAGEPOS, pos),
                                   (AUFRUFE_CLIENT, CLIENTTOSCREEN, client)):
        for va in stellen:                       # call [Import] (6 Byte) -> call Ersatz; nop
            ersetze(va, b'\xff\x15' + struct.pack('<I', eintrag), b'\xe8' + _rel(va + 5, ziel) + b'\x90')
    # .text bis zum Ende der Seite als belegt eintragen
    pe = struct.unpack_from('<I', daten, 0x3c)[0]
    kopf = pe + 24 + struct.unpack_from('<H', daten, pe + 20)[0]
    assert bytes(daten[kopf:kopf + 5]) == b'.text'
    assert struct.unpack_from('<I', daten, kopf + 8)[0] == 0x2537f6, 'unerwartete Größe von .text'
    struct.pack_into('<I', daten, kopf + 8, 0x254000)
