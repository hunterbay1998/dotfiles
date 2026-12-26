#!/usr/bin/env python3
"""System control: one fzf menu for all your scripts.

Every executable .py script in pages/ shows up automatically, using the
first line of its docstring as the description. Add a new script here and it
appears in the menu. When a script exits you land back in this menu
(after a pause if it failed, so you can read the error).

Keys:  Enter = run   Esc = quit (or go back from a submenu)

Run with --power for just the power menu.
"""
import ast
import json
import os
import re
import shutil
import subprocess
import sys
import textwrap
import time
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

SELF = Path(__file__).resolve()
HERE = SELF.parent / "pages"  # every executable .py in here is a menu page
sys.path.insert(0, str(HERE))  # ui.py lives beside the pages

import ui
from ui import fzf, run_interruptible

# Power actions: label -> (command, needs confirmation)
POWER = {
    "Lock": (["loginctl", "lock-session"], False),
    "Suspend": (["systemctl", "suspend"], False),
    "Log out": (["umbriel", "msg", "session-quit", "skip-confirmation"], True),
    "Reboot": (["systemctl", "reboot"], True),
    "Shut down": (["systemctl", "poweroff"], True),
}


# Nerd Font icon for each page in the main menu; new pages get a plain dot.
ICONS = {
    "appearance": 0xf1fc, "archives": 0xf187, "battery": 0xf240, "bluetooth": 0xf293,
    "brightness": 0xf185, "clock": 0xf017, "defaults": 0xf009, "display": 0xf108,
    "dotfiles": 0xf126, "drives": 0xf0a0, "input": 0xf11c, "keybinds": 0xf084,
    "logs": 0xf15c, "nvpn": 0xf132, "packages": 0xf1b2, "samba": 0xf0e8,
    "services": 0xf013, "snapshots": 0xf1da, "sound": 0xf028, "ssh": 0xf120,
    "startup": 0xf135, "sysinfo": 0xf05a, "tarball": 0xf1c6, "torrents": 0xf019,
    "update": 0xf021, "ventoy": 0xf287, "weblinks": 0xf0ac, "wifi": 0xf1eb,
    "zips": 0xf1c6, "__power": 0xf011,
}


def icon(page):
    return chr(ICONS.get(Path(page).stem, 0xf111))


# ---------- status header ----------

def sh(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=2).stdout
    except (OSError, subprocess.TimeoutExpired):
        return ""


def st_network():
    if not shutil.which("nmcli"):
        return ""
    for line in sh("nmcli", "-t", "-f", "TYPE,STATE,CONNECTION", "device").splitlines():
        typ, state, con = (line.replace("\\:", "\0").split(":") + ["", ""])[:3]
        if state == "connected" and typ in ("wifi", "ethernet"):
            return f"Wi-Fi: {con.replace(chr(0), ':')}" if typ == "wifi" else "Ethernet"
    return "Offline"


def st_vpn():
    if not shutil.which("nordvpn"):
        return ""
    s = dict(l.split(": ", 1) for l in sh("nordvpn", "status").splitlines() if ": " in l)
    return f"VPN: {s.get('Country', 'on')}" if s.get("Status") == "Connected" else "VPN off"


def st_battery():
    for bat in sorted(Path("/sys/class/power_supply").glob("BAT*")):
        try:
            cap = (bat / "capacity").read_text().strip()
            state = (bat / "status").read_text().strip()
        except OSError:
            continue
        extra = {"Charging": " charging", "Full": " full", "Not charging": " plugged in"}.get(state, "")
        return f"Battery {cap}%{extra}"
    return ""


def st_bluetooth():
    if not shutil.which("bluetoothctl"):
        return ""
    names = [l.split(" ", 2)[2] for l in sh("bluetoothctl", "devices", "Connected").splitlines()
             if l.startswith("Device ") and l.count(" ") >= 2]
    return f"BT: {', '.join(names)}" if names else ""


def st_sound():
    return "Muted" if "yes" in sh("pactl", "get-sink-mute", "@DEFAULT_SINK@") else ""


def st_services():
    try:
        n = len(json.loads(sh("systemctl", "--failed", "--output=json") or "[]"))
    except ValueError:
        return ""
    return f"{n} failed service{'s' if n != 1 else ''}" if n else ""


def st_updates():
    cache = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "control" / "updates.json"
    try:
        d = json.loads(cache.read_text())
    except (OSError, ValueError):
        return ""
    if time.time() - d["time"] > 2 * 86400:  # too old to trust
        return ""
    return f"{d['count']} update{'s' if d['count'] != 1 else ''}" if d["count"] else ""


def status_line():
    """One line like 'Wi-Fi: Home · VPN off · Battery 47% · 3 updates', checked in parallel."""
    checks = (st_network, st_vpn, st_battery, st_bluetooth, st_sound, st_services, st_updates)
    with ThreadPoolExecutor(len(checks)) as pool:
        parts = list(pool.map(lambda f: f(), checks))
    return "  ·  ".join(p for p in parts if p)


# ---------- helpers ----------

def docstring(path):
    try:
        return ast.get_docstring(ast.parse(path.read_text())) or ""
    except (OSError, SyntaxError):
        return ""


def title(path):
    """The page's one-word name: its TITLE = "…" if it sets one, else the file name."""
    try:
        for node in ast.parse(path.read_text()).body:
            if (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and getattr(node.targets[0], "id", None) == "TITLE"):
                return str(ast.literal_eval(node.value))
    except (OSError, SyntaxError, ValueError):
        pass
    return path.stem.capitalize()


def search_labels(path):
    """The page's SEARCH list (its main settings), read without importing the page."""
    try:
        for node in ast.parse(path.read_text()).body:
            if (isinstance(node, ast.Assign) and len(node.targets) == 1
                    and getattr(node.targets[0], "id", None) == "SEARCH"):
                return [str(x) for x in ast.literal_eval(node.value)]
    except (OSError, SyntaxError, ValueError):
        pass
    return []


def scripts():
    """Executable .py files in this folder (except this one), sorted by name."""
    return sorted(p for p in HERE.glob("*.py")
                  if p.resolve() != SELF and p.stat().st_mode & 0o111)


# ---------- menus ----------

def power_menu(choice=None):
    if choice is None:
        items = [f"{label}\t{label}" for label in POWER]
        _, choice = fzf(items, "Power", header="Esc: back", keyed=True)
    if choice is None:
        return
    cmd, confirm = POWER[choice]
    if confirm and not ui.confirm(f"{choice}?", f"Yes, {choice.lower()}"):
        return
    subprocess.run(cmd)


def main():
    if not shutil.which("fzf"):
        sys.exit("fzf not found in PATH")

    while True:
        found = scripts()
        # Just icon and name, like the Omarchy menu; the preview has the description.
        items = [f"{p.name}\t{icon(p)}   {title(p)}" for p in found]
        items.append(f"__power\t{icon('__power')}   Power")

        status = status_line()
        _, choice = fzf(items, "Control", header=(f"{status}\n" if status else "")
                        + "/ search · Enter open · Esc quit",
                        preview=f"{sys.executable} {SELF} --preview {{1}}", keyed=True, rank=True,
                        names_only=True,
                        height="100%")
        if choice is None:
            return
        page, _, label = choice.partition("|")
        if page == "__power":
            power_menu(label or None)
            continue
        env = dict(os.environ)
        if label:  # open the page with the setting typed into its search
            env["CONTROL_QUERY"] = label.lower()
        if run_interruptible([str(HERE / page)], env=env).returncode > 0:
            # the script failed (not just Ctrl-C'd): keep its output on screen
            input("\nPress Enter to return to the menu…")


def reflow(text, width):
    """Rewrap a docstring to the preview pane's width, breaking between words.
    Plain lines are joined into paragraphs and refilled, indented lines keep their
    indent, and a 'Keys:' block (plus its indented follow-on lines) gets one key per line."""
    out, para = [], []

    def flush():
        if para:
            out.append(textwrap.fill(" ".join(para), width))
            para.clear()

    lines = text.splitlines()
    i = 0
    while i < len(lines):
        line = lines[i]
        if not line.strip():
            flush()
            out.append("")
        elif line.startswith("Keys:"):
            flush()
            block = [line[5:]]
            while i + 1 < len(lines) and lines[i + 1][:1].isspace() and lines[i + 1].strip():
                i += 1
                block.append(lines[i])
            # "Enter  = x   Ctrl-D = y" → ["Enter = x", "Ctrl-D = y"]
            joined = re.sub(r"\s+=\s+", " = ", "   ".join(b.strip() for b in block))
            keys = re.split(r"\s{2,}", joined)
            if out and out[-1]:
                out.append("")  # blank line before the keys
            out.append("Keys:")
            out += [textwrap.fill(k, width, initial_indent="  ", subsequent_indent="    ")
                    for k in keys if k]
        elif line[:1].isspace():
            flush()
            indent = len(line) - len(line.lstrip())
            out.append(textwrap.fill(line, width, subsequent_indent=" " * (indent + 2)))
        else:
            para.append(line.strip())
        i += 1
    flush()
    return re.sub(r"\n{3,}", "\n\n", "\n".join(out)).strip()


def preview(key):
    width = max(int(os.environ.get("FZF_PREVIEW_COLUMNS", 60)) - 1, 20)
    page, _, label = key.partition("|")
    if page == "__power":
        text = "Lock, suspend, log out, reboot or shut down.\n\nLog out, reboot and shut down ask first."
    else:
        text = docstring(HERE / page)
        if label:
            text = f"Opens {Path(page).stem} with '{label}' selected.\n\n{text}"
    print(reflow(text, width))


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--preview"]:
            preview(sys.argv[2])
        elif sys.argv[1:2] == ["--power"]:  # just the power menu
            power_menu()
        else:
            main()
    except KeyboardInterrupt:
        print()
