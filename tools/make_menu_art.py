#!/usr/bin/env python3
"""Generate the PSP XMB icon and background for the game.

It takes an image from YOUR OWN copy of the game (the Undertale splash.png works
well) and writes the two files the PSP menu expects:

    ICON0.PNG  144x80    game icon
    PIC1.PNG   480x272   background

No game art is stored in this repository: the images are produced locally from
your copy.

Usage:
    python tools/make_menu_art.py --splash "C:\\...\\Undertale\\splash.png" --out art
"""
import argparse
from pathlib import Path

from PIL import Image

ICON_W, ICON_H = 144, 80
PIC_W, PIC_H = 480, 272


def make_icon(src: Image.Image, out: Path):
    scale = min(ICON_W / src.width, ICON_H / src.height)
    size = (max(1, round(src.width * scale)), max(1, round(src.height * scale)))
    icon = src.resize(size, Image.LANCZOS)
    canvas = Image.new("RGB", (ICON_W, ICON_H), (0, 0, 0))
    canvas.paste(icon, ((ICON_W - icon.width) // 2, (ICON_H - icon.height) // 2))
    canvas.save(out / "ICON0.PNG", optimize=True)


def make_wallpaper(src: Image.Image, out: Path):
    scale = max(PIC_W / src.width, PIC_H / src.height)
    img = src.resize((round(src.width * scale), round(src.height * scale)), Image.LANCZOS)
    left, top = (img.width - PIC_W) // 2, (img.height - PIC_H) // 2
    img.crop((left, top, left + PIC_W, top + PIC_H)).save(out / "PIC1.PNG", optimize=True)


def make_art(splash: Path, out: Path) -> Path:
    src = Image.open(splash).convert("RGB")
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    make_icon(src, out)
    make_wallpaper(src, out)
    return out


def main():
    ap = argparse.ArgumentParser(description="Generate ICON0.PNG and PIC1.PNG from your own game image.")
    ap.add_argument("--splash", type=Path, required=True, help="image from your copy (e.g. Undertale splash.png)")
    ap.add_argument("--out", type=Path, required=True, help="output folder")
    args = ap.parse_args()
    make_art(args.splash, args.out)
    print(f"ICON0.PNG ({ICON_W}x{ICON_H}) and PIC1.PNG ({PIC_W}x{PIC_H}) written to {args.out}")


if __name__ == "__main__":
    main()
