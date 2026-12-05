#!/usr/bin/env python3
"""Drives: mount, unmount, unlock, eject, open in yazi.

Lists every partition you can mount, skipping system ones (/, /boot, /home,
swap...). Encrypted (LUKS) partitions are unlocked before mounting and locked
again after unmounting.

Keys:  Enter  = mount / unmount
       Ctrl-O = open in yazi (mounts first if needed)
       Ctrl-E = eject: unmount and power off (removable drives only)
"""
import json
import shutil
import subprocess
import sys
from functools import partial

import ui

SYSTEM_MOUNTS = ("/", "/boot", "/efi", "/home", "/var", "/usr", "/nix", "[SWAP]")
MOUNTED, UNMOUNTED, LOCKED = "●", "○", "🔒"


# ---------- helpers ----------

def udisks(*args):
    """Run udisksctl with stdout on the terminal so passphrase / polkit prompts
    stay visible. Only stderr is captured, for error messages.
    Returns (ok, error message)."""
    r = subprocess.run(["udisksctl", *args], stderr=subprocess.PIPE, text=True)
    err = r.stderr.strip().splitlines()
    return r.returncode == 0, (err[-1] if err else "")


def lsblk_field(path, field):
    out = subprocess.run(["lsblk", "-nro", field, path], capture_output=True, text=True).stdout
    return [l for l in out.splitlines() if l]


def mountpoint(path):
    """Where path is mounted, or None. Uses findmnt rather than `lsblk -r`,
    which escapes spaces in mountpoints as \\x20."""
    out = subprocess.run(["findmnt", "-nfo", "TARGET", "-S", path],
                         capture_output=True, text=True).stdout.strip()
    return out or None


notify = partial(ui.notify, "Drives", "drive-removable-media")


def is_system(mounts):
    """True if any mountpoint is (or is under) a system path like /boot or /var."""
    for m in mounts:
        for s in SYSTEM_MOUNTS:
            if m == s or (s != "/" and m.startswith(s + "/")):
                return True
    return False


# ---------- discovery ----------

def drives():
    """Return a list of dicts describing mountable devices."""
    out = subprocess.run(
        ["lsblk", "-J", "-o", "NAME,PATH,TYPE,SIZE,FSTYPE,LABEL,MOUNTPOINTS,RM,HOTPLUG,MODEL"],
        capture_output=True, text=True).stdout
    found = []

    def walk(dev, disk, parent):
        mounts = [m for m in dev.get("mountpoints") or [] if m]
        children = dev.get("children") or []
        fs = dev.get("fstype")
        if fs == "crypto_LUKS" and children:
            pass  # already unlocked: the child shows up instead
        elif fs and fs != "swap" and not is_system(mounts) and dev["type"] in ("part", "crypt", "disk"):
            found.append({
                "path": dev["path"],
                "size": dev["size"],
                "fstype": fs,
                "name": dev.get("label") or " ".join(filter(None, [dev["name"], disk.get("model")])),
                "mounts": mounts,
                "locked": fs == "crypto_LUKS",
                "luks_parent": parent["path"] if dev["type"] == "crypt" else None,
                "disk": disk["path"],
                "removable": bool(disk.get("rm") or disk.get("hotplug")),
            })
        for child in children:
            walk(child, disk, dev)

    for disk in json.loads(out)["blockdevices"]:
        if not disk["name"].startswith(("zram", "loop")):
            walk(disk, disk, disk)
    return found


# ---------- actions ----------

def mount(d):
    """Mount d (unlocking first if needed). Returns (mountpoint or None, message)."""
    path = d["path"]
    if d["locked"]:
        print(f"Unlocking {d['name']} ({path})")
        ok, err = udisks("unlock", "-b", path)
        if not ok:
            return None, f"Unlock failed: {err}"
        # the unlocked device is the crypt child of the LUKS partition
        rows = [l.split() for l in lsblk_field(path, "PATH,TYPE")]
        crypt = [r[0] for r in rows if len(r) == 2 and r[1] == "crypt"]
        if not crypt:
            return None, "Unlocked, but couldn't find the decrypted device"
        path = crypt[0]
    ok, err = udisks("mount", "-b", path)
    if not ok:
        return None, f"Mount failed: {err}"
    mp = mountpoint(path)
    return mp, f"Mounted {d['name']} at {mp}"


def unmount(d):
    ok, err = udisks("unmount", "-b", d["path"])
    if not ok:
        return False, f"Unmount failed: {err}"
    msg = f"Unmounted {d['name']}"
    if d["luks_parent"]:
        udisks("lock", "-b", d["luks_parent"])
        msg += " and locked it"
    return True, msg


def eject(d):
    if not d["removable"]:
        return "Not a removable drive, won't power it off."
    for other in drives():  # unmount (and lock) every partition on the same disk
        if other["disk"] != d["disk"]:
            continue
        if other["mounts"]:
            ok, msg = unmount(other)
            if not ok:
                return msg
        elif other["luks_parent"]:  # unlocked but not mounted: still holds the disk
            ok, err = udisks("lock", "-b", other["luks_parent"])
            if not ok:
                return f"Lock failed: {err}"
    ok, err = udisks("power-off", "-b", d["disk"])
    return f"Safe to remove {d['name']}" if ok else f"Power off failed: {err}"


def open_in_yazi(d):
    mp = d["mounts"][0] if d["mounts"] else None
    if not mp:
        mp, msg = mount(d)
        if not mp:
            return msg
    ui.run_interruptible(["yazi", mp])  # in rofi mode this opens a kitty window
    return f"Opened {mp}"


# ---------- fzf ----------

def pick(devs, status):
    items = []
    for d in devs:
        icon = LOCKED if d["locked"] else MOUNTED if d["mounts"] else UNMOUNTED
        where = f"→ {d['mounts'][0]}" if d["mounts"] else ""
        items.append(f"{d['path']}\t{icon} {d['name'][:40]:<40} {d['size']:>7}  {d['fstype']:<11} {where}")

    preview = ("lsblk -o NAME,SIZE,FSTYPE,LABEL,UUID,MOUNTPOINTS {1}; "
               "mp=$(findmnt -nfo TARGET -S {1}); "
               "[ -n \"$mp\" ] && echo && df -h --output=size,used,avail,pcent \"$mp\"")
    header = "Enter: mount/unmount · Ctrl-O: open in yazi · Ctrl-E: eject"
    if status:
        header = f"{status}\n{header}"
    key, path = ui.fzf(items, "Drives", header=header, preview=preview,
                       preview_window="down,40%,wrap", expect="ctrl-o,ctrl-e", keyed=True)
    return key, next((d for d in devs if d["path"] == path), None)


# ---------- main ----------

def main():
    for tool in ("fzf", "udisksctl", "lsblk"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")

    status = ""
    while True:
        devs = drives()
        if not devs:
            sys.exit("No mountable drives found.")
        key, d = pick(devs, status)
        if d is None:
            return

        if key == "ctrl-o":
            status = open_in_yazi(d)
        elif key == "ctrl-e":
            status = eject(d)
            notify("Drive ejected" if status.startswith("Safe") else "Eject failed", status)
        elif d["mounts"]:
            ok, status = unmount(d)
            notify("Drive unmounted" if ok else "Unmount failed", status)
        else:
            mp, status = mount(d)
            notify("Drive mounted" if mp else "Mount failed", status)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
