#!/usr/bin/env python3
"""Wallpaper, theme mode, colour scheme, window gaps and borders.

The wallpaper picker shows the images themselves in the preview (kitty).
Gaps and border width are written to the Umbriel config and apply instantly;
theme mode, gaps, borders and the bar change in place.

Keys:  Enter = toggle / open   ←/→ = adjust gaps and border   Esc = quit
       In the wallpaper picker: Enter = set   Ctrl-R = random
"""
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import ui
import umbrielcfg

SELF = f"{shlex.quote(sys.executable)} {shlex.quote(os.path.abspath(__file__))}"
HELP = "Enter: toggle/open · ←/→: adjust · Esc: quit"
IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp"}
PALETTES = ["Ayu", "Catppuccin", "Dracula", "Eldritch", "Gruvbox", "Kanagawa", "Nord",
            "Rosé Pine", "Tokyo-Night"]
CUSTOM_PALETTES = Path.home() / ".config" / "noctalia" / "palettes"
# row key: (Umbriel config key, label, default, step, min, max)
NUMBERS = {"gaps": ("layout.gap", "Window gaps", 8, 5, 0, 60),
           "border": ("appearance.border_width", "Window border", 2, 1, 0, 10)}


def noctalia(*args):
    try:
        return subprocess.run(["noctalia", "msg", *args], capture_output=True, text=True,
                              timeout=5).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def wallpaper_dir():
    d = noctalia("config-get", "wallpaper.directory").strip("'\"")
    return Path(d) if d else Path.home() / "Pictures"


def number(key):
    cfg, _, default, *_ = NUMBERS[key]
    try:
        return int(umbrielcfg.get(cfg, default))
    except (TypeError, ValueError):
        return default


# ---------- rows (also printed for fzf's reload) ----------

def rows():
    wp = Path(noctalia("wallpaper-get")).name or "?"
    scheme = noctalia("color-scheme-get").split(" ", 1)
    scheme_txt = (f"from wallpaper ({scheme[1]})" if scheme[0] == "wallpaper"
                  else scheme[-1]) if scheme[0] else "?"
    return [
        f"wallpaper\t{'Wallpaper…':<18} → {wp}",
        f"random\t{'Random wallpaper':<18}   from {wallpaper_dir()}",
        f"mode\t{'Theme mode':<18} → {noctalia('theme-mode-get') or '?'}",
        f"scheme\t{'Colour scheme…':<18} → {scheme_txt}",
        f"gaps\t{'Window gaps':<18} ← {number('gaps')} →",
        f"border\t{'Window border':<18} ← {number('border')} →",
        f"bar\t{'Show / hide bar':<18}   toggle",
    ]


def press(key, row):
    if row in NUMBERS and key in ("left", "right"):
        cfg, label, default, step, lo, hi = NUMBERS[row]
        v = max(lo, min(hi, number(row) + (step if key == "right" else -step)))
        ok, msg = umbrielcfg.save({cfg: v})
        msg = f"{label}: {v}" if ok else msg
    elif row == "mode" and key == "enter":
        noctalia("theme-mode-toggle")
        msg = f"Theme mode: {noctalia('theme-mode-get')}"
    elif row == "random" and key == "enter":
        noctalia("wallpaper-random")
        msg = "Random wallpaper set"
    elif row == "bar" and key == "enter":
        noctalia("bar-toggle")
        msg = "Bar toggled"
    elif key == "enter":
        return "accept"  # wallpaper / scheme submenus
    else:
        return "ignore"
    return f"reload({SELF} --rows)+change-header:{msg} · {HELP}"


# ---------- image preview ----------

def preview_image(path):
    """Draw an image in fzf's preview pane (kitty graphics, else chafa, else just info)."""
    cols, lines = os.environ.get("FZF_PREVIEW_COLUMNS"), os.environ.get("FZF_PREVIEW_LINES")
    dim = f"{cols}x{int(lines) - 1}" if cols and lines else "60x25"
    if os.environ.get("KITTY_WINDOW_ID") and shutil.which("kitten"):
        r = subprocess.run(["kitten", "icat", "--clear", "--transfer-mode=memory",
                            "--unicode-placeholder", "--stdin=no", f"--place={dim}@0x0", path],
                           capture_output=True)
        if r.returncode != 0:
            print(f"(couldn't draw the image: {r.stderr.decode(errors='replace').strip()[:200]})")
        else:  # drop icat's trailing newline line and reset colours, as fzf's own preview script does
            out = r.stdout.rstrip(b"\n").rsplit(b"\n", 1)[0] if b"\n" in r.stdout else r.stdout
            sys.stdout.buffer.write(out + b"\x1b[m\n")
            sys.stdout.flush()
    elif shutil.which("chafa"):
        subprocess.run(["chafa", "-s", dim, path])
    else:
        print("(image previews need kitty or chafa)")
    print(Path(path).name)


# ---------- submenus ----------

def pick_wallpaper():
    d = wallpaper_dir()
    files = sorted((p for p in d.rglob("*") if p.suffix.lower() in IMAGES), key=lambda p: p.name.lower())
    if not files:
        return f"No images in {d}"
    cur = noctalia("wallpaper-get")
    items = [f"{p}\t{'●' if str(p) == cur else ' '} {p.relative_to(d)}" for p in files]
    key, choice = ui.fzf(items, "Wallpaper", keyed=True, expect="ctrl-r",
                         header="Enter: set · Ctrl-R: random · Esc: back",
                         preview=f"{SELF} --image {{1}}", preview_window="right,65%")
    if choice is None:
        return ""
    if key == "ctrl-r":
        noctalia("wallpaper-random")
        return "Random wallpaper set"
    noctalia("wallpaper-set", choice)
    return f"Wallpaper: {Path(choice).name}"


def pick_scheme():
    cur = noctalia("color-scheme-get")
    wall_scheme = noctalia("config-get", "theme.wallpaper_scheme").strip("'\"") or "m3-content"
    items = [f"wallpaper|{wall_scheme}\t{'●' if cur.startswith('wallpaper') else ' '} "
             f"Colours from the wallpaper ({wall_scheme})"]
    items += [f"builtin|{p}\t{'●' if cur == f'builtin {p}' else ' '} {p}" for p in PALETTES]
    items += [f"custom|{p.stem}\t{'●' if cur == f'custom {p.stem}' else ' '} {p.stem} (yours)"
              for p in sorted(CUSTOM_PALETTES.glob("*.json"))]
    _, choice = ui.fzf(items, "Colour scheme", keyed=True, header="Enter: apply · Esc: back")
    if choice is None:
        return ""
    source, name = choice.split("|", 1)
    noctalia("color-scheme-set", source, name)
    return f"Colour scheme: {name}"


# ---------- main ----------

def main():
    for tool in ("fzf", "noctalia"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")
    status = ""
    while True:
        header = f"{status} · {HELP}" if status else HELP
        _, choice = ui.fzf(rows(), "Appearance", keyed=True, header=header,
                           bind=[f"{k}:transform({SELF} --press {k} {{1}})"
                                 for k in ("enter", "left", "right")])
        if choice is None:
            return
        status = pick_wallpaper() if choice == "wallpaper" else pick_scheme()


# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Wallpaper', 'Random wallpaper', 'Theme mode', 'Colour scheme', 'Window gaps', 'Window border', 'Show / hide bar']


if __name__ == "__main__":
    try:
        args = sys.argv[1:]
        if args[:1] == ["--rows"]:
            print("\n".join(rows()))
        elif args[:1] == ["--press"]:
            print(press(args[1], args[2]))
        elif args[:1] == ["--image"]:
            preview_image(args[1])
        else:
            main()
    except KeyboardInterrupt:
        print()
