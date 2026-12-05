#!/usr/bin/env python3
"""Sound: volume, mute, output/input device, per-app volume.

Output and mic volume, mute, which speaker/headphones/mic to use, per-app
volume, and device profiles (turn HDMI audio on, or switch Bluetooth
headphones between high-quality audio and headset-with-mic mode).

Keys:  Enter = select   ←/→ = volume down/up 5% on a volume row   Esc = back
"""
import json
import os
import shlex
import shutil
import subprocess
import sys

import ui

STEP = 5
ARROW_MAX = 100  # ←/→ stop here; pick a level with Enter to go above (boost)

# How fzf calls back into this script, so volume and mute change in place
# without closing and reopening fzf (which makes the screen flash).
SELF = f"{shlex.quote(sys.executable)} {shlex.quote(os.path.abspath(__file__))}"


# ---------- pactl ----------

def pactl(*args):
    return subprocess.run(["pactl", *args], capture_output=True, text=True).stdout.strip()


def pactl_json(what):
    try:
        return json.loads(pactl("-f", "json", "list", what) or "[]")
    except ValueError:
        return []


def volume(obj):
    vals = [int(v["value_percent"].rstrip("%")) for v in obj.get("volume", {}).values()]
    return round(sum(vals) / len(vals)) if vals else 0


def bar(v):
    n = min(v, 100) // 10
    return "█" * n + "░" * (10 - n)


def sources():
    return [s for s in pactl_json("sources") if not s["name"].endswith(".monitor")]


def default(kind):
    """The default sink or source dict, or None."""
    name = pactl(f"get-default-{kind}")
    devs = pactl_json("sinks") if kind == "sink" else sources()
    return next((d for d in devs if d["name"] == name), None)


def usable_ports(dev):
    return [p for p in dev.get("ports", []) if p.get("availability") != "not available"]


def device_label(dev):
    """'Speakers (Ryzen HD Audio Controller Analog Stereo)' or just the description."""
    port = next((p for p in dev.get("ports", []) if p["name"] == dev.get("active_port")), None)
    if port:
        return f"{port['description']} ({dev['description']})"
    return dev["description"]


def set_volume(kind, target, v):
    pactl(f"set-{kind}-volume", str(target), f"{max(0, v)}%")


def step(v, direction):
    if direction == "right":
        return v if v >= ARROW_MAX else min(v + STEP, ARROW_MAX)
    return max(v - STEP, 0)


# ---------- rows (also printed for fzf's reload) ----------

def main_rows():
    out, mic = default("sink"), default("source")
    rows = []  # (key, text for fzf/rofi, the Quickshell menu's slider/switch or "")
    if out:
        v = volume(out)
        rows += [("out-vol", f"Output volume  {bar(v)} {v:>3}%{'  (muted)' if out['mute'] else ''}",
                  ui.slider("Output volume", min(v, ARROW_MAX), 0, ARROW_MAX, STEP, f"{v}%",
                            native={"pw": "sink"})),
                 ("out-mute", "Unmute output" if out["mute"] else "Mute output",
                  ui.switch("Mute output", out["mute"]))]
    rows += [("out-dev", f"Output device  → {device_label(out) if out else 'none'}")]
    if mic:
        v = volume(mic)
        rows += [("in-vol", f"Mic volume     {bar(v)} {v:>3}%{'  (muted)' if mic['mute'] else ''}",
                  ui.slider("Mic volume", min(v, ARROW_MAX), 0, ARROW_MAX, STEP, f"{v}%",
                            native={"pw": "source"})),
                 ("in-mute", "Unmute mic" if mic["mute"] else "Mute mic",
                  ui.switch("Mute mic", mic["mute"]))]
    rows += [("in-dev", f"Input device   → {device_label(mic) if mic else 'none'}")]
    n = len(pactl_json("sink-inputs"))
    rows += [("apps", f"App volumes…   ({n} playing)" if n else "App volumes…   (nothing playing)"),
             ("profiles", "Device profiles…  (HDMI audio, Bluetooth headset mode)")]
    return [f"{k}\t{label}{extra[0] if extra else ''}" for k, label, *extra in rows]


def app_rows():
    rows = []
    for a in pactl_json("sink-inputs"):
        props = a.get("properties", {})
        name = props.get("application.name") or props.get("node.name") or "?"
        v = volume(a)
        rows.append(f"{a['index']}\t{name[:24]:<24} {bar(v)} {v:>3}%"
                    f"{'  (muted)' if a['mute'] else ''}  {props.get('media.name', '')[:40]}"
                    + ui.slider(name[:24], min(v, ARROW_MAX), 0, ARROW_MAX, STEP,
                                f"{v}%" + (" muted" if a["mute"] else ""),
                                native={"pw": int(props.get("object.id") or a["index"])}))
    return rows


# ---------- in-place actions (run by fzf key bindings) ----------

def do(action, key):
    """action: left / right / toggle / set (a slider dragged to $CONTROL_VALUE).
    key: a main-menu row key or an app's index."""
    if key.isdigit():  # an app (sink input)
        app = next((a for a in pactl_json("sink-inputs") if str(a["index"]) == key), None)
        if not app:
            return
        if action == "toggle":
            pactl("set-sink-input-mute", key, "toggle")
        elif action == "set":
            set_volume("sink-input", key, round(ui.control_value()))
        else:
            set_volume("sink-input", key, step(volume(app), action))
        return
    kind = "sink" if key.startswith("out-") else "source"
    dev = default(kind)
    if not dev:
        return
    if action == "toggle":
        pactl(f"set-{kind}-mute", dev["name"], "toggle")
    elif key.endswith("-vol") and action == "set":
        set_volume(kind, dev["name"], round(ui.control_value()))
    elif key.endswith("-vol"):
        set_volume(kind, dev["name"], step(volume(dev), action))


def binds(rows, *, enter_in_place):
    """fzf bindings: ←/→ change volume, then reload the list in place (cursor stays put).
    enter_in_place: row keys where Enter also acts in place instead of closing fzf."""
    reload = f"reload({SELF} --rows {rows})"
    b = [f"left:execute-silent({SELF} --do left {{1}})+{reload}",
         f"right:execute-silent({SELF} --do right {{1}})+{reload}",
         f"set:execute-silent({SELF} --do set {{1}})+{reload}"]  # sliders (Quickshell)
    if enter_in_place == "all":
        b.append(f"enter:execute-silent({SELF} --do toggle {{1}})+{reload}")
    elif enter_in_place:
        b.append(f"enter:transform({SELF} --enter {{1}})")
    return b


def enter(key):
    """Printed for fzf's transform: what Enter does on this main-menu row."""
    if key in ("out-mute", "in-mute"):
        return f"execute-silent({SELF} --do toggle {key})+reload({SELF} --rows main)"
    return "accept"


# ---------- submenus ----------

def pick_level(kind, dev):
    v = volume(dev)
    levels = list(range(150, -1, -10))
    items = [f"{l}\t{'●' if l == v else ' '} {bar(l)} {l:>3}%{'  (boost)' if l > 100 else ''}"
             for l in levels]
    pos = min(range(len(levels)), key=lambda i: abs(levels[i] - v)) + 1
    _, choice = ui.fzf(items, "Volume", header="Enter: set · Esc: back", keyed=True,
                       bind=[f"load:pos({pos})"])
    if choice is not None:
        set_volume(kind, dev["name"], int(choice))


def pick_device(kind):
    """Choose the default output (sink) or input (source), including its port."""
    devs = pactl_json("sinks") if kind == "sink" else sources()
    current = pactl(f"get-default-{kind}")
    labels, items = {}, []
    for d in devs:
        for p in usable_ports(d) or [None]:
            active = d["name"] == current and (p is None or p["name"] == d.get("active_port"))
            key = f"{d['name']}|{p['name'] if p else ''}"
            labels[key] = f"{p['description']} — {d['description']}" if p else d["description"]
            items.append(f"{key}\t{'●' if active else ' '} {labels[key]}")
    if not items:
        return f"No {'outputs' if kind == 'sink' else 'inputs'} found"
    _, choice = ui.fzf(items, "Output" if kind == "sink" else "Input",
                       header="Enter: use this · Esc: back", keyed=True)
    if choice is None:
        return ""
    name, port = choice.split("|", 1)
    pactl(f"set-default-{kind}", name)
    if port:
        pactl(f"set-{kind}-port", name, port)
    # move anything already playing/recording over, too
    streams = "sink-inputs" if kind == "sink" else "source-outputs"
    mover = "move-sink-input" if kind == "sink" else "move-source-output"
    for s in pactl_json(streams):
        pactl(mover, str(s["index"]), name)
    return f"{'Output' if kind == 'sink' else 'Input'}: {labels[choice]}"


def app_volumes():
    rows = app_rows()
    if not rows:
        return "Nothing is playing"
    # fzf stays open: Enter mutes, ←/→ change volume, Esc goes back
    ui.fzf(rows, "Apps", keyed=True, header="Enter: mute/unmute · ←/→: volume · Esc: back",
           bind=binds("apps", enter_in_place="all"))
    return ""


def profiles():
    cards = pactl_json("cards")
    items = []
    for c in cards:
        desc = c.get("properties", {}).get("device.description", c["name"])
        active = c.get("profiles", {}).get(c.get("active_profile"), {})
        items.append(f"{c['name']}\t{desc[:40]:<40} → {active.get('description', c.get('active_profile'))}")
    _, choice = ui.fzf(items, "Device", keyed=True, header="Enter: choose profile · Esc: back")
    if choice is None:
        return ""
    card = next(c for c in cards if c["name"] == choice)
    profs = [(n, p) for n, p in card.get("profiles", {}).items() if p.get("available", True)]
    profs.sort(key=lambda np: -np[1].get("priority", 0))
    items = [f"{n}\t{'●' if n == card.get('active_profile') else ' '} {p.get('description', n)}"
             for n, p in profs]
    _, prof = ui.fzf(items, "Profile", keyed=True, header="Enter: switch · Esc: back")
    if prof is None:
        return ""
    pactl("set-card-profile", choice, prof)
    return f"Profile: {dict(profs)[prof].get('description', prof)}"


# ---------- main ----------

def main():
    for tool in ("fzf", "pactl"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")

    status, pos = "", 1
    while True:
        rows = main_rows()
        header = "Enter: select · ←/→: volume −/+ 5% · Esc: quit"
        if status:
            header = f"{status}\n{header}"
        # unbind(load) so pos() only applies once, not after every in-place reload
        _, choice = ui.fzf(rows, "Sound", header=header, keyed=True,
                           bind=[f"load:pos({pos})+unbind(load)",
                                 *binds("main", enter_in_place=True)])
        if choice is None:
            return
        keys = [r.split("\t", 1)[0] for r in rows]
        pos = keys.index(choice) + 1 if choice in keys else 1
        status = ""

        if choice in ("out-vol", "in-vol"):
            kind = "sink" if choice == "out-vol" else "source"
            if dev := default(kind):
                pick_level(kind, dev)
        elif choice == "out-dev":
            status = pick_device("sink")
        elif choice == "in-dev":
            status = pick_device("source")
        elif choice == "apps":
            status = app_volumes()
        elif choice == "profiles":
            status = profiles()


# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Output volume', 'Mute output', 'Output device', 'Mic volume', 'Mute mic', 'Input device', 'App volumes', 'Device profiles']


if __name__ == "__main__":
    try:
        args = sys.argv[1:]
        if args[:1] == ["--rows"]:
            print("\n".join(main_rows() if args[1] == "main" else app_rows()))
        elif args[:1] == ["--do"]:
            do(args[1], args[2])
        elif args[:1] == ["--enter"]:
            print(enter(args[1]))
        else:
            main()
    except KeyboardInterrupt:
        print()
