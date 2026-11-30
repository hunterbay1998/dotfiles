#!/usr/bin/env python3
"""Updates: pacman, AUR (paru) and Flatpak, with snapshots.

Checks every source for pending updates first, then lets you pick which
ones to run. The preview pane lists the pending packages for each source.

Pick "Update all" to run every source, or pick sources individually.
Keys:  Tab = select multiple   Ctrl-A = select all   Enter = update
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from functools import partial
from pathlib import Path

import ui


# Pending-update count, shown in the control menu's status header.
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "control" / "updates.json"


# ---------- helpers ----------

def remember(count):
    try:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text(json.dumps({"count": count, "time": time.time()}))
    except OSError:
        pass


def run(cmd):
    """Run a command quietly, return its stdout lines (exit code ignored)."""
    r = subprocess.run(cmd, capture_output=True, text=True)
    return [l for l in r.stdout.splitlines() if l.strip()]


notify = partial(ui.notify, "Updates", "system-software-update")


def header(text):
    print(f"\n\033[1;34m==>\033[0m \033[1m{text}\033[0m")


# ---------- pending updates ----------

def pending_pacman():
    if shutil.which("checkupdates"):
        return run(["checkupdates"])
    # Without pacman-contrib this reads the local db, which may be out of date.
    return run(["pacman", "-Qu"])


def pending_aur():
    return run(["paru", "-Qua"])


def pending_flatpak():
    return run(["flatpak", "remote-ls", "--updates", "--columns=name,application,version"])


# ---------- update actions ----------

def update_pacman():
    return subprocess.run(["sudo", "pacman", "-Syu"]).returncode == 0


def update_aur():
    # -Sua: AUR packages only, so repo packages aren't upgraded twice
    return subprocess.run(["paru", "-Sua"]).returncode == 0


def update_flatpak():
    ok = subprocess.run(["flatpak", "update"]).returncode == 0
    subprocess.run(["flatpak", "uninstall", "--unused", "-y"])
    return ok


# key: (label, binary needed, pending fn, update fn, wants snapshot)
SOURCES = {
    "pacman": ("Pacman", "pacman", pending_pacman, update_pacman, True),
    "aur": ("AUR (paru)", "paru", pending_aur, update_aur, True),
    "flatpak": ("Flatpak", "flatpak", pending_flatpak, update_flatpak, False),
}


# ---------- snapper ----------

def snapper_ok():
    """True if snapper has a 'root' config. (`snapper list` itself needs root, so
    check the config list instead; the snapshots are created with sudo.)"""
    if not shutil.which("snapper"):
        return False
    # snap-pac already snapshots every pacman/paru transaction; don't make a second pair
    if subprocess.run(["pacman", "-Q", "snap-pac"], capture_output=True).returncode == 0:
        return False
    r = subprocess.run(["snapper", "list-configs"], capture_output=True, text=True)
    return any(l.split()[:1] == ["root"] for l in r.stdout.splitlines())


def snapshot_pre():
    r = subprocess.run(["sudo", "snapper", "-c", "root", "create", "-t", "pre", "-p",
                        "-d", "update.py"], capture_output=True, text=True)
    num = r.stdout.strip()
    if num:
        print(f"Pre-update snapshot #{num}")
    return num or None


def snapshot_post(num):
    subprocess.run(["sudo", "snapper", "-c", "root", "create", "-t", "post",
                    "--pre-number", num, "-d", "update.py"])
    print(f"Post-update snapshot created (pair with #{num})")


# ---------- fzf ----------

def pick(pending, tmp):
    """Show sources in fzf with a preview of pending packages. Returns chosen keys."""
    def count(n):
        return f"{n} update{'s' if n != 1 else ''}" if n else "up to date"

    total = sum(len(lines) for lines in pending.values())
    items = [f"all\t{'Update all':<12} {count(total)}"]
    (tmp / "all.txt").write_text("\n\n".join(
        f"── {SOURCES[k][0]} ──\n" + ("\n".join(lines) or "Up to date.")
        for k, lines in pending.items()))
    for key, lines in pending.items():
        label = SOURCES[key][0]
        (tmp / f"{key}.txt").write_text("\n".join(lines) or "Up to date.")
        items.append(f"{key}\t{label:<12} {count(len(lines))}")

    _, chosen = ui.fzf(items, "Update", header="Tab: select · Ctrl-A: all · Enter: update",
                       preview=f"cat {tmp}/{{1}}.txt", preview_window="right,55%,wrap",
                       multi=True, keyed=True, bind=["ctrl-a:select-all"])
    if not chosen:
        return []
    return list(pending) if "all" in chosen else chosen


# ---------- main ----------

def main():
    if not shutil.which("fzf"):
        sys.exit("fzf not found in PATH")

    available = {k: v for k, v in SOURCES.items() if shutil.which(v[1])}
    print("Checking for updates…")
    pending = {k: v[2]() for k, v in available.items()}
    remember(sum(len(v) for v in pending.values()))

    with tempfile.TemporaryDirectory(prefix="update-py-") as d:
        chosen = pick(pending, Path(d))
    if not chosen:
        return

    snap = None
    if any(available[k][4] for k in chosen) and snapper_ok():
        snap = snapshot_pre()

    results = {}
    for key in chosen:
        label, _, _, update, _ = available[key]
        header(label)
        results[label] = update()

    if snap:
        snapshot_post(snap)

    failed = [l for l, ok in results.items() if not ok]
    if not failed:
        remember(sum(len(v) for k, v in pending.items() if k not in chosen))
    summary = ", ".join(f"{l} {'✗' if l in failed else '✓'}" for l in results)
    header("Done: " + summary)
    notify("Updates failed" if failed else "System updated", summary)
    input("\nPress Enter to close…")


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
