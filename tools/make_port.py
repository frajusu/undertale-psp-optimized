#!/usr/bin/env python3
"""Guided wizard for the Undertale PSP-1000 port.

Instead of running many commands by hand, run this and pick an option:

    python tools/make_port.py

It can:
  1) create the full port (game files from your own copy + optimized EBOOT)
  2) set the texture page size used by the kit
  3) generate the PSP menu icon and background from your own game image
  4) pack an EBOOT.PBP from a runner and the menu art
  5) build the runner from source (pspdev + CMake + Ninja)

Settings (kit folder, data.win, output folder...) are remembered in
.psp_port.json in the current directory. Every action can also be run
non-interactively, for example:

    python tools/make_port.py --action full --data-win "D:\\...\\Undertale\\data.win" --kit "C:\\...\\Kit_Undertale_PSP"
"""
import argparse
import json
import shutil
import subprocess
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import make_menu_art
import pack_eboot
import set_texture_tile

CONFIG_FILE = Path.cwd() / ".psp_port.json"
RELEASE_EBOOT_URL = "https://github.com/frajusu/undertale-psp-optimized/releases/latest/download/EBOOT.PBP"

DEFAULTS = {
    "kit": "",
    "data_win": "",
    "output": str(Path.cwd() / "salida"),
    "tile": 128,
    "art_source": "",
    "runner": "",
    "source": "",
    "pspdev": "",
}


# ===[ Config and prompts ]===

def load_config() -> dict:
    cfg = dict(DEFAULTS)
    if CONFIG_FILE.exists():
        try:
            cfg.update(json.loads(CONFIG_FILE.read_text(encoding="utf-8")))
        except (OSError, ValueError):
            pass
    return cfg


def save_config(cfg: dict):
    CONFIG_FILE.write_text(json.dumps(cfg, indent=1), encoding="utf-8")


def ask(prompt: str, default: str = "", interactive: bool = True) -> str:
    if not interactive:
        return default
    text = f"{prompt} [{default}]: " if default else f"{prompt}: "
    answer = input(text).strip().strip('"')
    return answer or default


def ask_yes_no(prompt: str, default: bool = True, interactive: bool = True) -> bool:
    if not interactive:
        return default
    answer = input(f"{prompt} [{'Y/n' if default else 'y/N'}]: ").strip().lower()
    return default if not answer else answer.startswith("y")


def show_settings(cfg: dict):
    print()
    print("Settings")
    print("--------")
    for label, key in (("Kit folder", "kit"), ("Undertale data.win", "data_win"), ("Output folder", "output"),
                       ("Texture page size", "tile"), ("Menu art source", "art_source"), ("Runner", "runner")):
        print(f"  {label:<20}: {cfg.get(key) or '(not set)'}")


def edit_settings(cfg: dict):
    print("\nPress Enter to keep the current value.\n")
    cfg["kit"] = ask("Kit folder (has crear_port.py)", cfg.get("kit", ""))
    cfg["data_win"] = ask("Undertale data.win", cfg.get("data_win", ""))
    if cfg.get("data_win"):
        splash = Path(cfg["data_win"]).parent / "splash.png"
        if splash.exists() and not cfg.get("art_source"):
            cfg["art_source"] = str(splash)
    cfg["output"] = ask("Output folder", cfg.get("output", ""))
    tile = ask("Texture page size (64, 128, 256, 512)", str(cfg.get("tile", 128)))
    cfg["tile"] = int(tile) if tile.isdigit() else cfg.get("tile", 128)
    cfg["art_source"] = ask("Menu art source image", cfg.get("art_source", ""))
    cfg["runner"] = ask("Runner (DATA.PSP or EBOOT.PBP, empty = kit default)", cfg.get("runner", ""))
    save_config(cfg)


# ===[ Helpers ]===

def valid_kit(kit: Path) -> bool:
    return (kit / "crear_port.py").exists() and (kit / "herramientas" / "reempaquetar_clut.py").exists()


def ffmpeg_ok(kit: Path) -> bool:
    return bool(shutil.which("ffmpeg")) or (kit / "ffmpeg.exe").exists() or Path(r"C:\MPV\ffmpeg.exe").exists()


def resolve_runner(cfg: dict, interactive: bool):
    """Returns (DATA.PSP bytes, where it came from) or (None, None)."""
    candidates = []
    if cfg.get("runner"):
        candidates.append(Path(cfg["runner"]))
    repo = HERE.parent
    candidates += [repo / "runner" / "DATA.PSP", repo / "build-psp" / "butterscotch.prx"]
    for path in candidates:
        if path.exists():
            try:
                return pack_eboot.data_psp_from(path), str(path)
            except (OSError, ValueError):
                pass
    if interactive:
        path = ask("Path to DATA.PSP or EBOOT.PBP for the optimized runner (empty = use the kit's runner)")
        if path:
            cfg["runner"] = path
            return pack_eboot.data_psp_from(Path(path)), path
    return None, None


def run_kit(cfg: dict) -> bool:
    kit = Path(cfg["kit"])
    data = Path(cfg["data_win"])
    out = Path(cfg["output"])
    if not valid_kit(kit):
        print(f"\nERROR: {kit} is not the kit folder (crear_port.py and herramientas/ must be there).")
        return False
    if not data.exists():
        print(f"\nERROR: data.win not found: {data}")
        return False
    if not ffmpeg_ok(kit):
        print("\nERROR: ffmpeg not found. Put ffmpeg.exe in the kit folder or in PATH.")
        return False

    set_texture_tile.set_tile(kit, int(cfg["tile"]))
    print(f"\nTexture page size set to {cfg['tile']}x{cfg['tile']}.")
    print("Creating the port (this takes a few minutes)...\n")
    cmd = [sys.executable, str(kit / "crear_port.py"), "--data-win", str(data), "--salida", str(out)]
    if subprocess.run(cmd, cwd=str(kit)).returncode != 0:
        print("\nERROR: the kit failed.")
        return False
    return True


def install_eboot(cfg: dict, interactive: bool) -> bool:
    out = Path(cfg["output"])
    game = out / "PSP" / "GAME" / "UNDERTALE"
    if not (game / "data.win").exists():
        print(f"\nERROR: {game} has no data.win; run the port creation first.")
        return False

    runner, source = resolve_runner(cfg, interactive)
    if runner is None:
        print("\nNo optimized runner found: keeping the kit's prebuilt runner.")
        print(f"Download one from {RELEASE_EBOOT_URL} and run this option again.")
        return True

    art_dir = None
    if cfg.get("art_source") and Path(cfg["art_source"]).exists():
        art_dir = make_menu_art.make_art(Path(cfg["art_source"]), out / "menu_art")
        print(f"Menu art generated in {art_dir}")

    pack_eboot.build_eboot(runner, game / "EBOOT.PBP",
                           icon=(art_dir / "ICON0.PNG") if art_dir else None,
                           pic=(art_dir / "PIC1.PNG") if art_dir else None,
                           title="Undertale")
    print(f"\nEBOOT.PBP written with the runner from {source}")
    print(f"Copy the folder {out / 'PSP'} to the root of the Memory Stick.")
    return True


def build_runner(cfg: dict, interactive: bool) -> bool:
    source = ask("Source folder (extracted butterscotch-psp-source)", cfg.get("source", ""), interactive)
    pspdev = ask("pspdev folder", cfg.get("pspdev") or r"C:\pspdev", interactive)
    if not source or not Path(source).is_dir():
        print("\nERROR: source folder not set.")
        return False
    cfg["source"], cfg["pspdev"] = source, pspdev
    script = HERE / "build_runner.ps1"
    cmd = ["powershell", "-NoProfile", "-ExecutionPolicy", "Bypass", "-File", str(script),
           "-SourceDir", source, "-PspDev", pspdev]
    if subprocess.run(cmd).returncode != 0:
        print("\nERROR: the build failed.")
        return False
    prx = Path(source) / "build-psp" / "butterscotch.prx"
    if prx.exists():
        cfg["runner"] = str(prx)
        print(f"\nRunner built: {prx}")
    return True


# ===[ Actions ]===

def action_full(cfg: dict, interactive: bool) -> bool:
    return run_kit(cfg) and install_eboot(cfg, interactive)


def action_textures(cfg: dict, interactive: bool) -> bool:
    kit = Path(ask("Kit folder", cfg.get("kit", ""), interactive))
    tile = ask("Texture page size", str(cfg.get("tile", 128)), interactive)
    try:
        script = set_texture_tile.set_tile(kit, int(tile))
    except (ValueError, FileNotFoundError) as exc:
        print(f"\nERROR: {exc}")
        return False
    cfg["kit"], cfg["tile"] = str(kit), int(tile)
    print(f"\n{script} now uses TILE = {tile}")
    return True


def action_art(cfg: dict, interactive: bool) -> bool:
    source = Path(ask("Menu art source image", cfg.get("art_source", ""), interactive))
    out = Path(ask("Where to write the art", str(Path(cfg["output"]) / "menu_art"), interactive))
    if not source.exists():
        print(f"\nERROR: image not found: {source}")
        return False
    cfg["art_source"] = str(source)
    make_menu_art.make_art(source, out)
    print(f"\nICON0.PNG and PIC1.PNG written to {out}")
    return True


def action_pack(cfg: dict, interactive: bool) -> bool:
    runner, source = resolve_runner(cfg, interactive)
    if runner is None:
        print("\nERROR: no runner found (DATA.PSP / EBOOT.PBP).")
        return False
    art = Path(ask("Menu art folder (empty = none)", str(Path(cfg["output"]) / "menu_art"), interactive))
    output = Path(ask("EBOOT.PBP to write", str(Path(cfg["output"]) / "EBOOT.PBP"), interactive))
    icon, pic = art / "ICON0.PNG", art / "PIC1.PNG"
    pack_eboot.build_eboot(runner, output,
                           icon=icon if icon.exists() else None,
                           pic=pic if pic.exists() else None,
                           title="Undertale")
    print(f"\n{output} written (runner from {source})")
    return True


ACTIONS = {
    "full": ("Create the full port (game files + EBOOT)", action_full),
    "textures": ("Only set the texture page size", action_textures),
    "art": ("Only generate the menu icon and background", action_art),
    "pack": ("Only pack an EBOOT.PBP", action_pack),
    "build": ("Build the runner from source", build_runner),
}


# ===[ Main ]===

def main():
    ap = argparse.ArgumentParser(description="Guided wizard for the Undertale PSP-1000 port.")
    ap.add_argument("--action", choices=["menu", *ACTIONS], default="menu")
    ap.add_argument("--kit", help="UndertalePSP1000 kit folder")
    ap.add_argument("--data-win", help="Undertale data.win")
    ap.add_argument("--output", help="output folder")
    ap.add_argument("--tile", type=int, help="texture page size (default 128)")
    ap.add_argument("--art-source", help="image used for ICON0/PIC1")
    ap.add_argument("--runner", help="DATA.PSP or EBOOT.PBP of the optimized runner")
    ap.add_argument("--source", help="Butterscotch source folder (for --action build)")
    ap.add_argument("--pspdev", help="pspdev folder (for --action build)")
    args = ap.parse_args()

    cfg = load_config()
    for key in ("kit", "data_win", "output", "tile", "art_source", "runner", "source", "pspdev"):
        value = getattr(args, key)
        if value is not None:
            cfg[key] = value

    interactive = args.action == "menu"
    if interactive:
        print("=" * 60)
        print("  Undertale PSP-1000 port wizard")
        print("=" * 60)
        show_settings(cfg)

    while True:
        if interactive:
            print("\nWhat do you want to do?")
            keys = list(ACTIONS)
            for i, key in enumerate(keys, 1):
                label = ACTIONS[key][0]
                mark = " (recommended)" if key == "full" else ""
                print(f"  {i}) {label}{mark}")
            print("  s) Settings")
            print("  0) Exit")
            choice = input("\nChoice [1]: ").strip() or "1"
            if choice in ("0", "q", "exit"):
                break
            if choice in ("s", "settings"):
                edit_settings(cfg)
                show_settings(cfg)
                continue
            if choice.isdigit() and 1 <= int(choice) <= len(keys):
                key = keys[int(choice) - 1]
            else:
                print("Invalid choice.")
                continue
        else:
            key = args.action

        ok = ACTIONS[key][1](cfg, interactive)
        if interactive:
            save_config(cfg)
            print("\nDone." if ok else "\nFailed.")
            input("Press Enter to continue...")
        else:
            sys.exit(0 if ok else 1)
        if not interactive:
            break


if __name__ == "__main__":
    main()
