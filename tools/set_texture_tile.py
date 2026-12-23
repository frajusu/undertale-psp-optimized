#!/usr/bin/env python3
"""Set the maximum texture page size used by the UndertalePSP1000 kit.

The kit packs every visible texture chunk into CLUT pages whose maximum size is
the TILE constant of herramientas/reempaquetar_clut.py.  Smaller pages mean a
much smaller working set at runtime (the PSP texture cache is tiny), at the cost
of more draw calls.

This edits your local copy of the kit; nothing is redistributed.

Usage:
    python tools/set_texture_tile.py "C:\\path\\to\\Kit_Undertale_PSP" 128
"""
import argparse
import re
import sys
from pathlib import Path


def set_tile(kit: Path, tile: int) -> Path:
    if not 16 <= tile <= 512:
        raise ValueError("tile must be between 16 and 512")
    script = Path(kit) / "herramientas" / "reempaquetar_clut.py"
    if not script.exists():
        raise FileNotFoundError(f"not found: {script}")

    text = script.read_text(encoding="utf-8")
    new_text, count = re.subn(r"(?m)^TILE\s*=\s*\d+", f"TILE = {tile}", text)
    if count != 1:
        raise ValueError("could not find the TILE constant (was the kit modified?)")

    backup = script.with_name(script.name + ".orig")
    if not backup.exists():
        backup.write_text(text, encoding="utf-8")
    script.write_text(new_text, encoding="utf-8")
    return script


def main():
    ap = argparse.ArgumentParser(description="Set the texture page size of the UndertalePSP1000 kit.")
    ap.add_argument("kit", type=Path, help="folder that contains crear_port.py and herramientas/")
    ap.add_argument("tile", type=int, nargs="?", default=128, help="page size in pixels (default 128)")
    args = ap.parse_args()
    try:
        script = set_tile(args.kit, args.tile)
    except (ValueError, FileNotFoundError) as exc:
        sys.exit(str(exc))
    print(f"{script} now uses TILE = {args.tile}")


if __name__ == "__main__":
    main()
