#!/usr/bin/env python3
"""NordVPN: connect, favourite locations, VPN settings.

Features: country/city picker, favourites + recents, settings toggles,
desktop notifications on connect/disconnect.

Keys in the location picker:  Enter = connect   Ctrl-S = star/unstar favourite

Run with --rofi (Mod+N) to show the menus in rofi instead of a terminal.
"""
import json
import os
import re
import shutil
import subprocess
import sys
from functools import partial
from pathlib import Path

import ui
from ui import fzf

STATE_FILE = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "nvpn" / "state.json"
MAX_RECENT = 5
FAV, RECENT = "★ ", "⟲ "

# Label shown by `nordvpn settings`  ->  `nordvpn set <cmd>`
TOGGLES = {
    "Kill Switch": "killswitch",
    "Real-time protection": "protection",
    "Auto-connect": "autoconnect",
    "LAN Discovery": "lan-discovery",
    "Post-quantum VPN": "post-quantum",
    "Meshnet": "meshnet",
    "Notify": "notify",
    "Tray": "tray",
}


# ---------- helpers ----------

def nord(*args):
    """Run a nordvpn command, return cleaned stdout lines."""
    r = subprocess.run(["nordvpn", *args], capture_output=True, text=True)
    out = r.stdout + r.stderr
    # strip spinner characters and blank lines the CLI sometimes emits
    lines = [re.sub(r"^[\s\-\\|/]+\r?", "", l).strip() for l in out.splitlines()]
    return [l for l in lines if l]


notify = partial(ui.notify, "NordVPN", "network-vpn")


def status_dict():
    d = {}
    for line in nord("status"):
        if ":" in line:
            k, v = line.split(":", 1)
            d[k.strip()] = v.strip()
    return d


def pretty(loc):
    return loc.replace("_", " ").replace("/", " — ")


def unpretty(text):
    return text.replace(" — ", "/").replace(" ", "_")


# ---------- state (favourites / recents) ----------

def load_state():
    try:
        return json.loads(STATE_FILE.read_text())
    except (OSError, ValueError):
        return {"favourites": [], "recent": []}


def save_state(state):
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, indent=2))


# ---------- actions ----------

def connect(loc=None):
    """loc is 'Country' or 'Country/City' (underscored), or None for quick connect."""
    args = loc.split("/") if loc else []
    print(f"Connecting to {pretty(loc) if loc else 'fastest server'}...")
    if ui.ROFI:  # no terminal to print to: say something while nordvpn connects
        ui.quick_notify("NordVPN", "network-vpn",
                        f"Connecting to {pretty(loc) if loc else 'fastest server'}…")
    out = nord("connect", *args)
    s = status_dict()
    if s.get("Status") == "Connected":
        where = ", ".join(x for x in (s.get("City"), s.get("Country")) if x)
        notify("VPN connected", f"{where}\n{s.get('Server', '')}  {s.get('IP', '')}")
        print(f"Connected: {where} ({s.get('Server', '')})")
        if loc:
            state = load_state()
            state["recent"] = [loc] + [r for r in state["recent"] if r != loc]
            state["recent"] = state["recent"][:MAX_RECENT]
            save_state(state)
    else:
        msg = out[-1] if out else "unknown error"
        notify("VPN connection failed", msg)
        print(f"Failed: {msg}")


def disconnect():
    out = nord("disconnect")
    notify("VPN disconnected", out[-1] if out else "")
    print(out[-1] if out else "Disconnected.")


def pick_location():
    while True:
        state = load_state()
        favs, recent = state["favourites"], [r for r in state["recent"] if r not in state["favourites"]]
        items = ([FAV + pretty(f) for f in favs] + [RECENT + pretty(r) for r in recent]
                 + [pretty(c) for c in nord("countries")])
        key, choice = fzf(items, "Location", header="Enter: connect · Ctrl-S: star/unstar",
                          expect="ctrl-s")
        if choice is None:
            return

        starred = choice.startswith(FAV)
        loc = unpretty(choice.removeprefix(FAV).removeprefix(RECENT))

        if key == "ctrl-s":
            if loc in state["favourites"]:
                state["favourites"].remove(loc)
            else:
                state["favourites"].append(loc)
            save_state(state)
            continue  # reopen list with updated stars

        if starred or choice.startswith(RECENT):
            return connect(loc)

        # plain country -> choose city
        cities = nord("cities", loc)
        key, city = fzf(["Any city"] + [pretty(c) for c in cities], pretty(loc),
                        header="Enter: connect · Ctrl-S: star/unstar", expect="ctrl-s")
        if city is None:
            continue
        full = loc if city == "Any city" else f"{loc}/{unpretty(city)}"
        if key == "ctrl-s":
            if full not in state["favourites"]:
                state["favourites"].append(full)
                save_state(state)
                print(f"Starred {pretty(full)}")
            continue
        return connect(full)


def settings_menu():
    while True:
        current = {}
        for line in nord("settings"):
            if ":" in line:
                k, v = line.split(":", 1)
                current[k.strip()] = v.strip()
        items = [f"{'●' if current.get(label) == 'enabled' else '○'} {label}"
                 for label in TOGGLES if label in current]
        _, choice = fzf(items, "Settings", header="Enter: toggle · Esc: back")
        if choice is None:
            return
        label = choice[2:]
        new = "off" if current.get(label) == "enabled" else "on"
        out = nord("set", TOGGLES[label], new)
        print(out[-1] if out else f"{label} -> {new}")


# ---------- main ----------

def status_line():
    """'VPN: connected to London, United Kingdom · 1.2.3.4' or 'VPN: disconnected', for rofi's header."""
    s = status_dict()
    if s.get("Status") != "Connected":
        return "VPN: disconnected"
    where = ", ".join(x for x in (s.get("City"), s.get("Country")) if x)
    return f"VPN: connected to {where} · {s.get('IP', '')}"


def main():
    for tool in ("nordvpn", "rofi" if ui.ROFI else "fzf"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")

    actions = {
        "Connect…": pick_location,
        "Quick connect (fastest)": connect,
        "Disconnect": disconnect,
        "Settings…": settings_menu,
    }
    while True:
        _, choice = fzf(list(actions), "NordVPN", preview="nordvpn status",
                        preview_window="right,45%,wrap",
                        header=status_line() if ui.ROFI else "")
        if choice is None:
            return
        actions[choice]()
        if choice != "Settings…":
            return


# One-word name in the control menu (Super+S)
TITLE = "NordVPN"

# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Connect', 'Quick connect', 'Disconnect', 'Settings']


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
