#!/usr/bin/env python3
"""Date & time: time zone, automatic time, world clock.

Search any of the ~600 time zones by city or region; the preview shows the
time there right now. Changing the zone or NTP asks for your password
through polkit.

Keys:  Enter = select   Esc = quit
"""
import datetime
import shutil
import subprocess
import sys
from zoneinfo import ZoneInfo

import ui


def timedatectl(*args, show=False):
    if show:  # run in the terminal so a polkit password prompt is visible
        return ui.run_interruptible(["timedatectl", *args]).returncode == 0
    return subprocess.run(["timedatectl", *args], capture_output=True, text=True).stdout


def state():
    return dict(l.split("=", 1) for l in timedatectl("show").splitlines() if "=" in l)


def now_in(zone):
    try:
        return datetime.datetime.now(ZoneInfo(zone))
    except Exception:  # unknown zone
        return None


def preview(zone):
    if zone == "__ntp":
        print("Keeps the clock right automatically by asking time servers on the internet.\n"
              "Leave this on unless you need to set the time by hand.")
        return
    if zone == "__tz":
        zone = state().get("Timezone", "UTC")
    t = now_in(zone)
    if not t:
        print(zone)
        return
    here = datetime.datetime.now().astimezone()
    diff = (t.utcoffset() - here.utcoffset()).total_seconds() / 3600
    print(f"{zone}\n\n  {t:%H:%M}  {t:%A %d %B}\n  UTC{t:%z}  ({t:%Z})")
    if diff:
        print(f"  {abs(diff):g} hour{'s' if abs(diff) != 1 else ''} "
              f"{'ahead of' if diff > 0 else 'behind'} you")


def pick_zone():
    cur = state().get("Timezone", "")
    zones = timedatectl("list-timezones").split()
    # current first, then alphabetical; show 'London (Europe)' so typing a city finds it
    items = [f"{z}\t{'●' if z == cur else ' '} {z.rsplit('/', 1)[-1].replace('_', ' ')}"
             f"  ({z.rsplit('/', 1)[0].replace('_', ' ') if '/' in z else z})"
             for z in sorted(zones, key=lambda z: (z != cur, z))]
    _, choice = ui.fzf(items, "Time zone", keyed=True, header="Type a city · Enter: set · Esc: back",
                       preview=f"{sys.executable} {__file__} --preview {{1}}")
    if choice is None or choice == cur:
        return ""
    ok = timedatectl("set-timezone", choice, show=True)
    return f"Time zone: {choice}" if ok else "Couldn't change the time zone"


def main():
    if not shutil.which("timedatectl"):
        sys.exit("timedatectl not found")
    status = ""
    while True:
        s = state()
        t = datetime.datetime.now().astimezone()
        rows = [("__tz", f"Time zone        → {s.get('Timezone', '?')}  ({t:%H:%M}, UTC{t:%z})"),
                ("__ntp", f"Automatic time   → {'on' if s.get('NTP') == 'yes' else 'off'}"
                          f"{', in sync' if s.get('NTPSynchronized') == 'yes' else ', not synced yet'}")]
        header = "Enter: select · Esc: quit"
        if status:
            header = f"{status}\n{header}"
        _, choice = ui.fzf([f"{k}\t{v}" for k, v in rows], "Date & time", keyed=True, header=header,
                           preview=f"{sys.executable} {__file__} --preview {{1}}")
        if choice is None:
            return
        if choice == "__tz":
            status = pick_zone()
        else:
            on = s.get("NTP") == "yes"
            ok = timedatectl("set-ntp", "false" if on else "true", show=True)
            status = f"Automatic time {'off' if on else 'on'}" if ok else "Couldn't change automatic time"


# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Time zone', 'Automatic time']


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--preview"]:
            preview(sys.argv[2])
        else:
            main()
    except KeyboardInterrupt:
        print()
