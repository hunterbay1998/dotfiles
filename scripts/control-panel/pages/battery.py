#!/usr/bin/env python3
"""Battery: power profile, health, charging limit.

The preview shows charge, power draw, time left, battery health (capacity
compared to new) and charge cycles. Charging mode "Long life" stops at
about 80%, which is kinder to the battery when you're mostly plugged in.
Changing it asks for your sudo password.

Keys:  Enter = select   Esc = quit
"""
import shutil
import subprocess
import sys
from pathlib import Path

import ui

TMPFILE = Path("/etc/tmpfiles.d/battery-charge-mode.conf")
PROFILES = {"performance": "Performance", "balanced": "Balanced", "power-saver": "Power saver"}
CHARGE = {"Fast": "Fast: charge as quickly as possible",
          "Standard": "Standard: normal charging to 100%",
          "Long_Life": "Long life: stop at about 80% (best when mostly plugged in)",
          "Adaptive": "Adaptive: let the firmware decide",
          "Custom": "Custom: firmware start/stop thresholds"}


# ---------- battery ----------

def battery():
    return next(iter(sorted(Path("/sys/class/power_supply").glob("BAT*"))), None)


def read(bat, name):
    try:
        return (bat / name).read_text().strip()
    except OSError:
        return ""


def num(bat, *names):
    for n in names:
        v = read(bat, n)
        if v.isdigit():
            return int(v)
    return None


def charge_modes(bat):
    """(current, [available]) from e.g. '[Fast] Standard Long_Life'."""
    raw = read(bat, "charge_types").split()
    cur = next((m.strip("[]") for m in raw if m.startswith("[")), None)
    return cur, [m.strip("[]") for m in raw]


def profile():
    return subprocess.run(["powerprofilesctl", "get"], capture_output=True, text=True).stdout.strip()


# ---------- preview ----------

def hours(h):
    return f"{int(h)}h {int(h % 1 * 60):02d}m"


def preview(key):
    bat = battery()
    if not bat:
        print("No battery found.")
        return
    cap, status = read(bat, "capacity"), read(bat, "status")
    now, full = num(bat, "energy_now", "charge_now"), num(bat, "energy_full", "charge_full")
    design, power = num(bat, "energy_full_design", "charge_full_design"), num(bat, "power_now", "current_now")
    print(f"Battery   {cap}%  {status.lower()}")
    if power and status == "Discharging" and now:
        print(f"Power     {power / 1e6:.1f} W, about {hours(now / power)} left")
    elif power and status == "Charging" and now and full:
        print(f"Power     {power / 1e6:.1f} W in, full in about {hours((full - now) / power)}")
    if full and design:
        print(f"Health    {full / design * 100:.0f}% of its original capacity "
              f"({full / 1e6:.0f} of {design / 1e6:.0f} Wh)")
    if read(bat, "cycle_count"):
        print(f"Cycles    {read(bat, 'cycle_count')}")
    print(f"Model     {read(bat, 'manufacturer')} {read(bat, 'model_name')}")
    cur, _ = charge_modes(bat)
    if cur:
        kept = TMPFILE.exists()
        print(f"\nCharging  {CHARGE.get(cur, cur).split(':')[0]}"
              f"{' (kept after reboot)' if kept else ' (resets at reboot)'}")
    if key == "profile":
        print("\nPerformance: fastest, loudest fans, most power.\n"
              "Balanced: the everyday default.\nPower saver: quieter and longer battery life.")


# ---------- actions ----------

def sudo_write(path, text):
    """Write a root-owned file through sudo (asks for your password in this terminal)."""
    r = ui.run_interruptible(["sudo", "tee", str(path)], input=text, text=True,
                             stdout=subprocess.DEVNULL)
    return r.returncode == 0


def pick_profile():
    cur = profile()
    items = [f"{k}\t{'●' if k == cur else ' '} {v}" for k, v in PROFILES.items()]
    _, choice = ui.fzf(items, "Power profile", keyed=True, header="Enter: switch · Esc: back",
                       preview=f"{sys.executable} {__file__} --preview profile")
    if choice is None or choice == cur:
        return ""
    ok = subprocess.run(["powerprofilesctl", "set", choice]).returncode == 0
    return f"Power profile: {PROFILES[choice]}" if ok else "Couldn't change the power profile"


def pick_charge(bat):
    cur, modes = charge_modes(bat)
    items = [f"{m}\t{'●' if m == cur else ' '} {CHARGE.get(m, m)}" for m in modes]
    _, choice = ui.fzf(items, "Charging", keyed=True, header="Enter: switch (asks for sudo) · Esc: back")
    if choice is None or choice == cur:
        return ""
    if not sudo_write(bat / "charge_types", choice + "\n"):
        return "Couldn't change the charging mode"
    if TMPFILE.exists():  # keep the saved-at-boot setting in step
        sudo_write(TMPFILE, tmpfile_line(bat, choice))
    return f"Charging: {CHARGE.get(choice, choice).split(':')[0]}"


def tmpfile_line(bat, mode):
    return f"# Written by battery.py: set the charging mode at boot\nw {bat / 'charge_types'} - - - - {mode}\n"


def toggle_keep(bat):
    if TMPFILE.exists():
        ok = ui.run_interruptible(["sudo", "rm", str(TMPFILE)]).returncode == 0
        return "Charging mode will reset at reboot" if ok else "Couldn't remove the boot setting"
    cur, _ = charge_modes(bat)
    ok = sudo_write(TMPFILE, tmpfile_line(bat, cur))
    return f"Charging mode {cur} will be kept after reboot" if ok else "Couldn't save the boot setting"


# ---------- main ----------

def main():
    if not shutil.which("fzf"):
        sys.exit("fzf not found in PATH")
    bat = battery()
    status = ""
    while True:
        rows = []
        if shutil.which("powerprofilesctl"):
            rows.append(("profile", f"Power profile        → {PROFILES.get(profile(), profile())}"))
        cur, modes = charge_modes(bat) if bat else (None, [])
        if cur:
            rows.append(("charge", f"Charging mode        → {CHARGE.get(cur, cur).split(':')[0]}"))
            rows.append(("keep", f"Keep after reboot    → {'yes' if TMPFILE.exists() else 'no'}"))
        if not rows:
            sys.exit("No power profiles or battery charging controls found.")
        header = "Enter: select · Esc: quit"
        if status:
            header = f"{status}\n{header}"
        _, choice = ui.fzf([f"{k}\t{v}" for k, v in rows], "Battery", keyed=True, header=header,
                           preview=f"{sys.executable} {__file__} --preview {{1}}")
        if choice is None:
            return
        status = {"profile": pick_profile, "charge": lambda: pick_charge(bat),
                  "keep": lambda: toggle_keep(bat)}[choice]()


# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Power profile', 'Charging mode', 'Keep after reboot']


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--preview"]:
            preview(sys.argv[2])
        else:
            main()
    except KeyboardInterrupt:
        print()
