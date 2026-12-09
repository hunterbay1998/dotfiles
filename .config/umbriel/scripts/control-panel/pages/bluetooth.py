#!/usr/bin/env python3
"""Bluetooth: connect, pair and remove devices, battery levels.

Lists your paired devices, connected ones first, with the battery level when
the device reports it. "Scan for new devices" finds, pairs and connects a new
one: put the device in pairing mode first.

Keys:  Enter  = connect / disconnect
       Ctrl-D = remove (unpair) a device
"""
import re
import shutil
import subprocess
import sys
from functools import partial

import ui

notify = partial(ui.notify, "Bluetooth", "bluetooth")
SCAN_SECONDS = 10


# ---------- bluetoothctl ----------

def btctl(*args, timeout=20):
    """Run bluetoothctl quietly. Returns its output lines (debug noise removed)."""
    try:
        r = subprocess.run(["bluetoothctl", *args], capture_output=True, text=True,
                           timeout=timeout)
    except subprocess.TimeoutExpired:
        return []
    return [l for l in r.stdout.splitlines() if l.strip() and not l.startswith("DBG")]


def devices(which=None):
    """[(mac, name)] for all known devices, or only "Paired" / "Connected" ones."""
    out = []
    for line in btctl("devices", *([which] if which else [])):
        m = re.match(r"Device ((?:[0-9A-F]{2}:){5}[0-9A-F]{2}) (.*)", line)
        if m:
            out.append((m[1], m[2]))
    return out


def info(mac):
    """`bluetoothctl info` as a dict (first value for each key)."""
    d = {}
    for line in btctl("info", mac):
        key, sep, value = line.strip().partition(": ")
        if sep and key not in d:
            d[key] = value
    return d


def battery(d):
    m = re.search(r"\((\d+)\)", d.get("Battery Percentage", ""))
    return f"{m[1]}%" if m else ""


def powered():
    return any(l.strip() == "Powered: yes" for l in btctl("show"))


# ---------- preview ----------

HELP = {
    "__scan": f"Scan for {SCAN_SECONDS} seconds, then pick a device to pair and connect.\n"
              "Put the device in pairing mode first.",
    "__power": "Turn the Bluetooth adapter on or off.",
}


def preview(key):
    """Called by fzf (bluetooth.py --preview MAC) to fill the preview pane."""
    if key in HELP:
        print(HELP[key])
        return
    d = info(key)
    print(d.get("Name", key), "\n")
    for label, field in (("Type", "Icon"), ("Connected", "Connected"), ("Paired", "Paired"),
                         ("Trusted", "Trusted")):
        print(f"  {label + ':':<11} {d.get(field, '?')}")
    if battery(d):
        print(f"  {'Battery:':<11} {battery(d)}")
    print(f"  {'Address:':<11} {key}")


# ---------- actions ----------

def toggle(mac, name, connected):
    verb = "disconnect" if connected else "connect"
    print(f"{verb.title()}ing {name}…")
    btctl(verb, mac)
    now = info(mac).get("Connected") == "yes"
    if now != connected:
        notify(f"Bluetooth {verb}ed", name)
        return f"{name} {verb}ed ✓"
    notify(f"Couldn't {verb} {name}", "Is it switched on and in range?" if verb == "connect" else "")
    return f"Couldn't {verb} {name}" + (": is it switched on and in range?" if verb == "connect" else "")


def remove(mac, name):
    if not ui.confirm(f"Remove {name}?", "Yes, unpair it"):
        return ""
    btctl("remove", mac)
    return f"Removed {name}" if not info(mac).get("Paired") == "yes" else f"Couldn't remove {name}"


def scan_and_pair():
    print(f"Scanning for {SCAN_SECONDS}s, put your device in pairing mode…")
    btctl("--timeout", str(SCAN_SECONDS), "scan", "on", timeout=SCAN_SECONDS + 10)
    paired = {mac for mac, _ in devices("Paired")}
    # devices with no name show their address instead; they're usually not what you want
    new = [(mac, name) for mac, name in devices()
           if mac not in paired and name != mac.replace(":", "-")]
    if not new:
        return "No new devices found. Is it in pairing mode?"
    _, mac = ui.fzf([f"{mac}\t{name}" for mac, name in new], "Pair", keyed=True,
                    header="Enter: pair and connect · Esc: back",
                    preview=f"{sys.executable} {__file__} --preview {{1}}")
    if mac is None:
        return ""
    name = dict(new)[mac]
    print(f"Pairing with {name}… (confirm on the device if it asks)")
    # run in the terminal so any passkey prompt is visible
    ui.run_interruptible(["bluetoothctl", "pair", mac])
    if info(mac).get("Paired") != "yes":
        notify("Bluetooth pairing failed", name)
        return f"Couldn't pair with {name}"
    btctl("trust", mac)  # lets it reconnect on its own later
    return toggle(mac, name, connected=False)


def set_power(on):
    btctl("power", "on" if on else "off")
    if powered() == on:
        return f"Bluetooth turned {'on' if on else 'off'}"
    return ("Couldn't turn Bluetooth on: it may be blocked (try `rfkill unblock bluetooth`)"
            if on else "Couldn't turn Bluetooth off")


# ---------- main ----------

def main():
    for tool in ("fzf", "bluetoothctl"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")
    if subprocess.run(["systemctl", "is-active", "-q", "bluetooth"]).returncode != 0:
        sys.exit("bluetooth.service isn't running. Start it from the services menu.")

    status = ""
    while True:
        on = powered()
        devs = []
        if on:
            for mac, name in devices("Paired"):
                d = info(mac)
                devs.append({"mac": mac, "name": name, "connected": d.get("Connected") == "yes",
                             "battery": battery(d), "type": d.get("Icon", "")})
            devs.sort(key=lambda d: (not d["connected"], d["name"].lower()))
            items = [f"{d['mac']}\t{'●' if d['connected'] else '○'} {d['name'][:32]:<32} "
                     f"{d['battery']:>4}  {d['type']}" for d in devs]
            items += ["__scan\t  Scan for new devices…", "__power\t  Turn Bluetooth off"]
            n = sum(d["connected"] for d in devs)
            title = f"{n} connected" if n else "Nothing connected"
        else:
            items = ["__power\t  Bluetooth is off: turn it on"]
            title = "Bluetooth is off"

        header = f"{title}\nEnter: connect/disconnect · Ctrl-D: remove"
        if status:
            header = f"{status}\n{header}"
        key, choice = ui.fzf(items, "Bluetooth", header=header, keyed=True, expect="ctrl-d",
                             preview=f"{sys.executable} {__file__} --preview {{1}}")
        if choice is None:
            return
        status = ""
        dev = next((d for d in devs if d["mac"] == choice), None)

        if choice == "__power":
            status = set_power(not on)
        elif choice == "__scan":
            status = scan_and_pair()
        elif dev and key == "ctrl-d":
            status = remove(dev["mac"], dev["name"])
        elif dev:
            status = toggle(dev["mac"], dev["name"], dev["connected"])


# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Scan for new devices', 'Turn Bluetooth']


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--preview"]:
            preview(sys.argv[2])
        else:
            main()
    except KeyboardInterrupt:
        print()
