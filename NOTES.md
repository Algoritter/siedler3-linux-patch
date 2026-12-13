# How the patch works

The game is a 32-bit DirectDraw program with three built-in game modes (640x480, 800x600, 1024x768).
The patch turns the 1024x768 mode into a large mode and lets F1–F3 change its size.
1093 bytes differ from the original; the file length stays the same, new code sits in unused space.

The readable version of the patch is in `src/`, applied in this order by `src/build.py`:

1. `resolution.py` (uses `width.py`, `mouse_clamp.py`): mode switch, scroll limit, mouse clamp, and the
   map draw table (row width 130 -> 514; without it the game crashes from about 1120 pixels width).
2. `sidebar_redraw.py`: control panel and minimap are redrawn every frame.
3. `map_under_menu.py`: terrain, figures and effects are drawn from x = 0, the panel on top.
4. `sort_lists.py`: per-row sort lists 250 -> 600 entries, otherwise the bottom of a large screen
   stays empty.
5. `hotkeys.py`: F1, F2, F3 switch between the three resolutions during a game.

Addresses and reasons are in the comments of the scripts (in German).

## Rebuild and check

```bash
python3 src/build.py /path/to/original/S3.EXE -o S3-patched.EXE
```

The result has SHA-256 `bd41fb26ddce9977c5770bd6f356cd9204b84d71d8ca5fc604111d26d41ae5b0`.
`patch_siedler3.py` does not run these scripts; it holds the resulting bytes. After changing a script,
update the checksum in the patcher and run `python3 src/make_table.py /path/to/original/S3.EXE`.

Never share a patched or original `S3.EXE`: it is the copyrighted game.
