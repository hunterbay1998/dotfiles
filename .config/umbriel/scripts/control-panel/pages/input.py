#!/usr/bin/env python3
"""Keyboard layouts, key repeat, touchpad and mouse settings, focus follows mouse.

Changes are written to the [input] tables of your Umbriel config, which Umbriel
reloads straight away, so they take effect immediately and stay after a
restart. Every change is checked with `umbriel config validate` first.

Keys:  Enter = toggle / open   ←/→ = adjust a speed or repeat setting   Esc = quit
"""
import json
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import ui
import umbrielcfg as cfg

SELF = f"{shlex.quote(sys.executable)} {shlex.quote(os.path.abspath(__file__))}"
XKB_LIST = Path("/usr/share/X11/xkb/rules/base.lst")
HELP = "Enter: toggle/open · ←/→: adjust · Esc: quit"
LAYOUT = "input.keyboard.layout"
FFM = "input.focus.follows_mouse"
FFM_MODES = ["off", "sloppy", "always"]
FLAT = "input.mouse.accel_profile"

# row key: (config key, label, value when unset: the device's usual default)  -- on/off
FLAGS = {
    "tp-tap": ("input.touchpad.tap", "Touchpad: tap to click", True),
    "tp-natural": ("input.touchpad.natural_scroll", "Touchpad: natural scrolling", False),
    "tp-dwt": ("input.touchpad.disable_while_typing", "Touchpad: off while typing", True),
    "mouse-natural": ("input.mouse.natural_scroll", "Mouse: natural scrolling", False),
}
# row key: (config key, label, default, step, min, max, unit)  -- numbers, ←/→ adjust
NUMBERS = {
    "tp-speed": ("input.touchpad.sensitivity", "Touchpad speed", 0.0, 0.1, -1.0, 1.0, ""),
    "mouse-speed": ("input.mouse.sensitivity", "Mouse speed", 0.0, 0.1, -1.0, 1.0, ""),
    "repeat-delay": ("input.keyboard.repeat_delay", "Key repeat delay", 600, 50, 100, 1500, " ms"),
    "repeat-rate": ("input.keyboard.repeat_rate", "Key repeat rate", 25, 5, 5, 100, "/s"),
}


# ---------- reading the config ----------

def flag(row):
    key, _, default = FLAGS[row]
    return bool(cfg.get(key, default))


def number(row):
    key, _, default, *_ = NUMBERS[row]
    try:
        return float(cfg.get(key, default))
    except (TypeError, ValueError):
        return default


def layouts():
    v = cfg.get(LAYOUT, "")
    return [l.strip() for l in v.split(",") if l.strip()] or ["us"]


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


def fmt(row, v):
    unit = NUMBERS[row][6]
    return f"{v:+.1f}" if not unit else f"{v:g}{unit}"


def onoff(b):
    return "on" if b else "off"


# ---------- rows (also printed for fzf's reload) ----------

def rows():
    names = layout_names()
    out = [f"layouts\tKeyboard layouts…            → {', '.join(names.get(l, l) for l in layouts())}"]
    for row in ("repeat-delay", "repeat-rate"):
        out.append(f"{row}\t{NUMBERS[row][1]:<29} ← {fmt(row, number(row))} →")
    for row in ("tp-tap", "tp-natural", "tp-dwt"):
        out.append(f"{row}\t{FLAGS[row][1]:<29} → {onoff(flag(row))}")
    out.append(f"tp-speed\t{'Touchpad speed':<29} ← {fmt('tp-speed', number('tp-speed'))} →")
    out.append(f"mouse-speed\t{'Mouse speed':<29} ← {fmt('mouse-speed', number('mouse-speed'))} →")
    flat = cfg.get(FLAT) == "flat"
    out.append(f"mouse-flat\t{'Mouse: no acceleration':<29} → {onoff(flat)}  (good for games)")
    out.append(f"mouse-natural\t{FLAGS['mouse-natural'][1]:<29} → {onoff(flag('mouse-natural'))}")
    out.append(f"ffm\t{'Focus follows mouse':<29} → {cfg.get(FFM, 'off')}")
    return out


# ---------- actions ----------

def press(key, row):
    """What a key press on a row does. Returns fzf actions for `transform`."""
    msg = ""
    if row in FLAGS and key == "enter":
        ckey, label, default = FLAGS[row]
        new = not flag(row)
        # back at the usual default: drop the line rather than spelling it out
        ok, msg = cfg.save({ckey: None if new == default else new})
        msg = f"{label}: {onoff(new)}" if ok else msg
    elif row == "mouse-flat" and key == "enter":
        flat = cfg.get(FLAT) == "flat"
        ok, msg = cfg.save({FLAT: None if flat else "flat"})
        msg = f"Mouse acceleration {onoff(flat)}" if ok else msg
    elif row == "ffm" and key == "enter":
        cur = cfg.get(FFM, "off")
        new = FFM_MODES[(FFM_MODES.index(cur) + 1) % len(FFM_MODES)] if cur in FFM_MODES else "off"
        ok, msg = cfg.save({FFM: None if new == "off" else new})
        msg = f"Focus follows mouse: {new}" if ok else msg
    elif row in NUMBERS and key in ("left", "right"):
        ckey, label, default, step, lo, hi, unit = NUMBERS[row]
        v = min(hi, max(lo, number(row) + (step if key == "right" else -step)))
        v = round(v, 1) if not unit else int(v)
        ok, msg = cfg.save({ckey: None if v == default else v})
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
            subprocess.run(["umbriel", "msg", "keyboard-layout-next"], capture_output=True)
            r = subprocess.run(["umbriel", "keyboard-layouts", "--json"], capture_output=True, text=True)
            try:
                d = json.loads(r.stdout)
                status = f"Now typing in {d['names'][d['current_index']]}"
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
            ok, msg = cfg.save({LAYOUT: ",".join(new_list)})
            status = "Layouts: " + ", ".join(new_list) if ok else msg


# ---------- main ----------

def main():
    for tool in ("fzf", "umbriel"):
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
