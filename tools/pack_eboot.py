#!/usr/bin/env python3
"""Pack a PSP EBOOT.PBP from a DATA.PSP (the compiled runner) and optional XMB assets.

It writes the PBP container and the PARAM.SFO the PSP needs to boot a homebrew
EBOOT.  No game data is involved: DATA.PSP is the runner and the optional
ICON0/PIC1/SND0 files are whatever you generated from your own copy.

Usage:
    python tools/pack_eboot.py --data-psp DATA.PSP --output EBOOT.PBP \
        [--icon ICON0.PNG] [--pic PIC1.PNG] [--snd SND0.AT3] [--title Undertale]
"""
import argparse
import struct
from pathlib import Path

# PARAM.SFO value formats
FMT_STRING = 0x0204
FMT_INT = 0x0404

PBP_MAGIC = b"\0PBP"
PBP_VERSION = 0x00010000
# DATA.PSP can be a plain ELF, a signed/compressed PRX ("PSP~") or an ELF PRX
RUNNER_MAGICS = (b"\x7fELF", b"PSP~", b"~PSP")


def make_sfo(title: str) -> bytes:
    entries = [
        ("MEMSIZE", 1),
        ("APP_VER", ""),
        ("BOOTABLE", 1),
        ("CATEGORY", "MG"),
        ("DISC_ID", "UCJS10041"),
        ("DISC_VERSION", "1.00"),
        ("PARENTAL_LEVEL", 1),
        ("PSP_SYSTEM_VER", "1.00"),
        ("REGION", 32768),
        ("TITLE", title),
    ]

    index, keys, data = b"", b"", b""
    for key, value in entries:
        key_offset = len(keys)
        if isinstance(value, int):
            raw = struct.pack("<I", value)
            fmt, length, max_len = FMT_INT, 4, 4
        else:
            raw = value.encode("utf-8") + b"\0"
            fmt, length = FMT_STRING, len(raw)
            max_len = (len(raw) + 3) // 4 * 4
            raw = raw.ljust(max_len, b"\0")
        index += struct.pack("<HHIII", key_offset, fmt, length, max_len, len(data))
        keys += key.encode("ascii") + b"\0"
        data += raw

    key_start = 20 + len(index)
    keys = keys.ljust((len(keys) + 3) // 4 * 4, b"\0")
    data_start = key_start + len(keys)
    header = struct.pack("<4sIIII", b"\0PSF", 0x0101, key_start, data_start, len(entries))
    return header + index + keys + data


def pack_pbp(path: Path, sfo: bytes, icon0: bytes, pic1: bytes, snd0: bytes, data_psp: bytes):
    # PBP entries: PARAM.SFO, ICON0, ICON1, PIC0, PIC1, SND0, DATA.PSP, DATA.PSAR
    parts = [sfo, icon0, b"", b"", pic1, snd0, data_psp, b""]
    offsets, pos = [], 40  # 4 bytes magic + 4 bytes version + 8 offsets
    for part in parts:
        offsets.append(pos)
        pos += len(part)
    with open(path, "wb") as f:
        f.write(PBP_MAGIC + struct.pack("<I8I", PBP_VERSION, *offsets))
        for part in parts:
            f.write(part)


def read_optional(path: Path) -> bytes:
    return Path(path).read_bytes() if path is not None and Path(path).exists() else b""


def data_psp_from(path: Path) -> bytes:
    """Accept either a DATA.PSP/PRX or a full EBOOT.PBP and return the runner bytes."""
    raw = Path(path).read_bytes()
    if raw[:4] == PBP_MAGIC:
        offsets = struct.unpack_from("<8I", raw, 8)
        return raw[offsets[6]:offsets[7]]
    return raw


def build_eboot(data_psp: bytes, output: Path, icon=None, pic=None, snd=None, title: str = "Undertale") -> Path:
    if not data_psp:
        raise ValueError("DATA.PSP is empty")
    if data_psp[:4] not in RUNNER_MAGICS:
        raise ValueError("DATA.PSP does not look like a PSP runner (ELF or PRX)")
    output = Path(output)
    output.parent.mkdir(parents=True, exist_ok=True)
    pack_pbp(output, make_sfo(title), read_optional(icon), read_optional(pic), read_optional(snd), data_psp)
    return output


def main():
    ap = argparse.ArgumentParser(description="Pack an EBOOT.PBP from DATA.PSP and optional XMB assets.")
    ap.add_argument("--data-psp", type=Path, required=True, help="compiled runner (PRX) or an existing EBOOT.PBP")
    ap.add_argument("--output", type=Path, required=True, help="EBOOT.PBP to write")
    ap.add_argument("--icon", type=Path, help="ICON0.PNG (144x80)")
    ap.add_argument("--pic", type=Path, help="PIC1.PNG (480x272)")
    ap.add_argument("--snd", type=Path, help="SND0.AT3 (menu music)")
    ap.add_argument("--title", default="Undertale", help="title shown in the PSP menu")
    args = ap.parse_args()

    try:
        runner = data_psp_from(args.data_psp)
        out = build_eboot(runner, args.output, args.icon, args.pic, args.snd, args.title)
    except ValueError as exc:
        raise SystemExit(str(exc))
    print(f"{out}: {out.stat().st_size} bytes (DATA.PSP {len(runner)} bytes)")


if __name__ == "__main__":
    main()
