# The Settlers III (GOG): widescreen fix for Linux

> **For the GOG version only.** This patch is made for *The Settlers III – Ultimate Collection* from
> GOG. It is **not** meant for the Ubisoft versions (History Edition, Ubisoft Connect). The patcher checks
> the file and refuses anything else.

![The Settlers III running at 1920x1080](screenshot-1920x1080.jpg)

A patch for `S3.EXE` of the **GOG** version of *The Settlers III – Ultimate Collection*. In a running
game, **F1, F2 and F3** switch between **1920x1080, 3200x1800 and 3840x2160**. Made and tested on Linux.

This repository contains **no game files**. You need your own copy of the game. This project is not
affiliated with or endorsed by Ubisoft, Blue Byte or GOG.

## What it does

- Three fixed 16:9 game resolutions on F1 / F2 / F3; the game remembers the choice.
- The map is drawn across the whole screen, also underneath the control panel.
- Fixes what broke at high resolutions: draw tables, sort lists, scroll limit, mouse outside the picture.
- Menus and videos stay 4:3 (800x600 / 640x480).

## Install

```bash
python3 patch_siedler3.py "/path/to/Settlers 3 Ultimate"
```

The original is saved as `S3.EXE.original` next to the game. `--check` reports the state, `--restore`
puts the original back. "Verify / repair" in your launcher will probably restore the original too.

Supported original: SHA-256 `00a925cfdcfc3349b5d0f3b8a4c312f01b813e363b4464f6f3d6de17804d950b`
(GOG build `59173261131354660`, German). Any other file is refused. The History Edition (Ubisoft) is
**not** supported.

## Run it with Heroic (tested)

Confirmed by the author on Fedora, GNOME Wayland, 3840x2160 monitor:

1. Patch the game (see Install).
2. In the game's settings in Heroic, choose **Proton-CachyOS** as Wine version
   (tested: `cachyos-11.0-20261015-slr`).
3. Add these environment variables there:

   | Name | Value |
   |---|---|
   | `WINE_DISABLE_FULLSCREEN_HACK` | `1` |
   | `PROTON_ENABLE_WAYLAND` | `0` |

4. In the game's prefix, set Windows XP mode for `S3.EXE` and `EmulateModeset` for the X11 driver.
   Both are in [`wine-settings.reg`](wine-settings.reg).

Without the first variable, F3 (3840x2160) showed a black screen. The second one is probably not needed
with CachyOS, which uses X11 by default.

This has not been tried on a fresh installation, it is not known whether step 4 is really required, and
importing the file through Heroic's user interface has not been tested.

If the keyboard does nothing, check in `winecfg` that the window manager is allowed to control the
windows. If the game starts too large for your screen, press F1. Other setups and monitor sizes are
untested.

How the patch works: [`NOTES.md`](NOTES.md).
