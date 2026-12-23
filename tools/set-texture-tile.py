#!/usr/bin/env python3
"""Set the maximum texture page size used by the UndertalePSP1000 kit.

The kit packs every visible texture chunk into CLUT pages whose maximum size is
the TILE constant of herramientas/reempaquetar_clut.py.  Smaller pages mean a
much smaller working set at runtime (the PSP texture cache is tiny), at the cost
of more draw calls.

This edits your local copy of the kit; nothing is redistributed.

Usage:
    python tools/set-texture-tile.py "C:\\path\\to\\Kit_Undertale_PSP" 128
"""
import argparse
import re
import sys
from pathlib import Path


def main():
    ap = argparse.ArgumentParser(description="Set the texture page size of the UndertalePSP1000 kit.")
    ap.add_argument("kit", type=Path, help="folder that contains crear_port.py and herramientas/")
    ap.add_argument("tile", type=int, nargs="?", default=128, help="page size in pixels (default 128)")
    args = ap.parse_args()

    if not 16 <= args.tile <= 512:
        sys.exit("tile must be between 16 and 512")

    script = args.kit / "herramientas" / "reempaquetar_clut.py"
    if not script.exists():
        sys.exit(f"not found: {script}")

    text = script.read_text(encoding="utf-8")
    new_text, count = re.subn(r"(?m)^TILE\s*=\s*\d+", f"TILE = {args.tile}", text)
    if count != 1:
        sys.exit("could not find the TILE constant (was the kit modified?)")

    backup = script.with_name(script.name + ".orig")
    if not backup.exists():
        backup.write_text(text, encoding="utf-8")
        print(f"backup: {backup}")
    script.write_text(new_text, encoding="utf-8")
    print(f"{script} now uses TILE = {args.tile}")


if __name__ == "__main__":
    main()
