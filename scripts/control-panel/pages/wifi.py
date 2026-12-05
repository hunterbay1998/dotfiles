#!/usr/bin/env python3
"""Wi-Fi: scan, connect, forget networks, hidden networks.

Lists nearby networks, the one you're on first, then strongest first.
Saved networks connect straight away; new ones ask for the password.
The preview shows each access point's signal, channel and security,
plus your IP address for the network you're connected to.

Keys:  Enter  = connect / disconnect
       Ctrl-R = rescan
       Ctrl-D = forget a saved network
"""
import shutil
import subprocess
import sys
from functools import partial

import ui

notify = partial(ui.notify, "Wi-Fi", "network-wireless")


# ---------- nmcli ----------

def nmcli(*args):
    return subprocess.run(["nmcli", *args], capture_output=True, text=True).stdout.splitlines()


def split_terse(line):
    """Split an `nmcli -t` line on ':' (nmcli escapes ':' and '\\' inside values)."""
    fields, cur, esc = [], "", False
    for ch in line:
        if esc:
            cur, esc = cur + ch, False
        elif ch == "\\":
            esc = True
        elif ch == ":":
            fields.append(cur)
            cur = ""
        else:
            cur += ch
    return fields + [cur]


def wifi_device():
    """(device, active connection name or None), or (None, None) without Wi-Fi."""
    for line in nmcli("-t", "-f", "DEVICE,TYPE,STATE,CONNECTION", "device"):
        dev, typ, state, con = split_terse(line)
        if typ == "wifi":
            return dev, (con if state == "connected" else None)
    return None, None


def radio_on():
    return nmcli("radio", "wifi")[:1] == ["enabled"]


def saved():
    """SSID -> connection profile name, for every saved Wi-Fi network."""
    out = {}
    for line in nmcli("-t", "-f", "NAME,TYPE", "connection", "show"):
        name, typ = split_terse(line)
        if typ == "802-11-wireless":
            ssid = nmcli("-g", "802-11-wireless.ssid", "connection", "show", "id", name)
            out[split_terse(ssid[0])[0] if ssid else name] = name
    return out


def networks(rescan="auto"):
    """Visible networks, one per SSID (the strongest access point)."""
    best = {}
    for line in nmcli("-t", "-f", "IN-USE,SSID,SIGNAL,SECURITY", "device", "wifi", "list",
                      "--rescan", rescan):
        inuse, ssid, signal, security = split_terse(line)
        if not ssid:  # hidden network
            continue
        n = {"ssid": ssid, "signal": int(signal or 0), "active": inuse == "*",
             "open": security in ("", "--")}
        old = best.get(ssid)
        if not old or n["active"] or (not old["active"] and n["signal"] > old["signal"]):
            best[ssid] = n
    return sorted(best.values(), key=lambda n: (not n["active"], -n["signal"], n["ssid"].lower()))


def bars(signal):
    n = 4 if signal > 75 else 3 if signal > 50 else 2 if signal > 25 else 1
    return "▂▄▆█"[:n] + " " * (4 - n)


# ---------- preview ----------

HELP = {
    "__hidden": "Connect to a network that doesn't broadcast its name.\nYou'll be asked for the name and password.",
    "__radio": "Turn the Wi-Fi radio on or off.",
}


def preview(ssid):
    """Called by fzf (wifi.py --preview SSID) to fill the preview pane."""
    if ssid in HELP:
        print(HELP[ssid])
        return
    print(ssid, "\n")
    for line in nmcli("-t", "-f", "SSID,BSSID,CHAN,FREQ,RATE,SIGNAL,SECURITY", "device", "wifi",
                      "list", "--rescan", "no"):
        f = split_terse(line)
        if f[0] == ssid:
            print(f"  {f[5]:>3}%  ch {f[2]:<4} {f[3]:<10} {f[4]:<12} {f[6] or 'open'}  {f[1]}")
    known = saved()
    print("\nSaved: " + ("yes, as " + repr(known[ssid]) if ssid in known else "no"))
    dev, current = wifi_device()
    if current and known.get(ssid) == current:
        print("\nConnected")
        for line in nmcli("-t", "-f", "IP4.ADDRESS,IP4.GATEWAY,IP4.DNS", "device", "show", dev):
            key, _, value = line.partition(":")
            label = {"ADDRESS": "Address", "GATEWAY": "Gateway"}.get(
                key.split("[")[0].removeprefix("IP4."), "DNS")
            print(f"  {label + ':':<9} {value}")


# ---------- actions ----------

def connect(ssid, known, hidden=False):
    print(f"Connecting to {ssid}…")
    if ssid in known:
        cmd = ["nmcli", "--ask", "connection", "up", "id", known[ssid]]
    elif ui.ROFI:  # no terminal: ask for the password in rofi (empty = open network)
        password = ui.rofi_mode.text_input(f"Password for {ssid}", password=True)
        cmd = (["nmcli", "device", "wifi", "connect", ssid]
               + (["password", password] if password else [])
               + (["hidden", "yes"] if hidden else []))
    else:  # --ask: prompt for the password in this terminal
        cmd = ["nmcli", "--ask", "device", "wifi", "connect", ssid] + (["hidden", "yes"] if hidden else [])
    ok = ui.run_interruptible(cmd).returncode == 0
    notify("Wi-Fi connected" if ok else "Wi-Fi connection failed", ssid)
    return f"Connected to {ssid} ✓" if ok else f"Couldn't connect to {ssid} (error above)"


def disconnect(name):
    ok = subprocess.run(["nmcli", "connection", "down", "id", name],
                        capture_output=True).returncode == 0
    notify("Wi-Fi disconnected" if ok else "Disconnect failed", name)
    return f"Disconnected from {name}" if ok else f"Couldn't disconnect from {name}"


def forget(ssid, known):
    if ssid not in known:
        return f"{ssid} isn't saved"
    if not ui.confirm(f"Forget {ssid}?", "Yes, forget it (and its password)"):
        return ""
    ok = subprocess.run(["nmcli", "connection", "delete", "id", known[ssid]],
                        capture_output=True).returncode == 0
    return f"Forgot {ssid}" if ok else f"Couldn't forget {ssid}"


# ---------- main ----------

def main():
    for tool in ("fzf", "nmcli"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")

    status, rescan = "", "auto"
    while True:
        dev, current = wifi_device()
        if not dev:
            sys.exit("No Wi-Fi device found.")
        if radio_on():
            print("Scanning…")
            nets, known = networks(rescan), saved()
            rescan = "auto"
            items = [f"{n['ssid']}\t{'●' if n['active'] else ' '} {bars(n['signal'])} "
                     f"{n['signal']:>3}%  {n['ssid'][:32]:<32} "
                     f"{'saved' if n['ssid'] in known and not n['active'] else '':<6}"
                     f"{'open' if n['open'] else ''}" for n in nets]
            items += ["__hidden\t  Connect to a hidden network…", "__radio\t  Turn Wi-Fi off"]
            title = f"Connected to {current}" if current else "Not connected"
        else:
            nets, known = [], {}
            items = ["__radio\t  Wi-Fi is off: turn it on"]
            title = "Wi-Fi is off"

        header = f"{title}\nEnter: connect/disconnect · Ctrl-R: rescan · Ctrl-D: forget"
        if status:
            header = f"{status}\n{header}"
        key, choice = ui.fzf(items, "Wi-Fi", header=header, keyed=True, expect="ctrl-r,ctrl-d",
                             preview=f"{sys.executable} {__file__} --preview {{1}}")
        if choice is None:
            return
        status = ""
        active = next((n for n in nets if n["ssid"] == choice and n["active"]), None)

        if key == "ctrl-r":
            rescan = "yes"
        elif key == "ctrl-d":
            status = forget(choice, known)
        elif choice == "__radio":
            on = not radio_on()
            subprocess.run(["nmcli", "radio", "wifi", "on" if on else "off"])
            status, rescan = f"Wi-Fi turned {'on' if on else 'off'}", "yes"
        elif choice == "__hidden":
            try:
                ssid = input("Hidden network name (SSID): ").strip()
            except EOFError:
                ssid = ""
            if ssid:
                status = connect(ssid, known, hidden=True)
        elif active:
            status = disconnect(current)
        else:
            status = connect(choice, known)


# One-word name in the control menu (Super+S)
TITLE = "Wi-Fi"

# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Connect to a hidden network', 'Turn Wi-Fi']


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--preview"]:
            preview(sys.argv[2])
        else:
            main()
    except KeyboardInterrupt:
        print()
