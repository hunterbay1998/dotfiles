#!/usr/bin/env python3
"""Samba: mount network shares (Windows/NAS), and share folders from this laptop.

Mounting uses mount.cifs with sudo; it asks for the share's password itself.
Shares are mounted under ~/Network/<server>/<share> and open in yazi.
Sharing a folder writes /etc/samba/smb.conf, starts the Samba server and
opens it in the firewall (ufw), each step asking first.

Keys:  Enter  = open / mount / select
       Ctrl-U = unmount
       Ctrl-D = forget a saved server / stop sharing a folder
"""
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

import ui

MOUNT_ROOT = Path.home() / "Network"
STATE = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "control" / "samba.json"
SMB_CONF = Path("/etc/samba/smb.conf")
USER = os.environ.get("USER", "")
GLOBAL = """[global]
   # written by samba.py (control panel)
   workgroup = WORKGROUP
   server string = %h
   server role = standalone server
   map to guest = never
   disable netbios = no
"""


def sh(*cmd, timeout=10):
    try:
        r = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        return r.returncode, r.stdout
    except (OSError, subprocess.TimeoutExpired):
        return 1, ""


# ---------- saved servers ----------

def load():
    try:
        return json.loads(STATE.read_text())
    except (OSError, ValueError):
        return {"servers": []}


def save(state):
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(state, indent=2))


def remember(server):
    s = load()
    s["servers"] = [server] + [x for x in s["servers"] if x != server]
    save(s)


# ---------- mounted shares ----------

def mounts():
    """[(target, source)] for mounted SMB shares."""
    _, out = sh("findmnt", "-J", "-t", "cifs,smb3", "-o", "TARGET,SOURCE")
    try:
        return [(f["target"], f["source"]) for f in json.loads(out or "{}").get("filesystems", [])]
    except ValueError:
        return []


def list_shares(server):
    """Share names on server, asking anonymously. None if the server won't say."""
    rc, out = sh("smbclient", "-L", f"//{server}", "-N", "-g", timeout=15)
    if rc != 0:
        return None
    return [l.split("|")[1] for l in out.splitlines() if l.startswith("Disk|") and not l.split("|")[1].endswith("$")]


def find_servers():
    """SMB servers answering on this network (NetBIOS broadcast)."""
    _, out = sh("nmblookup", "-S", "*", timeout=8)
    names = []
    for line in out.splitlines():
        m = re.match(r"\s+(\S+)\s+<20>", line)  # <20> = file server
        if m and m[1] not in names:
            names.append(m[1])
    return names


def mount(server, share):
    point = MOUNT_ROOT / server / share
    point.mkdir(parents=True, exist_ok=True)
    try:
        user = input(f"User for //{server}/{share} [{USER}, or 'guest']: ").strip() or USER
    except EOFError:
        return ""
    opts = f"uid={os.getuid()},gid={os.getgid()},iocharset=utf8,file_mode=0644,dir_mode=0755"
    opts += ",guest" if user == "guest" else f",username={user}"
    print("sudo may ask for your password first, then mount.cifs asks for the share's password.")
    ok = ui.run_interruptible(["sudo", "mount", "-t", "cifs", f"//{server}/{share}", str(point),
                               "-o", opts]).returncode == 0
    if not ok:
        try:
            point.rmdir()
        except OSError:
            pass
        return f"Couldn't mount //{server}/{share}"
    remember(server)
    return f"Mounted at {point}"


def unmount(target):
    ok = ui.run_interruptible(["sudo", "umount", target]).returncode == 0
    if ok:
        try:
            Path(target).rmdir()
            Path(target).parent.rmdir()  # ~/Network/<server> if it's now empty
        except OSError:
            pass
    return f"Unmounted {target}" if ok else f"Couldn't unmount {target} (still in use?)"


def open_dir(path):
    if shutil.which("yazi"):
        ui.run_interruptible(["yazi", path])
        return ""
    return f"Mounted at {path}"


# ---------- sharing from this laptop ----------

def conf_text():
    try:
        return SMB_CONF.read_text()
    except OSError:
        return ""


def my_shares():
    """{name: path} from smb.conf, excluding [global], [homes], [printers]."""
    shares, name = {}, None
    for line in conf_text().splitlines():
        m = re.match(r"\s*\[([^\]]+)\]", line)
        if m:
            name = m[1] if m[1].lower() not in ("global", "homes", "printers", "print$") else None
            continue
        m = re.match(r"\s*path\s*=\s*(.+)", line)
        if name and m:
            shares[name] = m[1].strip()
    return shares


def sudo_write(path, text):
    return ui.run_interruptible(["sudo", "tee", str(path)], input=text, text=True,
                                stdout=subprocess.DEVNULL).returncode == 0


def smb_on():
    return subprocess.run(["systemctl", "is-active", "-q", "smb"]).returncode == 0


def share_folder():
    # pick a folder in your home (two levels deep)
    dirs = sorted(p for p in Path.home().glob("*/") if not p.name.startswith("."))
    dirs += sorted(p for d in list(dirs) for p in d.glob("*/") if not p.name.startswith("."))
    items = [f"{p}\t{p.relative_to(Path.home())}" for p in sorted(set(dirs), key=lambda p: str(p).lower())]
    _, folder = ui.fzf(items, "Share which folder?", keyed=True, header="Type to search · Esc: back")
    if folder is None:
        return ""
    name = re.sub(r"[^\w-]", "", Path(folder).name) or "share"
    if not ui.confirm(f"Share {folder} as '{name}'?",
                      f"Yes: only you ({USER}) can open it, with a Samba password"):
        return ""
    text = conf_text() or GLOBAL
    text = text.rstrip("\n") + f"\n\n[{name}]\n   path = {folder}\n   valid users = {USER}\n   read only = no\n"
    if not sudo_write(SMB_CONF, text):
        return "Couldn't write smb.conf"
    has_user = subprocess.run(["sudo", "-n", "pdbedit", "-L", "-u", USER], capture_output=True).returncode == 0
    if not has_user:
        print(f"\nSet a Samba password for {USER} (other machines will use it to connect):")
        if ui.run_interruptible(["sudo", "smbpasswd", "-a", USER]).returncode != 0:
            return "Share written, but setting the Samba password failed"
    ui.run_interruptible(["sudo", "systemctl", "enable", "--now", "smb"])
    if shutil.which("ufw"):
        ui.run_interruptible(["sudo", "ufw", "allow", "CIFS"], stdout=subprocess.DEVNULL)
    _, ips = sh("ip", "-4", "-br", "addr")
    ip = next((a.split("/")[0] for l in ips.splitlines() if not l.startswith("lo") for a in l.split()[2:]), "this-laptop")
    return f"Sharing {folder} as \\\\{ip}\\{name}  (smb://{ip}/{name})"


def stop_sharing(name):
    if not ui.confirm(f"Stop sharing '{name}'?", "Yes, remove it from smb.conf"):
        return ""
    out, skip = [], False
    for line in conf_text().splitlines():
        m = re.match(r"\s*\[([^\]]+)\]", line)
        if m:
            skip = m[1] == name
        if not skip:
            out.append(line)
    if not sudo_write(SMB_CONF, "\n".join(out).rstrip("\n") + "\n"):
        return "Couldn't write smb.conf"
    if not my_shares():  # nothing left to share: stop the server and close the firewall
        ui.run_interruptible(["sudo", "systemctl", "disable", "--now", "smb"])
        if shutil.which("ufw"):
            ui.run_interruptible(["sudo", "ufw", "delete", "allow", "CIFS"], stdout=subprocess.DEVNULL)
        return f"Stopped sharing '{name}'; nothing else is shared, so the Samba server is off"
    ui.run_interruptible(["sudo", "systemctl", "reload", "smb"])
    return f"Stopped sharing '{name}'"


# ---------- preview ----------

def preview(key):
    if key.startswith("mnt|"):
        target = key[4:]
        print(f"Mounted: {target}\n")
        subprocess.run(["df", "-h", "--output=size,used,avail,pcent", target])
        print("\nEnter: open in yazi · Ctrl-U: unmount")
    elif key.startswith("srv|"):
        print(f"{key[4:]}\n\nEnter lists its shares to mount.\nCtrl-D forgets it.")
    elif key.startswith("shr|"):
        name = key[4:]
        print(f"Shared from this laptop as '{name}'\n  {my_shares().get(name, '?')}\n\n"
              f"Samba server is {'on' if smb_on() else 'off'}.\nCtrl-D stops sharing it.")
    elif key == "__connect":
        print("Type a server name or IP, e.g.\n  nas.lan\n  192.168.1.20")
    elif key == "__find":
        print("Ask the network which machines share files (NetBIOS).\n"
              "Some NAS boxes only answer to their name or IP; use Connect for those.")
    elif key == "__share":
        print("Share a folder in your home so other computers can open it.\n"
              "Only you can connect, with a separate Samba password.")


# ---------- main ----------

def pick_share(server):
    print(f"Asking {server} for its shares…")
    shares = list_shares(server)
    if shares is None:
        try:
            name = input(f"{server} didn't list its shares (it may need a login).\nShare name to mount: ").strip()
        except EOFError:
            return ""
        return mount(server, name) if name else ""
    if not shares:
        return f"{server} has no shared folders"
    _, share = ui.fzf([f"{s}\t{s}" for s in shares], f"//{server}", keyed=True,
                      header="Enter: mount · Esc: back")
    return mount(server, share) if share else ""


def main():
    for tool in ("fzf", "smbclient"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found (install samba / smbclient)")
    if not shutil.which("mount.cifs"):
        sys.exit("mount.cifs not found (install cifs-utils)")
    status = ""
    while True:
        items = [f"mnt|{t}\t● {t.replace(str(Path.home()), '~')}  ({s})" for t, s in mounts()]
        items += [f"srv|{s}\t  {s}" for s in load()["servers"]]
        items += ["__connect\t  Connect to a server…", "__find\t  Find servers on this network…"]
        items += [f"shr|{n}\t⇪ Sharing '{n}' → {p}" for n, p in my_shares().items()]
        items += ["__share\t  Share a folder from this laptop…"]
        header = "Enter: open/mount · Ctrl-U: unmount · Ctrl-D: forget/stop sharing"
        if status:
            header = f"{status}\n{header}"
        key, choice = ui.fzf(items, "Samba", keyed=True, header=header, expect="ctrl-u,ctrl-d",
                             preview=f"{sys.executable} {__file__} --preview {{1}}")
        if choice is None:
            return
        status = ""
        kind, _, value = choice.partition("|")
        if kind == "mnt":
            status = unmount(value) if key == "ctrl-u" else open_dir(value)
        elif kind == "srv":
            if key == "ctrl-d":
                s = load()
                s["servers"] = [x for x in s["servers"] if x != value]
                save(s)
                status = f"Forgot {value}"
            else:
                status = pick_share(value)
        elif kind == "shr":
            status = stop_sharing(value) if key == "ctrl-d" else f"'{value}' is shared from {my_shares().get(value)}"
        elif choice == "__connect":
            try:
                server = input("Server name or IP: ").strip().removeprefix("smb://").strip("/\\")
            except EOFError:
                continue
            if server:
                status = pick_share(server)
        elif choice == "__find":
            print("Looking for file servers…")
            found = find_servers()
            if not found:
                status = "No servers answered (try Connect with its name or IP)"
                continue
            _, server = ui.fzf([f"{s}\t{s}" for s in found], "Servers", keyed=True,
                               header="Enter: list shares · Esc: back")
            if server:
                status = pick_share(server)
        elif choice == "__share":
            status = share_folder()


# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Connect to a server', 'Find servers', 'Share a folder']


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--preview"]:
            preview(sys.argv[2])
        else:
            main()
    except KeyboardInterrupt:
        print()
