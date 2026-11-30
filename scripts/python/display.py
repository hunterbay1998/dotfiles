#!/usr/bin/env python3
"""Monitors: resolution, refresh rate, scale, rotation, position.

Resolution, refresh rate, scale, rotation, position, VRR and on/off for each
monitor. Changes apply live; resolution, scale and rotation changes revert by
themselves after 15 seconds unless you keep them, in case the screen ends up
unusable. "Save" writes the current settings into the niri config.

Keys:  Enter = select   Esc = back
"""
import json
import shutil
import subprocess
import sys

import niricfg
import ui

REVERT_SECONDS = 15
SCALES = [1, 1.25, 1.5, 1.6, 1.75, 2, 2.25, 2.5, 3]
TRANSFORMS = {"normal": "Normal", "90": "Rotated 90°", "180": "Upside down", "270": "Rotated 270°",
              "flipped": "Mirrored", "flipped-90": "Mirrored, 90°",
              "flipped-180": "Mirrored, upside down", "flipped-270": "Mirrored, 270°"}


# ---------- niri ----------

def outputs():
    r = subprocess.run(["niri", "msg", "--json", "outputs"], capture_output=True, text=True)
    try:
        return json.loads(r.stdout or "{}")
    except ValueError:
        return {}


def msg(name, *args):
    r = subprocess.run(["niri", "msg", "output", name, *args], capture_output=True, text=True)
    return r.returncode == 0


def mode_str(m):
    return f"{m['width']}x{m['height']}@{m['refresh_rate'] / 1000:.3f}"


def mode_label(m):
    return f"{m['width']}×{m['height']} @ {m['refresh_rate'] / 1000:g} Hz"


def current(o):
    return o["modes"][o["current_mode"]] if o.get("current_mode") is not None else None


def transform_name(o):
    """niri's JSON says 'Normal' / '_90' / 'Flipped90'; the config wants 'normal' / '90' / 'flipped-90'."""
    t = (o.get("logical") or {}).get("transform", "Normal").lower().lstrip("_")
    return t.replace("flipped", "flipped-").rstrip("-") if t != "flipped" else t


def fmt_scale(s):
    return f"{s:g}"


# ---------- keep or revert ----------

def keep_or_revert(name, undo):
    """Ask to keep a change; anything but 'Keep' (including the timeout) runs undo."""
    _, choice = ui.fzf(["keep\tKeep these settings", "revert\tRevert"],
                       f"Keep? (reverting in {REVERT_SECONDS}s)", keyed=True,
                       header="Nothing pressed = revert", timeout=REVERT_SECONDS)
    if choice == "keep":
        return True
    undo()
    return False


def change(name, args, undo_args, what):
    if not msg(name, *args):
        return f"Couldn't set {what}"
    if keep_or_revert(name, lambda: msg(name, *undo_args)):
        return f"{what} set (not saved yet: pick Save to keep it after a restart)"
    return f"{what} reverted"


# ---------- submenus ----------

def pick_mode(name, o):
    cur = current(o)
    modes = sorted({mode_str(m): m for m in o["modes"]}.values(),
                   key=lambda m: (-m["width"] * m["height"], -m["refresh_rate"]))
    items = [f"{mode_str(m)}\t{'●' if cur and mode_str(m) == mode_str(cur) else ' '} "
             f"{mode_label(m)}{'  (preferred)' if m.get('is_preferred') else ''}" for m in modes]
    _, choice = ui.fzf(items, "Resolution", keyed=True, header="Enter: apply · Esc: back")
    if choice is None or (cur and choice == mode_str(cur)):
        return ""
    return change(name, ["mode", choice], ["mode", mode_str(cur)] if cur else ["mode", "auto"],
                  "Resolution")


def pick_scale(name, o):
    cur = o["logical"]["scale"]
    items = [f"{fmt_scale(s)}\t{'●' if abs(s - cur) < 0.001 else ' '} {fmt_scale(s)}×  "
             f"(looks like {round(current(o)['width'] / s)}×{round(current(o)['height'] / s)})"
             for s in SCALES]
    _, choice = ui.fzf(items, "Scale", keyed=True, header="Bigger number = bigger text · Esc: back")
    if choice is None or abs(float(choice) - cur) < 0.001:
        return ""
    return change(name, ["scale", choice], ["scale", fmt_scale(cur)], "Scale")


def pick_transform(name, o):
    cur = transform_name(o)
    items = [f"{k}\t{'●' if k == cur else ' '} {label}" for k, label in TRANSFORMS.items()]
    _, choice = ui.fzf(items, "Rotation", keyed=True, header="Enter: apply · Esc: back")
    if choice is None or choice == cur:
        return ""
    return change(name, ["transform", choice], ["transform", cur], "Rotation")


def pick_position(name, o, outs):
    others = {n: x for n, x in outs.items() if n != name and x.get("logical")}
    items = [f"{n}|{side}\t{label} {n}" for n in others
             for side, label in (("right", "Right of"), ("left", "Left of"),
                                 ("above", "Above"), ("below", "Below"))]
    _, choice = ui.fzf(items, "Position", keyed=True, header="Where is this monitor? · Esc: back")
    if choice is None:
        return ""
    other, side = choice.split("|")
    ol, me = others[other]["logical"], o["logical"]
    x, y = {"right": (ol["x"] + ol["width"], ol["y"]), "left": (ol["x"] - me["width"], ol["y"]),
            "above": (ol["x"], ol["y"] - me["height"]), "below": (ol["x"], ol["y"] + ol["height"])}[side]
    msg(name, "position", "set", str(x), str(y))
    return f"{name} placed {side} {other} (not saved yet)"


def save(name, o):
    """Write the output's current live settings into its block in the niri config."""
    lo, m = o["logical"], current(o)
    changes = {
        "off": None,  # it's on right now; a leftover `off` would switch it off on reload
        "mode": f'"{mode_str(m)}"',
        "scale": fmt_scale(lo["scale"]),
        "transform": f'"{transform_name(o)}"',
        "position": f'x={lo["x"]} y={lo["y"]}',
    }
    if o.get("vrr_supported"):
        changes["variable-refresh-rate"] = "" if o.get("vrr_enabled") else None
    ok, message = niricfg.update([f'output "{name}"'], changes)
    return message


# ---------- menus ----------

def output_menu(name):
    status = ""
    while True:
        outs = outputs()
        o = outs.get(name)
        if not o:
            return f"{name} was disconnected"
        on = o.get("current_mode") is not None and o.get("logical")
        rows = []
        if on:
            lo = o["logical"]
            rows += [("mode", f"Resolution & refresh → {mode_label(current(o))}"),
                     ("scale", f"Scale                → {fmt_scale(lo['scale'])}×"),
                     ("transform", f"Rotation             → {TRANSFORMS.get(transform_name(o), '?')}")]
            if len(outs) > 1:
                rows += [("position", f"Position             → x={lo['x']} y={lo['y']}")]
            if o.get("vrr_supported"):
                rows += [("vrr", f"Variable refresh     → {'on' if o.get('vrr_enabled') else 'off'}")]
            rows += [("off", "Turn this monitor off"), ("save", "Save these settings to the niri config")]
        else:
            rows += [("on", "Turn this monitor on")]

        header = "Enter: select · Esc: back"
        if status:
            header = f"{status}\n{header}"
        _, choice = ui.fzf([f"{k}\t{v}" for k, v in rows], name, keyed=True, header=header)
        if choice is None:
            return ""
        enabled = [n for n, x in outs.items() if x.get("current_mode") is not None]
        if choice == "mode":
            status = pick_mode(name, o)
        elif choice == "scale":
            status = pick_scale(name, o)
        elif choice == "transform":
            status = pick_transform(name, o)
        elif choice == "position":
            status = pick_position(name, o, outs)
        elif choice == "vrr":
            msg(name, "vrr", "off" if o.get("vrr_enabled") else "on")
            status = "Variable refresh rate toggled (not saved yet)"
        elif choice == "off":
            if enabled == [name]:
                status = "That's your only screen, not turning it off"
            elif ui.confirm(f"Turn off {name}?", "Yes, turn it off"):
                msg(name, "off")
                status = f"{name} turned off"
        elif choice == "on":
            msg(name, "on")
            status = f"{name} turned on"
        elif choice == "save":
            status = save(name, o)


def preview(name):
    o = outputs().get(name)
    if not o:
        return
    print(f"{name}: {o.get('make', '')} {o.get('model', '')}")
    if o.get("physical_size"):
        w, h = o["physical_size"]
        print(f"Size: {w}×{h} mm ({(w * w + h * h) ** 0.5 / 25.4:.1f}\")")
    m = current(o)
    if not m:
        print("\nOff")
        return
    lo = o["logical"]
    print(f"\nMode:      {mode_label(m)}\nScale:     {fmt_scale(lo['scale'])}×  "
          f"(desktop is {lo['width']}×{lo['height']})\nRotation:  {TRANSFORMS.get(transform_name(o))}"
          f"\nPosition:  x={lo['x']} y={lo['y']}")
    if o.get("vrr_supported"):
        print(f"VRR:       {'on' if o.get('vrr_enabled') else 'off'}")
    path = [f'output "{name}"']
    print("\nIn niri config: " + (f"yes, in {niricfg.find_file(path).name}"
                                   if niricfg.has_block(path) else "no"))


def main():
    for tool in ("fzf", "niri"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")

    status = ""
    while True:
        outs = outputs()
        if not outs:
            sys.exit("niri didn't report any monitors (is niri running?)")
        items = []
        for name, o in outs.items():
            m = current(o)
            desc = f"{o.get('make', '')} {o.get('model', '')}".strip()[:28]
            state = (f"{mode_label(m)}  {fmt_scale(o['logical']['scale'])}×" if m and o.get("logical")
                     else "off")
            items.append(f"{name}\t{'●' if m else '○'} {name:<10} {desc:<28} {state}")
        header = "Enter: settings · Esc: quit"
        if status:
            header = f"{status}\n{header}"
        _, name = ui.fzf(items, "Display", keyed=True, header=header,
                         preview=f"{sys.executable} {__file__} --preview {{1}}")
        if name is None:
            return
        status = output_menu(name)


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--preview"]:
            preview(sys.argv[2])
        else:
            main()
    except KeyboardInterrupt:
        print()
