#!/usr/bin/env python3
"""Ventoy: update Ventoy on your USB stick to the newest release.

Finds a USB stick with a partition labelled "Ventoy", fetches the newest
Ventoy for Linux from GitHub, checks it against the release's sha256.txt, and
runs Ventoy's own updater (Ventoy2Disk.sh -u) on the stick. Updating keeps your
ISOs: only Ventoy's boot files change. Ventoy's updater shows the version on the
stick and asks before it writes anything; it needs your sudo password.

Downloads are kept in ~/.cache/control/ventoy (only the newest version).

Keys:  Enter = select   Esc = quit
"""
import hashlib
import json
import os
import re
import shutil
import subprocess
import sys
import tarfile
import urllib.request
from pathlib import Path

import ui

LATEST_PAGE = "https://github.com/ventoy/Ventoy/releases/latest"
API = "https://api.github.com/repos/ventoy/Ventoy/releases/latest"
DOWNLOAD = "https://github.com/ventoy/Ventoy/releases/download/v{tag}/{name}"
CACHE = Path(os.environ.get("XDG_CACHE_HOME", Path.home() / ".cache")) / "control" / "ventoy"
UA = {"User-Agent": "control-panel-ventoy"}


# ---------- the stick ----------

def sticks():
    """[{disk, model, size, parts: [paths], mounted: [paths]}] for USB disks with a Ventoy partition."""
    r = subprocess.run(["lsblk", "-J", "-o", "NAME,PATH,TYPE,TRAN,SIZE,MODEL,LABEL,MOUNTPOINTS"],
                       capture_output=True, text=True)
    try:
        disks = json.loads(r.stdout)["blockdevices"]
    except (ValueError, KeyError):
        return []
    out = []
    for d in disks:
        parts = d.get("children") or []
        if d.get("type") != "disk" or d.get("tran") != "usb":
            continue
        if not any(p.get("label") == "Ventoy" for p in parts):
            continue
        out.append({"disk": d["path"], "model": (d.get("model") or "USB stick").strip(),
                    "size": d.get("size", "?"), "parts": [p["path"] for p in parts],
                    "mounted": [p["path"] for p in parts if any(p.get("mountpoints") or [])]})
    return out


def unmount(stick):
    """Unmount every mounted partition on the stick (Ventoy won't update a mounted disk)."""
    for part in stick["mounted"]:
        r = subprocess.run(["udisksctl", "unmount", "-b", part], capture_output=True, text=True)
        if r.returncode != 0:
            return f"Couldn't unmount {part}: {r.stderr.strip().splitlines()[-1:] or ['in use?']}"
    return ""


# ---------- the release ----------

def fetch(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()


def latest_tag():
    """'1.1.05' from GitHub, or None if it can't be reached. The releases/latest page
    redirects to .../tag/v1.1.05, which isn't rate-limited like the API is."""
    try:
        req = urllib.request.Request(LATEST_PAGE, headers=UA, method="HEAD")
        with urllib.request.urlopen(req, timeout=30) as r:
            m = re.search(r"/tag/v?([^/?#]+)$", r.geturl())
        if m:
            return m[1]
    except OSError:
        pass
    try:
        return json.loads(fetch(API))["tag_name"].removeprefix("v")
    except (OSError, ValueError, KeyError):
        return None


def tool_dir(tag):
    return CACHE / f"ventoy-{tag}"


def download(tag):
    """Download, verify and unpack Ventoy <tag>. Returns (folder or None, message)."""
    folder = tool_dir(tag)
    if (folder / "Ventoy2Disk.sh").is_file():
        return folder, f"Ventoy {tag} already downloaded"
    name = f"ventoy-{tag}-linux.tar.gz"
    print(f"Downloading {name}…")
    try:
        data = fetch(DOWNLOAD.format(tag=tag, name=name))
        sums = fetch(DOWNLOAD.format(tag=tag, name="sha256.txt")).decode()
    except OSError as e:
        return None, f"Download failed: {e}"
    expected = next((l.split()[0] for l in sums.splitlines() if l.strip().endswith(name)), None)
    if not expected:
        return None, f"sha256.txt has no checksum for {name}, not using it"
    actual = hashlib.sha256(data).hexdigest()
    if actual != expected:
        return None, f"Checksum mismatch for {name}: expected {expected[:16]}…, got {actual[:16]}…"
    print("Checksum OK.")
    CACHE.mkdir(parents=True, exist_ok=True)
    archive = CACHE / name
    archive.write_bytes(data)
    try:
        with tarfile.open(archive) as tar:
            tar.extractall(CACHE, filter="data")
    except (OSError, tarfile.TarError) as e:
        return None, f"Couldn't unpack {name}: {e}"
    finally:
        archive.unlink(missing_ok=True)
    if not (folder / "Ventoy2Disk.sh").is_file():
        return None, f"{name} doesn't contain ventoy-{tag}/Ventoy2Disk.sh"
    for old in CACHE.glob("ventoy-*"):  # keep only the newest version
        if old.is_dir() and old != folder:
            shutil.rmtree(old, ignore_errors=True)
    return folder, f"Ventoy {tag} downloaded and verified"


def cached_tag():
    versions = [p.name.removeprefix("ventoy-") for p in CACHE.glob("ventoy-*")
                if (p / "Ventoy2Disk.sh").is_file()]
    return max(versions, key=lambda v: [int(x) for x in re.findall(r"\d+", v)], default=None)


# ---------- actions ----------

def update(stick, tag):
    if not ui.confirm(f"Update Ventoy on {stick['disk']} ({stick['model']}, {stick['size']}) to {tag}?",
                      "Yes, update it (my ISOs are kept)"):
        return ""
    folder, msg = download(tag)
    if not folder:
        return msg
    err = unmount(stick)
    if err:
        return err
    print(f"\nRunning Ventoy2Disk.sh -u {stick['disk']} (it shows the version on the stick and asks first)\n")
    # Ventoy2Disk.sh has to run from its own folder
    ok = ui.run_interruptible(["sudo", "./Ventoy2Disk.sh", "-u", stick["disk"]],
                              cwd=folder).returncode == 0
    ui.notify("Ventoy", "drive-removable-media", "Ventoy updated" if ok else "Ventoy update failed",
              f"{stick['model']} ({stick['disk']})")
    return f"Ventoy on {stick['disk']} is now {tag}" if ok else "Ventoy2Disk.sh didn't finish (see above)"


def show_version(stick, tag):
    folder, msg = download(tag)
    if not folder:
        return msg
    print("Ventoy needs sudo to read the stick.\n")
    ui.run_interruptible(["sudo", "./Ventoy2Disk.sh", "-l", stick["disk"]], cwd=folder)
    input("\nPress Enter to go back…")
    return ""


# ---------- main ----------

def main():
    for tool in ("fzf", "lsblk", "udisksctl", "sudo"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")
    print("Checking GitHub for the newest Ventoy…")
    tag = latest_tag() or cached_tag()
    if not tag:
        sys.exit("Couldn't reach GitHub, and no Ventoy is downloaded yet.")
    status = ""
    while True:
        found = sticks()
        if not found:
            sys.exit("No Ventoy USB stick found. Plug it in and try again.")
        rows = [f"{s['disk']}|update\tUpdate Ventoy on {s['disk']}  ({s['model']}, {s['size']})"
                for s in found]
        rows += [f"{s['disk']}|version\tShow the Ventoy version on {s['disk']} (needs sudo)" for s in found]
        header = f"Newest Ventoy: {tag}\nEnter: select · Esc: quit"
        if status:
            header = f"{status}\n{header}"
        _, choice = ui.fzf(rows, "Ventoy", keyed=True, header=header)
        if choice is None:
            return
        disk, _, action = choice.partition("|")
        stick = next((s for s in found if s["disk"] == disk), None)
        if not stick:
            status = f"{disk} was unplugged"
            continue
        status = update(stick, tag) if action == "update" else show_version(stick, tag)


# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ["Update Ventoy", "Show the Ventoy version"]

if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
