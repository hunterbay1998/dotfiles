#!/usr/bin/env python3
"""Torrents: download .torrent files and magnet links with aria2c.

Lists the .torrent files in your Downloads folder (newest first; the preview
shows what's inside), a magnet link on your clipboard, or lets you paste one.
For a torrent with several files you can pick which ones to download.
Downloads go to ~/Downloads and stop as soon as they finish (no seeding).

aria2c runs in this terminal and shows its progress. Ctrl-C stops it; start the
same torrent again and it carries on where it left off.

Keys:  Enter = download   Tab = pick several files   Esc = back
"""
import os
import re
import shutil
import signal
import subprocess
import sys
from urllib.parse import unquote_plus
from pathlib import Path

import ui

DOWNLOADS = Path(os.environ.get("XDG_DOWNLOAD_DIR", Path.home() / "Downloads"))
FLAGS = [
    "--continue=true",          # resume a stopped download (aria2 keeps a .aria2 file beside it)
    "--seed-time=0",            # stop when the download is done, don't seed
    "--bt-save-metadata=true",  # keep a .torrent for magnet links, so a restart resumes them too
    "--follow-torrent=mem",
    "--summary-interval=0",     # just the live progress line, no summary every minute
    "--console-log-level=warn",
    "--bt-tracker-connect-timeout=5",  # Ctrl-C waits for the tracker: don't hang on a dead one
    "--bt-tracker-timeout=10",
]
MAGNET = re.compile(r"^magnet:\?\S*xt=urn:bt", re.I)


# ---------- torrents ----------

def torrent_files():
    files = [p for p in DOWNLOADS.glob("*.torrent") if p.is_file()]
    return sorted(files, key=lambda p: -p.stat().st_mtime)


def info(torrent):
    """(name, total size, [(index, path, size)]) from `aria2c -S`."""
    out = subprocess.run(["aria2c", "-S", str(torrent)], capture_output=True, text=True).stdout
    name = re.search(r"^Name: (.*)$", out, re.M)
    total = re.search(r"^Total Length: (\S+)", out, re.M)
    files, lines = [], out.split("Files:", 1)[-1].splitlines()
    for i, line in enumerate(lines):
        m = re.match(r"^\s*(\d+)\|(.*)$", line)
        if m:
            sz = re.match(r"^\s*\|(\S+)", lines[i + 1]) if i + 1 < len(lines) else None
            files.append((m[1], m[2].removeprefix("./"), sz[1] if sz else "?"))
    return (name[1] if name else torrent.stem), (total[1] if total else "?"), files


def clipboard_magnet():
    if not shutil.which("wl-paste"):
        return None
    try:
        # errors="replace": the clipboard may hold an image, which isn't valid text
        text = subprocess.run(["wl-paste", "-n"], capture_output=True, text=True,
                              errors="replace", timeout=2).stdout.strip()
    except (OSError, subprocess.TimeoutExpired):
        return None
    return text if MAGNET.match(text) else None


def magnet_name(link):
    m = re.search(r"[?&]dn=([^&]+)", link)
    return unquote_plus(m[1]) if m else "magnet link"


# ---------- preview ----------

def preview(key):
    if key == "__paste":
        print("Paste a magnet link (magnet:?xt=urn:btih:…) and it downloads to "
              f"{DOWNLOADS}.\n\nTip: copy the link first and it shows up at the top of this list.")
    elif key.startswith("magnet:"):
        print(f"{magnet_name(key)}\n\nMagnet link from your clipboard.\n"
              "The file list arrives once aria2c has found peers.")
    else:
        name, total, files = info(Path(key))
        print(f"{name}\n{total}, {len(files)} file{'s' if len(files) != 1 else ''}\n")
        for idx, path, sz in files[:200]:
            print(f"{sz:>9}  {path}")
        if len(files) > 200:
            print(f"\n… and {len(files) - 200} more")


# ---------- downloading ----------

def run(target, label, select=None):
    cmd = ["aria2c", f"--dir={DOWNLOADS}", *FLAGS]
    if select:
        cmd.append("--select-file=" + ",".join(select))
    print(f"Downloading {label} to {DOWNLOADS}  (Ctrl-C stops; run it again to resume)\n")
    # Like ui.run_interruptible, but remembers Ctrl-C: aria2c's exit code can't be trusted
    # for that (it reports an earlier error, like a dead web seed, instead).
    stopped = []
    old = signal.signal(signal.SIGINT, lambda *_: stopped.append(True))
    try:
        r = subprocess.run(cmd + [target])
    finally:
        signal.signal(signal.SIGINT, old)
    if r.returncode == 0:
        ui.notify("Torrents", "folder-download", "Download finished", label)
        return f"Finished: {label}"
    if stopped or r.returncode in (7, 130, -2):  # 7 = stopped by Ctrl-C in aria2c
        return f"Stopped {label}: start it again to resume"
    ui.notify("Torrents", "folder-download", "Download failed", label)
    return f"aria2c stopped with error {r.returncode} for {label} (see above)"


def download_torrent(torrent):
    name, total, files = info(torrent)
    select = None
    if len(files) > 1:
        items = [f"{idx}\t{sz:>9}  {path}" for idx, path, sz in files]
        _, chosen = ui.fzf(items, name[:40], keyed=True, multi=True, bind=["ctrl-a:select-all"],
                           header="Enter: download everything (or Tab to pick files first) · "
                                  "Ctrl-A: all · Esc: back")
        if not chosen:
            return ""
        if len(chosen) < len(files):
            select = chosen
    return run(str(torrent), name, select)


def paste_magnet():
    try:
        link = input("Magnet link: ").strip()
    except EOFError:
        return ""
    if not link:
        return ""
    if not MAGNET.match(link):
        return "That doesn't look like a magnet link (magnet:?xt=urn:btih:…)"
    return run(link, magnet_name(link))


def main():
    for tool in ("fzf", "aria2c"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")
    DOWNLOADS.mkdir(parents=True, exist_ok=True)
    status = ""
    while True:
        items = []
        clip = clipboard_magnet()
        if clip:
            items.append(f"{clip}\t🧲 From clipboard: {magnet_name(clip)[:60]}")
        items.append("__paste\t🧲 Paste a magnet link…")
        items += [f"{p}\t   {p.name.removesuffix('.torrent')[:70]}" for p in torrent_files()]
        header = f"Downloads to {DOWNLOADS}, no seeding · Enter: download · Esc: quit"
        if status:
            header = f"{status}\n{header}"
        _, choice = ui.fzf(items, "Torrents", keyed=True, header=header,
                           preview=f"{sys.executable} {__file__} --preview {{1}}")
        if choice is None:
            return
        if choice == "__paste":
            status = paste_magnet()
        elif choice.startswith("magnet:"):
            status = run(choice, magnet_name(choice))
        else:
            status = download_torrent(Path(choice))


TITLE = "Torrents"

# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ["Paste a magnet link", "Download a torrent"]

if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--preview"]:
            preview(sys.argv[2])
        elif len(sys.argv) > 1 and MAGNET.match(sys.argv[1]):
            # a magnet link clicked in the browser (aria2c-magnet.desktop): download it straight away
            DOWNLOADS.mkdir(parents=True, exist_ok=True)
            print(run(sys.argv[1], magnet_name(sys.argv[1])))
            input("\nPress Enter to close…")
        else:
            main()
    except KeyboardInterrupt:
        print()
