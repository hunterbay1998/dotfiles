#!/usr/bin/env python3
"""System: update (pacman, AUR, Flatpak, with snapshots) or install packages.

Update checks every source for pending updates first, then lets you pick which
ones to run. The preview pane lists the pending packages for each source.
Pick "Update all" to run every source, or pick sources individually.
Keys:  Tab = select multiple   Ctrl-A = select all   Enter = update

Install searches one source (Pacman, AUR or Flatpak) and installs what you pick.
Keys:  Tab = pick several   Enter = install   Esc = back

Run with --rofi (Mod+U) to pick in rofi instead: the menus pop up without a
terminal, and kitty only opens to run the update or install you picked.
Keys in rofi:  Enter = go   Esc = back
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import time
from concurrent.futures import ThreadPoolExecutor
from functools import partial
from pathlib import Path

import packages  # reuse aur_names() (cached daily) and preview() from the Packages page
import ui

SELF = f"{sys.executable} {os.path.abspath(__file__)}"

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

def count(n):
    return f"{n} update{'s' if n != 1 else ''}" if n else "up to date"


def check_pending(available):
    """Pending updates per source; the sources are checked at the same time."""
    with ThreadPoolExecutor() as pool:
        futures = {k: pool.submit(v[2]) for k, v in available.items()}
    return {k: f.result() for k, f in futures.items()}


def pick(pending, tmp):
    """Show sources in fzf with a preview of pending packages. Returns chosen keys."""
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


# ---------- install ----------

def list_pacman():
    items = []
    for l in run(["pacman", "-Sl"]):
        repo, name, ver, *rest = l.split() + [""]
        mark = "  [installed]" if rest[0] else ""
        items.append(f"{repo}/{name}\t{repo + '/':<10} {name:<40} {ver}{mark}")
    return items


def list_aur():
    installed = set(run(["pacman", "-Qq"]))
    return [f"aur/{n}\t{n}{'  [installed]' if n in installed else ''}"
            for n in packages.aur_names()]


def list_flatpak():
    installed = set(run(["flatpak", "list", "--app", "--columns=application"]))
    items = []
    for l in run(["flatpak", "remote-ls", "--app", "--columns=origin,application,name,version"]):
        remote, app, name, ver = (l.split("\t") + ["", "", ""])[:4]
        mark = "  [installed]" if app in installed else ""
        items.append(f"flatpak/{remote}/{app}\t{name:<30} {ver:<14} {app}{mark}")
    return items


def install_pacman(keys):
    return ui.run_interruptible(["sudo", "pacman", "-S", *keys]).returncode == 0


def install_aur(keys):
    names = [k.split("/", 1)[1] for k in keys]
    return ui.run_interruptible(["paru", "-S", "--aur", *names]).returncode == 0


def install_flatpak(keys):
    by_remote = {}
    for k in keys:
        _, remote, app = k.split("/", 2)
        by_remote.setdefault(remote, []).append(app)
    return all([ui.run_interruptible(["flatpak", "install", r, *apps]).returncode == 0
                for r, apps in by_remote.items()])


# key: (label, binary needed, list fn, install fn)
INSTALL = {
    "pacman": ("Pacman", "pacman", list_pacman, install_pacman),
    "aur": ("AUR", "paru", list_aur, install_aur),
    "flatpak": ("Flatpak", "flatpak", list_flatpak, install_flatpak),
}


def preview(key):
    if key.startswith("flatpak/"):
        _, remote, app = key.split("/", 2)
        subprocess.run(["flatpak", "remote-info", remote, app])
    else:
        packages.preview(key)  # repo/name → pacman -Si, aur/name → paru -Si --aur


def install_menu():
    available = {k: v for k, v in INSTALL.items() if shutil.which(v[1])}
    while True:
        _, src = ui.fzf([f"{k}\t{v[0]}" for k, v in available.items()], "Install",
                        keyed=True, header="Enter: search · Esc: back")
        if src is None:
            return
        label, _, listing, install = available[src]
        print(f"Loading {label} packages…")
        _, chosen = ui.fzf(listing(), f"Install ({label})", keyed=True, rank=True, multi=True,
                           header="Type to search · Tab: pick several · Enter: install · Esc: back",
                           preview=f"{SELF} --preview {{1}}", preview_window="right,50%,wrap")
        if not chosen:
            continue
        run_install(src, chosen)
        input("\nPress Enter to go back…")


def run_install(src, keys):
    label, _, _, install = INSTALL[src]
    header(f"Installing from {label}")
    ok = install(keys)
    names = ", ".join(k.rsplit("/", 1)[1] for k in keys)
    notify("Installed" if ok else "Install failed", names)


# ---------- main ----------

def available_sources():
    return {k: v for k, v in SOURCES.items() if shutil.which(v[1])}


def update_menu():
    available = available_sources()
    print("Checking for updates…")
    pending = check_pending(available)
    remember(sum(len(v) for v in pending.values()))

    with tempfile.TemporaryDirectory(prefix="update-py-") as d:
        chosen = pick(pending, Path(d))
    if chosen:
        run_updates(chosen, pending)


def run_updates(chosen, pending=None):
    """Update the chosen sources (with a snapper snapshot pair around them)."""
    available = available_sources()
    chosen = [k for k in chosen if k in available]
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
        if pending is None:  # started from rofi: re-check the sources that weren't updated
            pending = check_pending({k: v for k, v in available.items() if k not in chosen})
        remember(sum(len(v) for k, v in pending.items() if k not in chosen))
    summary = ", ".join(f"{l} {'✗' if l in failed else '✓'}" for l in results)
    header("Done: " + summary)
    notify("Updates failed" if failed else "System updated", summary)
    input("\nPress Enter to close…")


# ---------- rofi (Mod+U) ----------

def in_kitty(*args):
    """Run this script with args in a new kitty window, and return straight away."""
    subprocess.Popen(["kitty", "-T", "update.py", "-e", sys.executable,
                      os.path.abspath(__file__), *args], start_new_session=True)


quick_notify = partial(ui.quick_notify, "Updates", "system-software-update")


def rofi_update():
    available = available_sources()
    quick_notify("Checking for updates…")
    pending = check_pending(available)
    total = sum(len(v) for v in pending.values())
    remember(total)
    if not total:
        return quick_notify("Everything is up to date")

    items = [f"all\t{'Update all':<14} {count(total)}"]
    items += [f"{k}\t{SOURCES[k][0]:<14} {count(len(v))}" for k, v in pending.items()]
    chosen = ui.rofi(items, "Update", multi=True, keyed=True, mesg="Enter: update")
    if chosen:
        in_kitty("--run", *(list(pending) if "all" in chosen else chosen))


def rofi_install():
    available = {k: v for k, v in INSTALL.items() if shutil.which(v[1])}
    src = ui.rofi([f"{k}\t{v[0]}" for k, v in available.items()], "Install from", keyed=True)
    if src is None:
        return
    label, _, listing, _ = available[src]
    chosen = ui.rofi(listing(), f"Install ({label})", multi=True, keyed=True,
                     mesg="Type to search · Enter: install")
    if chosen:
        in_kitty("--install", src, *chosen)


def rofi_main():
    if not shutil.which("rofi"):
        sys.exit("rofi not found in PATH")
    choice = ui.rofi(["update\tUpdate", "install\tInstall"], "System", keyed=True)
    if choice == "update":
        rofi_update()
    elif choice == "install":
        rofi_install()


def main():
    if not shutil.which("fzf"):
        sys.exit("fzf not found in PATH")
    while True:
        _, choice = ui.fzf(["update\tUpdate", "install\tInstall"], "System",
                           keyed=True, header="Enter: open · Esc: quit")
        if choice is None:
            return
        if choice == "update":
            return update_menu()
        install_menu()

# One-word name in the control menu (Super+S)
TITLE = "Updates"


if __name__ == "__main__":
    try:
        arg = sys.argv[1:2]
        if arg == ["--preview"]:
            preview(sys.argv[2])
        elif arg == ["--rofi"]:
            rofi_main()
        elif arg == ["--run"]:  # update these sources: --run pacman aur flatpak
            run_updates(sys.argv[2:])
        elif arg == ["--install"]:  # --install pacman extra/vim extra/htop
            run_install(sys.argv[2], sys.argv[3:])
            input("\nPress Enter to close…")
        else:
            main()
    except KeyboardInterrupt:
        print()
