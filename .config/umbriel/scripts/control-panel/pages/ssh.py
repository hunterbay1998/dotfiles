#!/usr/bin/env python3
"""SSH: connect to your hosts, save new ones, share your key, run an SSH server.

Hosts come from ~/.ssh/config plus any you've connected to before
(~/.ssh/known_hosts). The SSH server row lets other machines log in to this
laptop; turning it on also opens port 22 in the firewall (ufw). Both ask for
your sudo password.

Keys:  Enter  = connect
       Ctrl-K = send my key to the host (so it stops asking for a password)
       Ctrl-D = remove a saved host from ~/.ssh/config
"""
import os
import re
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import ui

SSH_DIR = Path.home() / ".ssh"
CONFIG = SSH_DIR / "config"
KNOWN = SSH_DIR / "known_hosts"


# ---------- hosts ----------

def config_hosts():
    """alias -> {HostName, User, Port, ...} from ~/.ssh/config (patterns like * skipped)."""
    hosts, current = {}, []
    try:
        lines = CONFIG.read_text().splitlines()
    except OSError:
        return hosts
    for line in lines:
        parts = line.strip().split(None, 1)
        if len(parts) < 2 or parts[0].startswith("#"):
            continue
        key, value = parts[0].lower(), parts[1].strip()
        if key in ("host", "match"):
            current = [a for a in value.split() if not any(c in a for c in "*?!")] if key == "host" else []
            for a in current:
                hosts.setdefault(a, {})
        else:
            for a in current:
                hosts[a].setdefault(parts[0], value)
    return hosts


def known_hosts():
    """Plain (unhashed) host names and IPs from known_hosts."""
    out = []
    try:
        for line in KNOWN.read_text().splitlines():
            first = line.split(None, 1)[0] if line.strip() else ""
            if first and not first.startswith(("|", "#", "@")):
                for h in first.split(","):
                    h = re.sub(r"^\[(.*)\]:\d+$", r"\1", h)
                    if h not in out:
                        out.append(h)
    except OSError:
        pass
    return out


def all_hosts():
    """[(name, detail, saved)]: saved hosts first, then other known ones."""
    cfg = config_hosts()
    covered = set(cfg) | {v.get("HostName") for v in cfg.values()}
    rows = []
    for alias, v in cfg.items():
        target = v.get("HostName", alias)
        user = f"{v['User']}@" if v.get("User") else ""
        port = f":{v['Port']}" if v.get("Port") and v["Port"] != "22" else ""
        rows.append((alias, f"{user}{target}{port}", True))
    rows += [(h, "connected before", False) for h in known_hosts() if h not in covered]
    return rows


# ---------- keys ----------

def key_files():
    return sorted(p for p in SSH_DIR.glob("id_*.pub"))


def fingerprint(pub):
    r = subprocess.run(["ssh-keygen", "-lf", str(pub)], capture_output=True, text=True)
    return r.stdout.strip()


# ---------- server ----------

def sshd_on():
    return subprocess.run(["systemctl", "is-active", "-q", "sshd"]).returncode == 0


def my_ips():
    out = subprocess.run(["ip", "-4", "-br", "addr"], capture_output=True, text=True).stdout
    return [a.split("/")[0] for l in out.splitlines() for a in l.split()[2:]
            if not l.startswith("lo")]


# ---------- preview ----------

def preview(key):
    if key == "__key":
        pubs = key_files()
        if not pubs:
            print("No SSH key yet. Enter makes one (ed25519).")
        for p in pubs:
            print(f"{p.name}\n  {fingerprint(p)}\n")
        print("Enter: copy your public key, show it, or make a new key.")
    elif key == "__server":
        print(f"SSH server (sshd) is {'on' if sshd_on() else 'off'}.\n")
        print("When it's on, other machines can log in to this laptop with:")
        for ip in my_ips():
            print(f"  ssh {os.environ.get('USER', 'you')}@{ip}")
        print("\nTurning it on also allows SSH through the firewall (ufw);\nturning it off removes that rule again.")
    elif key == "__new":
        print("Connect to a host you haven't saved, e.g.\n  pi@192.168.1.50\n  server.lan\n\n"
              "You can save it afterwards.")
    else:
        v = config_hosts().get(key)
        if v:
            print(f"Host {key}")
            for k, val in v.items():
                print(f"    {k} {val}")
        else:
            print(f"{key}\n\nNot in ~/.ssh/config yet (Enter connects; you can save it).")


# ---------- actions ----------

def connect(target):
    print(f"Connecting to {target}… (exit or Ctrl-D to come back)\n")
    r = ui.run_interruptible(["ssh", target])
    return f"Disconnected from {target}" if r.returncode in (0, 130) else f"ssh exited with {r.returncode}"


def save_host(default_host=""):
    try:
        host = input(f"Host name or IP{f' [{default_host}]' if default_host else ''}: ").strip() or default_host
        if not host:
            return ""
        user, _, host = host.rpartition("@") if "@" in host else ("", "", host)
        alias = input(f"Short name to use [{host.split('.')[0]}]: ").strip() or host.split(".")[0]
        user = input(f"User [{user or os.environ.get('USER', '')}]: ").strip() or user or os.environ.get("USER", "")
        port = input("Port [22]: ").strip() or "22"
    except EOFError:
        return ""
    if not re.fullmatch(r"[\w.-]+", alias) or not port.isdigit():
        return "That name or port doesn't look right, nothing saved"
    if alias in config_hosts():
        return f"{alias} is already saved"
    SSH_DIR.mkdir(mode=0o700, exist_ok=True)
    block = f"\nHost {alias}\n    HostName {host}\n    User {user}\n" + (f"    Port {port}\n" if port != "22" else "")
    existing = CONFIG.read_text() if CONFIG.exists() else ""
    CONFIG.write_text(existing.rstrip("\n") + ("\n" if existing else "") + block)
    CONFIG.chmod(0o600)
    return f"Saved {alias} (ssh {alias})"


def remove_host(alias):
    lines = CONFIG.read_text().split("\n")
    out, skipping = [], False
    for line in lines:
        words = line.strip().split()
        if words and words[0].lower() in ("host", "match"):
            skipping = words[0].lower() == "host" and words[1:] == [alias]
        if not skipping:
            out.append(line)
    CONFIG.write_text("\n".join(out).rstrip("\n") + "\n")
    return f"Removed {alias} from ~/.ssh/config"


def send_key(target):
    if not key_files():
        return "You don't have an SSH key yet (make one from 'My SSH key')"
    print(f"Copying your public key to {target}; it'll ask for that machine's password once.\n")
    ok = ui.run_interruptible(["ssh-copy-id", target]).returncode == 0
    return f"Key copied: {target} won't ask for a password now" if ok else "Couldn't copy the key"


def key_menu():
    pubs = key_files()
    items = [f"copy|{p}\t  Copy {p.name} to the clipboard" for p in pubs]
    items += [f"show|{p}\t  Show {p.name}" for p in pubs]
    items += ["new|\t  Make a new key (ed25519)"]
    _, choice = ui.fzf(items, "SSH key", keyed=True, header="Enter: select · Esc: back")
    if choice is None:
        return ""
    action, path = choice.split("|", 1)
    if action == "copy":
        if not shutil.which("wl-copy"):
            return "wl-copy not found (install wl-clipboard)"
        subprocess.run(["wl-copy"], input=Path(path).read_text().strip(), text=True)
        return "Public key copied (safe to paste into GitHub, servers…)"
    if action == "show":
        print("\n" + Path(path).read_text())
        input("Press Enter to go back…")
        return ""
    target = SSH_DIR / "id_ed25519"
    if target.exists():
        target = SSH_DIR / f"id_ed25519_{os.uname().nodename}"
    if target.exists():
        return f"{target.name} already exists"
    ok = ui.run_interruptible(["ssh-keygen", "-t", "ed25519", "-f", str(target),
                               "-C", f"{os.environ.get('USER', '')}@{os.uname().nodename}"]).returncode == 0
    return f"Made {target.name}" if ok else "ssh-keygen failed"


def toggle_server():
    on = sshd_on()
    if on:
        if not ui.confirm("Turn the SSH server off?", "Yes, stop it and close port 22"):
            return ""
        ok = ui.run_interruptible(["sudo", "systemctl", "disable", "--now", "sshd"]).returncode == 0
        if shutil.which("ufw"):
            ui.run_interruptible(["sudo", "ufw", "delete", "allow", "SSH"], stdout=subprocess.DEVNULL)
        return "SSH server off" if ok else "Couldn't stop sshd"
    if not ui.confirm("Turn the SSH server on?", "Yes, let other machines log in to this laptop"):
        return ""
    ok = ui.run_interruptible(["sudo", "systemctl", "enable", "--now", "sshd"]).returncode == 0
    if ok and shutil.which("ufw"):
        ui.run_interruptible(["sudo", "ufw", "allow", "SSH"], stdout=subprocess.DEVNULL)
    return f"SSH server on: ssh {os.environ.get('USER', '')}@{(my_ips() or ['this-laptop'])[0]}" if ok else "Couldn't start sshd"


# ---------- main ----------

def main():
    if not shutil.which("ssh"):
        sys.exit("ssh not found (install openssh)")
    status = ""
    while True:
        hosts = all_hosts()
        width = max((len(h) for h, _, _ in hosts), default=8) + 2
        items = [f"{h}\t{'●' if saved else ' '} {h:<{width}} {detail}" for h, detail, saved in hosts]
        pubs = key_files()
        items += ["__new\t  Connect to another host…", "__add\t  Save a host…",
                  f"__key\t  My SSH key → {pubs[0].name if pubs else 'none yet'}",
                  f"__server\t  SSH server on this laptop → {'on' if sshd_on() else 'off'}"]
        header = "Enter: connect · Ctrl-K: send my key · Ctrl-D: remove saved host"
        if status:
            header = f"{status}\n{header}"
        key, choice = ui.fzf(items, "SSH", keyed=True, header=header, expect="ctrl-k,ctrl-d",
                             preview=f"{shlex.quote(sys.executable)} {shlex.quote(__file__)} --preview {{1}}")
        if choice is None:
            return
        status = ""
        saved = {h for h, _, s in hosts if s}
        if choice == "__new":
            try:
                target = input("Connect to (user@host): ").strip()
            except EOFError:
                continue
            if target:
                status = connect(target)
                if ui.confirm(f"Save {target}?", "Yes, save it to ~/.ssh/config"):
                    status = save_host(target)
        elif choice == "__add":
            status = save_host()
        elif choice == "__key":
            status = key_menu()
        elif choice == "__server":
            status = toggle_server()
        elif key == "ctrl-k":
            status = send_key(choice)
        elif key == "ctrl-d":
            if choice not in saved:
                status = f"{choice} isn't saved in ~/.ssh/config"
            elif ui.confirm(f"Remove {choice}?", "Yes, remove it from ~/.ssh/config"):
                status = remove_host(choice)
        else:
            status = connect(choice)


# One-word name in the control menu (Super+S)
TITLE = "SSH"

# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Connect to another host', 'Save a host', 'My SSH key', 'SSH server']


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--preview"]:
            preview(sys.argv[2])
        else:
            main()
    except KeyboardInterrupt:
        print()
