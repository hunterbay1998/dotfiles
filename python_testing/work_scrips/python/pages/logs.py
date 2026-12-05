#!/usr/bin/env python3
"""System logs: errors, warnings, boots, search, follow live.

Pick what to read; the preview shows the newest matching lines. Logs open
in less at the newest entry (q to close, / to search). "Follow live"
streams new entries until Ctrl-C. Per-service logs are in the services menu.

Keys:  Enter = open   Esc = quit
"""
import datetime
import json
import os
import shutil
import subprocess
import sys

import ui

# key: (label, journalctl args)
VIEWS = {
    "err": ("Errors this boot", ["-b", "-p", "err"]),
    "warn": ("Warnings and errors this boot", ["-b", "-p", "warning"]),
    "boot": ("Everything this boot", ["-b"]),
    "kernel": ("Kernel messages this boot", ["-k", "-b"]),
    "user": ("My user services this boot", ["--user", "-b"]),
    "prev-err": ("Errors from the previous boot", ["-b", "-1", "-p", "err"]),
    "prev": ("Everything from the previous boot", ["-b", "-1"]),
    "follow": ("Follow live (Ctrl-C to stop)", ["-f", "-n", "50"]),
    "search": ("Search this boot…", None),
    "pick-boot": ("Pick an older boot…", None),
}


# ---------- helpers ----------

def preview(key):
    """Called by fzf (logs.py --preview KEY) to fill the preview pane."""
    env = dict(os.environ, SYSTEMD_COLORS="1")
    if key == "search":
        print("Type a word or regex to search this boot's journal (case-insensitive).")
    elif key == "pick-boot":
        subprocess.run(["journalctl", "--list-boots", "--no-pager", "-q"], env=env)
    elif key.startswith("boot:"):  # a boot in the boot picker
        print(f"Errors from boot {key[5:]}:\n", flush=True)
        subprocess.run(["journalctl", "-b", key[5:], "-p", "err", "-n", "40", "-q",
                        "--no-pager"], env=env)
    else:
        args = [a for a in VIEWS[key][1] if a != "-f"]  # never follow in the preview
        if "-n" not in args:
            args += ["-n", "40"]
        out = subprocess.run(["journalctl", *args, "-q", "--no-pager"], env=env,
                             capture_output=True, text=True).stdout
        print(out or "No entries.")


def open_logs(args):
    if "-f" in args:
        print("Following the journal, Ctrl-C to stop\n")
    else:
        args = [*args, "-e"]  # open the pager at the newest entry
    ui.run_interruptible(["journalctl", *args])


def stamp(usec):
    return datetime.datetime.fromtimestamp(usec / 1e6).strftime("%a %d %b %H:%M")


def pick_boot():
    r = subprocess.run(["journalctl", "--list-boots", "--output=json", "-q", "--no-pager"],
                       capture_output=True, text=True)
    try:
        boots = json.loads(r.stdout)
    except ValueError:
        return
    items = [f"boot:{b['index']}\t{b['index']:>4}  {stamp(b['first_entry'])} → "
             f"{stamp(b['last_entry'])}" for b in reversed(boots)]
    _, choice = ui.fzf(items, "Boot", header="Enter: open · Esc: back", keyed=True,
                       preview=f"{sys.executable} {__file__} --preview {{1}}")
    if choice:
        open_logs(["-b", choice[5:]])


def search():
    try:
        pattern = input("Search this boot for: ").strip()
    except EOFError:
        return
    if pattern:
        # -g is a regex; journalctl matches case-insensitively when it's all lowercase
        open_logs(["-b", "-g", pattern])


# ---------- main ----------

def main():
    for tool in ("fzf", "journalctl"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")

    items = [f"{k}\t{label}" for k, (label, _) in VIEWS.items()]
    while True:
        _, choice = ui.fzf(items, "Logs", header="Enter: open · Esc: quit", keyed=True,
                           preview=f"{sys.executable} {__file__} --preview {{1}}",
                           preview_window="right,60%,wrap")
        if choice is None:
            return
        if choice == "search":
            search()
        elif choice == "pick-boot":
            pick_boot()
        else:
            open_logs(VIEWS[choice][1])


# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Errors this boot', 'Warnings and errors', 'Everything this boot', 'Kernel messages', 'User services', 'Errors from the previous boot', 'Follow live', 'Search this boot', 'Pick an older boot']


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--preview"]:
            preview(sys.argv[2])
        else:
            main()
    except KeyboardInterrupt:
        print()
