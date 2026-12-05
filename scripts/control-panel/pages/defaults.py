#!/usr/bin/env python3
"""Default apps: browser, file manager, editor, viewers, email.

Picks from the apps installed on your system that say they can open that
kind of file. Writes ~/.config/mimeapps.list in place (it's kept as a
symlink if it is one, so your dotfiles stay linked).

Keys:  Enter = choose app   Esc = back
"""
import os
import subprocess
import sys
from pathlib import Path

import ui

CONFIG = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config"))
MIMEAPPS = CONFIG / "mimeapps.list"
SECTION = "[Default Applications]"

# key: (label, mime types set together; the first one decides who's listed)
CATEGORIES = {
    "browser": ("Web browser", ["x-scheme-handler/https", "x-scheme-handler/http", "text/html",
                                "x-scheme-handler/about", "x-scheme-handler/unknown"]),
    "files": ("File manager", ["inode/directory"]),
    "text": ("Text editor", ["text/plain", "text/markdown", "application/x-shellscript",
                             "text/x-python", "application/json"]),
    "image": ("Image viewer", ["image/png", "image/jpeg", "image/gif", "image/webp",
                               "image/bmp", "image/svg+xml"]),
    "video": ("Video player", ["video/mp4", "video/x-matroska", "video/webm", "video/quicktime",
                               "video/x-msvideo"]),
    "audio": ("Music player", ["audio/mpeg", "audio/flac", "audio/ogg", "audio/x-wav", "audio/mp4"]),
    "pdf": ("PDF viewer", ["application/pdf"]),
    "mail": ("Email", ["x-scheme-handler/mailto"]),
}


# ---------- installed apps ----------

def app_dirs():
    data_home = os.environ.get("XDG_DATA_HOME", str(Path.home() / ".local/share"))
    data_dirs = os.environ.get("XDG_DATA_DIRS", "/usr/local/share:/usr/share").split(":")
    dirs = [data_home, *data_dirs, "/var/lib/flatpak/exports/share",
            str(Path.home() / ".local/share/flatpak/exports/share")]
    seen, out = set(), []
    for d in dirs:
        p = Path(d) / "applications"
        if p.is_dir() and p.resolve() not in seen:
            seen.add(p.resolve())
            out.append(p)
    return out


def apps():
    """desktop id -> {name, mimes, exec}. Earlier dirs win, like the spec says."""
    found = {}
    for base in app_dirs():
        for f in base.rglob("*.desktop"):
            did = str(f.relative_to(base)).replace("/", "-")
            if did in found:
                continue
            try:
                text = f.read_text(errors="replace")
            except OSError:
                continue
            entry = text.split("[Desktop Entry]", 1)[-1].split("\n[", 1)[0]
            kv = dict(l.split("=", 1) for l in entry.splitlines() if "=" in l and not l.startswith("#"))
            found[did] = {
                "name": kv.get("Name", did), "exec": kv.get("Exec", ""),
                "mimes": {m for m in kv.get("MimeType", "").split(";") if m},
                "hidden": kv.get("NoDisplay") == "true" or kv.get("Hidden") == "true"
                          or kv.get("Type", "Application") != "Application",
            }
    return found


def current(mime):
    r = subprocess.run(["xdg-mime", "query", "default", mime], capture_output=True, text=True)
    return r.stdout.strip()


# ---------- mimeapps.list ----------

def set_defaults(desktop_id, mimes):
    """Set mime=desktop_id in [Default Applications], keeping everything else as it is."""
    try:
        lines = MIMEAPPS.read_text().splitlines()
    except OSError:
        lines = []
    if SECTION not in (l.strip() for l in lines):
        lines = [SECTION, ""] + lines
    start = next(i for i, l in enumerate(lines) if l.strip() == SECTION)
    end = next((i for i in range(start + 1, len(lines)) if lines[i].startswith("[")), len(lines))
    todo = list(mimes)
    for i in range(start + 1, end):
        key = lines[i].split("=", 1)[0].strip()
        if key in todo:
            lines[i] = f"{key}={desktop_id}"
            todo.remove(key)
    # new keys go after the last non-blank line of the section
    insert = end
    while insert > start + 1 and not lines[insert - 1].strip():
        insert -= 1
    lines[insert:insert] = [f"{m}={desktop_id}" for m in todo]
    MIMEAPPS.write_text("\n".join(lines) + "\n")  # writes through a symlink, doesn't replace it


# ---------- menus ----------

def preview(key):
    if key in CATEGORIES:
        label, mimes = CATEGORIES[key]
        print(f"{label}\n\nCurrently: {current(mimes[0]) or 'not set'}\n\nSets these file types:")
        for m in mimes:
            print(f"  {m:<28} {current(m) or '-'}")
        return
    a = apps().get(key)
    if a:
        print(f"{a['name']}\n{key}\n\nRuns: {a['exec']}\n\nOpens {len(a['mimes'])} file types")


def pick_app(cat):
    label, mimes = CATEGORIES[cat]
    everything = apps()
    cur = current(mimes[0])
    cands = {d: a for d, a in everything.items()
             if not a["hidden"] and mimes[0] in a["mimes"]}
    if cur in everything:
        cands.setdefault(cur, everything[cur])
    if not cands:
        return f"No installed apps say they can be a {label.lower()}"
    items = [f"{d}\t{'●' if d == cur else ' '} {a['name']}  ({d})"
             for d, a in sorted(cands.items(), key=lambda da: (da[0] != cur, da[1]["name"].lower()))]
    _, choice = ui.fzf(items, label, keyed=True, header="Enter: make default · Esc: back",
                       preview=f"{sys.executable} {__file__} --preview {{1}}")
    if choice is None or choice == cur:
        return ""
    set_defaults(choice, mimes)
    return f"{label}: {cands[choice]['name']}"


def main():
    if not subprocess.run(["which", "xdg-mime"], capture_output=True).returncode == 0:
        sys.exit("xdg-mime not found (install xdg-utils)")
    status = ""
    while True:
        names = {d: a["name"] for d, a in apps().items()}
        items = []
        for key, (label, mimes) in CATEGORIES.items():
            cur = current(mimes[0])
            items.append(f"{key}\t{label:<14} → {names.get(cur, cur) or 'not set'}")
        header = "Enter: choose app · Esc: quit"
        if status:
            header = f"{status}\n{header}"
        _, choice = ui.fzf(items, "Default apps", keyed=True, header=header,
                           preview=f"{sys.executable} {__file__} --preview {{1}}")
        if choice is None:
            return
        status = pick_app(choice)


# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Web browser', 'File manager', 'Text editor', 'Image viewer', 'Video player', 'Music player', 'PDF viewer', 'Email']


if __name__ == "__main__":
    try:
        if sys.argv[1:2] == ["--preview"]:
            preview(sys.argv[2])
        else:
            main()
    except KeyboardInterrupt:
        print()
