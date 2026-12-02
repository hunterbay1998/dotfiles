#!/usr/bin/env python3
"""Packages: search and install (repos + AUR), remove, orphans, history, cache.

Search covers every repo and AUR package; Tab picks several. Installing and
removing run pacman/paru in this terminal, so they show what will change
and ask before doing it, as usual.

Keys:  Enter = open / install / remove   Tab = pick several   Ctrl-A = pick all
"""
import os
import re
import shutil
import subprocess
import sys
import time
from pathlib import Path

import ui

CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "control" / "aur-packages.txt"
CACHE_MAX_AGE = 86400
PKG_CACHE = Path("/var/cache/pacman/pkg")
LOG = Path("/var/log/pacman.log")


def lines(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=60).stdout.splitlines()
    except (OSError, subprocess.TimeoutExpired):
        return []


def pause():
    try:
        input("\nPress Enter to go back…")
    except EOFError:
        pass


def aur_names():
    """All AUR package names, cached for a day (the list is ~130k names)."""
    try:
        if time.time() - CACHE.stat().st_mtime < CACHE_MAX_AGE:
            return CACHE.read_text().split()
    except OSError:
        pass
    if not shutil.which("paru"):
        return []
    print("Fetching the AUR package list…")
    names = lines("paru", "-Slq", "aur")
    if names:
        CACHE.parent.mkdir(parents=True, exist_ok=True)
        CACHE.write_text("\n".join(names))
    return names


def du(path):
    out = lines("du", "-sh", str(path))
    return out[0].split()[0] if out else "?"


# ---------- preview ----------

def preview(key):
    repo, _, name = key.partition("/")
    if repo == "aur":
        subprocess.run(["paru", "-Si", "--aur", name])
    elif repo == "local":
        subprocess.run(["pacman", "-Qi", name])
    elif repo:
        subprocess.run(["pacman", "-Si", f"{repo}/{name}"])


SELF = f"{sys.executable} {os.path.abspath(__file__)}"
MULTI = {"multi": True, "bind": ["ctrl-a:select-all"]}


# ---------- pages ----------

def search():
    installed = set(lines("pacman", "-Qq"))
    items = []
    for l in lines("pacman", "-Sl"):
        repo, name, ver, *rest = l.split() + [""]
        items.append(f"{repo}/{name}\t{repo + '/':<10} {name:<40} {ver}{'  [installed]' if rest[0] else ''}")
    items += [f"aur/{n}\taur/       {n}{'  [installed]' if n in installed else ''}" for n in aur_names()]
    _, chosen = ui.fzf(items, "Install", keyed=True, rank=True, **MULTI,
                       header="Type to search · Tab: pick several · Enter: install",
                       preview=f"{SELF} --preview {{1}}", preview_window="right,50%,wrap")
    if not chosen:
        return ""
    names = [c.split("/", 1)[1] for c in chosen]
    aur = any(c.startswith("aur/") for c in chosen)
    cmd = ["paru", "-S", *names] if aur else ["sudo", "pacman", "-S", *names]
    ok = ui.run_interruptible(cmd).returncode == 0
    pause()
    return f"Installed {', '.join(names)}" if ok else "Nothing installed"


def remove(names, what="Removed"):
    # -Rns: also remove dependencies nothing else needs, and their config backups
    ok = ui.run_interruptible(["sudo", "pacman", "-Rns", *names]).returncode == 0
    pause()
    return f"{what} {', '.join(names[:5])}{'…' if len(names) > 5 else ''}" if ok else "Nothing removed"


def installed_page():
    foreign = {l.split()[0] for l in lines("pacman", "-Qm")}
    items = [f"local/{n}\t{n:<40} {v}{'  (AUR)' if n in foreign else ''}"
             for n, v in (l.split()[:2] for l in lines("pacman", "-Qe"))]
    _, chosen = ui.fzf(items, "Installed", keyed=True, rank=True, **MULTI,
                       header="Packages you installed yourself · Tab: pick · Enter: remove",
                       preview=f"{SELF} --preview {{1}}")
    return remove([c.split("/", 1)[1] for c in chosen]) if chosen else ""


def orphans_page():
    names = lines("pacman", "-Qdtq")
    if not names:
        return "No orphans: nothing installed as a dependency is unused"
    items = [f"local/{n}\t{n}" for n in names]
    _, chosen = ui.fzf(items, f"Orphans ({len(names)})", keyed=True, **MULTI,
                       header="Installed as dependencies, now unused · Ctrl-A: all · Enter: remove",
                       preview=f"{SELF} --preview {{1}}")
    return remove([c.split("/", 1)[1] for c in chosen], "Removed orphans") if chosen else ""


def history_page():
    events = []
    try:
        log = LOG.read_text(errors="replace").splitlines()[-4000:]
    except OSError:
        return "Can't read the pacman log"
    pat = re.compile(r"\[(\d{4}-\d\d-\d\dT\d\d:\d\d)[^\]]*\] \[ALPM\] (installed|upgraded|removed|downgraded) (\S+) \((.*)\)")
    for l in log:
        m = pat.match(l)
        if m:
            events.append(m.groups())
    items = [f"local/{name}\t{when.replace('T', ' ')}  {what:<10} {name:<36} {ver}"
             for when, what, name, ver in reversed(events)]
    ui.fzf(items, "History", keyed=True, rank=True, header="Newest first · Esc: back",
           preview=f"{SELF} --preview {{1}}")
    return ""


def cache_page():
    size = du(PKG_CACHE)
    has_paccache = bool(shutil.which("paccache"))
    items = []
    if has_paccache:
        items += ["keep3\tKeep the 3 newest versions of each package (paccache -rk3)",
                  "uninst\tRemove cached versions of packages you've uninstalled (paccache -ruk0)"]
    items += ["sc\tRemove everything except what's installed now (pacman -Sc)"]
    if not has_paccache:
        items += ["contrib\tInstall pacman-contrib (adds paccache for finer cleanup, and checkupdates)"]
    _, choice = ui.fzf(items, f"Cache ({size})", keyed=True,
                       header=f"{PKG_CACHE} is using {size} · Enter: run · Esc: back")
    if choice is None:
        return ""
    cmd = {"keep3": ["sudo", "paccache", "-rk3"], "uninst": ["sudo", "paccache", "-ruk0"],
           "sc": ["sudo", "pacman", "-Sc"], "contrib": ["sudo", "pacman", "-S", "pacman-contrib"]}[choice]
    ui.run_interruptible(cmd)
    pause()
    return f"Package cache is now {du(PKG_CACHE)}"


def flatpak_page():
    apps = [l.split("\t") for l in lines("flatpak", "list", "--app", "--columns=application,name,version")]
    if not apps:
        return "No Flatpak apps"
    items = [f"{a[0]}\t{(a[1] if len(a) > 1 else a[0]):<30} {a[2] if len(a) > 2 else ''}  ({a[0]})" for a in apps]
    _, chosen = ui.fzf(items, "Flatpak", keyed=True, **MULTI, header="Tab: pick · Enter: uninstall · Esc: back")
    if not chosen:
        return ""
    ok = ui.run_interruptible(["flatpak", "uninstall", *chosen]).returncode == 0
    pause()
    return f"Uninstalled {', '.join(chosen)}" if ok else "Nothing uninstalled"


# ---------- main ----------

def main():
    for tool in ("fzf", "pacman"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")
    status = ""
    while True:
        n_explicit, n_orphans = len(lines("pacman", "-Qeq")), len(lines("pacman", "-Qdtq"))
        rows = [("search", "Search & install…"),
                ("installed", f"Installed by you…          ({n_explicit})"),
                ("orphans", f"Orphans…                   ({n_orphans} unused dependencies)"),
                ("history", "History…                   (installs, upgrades, removals)"),
                ("cache", f"Package cache…             ({du(PKG_CACHE)})")]
        if shutil.which("flatpak"):
            rows.append(("flatpak", "Flatpak apps…"))
        header = "Enter: open · Esc: quit"
        if status:
            header = f"{status}\n{header}"
        _, choice = ui.fzf([f"{k}\t{v}" for k, v in rows], "Packages", keyed=True, header=header)
        if choice is None:
            return
        status = {"search": search, "installed": installed_page, "orphans": orphans_page,
                  "history": history_page, "cache": cache_page, "flatpak": flatpak_page}[choice]()


# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ["Search & install", "Installed by you", "Orphans", "History", "Package cache", "Flatpak apps"]

if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--preview"]:
            preview(sys.argv[2])
        else:
            main()
    except KeyboardInterrupt:
        print()
