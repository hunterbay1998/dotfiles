#!/usr/bin/env python3
"""System info: CPU, GPU, memory, disks, network, temperatures.

Highlight a section to see its details in the preview. Enter copies that
section to the clipboard (handy for pasting into a bug report or forum post).

Keys:  Enter = copy section   Esc = quit
"""
import json
import os
import platform
import shutil
import subprocess
import sys
import time
from pathlib import Path

import ui

SECTIONS = {"overview": "Overview", "cpu": "CPU", "gpu": "Graphics", "memory": "Memory",
            "disks": "Disks", "network": "Network", "temps": "Temperatures"}


def sh(*cmd):
    try:
        return subprocess.run(cmd, capture_output=True, text=True, timeout=3).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return ""


def read(path):
    try:
        return Path(path).read_text().strip()
    except OSError:
        return ""


def gib(kb):
    return f"{kb / 1024 / 1024:.1f} GiB"


def uptime():
    secs = float(read("/proc/uptime").split()[0] or 0)
    d, rem = divmod(int(secs), 86400)
    h, m = divmod(rem // 60, 60)
    return (f"{d}d " if d else "") + f"{h}h {m}m"


# ---------- sections ----------

def overview():
    osr = dict(l.split("=", 1) for l in read("/etc/os-release").splitlines() if "=" in l)
    pkgs = len(sh("pacman", "-Qq").splitlines()) if shutil.which("pacman") else 0
    flat = len(sh("flatpak", "list", "--app").splitlines()) if shutil.which("flatpak") else 0
    vendor = read("/sys/class/dmi/id/sys_vendor")
    model = read("/sys/class/dmi/id/product_version") or read("/sys/class/dmi/id/product_name")
    return [f"Computer   {vendor} {model}".rstrip(),
            f"Hostname   {platform.node()}",
            f"OS         {osr.get('PRETTY_NAME', '?').strip(chr(34))}",
            f"Kernel     {platform.release()}",
            f"Desktop    {sh('umbriel', '--version') or os.environ.get('XDG_CURRENT_DESKTOP', '?')}",
            f"Uptime     {uptime()}",
            f"Packages   {pkgs} pacman" + (f", {flat} flatpak" if flat else ""),
            f"Shell      {Path(os.environ.get('SHELL', '?')).name}"]


def cpu():
    info = read("/proc/cpuinfo")
    model = next((l.split(":", 1)[1].strip() for l in info.splitlines() if l.startswith("model name")), "?")
    freqs = [int(read(p)) for p in Path("/sys/devices/system/cpu").glob("cpu[0-9]*/cpufreq/scaling_cur_freq")
             if read(p).isdigit()]
    load = os.getloadavg()
    out = [f"Model      {model}", f"Threads    {os.cpu_count()}"]
    if freqs:
        out.append(f"Speed      {sum(freqs) / len(freqs) / 1e6:.2f} GHz average, "
                   f"{max(freqs) / 1e6:.2f} GHz fastest core")
    out.append(f"Load       {load[0]:.2f} / {load[1]:.2f} / {load[2]:.2f}  (1, 5, 15 min)")
    gov = read("/sys/devices/system/cpu/cpu0/cpufreq/scaling_governor")
    if gov:
        out.append(f"Governor   {gov}")
    return out


def gpu():
    out = [f"GPU        {l.split(': ', 1)[-1]}" for l in sh("lspci").splitlines()
           if any(k in l for k in ("VGA", "3D controller", "Display controller"))]
    for card in sorted(Path("/sys/class/drm").glob("card[0-9]")):
        dev = card / "device"
        busy = read(dev / "gpu_busy_percent")
        used, total = read(dev / "mem_info_vram_used"), read(dev / "mem_info_vram_total")
        if busy:
            out.append(f"{card.name:<10} {busy}% busy")
        if used.isdigit() and total.isdigit() and int(total):
            out.append(f"{'':<10} VRAM {int(used) / 2**30:.1f} of {int(total) / 2**30:.1f} GiB")
    return out or ["No GPU found"]


def memory():
    m = {l.split(":")[0]: int(l.split()[1]) for l in read("/proc/meminfo").splitlines() if l.split()[1:2]}
    used = m["MemTotal"] - m["MemAvailable"]
    out = [f"RAM        {gib(used)} used of {gib(m['MemTotal'])} ({used / m['MemTotal'] * 100:.0f}%)",
           f"Available  {gib(m['MemAvailable'])}"]
    if m.get("SwapTotal"):
        su = m["SwapTotal"] - m["SwapFree"]
        out.append(f"Swap       {gib(su)} used of {gib(m['SwapTotal'])}")
    return out


def disks():
    out = []
    lines = sh("df", "-h", "--output=target,size,used,avail,pcent,fstype", "-x", "tmpfs", "-x",
               "devtmpfs", "-x", "efivarfs", "-x", "overlay").splitlines()
    for l in lines:
        parts = l.split()
        if parts and (parts[0] in ("Mounted", "/", "/home", "/boot", "/efi") or parts[0].startswith("/run/media")):
            out.append(l)
    return out or ["No disks found"]


def network():
    out = []
    for l in sh("ip", "-br", "addr").splitlines():
        parts = l.split()
        if parts and parts[0] != "lo" and parts[1] == "UP":
            addrs = [a for a in parts[2:] if ("." in a or ":" in a) and not a.startswith("fe80:")]
            out.append(f"{parts[0]:<12} {'  '.join(addrs)}")
    gw = sh("ip", "route", "show", "default").split()
    if "via" in gw:
        out.append(f"Gateway      {gw[gw.index('via') + 1]}")
    dns = [l.split()[1] for l in read("/etc/resolv.conf").splitlines() if l.startswith("nameserver")]
    if dns:
        out.append(f"DNS          {', '.join(dns)}")
    return out or ["Not connected"]


def temps():
    out = []
    for h in sorted(Path("/sys/class/hwmon").glob("hwmon*")):
        name = read(h / "name")
        for t in sorted(h.glob("temp*_input")):
            v = read(t)
            if v.lstrip("-").isdigit():
                label = read(t.with_name(t.name.replace("_input", "_label")))
                out.append(f"{name:<17} {label[:12]:<12} {int(v) / 1000:5.1f} °C")
        for f in sorted(h.glob("fan*_input")):
            if read(f).isdigit():
                out.append(f"{name:<17} {f.name.split('_')[0]:<12} {read(f):>5} rpm")
    return out or ["No sensors found"]


FUNCS = {"overview": overview, "cpu": cpu, "gpu": gpu, "memory": memory, "disks": disks,
         "network": network, "temps": temps}


def section_text(key):
    return f"{SECTIONS[key]}\n" + "\n".join(FUNCS[key]())


def main():
    if not shutil.which("fzf"):
        sys.exit("fzf not found in PATH")
    status = ""
    while True:
        items = [f"{k}\t{v}" for k, v in SECTIONS.items()] + ["all\tCopy everything"]
        header = "Enter: copy to clipboard · Esc: quit"
        if status:
            header = f"{status}\n{header}"
        _, choice = ui.fzf(items, "System", keyed=True, header=header,
                           preview=f"{sys.executable} {__file__} --preview {{1}}",
                           preview_window="right,70%,wrap")
        if choice is None:
            return
        text = ("\n\n".join(section_text(k) for k in SECTIONS) if choice == "all"
                else section_text(choice))
        if shutil.which("wl-copy"):
            subprocess.run(["wl-copy"], input=text, text=True)
            status = f"Copied {'everything' if choice == 'all' else SECTIONS[choice]} to the clipboard"
        else:
            status = "wl-copy not found (install wl-clipboard)"


# One-word name in the control menu (Super+S)
TITLE = "System"

# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Overview', 'CPU', 'Graphics', 'Memory', 'Disks', 'Network', 'Temperatures']


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--preview"]:
            key = sys.argv[2]
            print("\n\n".join(section_text(k) for k in SECTIONS) if key == "all" else section_text(key))
        else:
            main()
    except KeyboardInterrupt:
        print()
