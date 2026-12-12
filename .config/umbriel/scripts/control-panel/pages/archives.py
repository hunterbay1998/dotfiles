"""Shared code for the archive pages (tarball.py, zips.py): pick files, compress, extract.

Not executable on purpose, so control.py doesn't list it in the menu.

A page gives a Format (how to write, read and list one kind of archive) and calls
main(fmt). Compressing writes the archive next to the files you picked and never
overwrites one without asking. Extracting always unpacks into a new folder named
after the archive, so it can't spill files over the folder it's in, and refuses
members that would land outside that folder.
"""
import os
import shlex
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Callable

import ui

HOME = Path.home()
PLACES = ["Downloads", "Documents", "Desktop", "Pictures", "Videos", "Music"]
SCAN_DEPTH = 3  # how deep to look for archives under the chosen folder


@dataclass
class Format:
    name: str                                  # "tar.gz"
    suffixes: tuple                            # (".tar.gz", ".tgz")
    create: Callable[[Path, Path, list], None]  # (archive, base folder, [paths]) -> None
    extract: Callable[[Path, Path], int]         # (archive, into folder) -> files written
    names: Callable[[Path], list]                # archive -> member names


def is_archive(fmt, p):
    return p.is_file() and p.name.lower().endswith(fmt.suffixes)


def stem(fmt, p):
    low = p.name.lower()
    suffix = next(s for s in fmt.suffixes if low.endswith(s))
    return p.name[:-len(suffix)] or "archive"


def short(p):
    p = Path(p)
    return "~/" + str(p.relative_to(HOME)) if p.is_relative_to(HOME) and p != HOME else str(p)


def size(n):
    for unit in ("B", "KiB", "MiB", "GiB"):
        if n < 1024 or unit == "GiB":
            return f"{n:.0f} {unit}" if unit == "B" else f"{n:.1f} {unit}"
        n /= 1024


def free_name(p):
    """p, or 'name (2)', 'name (3)'… if p is taken."""
    if not p.exists():
        return p
    base, ext = (p.stem, p.suffix) if p.is_file() else (p.name, "")
    n = 2
    while (p.with_name(f"{base} ({n}){ext}")).exists():
        n += 1
    return p.with_name(f"{base} ({n}){ext}")


def ask(prompt):
    try:
        return input(prompt).strip()
    except EOFError:
        return ""


def inside(root, member):
    """True if member (a path inside an archive) stays inside root once extracted."""
    target = (root / member).resolve()
    return target == root.resolve() or target.is_relative_to(root.resolve())


# ---------- picking ----------

def pick_folder(title):
    """A folder to work in: home, the usual places, or a path you type."""
    places = [HOME] + [HOME / p for p in PLACES if (HOME / p).is_dir()]
    cwd = Path.cwd()
    if cwd not in places and cwd.is_dir():
        places.insert(0, cwd)
    items = [f"{p}\t{short(p)}" for p in places] + ["__type\t  Type a folder…"]
    _, choice = ui.fzf(items, title, keyed=True, header="Enter: open this folder · Esc: back",
                       preview="ls -lAh --group-directories-first {1}")
    if choice is None:
        return None
    if choice == "__type":
        typed = ask("Folder: ")
        if not typed:
            return None
        p = Path(os.path.expandvars(typed)).expanduser()
        if not p.is_dir():
            print(f"{typed} isn't a folder")
            return None
        return p
    return Path(choice)


def preview(fmt, path):
    """Called by fzf: an archive's contents, a folder's listing, or a file's details."""
    p = Path(path)
    if is_archive(fmt, p):
        try:
            names = fmt.names(p)
        except Exception as e:  # corrupt or not really this format
            print(f"Can't read {p.name}: {e}")
            return
        print(f"{p.name}  ({size(p.stat().st_size)}, {len(names)} entries)\n")
        print("\n".join(names[:200]))
        if len(names) > 200:
            print(f"\n… and {len(names) - 200} more")
    elif p.is_dir():
        os.execvp("ls", ["ls", "-lAh", "--group-directories-first", str(p)])
    elif p.exists():
        print(f"{p.name}\n{size(p.stat().st_size)}")


# ---------- compress ----------

def compress(fmt, self_cmd):
    folder = pick_folder(f"Compress ({fmt.name}): where are the files?")
    if folder is None:
        return ""
    entries = sorted(folder.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower()))
    entries = [p for p in entries if not p.name.startswith(".")] + \
              [p for p in entries if p.name.startswith(".")]  # hidden ones last
    if not entries:
        return f"{short(folder)} is empty"
    items = [f"{p}\t{'📁' if p.is_dir() else '  '} {p.name}" for p in entries]
    _, chosen = ui.fzf(items, f"Compress from {short(folder)}", keyed=True, multi=True,
                       header="Tab: pick several · Ctrl-A: all · Enter: compress · Esc: back",
                       bind=["ctrl-a:select-all"], preview=f"{self_cmd} --preview {{1}}")
    if not chosen:
        return ""
    paths = [Path(c) for c in chosen]
    default = paths[0].name if len(paths) == 1 else folder.name or "archive"
    name = ask(f"Archive name [{default}]: ") or default
    if "/" in name:
        return "Just a name please, no folders: the archive goes next to the files"
    if not name.lower().endswith(fmt.suffixes):
        name += fmt.suffixes[0]
    archive = folder / name
    if archive.exists() and not ui.confirm(f"{name} exists. Replace it?", "Yes, replace it"):
        return ""
    if archive in paths:
        return "Can't put an archive inside itself"
    print(f"Compressing {len(paths)} item{'s' if len(paths) != 1 else ''} into {name}…")
    tmp = archive.with_name(f".{name}.part")  # a failed run never leaves half an archive
    try:
        fmt.create(tmp, folder, paths)
        tmp.replace(archive)
    except (OSError, ValueError) as e:
        tmp.unlink(missing_ok=True)
        return f"Couldn't compress: {e}"
    msg = f"Made {short(archive)} ({size(archive.stat().st_size)})"
    ui.notify("Archives", "package-x-generic", "Compressed", msg)
    return msg


# ---------- extract ----------

def find_archives(fmt, folder):
    found = []
    for root, dirs, files in os.walk(folder):
        depth = len(Path(root).relative_to(folder).parts)
        dirs[:] = [d for d in dirs if not d.startswith(".")] if depth < SCAN_DEPTH - 1 else []
        found += [Path(root) / f for f in files if f.lower().endswith(fmt.suffixes)]
    return sorted(found, key=lambda p: -p.stat().st_mtime)  # newest first


def extract(fmt, self_cmd):
    folder = pick_folder(f"Extract ({fmt.name}): where is the archive?")
    if folder is None:
        return ""
    archives = find_archives(fmt, folder)
    if not archives:
        return f"No {fmt.name} files in {short(folder)} (or {SCAN_DEPTH - 1} folders down)"
    items = [f"{p}\t{str(p.relative_to(folder)):<50} {size(p.stat().st_size):>10}" for p in archives]
    _, chosen = ui.fzf(items, f"Extract from {short(folder)}", keyed=True, multi=True,
                       header="Newest first · Tab: pick several · Enter: extract · Esc: back",
                       preview=f"{self_cmd} --preview {{1}}")
    if not chosen:
        return ""
    done = []
    for c in chosen:
        archive = Path(c)
        into = free_name(archive.parent / stem(fmt, archive))
        print(f"Extracting {archive.name} into {short(into)}…")
        try:
            into.mkdir(parents=True)
            n = fmt.extract(archive, into)
        except Exception as e:  # tarfile/zipfile raise several kinds for bad archives
            try:
                into.rmdir()  # only if nothing was written
            except OSError:
                pass
            return f"Couldn't extract {archive.name}: {e}"
        done.append(f"{archive.name} → {short(into)} ({n} files)")
    msg = "Extracted " + "; ".join(done)
    ui.notify("Archives", "package-x-generic", "Extracted", msg)
    return msg


# ---------- page ----------

def main(fmt, page_file):
    self_cmd = f"{shlex.quote(sys.executable)} {shlex.quote(os.path.abspath(page_file))}"
    if sys.argv[1:2] == ["--preview"]:
        preview(fmt, sys.argv[2])
        return
    status = ""
    while True:
        header = "Enter: select · Esc: quit"
        if status:
            header = f"{status}\n{header}"
        _, choice = ui.fzf([f"compress\tCompress files into a {fmt.name}…",
                            f"extract\tExtract a {fmt.name}…"],
                           fmt.name, keyed=True, header=header)
        if choice is None:
            return
        status = compress(fmt, self_cmd) if choice == "compress" else extract(fmt, self_cmd)
