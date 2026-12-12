#!/usr/bin/env python3
"""Zip: compress files and folders into a .zip, or extract one.

Compress: pick a folder, then the files in it (Tab for several); the .zip is
written next to them. Extract: pick a .zip and it unpacks into a new folder
named after it, beside the archive. The preview lists what's inside an archive
before you extract it.

Keys:  Enter = select   Tab = pick several   Ctrl-A = pick all   Esc = back
"""
import os
import zipfile
from pathlib import Path

import archives


def create(archive, base, paths):
    with zipfile.ZipFile(archive, "w", zipfile.ZIP_DEFLATED) as z:
        for p in paths:
            if p.is_dir():
                z.write(p, p.relative_to(base))  # keeps empty folders
                for root, dirs, files in os.walk(p):
                    for name in sorted(dirs) + sorted(files):
                        f = Path(root) / name
                        z.write(f, f.relative_to(base))
            else:
                z.write(p, p.relative_to(base))


def extract(archive, into):
    with zipfile.ZipFile(archive) as z:
        bad = [n for n in z.namelist() if not archives.inside(into, n)]
        if bad:
            raise ValueError(f"it has paths that leave the folder ({bad[0]}), not extracting")
        z.extractall(into)
        return sum(not i.is_dir() for i in z.infolist())


def names(archive):
    with zipfile.ZipFile(archive) as z:
        return z.namelist()


FORMAT = archives.Format("zip", (".zip",), create, extract, names)

TITLE = "Zip"

# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ["Compress files into a zip", "Extract a zip"]

if __name__ == "__main__":
    try:
        archives.main(FORMAT, __file__)
    except KeyboardInterrupt:
        print()
