#!/usr/bin/env python3
"""Brightness, keyboard light, night light, Do Not Disturb.

Everything changes in place: ←/→ adjust brightness, keyboard light and night
light warmth; Enter switches the on/off rows. Noctalia shows its on-screen
display as you go.

Keys:  Enter = toggle   ←/→ = adjust   Esc = quit
"""
import os
import shlex
import shutil
import subprocess
import sys

import ui

SELF = f"{shlex.quote(sys.executable)} {shlex.quote(os.path.abspath(__file__))}"
HELP = "Enter: toggle · ←/→: adjust · Esc: quit"
KBD = "platform::kbd_backlight"


def sh(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=3).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def noctalia(*args):
    return sh("noctalia", "msg", *args)


def light(device=None):
    """(percent, max level) from brightnessctl -m, or (None, None)."""
    out = sh("brightnessctl", *(["-d", device] if device else []), "-m")
    try:
        _, _, cur, pct, mx = out.split(",")[:5]
        return int(pct.rstrip("%")), int(mx)
    except ValueError:
        return None, None


def cfg(path):
    return noctalia("config-get", path).strip("'\"")


def bar(v):
    return "█" * (v // 10) + "░" * (10 - v // 10)


def kbd_step(levels):
    return 100 // levels if levels and levels <= 10 else 10


def rows():
    """Rows as text for fzf/rofi; ui.slider/ui.switch add the Quickshell menu's controls."""
    out = []
    screen, _ = light()
    if screen is not None:
        out.append(f"screen\t{'Screen brightness':<24} ← {bar(screen)} {screen:>3}% →"
                   + ui.slider("Screen brightness", screen, 1, 100, 5, f"{screen}%",
                             native={"run": ["noctalia", "msg", "brightness-set", "{}"]}))
    kbd, levels = light(KBD)
    if kbd is not None:
        text = ['off', 'low', 'high'][min(2, round(kbd / 50))] if levels == 2 else f'{kbd}%'
        out.append(f"kbd\t{'Keyboard light':<24} ← {text} →"
                   + ui.slider("Keyboard light", kbd, 0, 100, kbd_step(levels), f"{kbd}%",
                             native={"run": ["noctalia", "msg", "keyboard-backlight-set", "{}"]}))
    night = cfg('nightlight.enabled') == 'true'
    out.append(f"night\t{'Night light schedule':<24} → {'on' if night else 'off'}"
               + ui.switch("Night light schedule", night))
    now = cfg('nightlight.force') == 'true'
    out.append(f"night-now\t{'Night light right now':<24} → {'on' if now else 'off'}"
               + ui.switch("Night light right now", now))
    temp = int(cfg("nightlight.temperature_night") or 4000)
    out.append(f"warmth\t{'Night light warmth':<24} ← {temp} K →  (lower = warmer)"
               + ui.slider("Night light warmth", temp, 2500, 6000, 250, f"{temp} K",
                             native={"run": ["noctalia", "msg", "config-set", "nightlight.temperature_night", "{}"]}))
    dnd = (noctalia('notification-dnd-status') or 'off') == 'on'
    out.append(f"dnd\t{'Do not disturb':<24} → {'on' if dnd else 'off'}" + ui.switch("Do not disturb", dnd))
    out.append(f"caffeine\t{'Keep awake (caffeine)':<24}   toggle: stops the screen locking/sleeping")
    return out


def press(key, row):
    msg = ""
    if key == "set":  # a slider dragged in the Quickshell menu
        v = round(ui.control_value())
        if row == "screen":
            noctalia("brightness-set", str(max(1, min(100, v))))
        elif row == "kbd":
            noctalia("keyboard-backlight-set", str(max(0, min(100, v))))
        elif row == "warmth":
            noctalia("config-set", "nightlight.temperature_night", str(max(2500, min(6000, v))))
        else:
            return "ignore"
        return f"reload({SELF} --rows)"
    if row == "screen" and key in ("left", "right"):
        v, _ = light()
        v = max(1, min(100, (v or 0) + (5 if key == "right" else -5)))  # never fully black
        noctalia("brightness-set", str(v))
        msg = f"Brightness {v}%"
    elif row == "kbd" and key in ("left", "right"):
        v, levels = light(KBD)
        step = kbd_step(levels)
        v = max(0, min(100, (v or 0) + (step if key == "right" else -step)))
        noctalia("keyboard-backlight-set", str(v))
        msg = f"Keyboard light {v}%"
    elif row == "warmth" and key in ("left", "right"):
        t = int(cfg("nightlight.temperature_night") or 4000)
        t = max(2500, min(6000, t + (250 if key == "right" else -250)))
        noctalia("config-set", "nightlight.temperature_night", str(t))
        msg = f"Night light warmth {t} K"
    elif row == "night" and key == "enter":
        on = cfg("nightlight.enabled") == "true"
        noctalia("nightlight-disable" if on else "nightlight-enable")
        msg = f"Night light schedule {'off' if on else 'on'}"
    elif row == "night-now" and key == "enter":
        noctalia("nightlight-force-toggle")
        msg = "Night light toggled"
    elif row == "dnd" and key == "enter":
        noctalia("notification-dnd-toggle")
        msg = f"Do not disturb {noctalia('notification-dnd-status')}"
    elif row == "caffeine" and key == "enter":
        noctalia("caffeine-toggle")
        msg = "Keep awake toggled"
    else:
        return "ignore"
    return f"reload({SELF} --rows)+change-header:{msg} · {HELP}"


def main():
    for tool in ("fzf", "noctalia", "brightnessctl"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")
    ui.fzf(rows(), "Brightness", keyed=True, header=HELP,
           bind=[f"{k}:transform({SELF} --press {k} {{1}})" for k in ("enter", "left", "right", "set")])


# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Screen brightness', 'Keyboard light', 'Night light schedule', 'Night light right now', 'Night light warmth', 'Do not disturb', 'Keep awake']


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
