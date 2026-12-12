#!/usr/bin/env python3
"""Monitors: resolution, refresh rate, scale, rotation, position.

Resolution, refresh rate, scale, rotation, position, VRR and on/off for each
monitor. Changes apply live (as Umbriel runtime overrides); resolution, scale,
rotation and on/off revert by themselves after 15 seconds unless you keep them,
in case the screen ends up unusable. "Save" writes the current settings into
display.toml, so they stay after a restart.

Keys:  Enter = select   Esc = back
"""
import json
import shutil
import subprocess
import sys

import ui
import umbrielcfg

REVERT_SECONDS = 15
SCALES = [1, 1.25, 1.5, 1.6, 1.75, 2, 2.25, 2.5, 3]
TRANSFORMS = {"normal": "Normal", "90": "Rotated 90°", "180": "Upside down", "270": "Rotated 270°",
              "flipped": "Mirrored", "flipped-90": "Mirrored, 90°",
              "flipped-180": "Mirrored, upside down", "flipped-270": "Mirrored, 270°"}
VRR = {"disabled": "off", "always": "always", "fullscreen": "fullscreen apps",
       "fullscreen_any": "any fullscreen window"}


# ---------- umbriel ----------

def outputs():
    """{connector name: output} from `umbriel outputs --json`."""
    r = subprocess.run(["umbriel", "outputs", "--json"], capture_output=True, text=True)
    try:
        return {o["name"]: o for o in json.loads(r.stdout or "[]")}
    except (ValueError, KeyError, TypeError):
        return {}


def cfg_name(name, o):
    """The [output.<name>] the config uses: the monitor's identity section wins
    over the connector one, as in Umbriel."""
    ident = o.get("config_name")
    if ident and umbrielcfg.has_table(["output", ident]):
        return ident
    return name


def key(name, o, setting):
    return umbrielcfg.join_key(["output", cfg_name(name, o), setting])


def mode_str(m):
    return f"{m['width']}x{m['height']}@{m['refresh_mhz'] / 1000:.3f}"


def mode_label(m):
    return f"{m['width']}×{m['height']} @ {m['refresh_mhz'] / 1000:g} Hz"


def current(o):
    return next((m for m in o.get("modes", []) if m.get("current")), None)


def is_on(o):
    return o.get("enabled") and current(o) is not None


def fmt_scale(s):
    return f"{s:g}"


# ---------- keep or revert ----------

def keep_or_revert():
    """Ask to keep a change; anything but 'Keep' (including the timeout) is a revert."""
    _, choice = ui.fzf(["keep\tKeep these settings", "revert\tRevert"],
                       f"Keep? (reverting in {REVERT_SECONDS}s)", keyed=True,
                       header="Nothing pressed = revert", timeout=REVERT_SECONDS)
    return choice == "keep"


def change(name, o, setting, value, what, confirm=True):
    """Apply one setting live; with confirm, put it back unless it's kept."""
    k = key(name, o, setting)
    had_override, old = umbrielcfg.overridden(k), umbrielcfg.get(k)
    ok, err = umbrielcfg.preview(k, value)
    if not ok:
        return f"Couldn't set {what}: {err}"
    if not confirm or keep_or_revert():
        return f"{what} set (not saved yet: pick Save to keep it after a restart)"
    if had_override and old is not None:
        umbrielcfg.preview(k, old)  # back to the earlier unsaved value
    else:
        umbrielcfg.unpreview(k)  # back to what the config file says
    return f"{what} reverted"


# ---------- submenus ----------

def pick_mode(name, o):
    cur = current(o)
    modes = sorted({mode_str(m): m for m in o["modes"]}.values(),
                   key=lambda m: (-m["width"] * m["height"], -m["refresh_mhz"]))
    items = [f"{mode_str(m)}\t{'●' if cur and mode_str(m) == mode_str(cur) else ' '} "
             f"{mode_label(m)}{'  (preferred)' if m.get('preferred') else ''}" for m in modes]
    _, choice = ui.fzf(items, "Resolution", keyed=True, header="Enter: apply · Esc: back")
    if choice is None or (cur and choice == mode_str(cur)):
        return ""
    return change(name, o, "mode", choice, "Resolution")


def pick_scale(name, o):
    cur, m = o["scale"], current(o)
    items = [f"{fmt_scale(s)}\t{'●' if abs(s - cur) < 0.001 else ' '} {fmt_scale(s)}×  "
             f"(looks like {round(m['width'] / s)}×{round(m['height'] / s)})"
             for s in SCALES]
    _, choice = ui.fzf(items, "Scale", keyed=True, header="Bigger number = bigger text · Esc: back")
    if choice is None or abs(float(choice) - cur) < 0.001:
        return ""
    return change(name, o, "scale", float(choice), "Scale")


def pick_transform(name, o):
    cur = o.get("transform", "normal")
    items = [f"{k}\t{'●' if k == cur else ' '} {label}" for k, label in TRANSFORMS.items()]
    _, choice = ui.fzf(items, "Rotation", keyed=True, header="Enter: apply · Esc: back")
    if choice is None or choice == cur:
        return ""
    return change(name, o, "transform", choice, "Rotation")


def pick_position(name, o, outs):
    others = {n: x for n, x in outs.items() if n != name and is_on(x)}
    items = [f"{n}|{side}\t{label} {n}" for n in others
             for side, label in (("right", "Right of"), ("left", "Left of"),
                                 ("above", "Above"), ("below", "Below"))]
    _, choice = ui.fzf(items, "Position", keyed=True, header="Where is this monitor? · Esc: back")
    if choice is None:
        return ""
    other, side = choice.split("|")
    op, osz = others[other]["position"], others[other]["logical_size"]
    me = o["logical_size"]
    x, y = {"right": (op["x"] + osz["width"], op["y"]), "left": (op["x"] - me["width"], op["y"]),
            "above": (op["x"], op["y"] - me["height"]), "below": (op["x"], op["y"] + osz["height"])}[side]
    return change(name, o, "position", [x, y], f"{name} placed {side} {other}", confirm=False)


def pick_vrr(name, o):
    cur = umbrielcfg.get(key(name, o, "vrr"), "disabled")
    items = [f"{k}\t{'●' if k == cur else ' '} {label}" for k, label in VRR.items()]
    _, choice = ui.fzf(items, "Variable refresh", keyed=True, header="Enter: apply · Esc: back")
    if choice is None or choice == cur:
        return ""
    return change(name, o, "vrr", choice, "Variable refresh rate", confirm=False)


def save(name, o):
    """Write the output's current live settings into display.toml."""
    m = current(o)
    changes = {
        key(name, o, "enabled"): None,  # it's on right now; drop a leftover `enabled = false`
        key(name, o, "mode"): mode_str(m),
        key(name, o, "scale"): o["scale"],
        key(name, o, "transform"): o.get("transform", "normal"),
        key(name, o, "position"): [o["position"]["x"], o["position"]["y"]],
    }
    vrr = key(name, o, "vrr")
    if umbrielcfg.overridden(vrr):
        changes[vrr] = umbrielcfg.get(vrr)
    _, message = umbrielcfg.save(changes)
    return message


# ---------- menus ----------

def output_menu(name):
    status = ""
    while True:
        outs = outputs()
        o = outs.get(name)
        if not o:
            return f"{name} was disconnected"
        rows = []
        if is_on(o):
            rows += [("mode", f"Resolution & refresh → {mode_label(current(o))}"),
                     ("scale", f"Scale                → {fmt_scale(o['scale'])}×"),
                     ("transform", f"Rotation             → {TRANSFORMS.get(o.get('transform'), '?')}")]
            if len(outs) > 1:
                rows += [("position", f"Position             → x={o['position']['x']} y={o['position']['y']}")]
            if o.get("adaptive_sync") is not None:  # null: the screen can't do VRR
                cur = umbrielcfg.get(key(name, o, "vrr"), "disabled")
                rows += [("vrr", f"Variable refresh     → {VRR.get(cur, cur)}")]
            rows += [("off", "Turn this monitor off"), ("save", "Save these settings to display.toml")]
        else:
            rows += [("on", "Turn this monitor on")]

        header = "Enter: select · Esc: back"
        if status:
            header = f"{status}\n{header}"
        _, choice = ui.fzf([f"{k}\t{v}" for k, v in rows], name, keyed=True, header=header)
        if choice is None:
            return ""
        enabled = [n for n, x in outs.items() if is_on(x)]
        if choice == "mode":
            status = pick_mode(name, o)
        elif choice == "scale":
            status = pick_scale(name, o)
        elif choice == "transform":
            status = pick_transform(name, o)
        elif choice == "position":
            status = pick_position(name, o, outs)
        elif choice == "vrr":
            status = pick_vrr(name, o)
        elif choice == "off":
            if enabled == [name]:
                status = "That's your only screen, not turning it off"
            elif ui.confirm(f"Turn off {name}?", "Yes, turn it off"):
                status = change(name, o, "enabled", False, f"{name} off")
        elif choice == "on":
            k = key(name, o, "enabled")
            if umbrielcfg.overridden(k):
                umbrielcfg.unpreview(k)  # it was switched off from here: just drop that
            if not is_on(outputs().get(name, {})):
                umbrielcfg.preview(k, True)
            status = f"{name} turned on"
        elif choice == "save":
            status = save(name, o)


def preview(name):
    o = outputs().get(name)
    if not o:
        return
    print(o.get("description") or f"{name}: {o.get('make', '')} {o.get('model', '')}")
    size = o.get("physical_size") or {}
    w, h = size.get("width_mm"), size.get("height_mm")
    if w and h:
        print(f"Size: {w}×{h} mm ({(w * w + h * h) ** 0.5 / 25.4:.1f}\")")
    m = current(o)
    if not is_on(o):
        print("\nOff")
        return
    ls = o["logical_size"]
    print(f"\nMode:      {mode_label(m)}\nScale:     {fmt_scale(o['scale'])}×  "
          f"(desktop is {ls['width']}×{ls['height']})\nRotation:  {TRANSFORMS.get(o.get('transform'))}"
          f"\nPosition:  x={o['position']['x']} y={o['position']['y']}")
    if o.get("adaptive_sync") is not None:
        cur = umbrielcfg.get(key(name, o, "vrr"), "disabled")
        print(f"VRR:       {VRR.get(cur, cur)}")
    parts = ["output", cfg_name(name, o)]
    print("\nIn the config: " + (f"yes, [output.{umbrielcfg.quote_part(parts[1])}] in "
                                 f"{umbrielcfg.find_file(parts).name}"
                                 if umbrielcfg.has_table(parts) else "no"))


def main():
    for tool in ("fzf", "umbriel"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")

    status = ""
    while True:
        outs = outputs()
        if not outs:
            sys.exit("Umbriel didn't report any monitors (is it running?)")
        items = []
        for name, o in outs.items():
            m = current(o)
            desc = f"{o.get('make', '')} {o.get('model', '')}".strip()[:28]
            state = f"{mode_label(m)}  {fmt_scale(o['scale'])}×" if is_on(o) else "off"
            items.append(f"{name}\t{'●' if is_on(o) else '○'} {name:<10} {desc:<28} {state}")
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
