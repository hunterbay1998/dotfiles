#!/usr/bin/env python3
"""Keyboard layouts, key repeat, touchpad and mouse settings.

Changes are written to the `input { }` block of your niri config, which niri
reloads straight away, so they take effect immediately and stay after a
restart. Every change is checked with `niri validate` first.

Keys:  Enter = toggle / open   ←/→ = adjust a speed or repeat setting   Esc = quit
"""
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import niricfg
import ui

SELF = f"{shlex.quote(sys.executable)} {shlex.quote(os.path.abspath(__file__))}"
XKB_LIST = Path("/usr/share/X11/xkb/rules/base.lst")
HELP = "Enter: toggle/open · ←/→: adjust · Esc: quit"

KBD, XKB = ["input", "keyboard"], ["input", "keyboard", "xkb"]
TOUCHPAD, MOUSE, INPUT = ["input", "touchpad"], ["input", "mouse"], ["input"]

# row key: (block, config flag, label)  -- on/off flags
FLAGS = {
    "tp-tap": (TOUCHPAD, "tap", "Touchpad: tap to click"),
    "tp-natural": (TOUCHPAD, "natural-scroll", "Touchpad: natural scrolling"),
    "tp-dwt": (TOUCHPAD, "dwt", "Touchpad: off while typing"),
    "mouse-natural": (MOUSE, "natural-scroll", "Mouse: natural scrolling"),
    "ffm": (INPUT, "focus-follows-mouse", "Focus follows mouse"),
}
# row key: (block, config key, label, default, step, min, max, unit)  -- numbers, ←/→ adjust
NUMBERS = {
    "tp-speed": (TOUCHPAD, "accel-speed", "Touchpad speed", 0.0, 0.1, -1.0, 1.0, ""),
    "mouse-speed": (MOUSE, "accel-speed", "Mouse speed", 0.0, 0.1, -1.0, 1.0, ""),
    "repeat-delay": (KBD, "repeat-delay", "Key repeat delay", 600, 50, 100, 1500, " ms"),
    "repeat-rate": (KBD, "repeat-rate", "Key repeat rate", 25, 5, 5, 100, "/s"),
}


# ---------- reading the config ----------

def flag(path, key):
    return niricfg.get(path, key) is not None


def number(key):
    path, cfg, _, default, *_ = NUMBERS[key]
    v = niricfg.get(path, cfg)
    try:
        return float(v) if v else default
    except ValueError:
        return default


def layouts():
    v = niricfg.get(XKB, "layout")
    return [l.strip() for l in v.strip('"').split(",") if l.strip()] if v else ["us"]


def layout_names():
    """xkb code -> name, e.g. 'gb' -> 'English (UK)'."""
    names, on = {}, False
    try:
        for line in XKB_LIST.read_text().splitlines():
            if line.startswith("!"):
                on = line.strip() == "! layout"
            elif on and line.strip():
                code, _, name = line.strip().partition(" ")
                names[code] = name.strip()
    except OSError:
        pass
    return names


def fmt(key, v):
    unit = NUMBERS[key][7]
    return f"{v:+.1f}" if not unit else f"{v:g}{unit}"


# ---------- rows (also printed for fzf's reload) ----------

def rows():
    names = layout_names()
    out = [f"layouts\tKeyboard layouts…            → {', '.join(names.get(l, l) for l in layouts())}"]
    for key in ("repeat-delay", "repeat-rate"):
        out.append(f"{key}\t{NUMBERS[key][2]:<29} ← {fmt(key, number(key))} →")
    for key in ("tp-tap", "tp-natural", "tp-dwt"):
        path, cfg, label = FLAGS[key]
        out.append(f"{key}\t{label:<29} → {'on' if flag(path, cfg) else 'off'}")
    out.append(f"tp-speed\t{'Touchpad speed':<29} ← {fmt('tp-speed', number('tp-speed'))} →")
    out.append(f"mouse-speed\t{'Mouse speed':<29} ← {fmt('mouse-speed', number('mouse-speed'))} →")
    flat = niricfg.get(MOUSE, "accel-profile") == '"flat"'
    out.append(f"mouse-flat\t{'Mouse: no acceleration':<29} → {'on' if flat else 'off'}  (good for games)")
    path, cfg, label = FLAGS["mouse-natural"]
    out.append(f"mouse-natural\t{label:<29} → {'on' if flag(path, cfg) else 'off'}")
    path, cfg, label = FLAGS["ffm"]
    out.append(f"ffm\t{label:<29} → {'on' if flag(path, cfg) else 'off'}")
    return out


# ---------- actions ----------

def press(key, row):
    """What a key press on a row does. Returns fzf actions for `transform`."""
    msg = ""
    if row in FLAGS and key == "enter":
        path, cfg, label = FLAGS[row]
        ok, msg = niricfg.update(path, {cfg: None if flag(path, cfg) else ""})
        msg = f"{label}: {'on' if flag(path, cfg) else 'off'}" if ok else msg
    elif row == "mouse-flat" and key == "enter":
        flat = niricfg.get(MOUSE, "accel-profile") == '"flat"'
        ok, msg = niricfg.update(MOUSE, {"accel-profile": None if flat else '"flat"'})
        msg = f"Mouse acceleration {'on' if flat else 'off'}" if ok else msg
    elif row in NUMBERS and key in ("left", "right"):
        path, cfg, label, default, step, lo, hi, unit = NUMBERS[row]
        v = min(hi, max(lo, number(row) + (step if key == "right" else -step)))
        v = round(v, 1) if not unit else int(v)
        # back at the default: drop the line rather than spelling out the default
        ok, msg = niricfg.update(path, {cfg: None if v == default else (f"{v:.1f}" if not unit else str(v))})
        msg = f"{label}: {fmt(row, v)}" if ok else msg
    elif key == "enter":
        return "accept"  # opens a submenu (layouts) in the main loop
    else:
        return "ignore"
    header = f"{msg} · {HELP}".replace(")", "").replace("(", "") if msg else HELP
    return f"reload({SELF} --rows)+change-header:{header}"


def layouts_menu():
    names = layout_names()
    status = ""
    while True:
        cur = layouts()
        items = [f"{l}\t{'●' if i == 0 else ' '} {names.get(l, l)}  ({l})" for i, l in enumerate(cur)]
        items += ["__add\t  Add a layout…", "__next\t  Switch to the next layout now"]
        header = "Enter: make default · Ctrl-D: remove · Esc: back"
        if status:
            header = f"{status}\n{header}"
        key, choice = ui.fzf(items, "Layouts", keyed=True, expect="ctrl-d", header=header)
        if choice is None:
            return
        status = ""
        if choice == "__next":
            subprocess.run(["niri", "msg", "action", "switch-layout", "next"])
            r = subprocess.run(["niri", "msg", "--json", "keyboard-layouts"], capture_output=True, text=True)
            try:
                d = json.loads(r.stdout)
                status = f"Now typing in {d['names'][d['current_idx']]}"
            except (ValueError, KeyError, IndexError):
                pass
            continue
        if choice == "__add":
            pick = [f"{c}\t{n}  ({c})" for c, n in sorted(names.items(), key=lambda cn: cn[1])
                    if c not in cur]
            _, new = ui.fzf(pick, "Add layout", keyed=True, header="Type to search · Esc: back")
            new_list = cur + [new] if new else None
        elif key == "ctrl-d":
            if len(cur) == 1:
                status = "That's your only layout, not removing it"
                continue
            new_list = [l for l in cur if l != choice]
        else:  # make default = move to the front
            new_list = [choice] + [l for l in cur if l != choice]
        if new_list and new_list != cur:
            ok, msg = niricfg.update(XKB, {"layout": f'"{",".join(new_list)}"'})
            status = "Layouts: " + ", ".join(new_list) if ok else msg


# ---------- main ----------

def main():
    for tool in ("fzf", "niri"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")
    while True:
        # Enter/←/→ run `input.py --press` inside fzf: toggles and speeds change in place
        _, choice = ui.fzf(rows(), "Input", keyed=True, header=HELP,
                           bind=[f"{k}:transform({SELF} --press {k} {{1}})"
                                 for k in ("enter", "left", "right")])
        if choice is None:
            return
        if choice == "layouts":
            layouts_menu()


# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Keyboard layouts', 'Key repeat delay', 'Key repeat rate', 'Touchpad: tap to click', 'Touchpad: natural scrolling', 'Touchpad: off while typing', 'Touchpad speed', 'Mouse speed', 'Mouse: no acceleration', 'Mouse: natural scrolling', 'Focus follows mouse']


if __name__ == "__main__":
    try:
        args = sys.argv[1:]
        if args[:1] == ["--rows"]:
            print("\n".join(rows()))
        elif args[:1] == ["--press"]:
            print(press(args[1], args[2]))
        else:
            main()
    except KeyboardInterrupt:
        print()
