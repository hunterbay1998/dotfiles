#!/usr/bin/env python3
"""Services: start, stop, enable and read logs of systemd services.

Lists every service with its state, failed ones first, then running ones.
The preview shows `systemctl status`. System services ask for your password
through polkit when needed; user services never do.

Keys:  Enter  = actions (start, stop, restart, enable, disable, logs)
       Ctrl-R = restart   Ctrl-L = logs (this boot)
       Ctrl-T = switch between system and user services
"""
import json
import shutil
import subprocess
import sys

import ui

ICONS = {"active": "●", "failed": "✗"}  # anything else: ○
RUNNING = ("active", "activating", "reloading")


# ---------- discovery ----------

def systemctl_json(scope, *args):
    r = subprocess.run(["systemctl", scope, *args, "--output=json", "--no-pager"],
                       capture_output=True, text=True)
    try:
        return json.loads(r.stdout or "[]")
    except ValueError:
        return []


def services(scope):
    """Loaded services plus installed-but-not-loaded ones (e.g. disabled)."""
    loaded = {u["unit"]: u for u in systemctl_json(scope, "list-units", "--type=service", "--all")
              if u.get("load") != "not-found"}
    files = {f["unit_file"]: f["state"]
             for f in systemctl_json(scope, "list-unit-files", "--type=service")}
    names = set(loaded) | {n for n in files if not n.endswith("@.service")}  # skip templates

    found = []
    for name in names:
        u = loaded.get(name, {})
        found.append({
            "unit": name,
            "active": u.get("active", "inactive"),
            "sub": u.get("sub", "dead"),
            "enabled": files.get(name, "-"),
            "description": u.get("description", ""),
        })
    found.sort(key=lambda s: (s["active"] != "failed", s["active"] not in RUNNING, s["unit"].lower()))
    return found


# ---------- actions ----------

def actions_for(s):
    """(systemctl args, label) for what makes sense in this service's state."""
    acts = []
    if s["active"] in RUNNING:
        acts += [(["restart"], "Restart"), (["stop"], "Stop")]
    else:
        acts += [(["start"], "Start")]
    if s["enabled"] in ("enabled", "enabled-runtime"):
        acts += [(["disable"], "Disable (don't start at boot)")]
    elif s["enabled"] == "disabled":
        acts += [(["enable"], "Enable (start at boot)")]
        if s["active"] not in RUNNING:
            acts += [(["enable", "--now"], "Enable and start now")]
    elif s["enabled"] == "masked":
        acts += [(["unmask"], "Unmask")]
    if s["active"] == "failed":
        acts += [(["reset-failed"], "Clear failed state")]
    return acts


def systemctl(scope, args, unit, label):
    name = unit.removesuffix(".service")
    print(f"{label}: {name}…")
    ok = ui.run_interruptible(["systemctl", scope, *args, unit]).returncode == 0
    return f"{label}: {name} ✓" if ok else f"{label} failed for {name} (error above)"


def logs(scope, unit, follow=False):
    cmd = ["journalctl", scope, "-u", unit]
    cmd += ["-f", "-n", "50"] if follow else ["-b", "-e"]  # -e: open the pager at the end
    if follow:
        print(f"Following {unit}, Ctrl-C to stop\n")
    ui.run_interruptible(cmd)


def action_menu(scope, s):
    unit = s["unit"]
    items = [f"{i}\t{label}" for i, (_, label) in enumerate(actions_for(s))]
    items += ["logs\tLogs (this boot)", "follow\tFollow logs live (Ctrl-C to stop)"]
    _, choice = ui.fzf(items, unit.removesuffix(".service"), header="Esc: back", keyed=True,
                       preview=f"SYSTEMD_COLORS=1 systemctl {scope} status --no-pager -n 15 -- {unit}")
    if choice is None:
        return ""
    if choice in ("logs", "follow"):
        logs(scope, unit, follow=choice == "follow")
        return ""
    args, label = actions_for(s)[int(choice)]
    return systemctl(scope, args, unit, label.split(" (")[0])


# ---------- main ----------

def main():
    for tool in ("fzf", "systemctl", "journalctl"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")

    scope, status = "--system", ""
    while True:
        svcs = services(scope)
        by_unit = {s["unit"]: s for s in svcs}
        width = min(max((len(s["unit"]) for s in svcs), default=10) - 8 + 2, 40)
        items = [f"{s['unit']}\t{ICONS.get(s['active'], '○')} "
                 f"{s['unit'].removesuffix('.service')[:width]:<{width}} "
                 f"{s['active'] + '/' + s['sub']:<20} {s['enabled']:<9} {s['description']}"
                 for s in svcs]

        which = "System" if scope == "--system" else "User"
        failed = sum(s["active"] == "failed" for s in svcs)
        header = (f"{which} services: {len(svcs)}, {failed} failed\n"
                  "Enter: actions · Ctrl-R: restart · Ctrl-L: logs · Ctrl-T: system/user")
        if status:
            header = f"{status}\n{header}"
        preview = f"SYSTEMD_COLORS=1 systemctl {scope} status --no-pager -n 15 -- {{1}}"

        key, unit = ui.fzf(items, which, header=header, preview=preview, keyed=True,
                           expect="ctrl-r,ctrl-l,ctrl-t")
        if unit is None:
            return
        status = ""
        if key == "ctrl-t":
            scope = "--user" if scope == "--system" else "--system"
        elif key == "ctrl-r":
            status = systemctl(scope, ["restart"], unit, "Restart")
        elif key == "ctrl-l":
            logs(scope, unit)
        else:
            status = action_menu(scope, by_unit[unit])


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
