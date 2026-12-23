# Undertale PSP-1000 - optimized runner

An optimized build of the Undertale port for the **PSP-1000** (and later models with custom
firmware), based on the [UndertalePSP1000](https://github.com/mofazz/UndertalePSP1000)
conversion kit and the [Butterscotch](https://github.com/ButterscotchRunner/Butterscotch)
open-source GameMaker runner.

> **No game files are included in this repository or in its releases.** There is no
> `data.win`, texture file, audio, or game art here. Undertale is (c) Toby Fox. You need
> your own legally purchased copy of Undertale for PC.

*Note: this README was written with AI assistance, because English is not my first
language. All measurements come from real testing on my PSP-1000.*

## Results

Measured on a real PSP-1000 (32 MB RAM, ~24 MB usable) running Undertale 1.08 from a Memory
Stick:

| Metric | Before | After |
|---|---|---|
| FPS in battle rooms | 11-23 | 29-30 (frame cap) |
| Texture cache hit rate | ~63% | ~99.9% |
| Texture reads from the Memory Stick | 2.6-4.5 MB every 5 s | ~0 after warm-up |
| Texture cache size | ~40 KB | ~600 KB (VRAM) |

## What changed

The PSP port streams `texturas.utpt` from the Memory Stick into a small cache in main RAM.
On a PSP-1000 the game's VM already uses almost the whole heap (355 KB free), so the texture
cache had nowhere to live and every sprite kept re-reading its texture page from the Memory
Stick. This runner:

- **Caches texture pages in VRAM.** The two framebuffers use ~1.1 MB of the PSP's 2 MB of
  VRAM; the remaining ~960 KB is used as a texture cache. The GE reads textures from there
  and the game cannot use that memory anyway.
- **Uses an adaptive RAM cache** that starts at 4 MB, grows while the heap has room, and
  evicts pages by frequency (LFU with aging) instead of pure LRU.
- **Packs 128x128 texture pages instead of 512x512.** Measured against the real game data, a
  sprite frame loads 8 KB of pages instead of 86 KB (median), and the re-packed texture file
  is smaller too (22.4 MB vs 25.3 MB). This is done by the kit's own converter; see below.
- **Never evicts the page the GPU is using** and retries short Memory Stick reads.
- **Writes `psp_log.txt`** next to the EBOOT with FPS, heap, cache, read and hit counters.

## Requirements

- A PSP-1000 or later with custom firmware.
- A Memory Stick with ~250 MB free.
- A Windows 10/11 PC.
- Your own Undertale for PC (GameMaker WAD 15/16, e.g. Steam 1.08).
- Python 3 with Pillow and numpy, plus ffmpeg.
- Optional, to rebuild the runner: [pspdev](https://pspdev.github.io/installation.html),
  CMake and Ninja.

## Usage (short)

1. Download the conversion kit from the
   [UndertalePSP1000 release](https://github.com/mofazz/UndertalePSP1000/releases)
   (`Kit_Undertale_PSP_1000.zip`) and unzip it.
2. Download `EBOOT.PBP` from this project's release.
3. Run the guided wizard:

   ```
   python tools/make_port.py
   ```

   Choose **Create the full port** and answer the prompts (kit folder, your `data.win`, output
   folder, and the `EBOOT.PBP` you downloaded). It sets 128x128 texture pages, generates the
   game files with the kit, makes the PSP menu icon/background from your own `splash.png` and
   packs the optimized EBOOT. Nothing from the game is uploaded anywhere.
4. Copy the generated `PSP` folder to the root of the Memory Stick and start the game from
   the XMB.

The wizard remembers your paths in `.psp_port.json`. Each step is also available separately
from its menu (texture size, menu art, EBOOT packing, runner build) and non-interactively:

```
python tools/make_port.py --action full --kit "C:\kit" --data-win "C:\...\data.win" --runner "C:\...\EBOOT.PBP"
```

To try a different texture page size, run the wizard's texture option with another value
(64 gives an even smaller working set but more draw calls; 256 is the other direction).

## Building the runner from source

The complete corresponding source is attached to the release as
`butterscotch-psp-source-v1.0.zip`. It is also reproducible by applying
`patch/butterscotch-psp-optimized.patch` to Butterscotch commit
`fec280ff3ba1333f65df1428ba907917860447c4`.

```powershell
.\tools\build_runner.ps1 -SourceDir ".\butterscotch-psp-source" -PspDev "C:\pspdev"
```

The build produces `build-psp\EBOOT.PBP`; its `DATA.PSP` entry is the runner.

## Repository layout

```
patch/butterscotch-psp-optimized.patch   full source patch against Butterscotch fec280f
tools/make_port.py                      guided wizard (start here)
tools/build_runner.ps1                  build the runner on Windows with pspdev
tools/set_texture_tile.py               set the kit's texture page size
tools/make_menu_art.py                 ICON0/PIC1 from your own game image
tools/pack_eboot.py                    pack DATA.PSP + assets into EBOOT.PBP
```

## Credits and licenses

- **Undertale** (c) Toby Fox. Not included. This project is not affiliated with or endorsed
  by Toby Fox.
- **[Butterscotch](https://github.com/ButterscotchRunner/Butterscotch)** - open-source
  GameMaker runner, licensed **AGPL-3.0**. This runner is a derivative work of its PSP port.
- **[UndertalePSP1000](https://github.com/mofazz/UndertalePSP1000)** by **mofazz** - the PSP
  backend port and the conversion tools used to build the game files.
- **[pspdev / PSPSDK](https://github.com/pspdev)** - PSP toolchain and SDK.
- **[atracdenc](https://github.com/dcherednik/atracdenc)** (optional, PSP menu music) -
  **LGPL-2.1**.
- **ffmpeg** (used by the conversion tools) - LGPL-2.1+ or GPL depending on the build.
- Libraries bundled by Butterscotch (miniz, wuffs, stb, ...) keep their own licenses; see the
  source tree.

This project is distributed under the **GNU Affero General Public License v3.0** (see
`LICENSE`), because it is a derivative work of Butterscotch.
