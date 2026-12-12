#!/usr/bin/env python3
"""Tar.gz: compress files and folders into a .tar.gz, or extract one.

Compress: pick a folder, then the files in it (Tab for several); the .tar.gz
is written next to them. Extract: pick a .tar.gz (or .tgz) and it unpacks into
a new folder named after it, beside the archive. The preview lists what's
inside an archive before you extract it.

Keys:  Enter = select   Tab = pick several   Ctrl-A = pick all   Esc = back
"""
import tarfile

import archives


def create(archive, base, paths):
    with tarfile.open(archive, "w:gz") as tar:
        for p in paths:
            tar.add(p, arcname=p.relative_to(base))


def extract(archive, into):
    with tarfile.open(archive, "r:*") as tar:
        members = tar.getmembers()
        bad = [m.name for m in members if not archives.inside(into, m.name)]
        if bad:
            raise ValueError(f"it has paths that leave the folder ({bad[0]}), not extracting")
        # filter="data": no device files, no links pointing outside, no setuid bits
        tar.extractall(into, filter="data")
        return sum(m.isfile() for m in members)


def names(archive):
    with tarfile.open(archive, "r:*") as tar:
        return [m.name + ("/" if m.isdir() else "") for m in tar.getmembers()]


FORMAT = archives.Format("tar.gz", (".tar.gz", ".tgz"), create, extract, names)

TITLE = "Tar.gz"

# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ["Compress files into a tar.gz", "Extract a tar.gz"]

if __name__ == "__main__":
    try:
        archives.main(FORMAT, __file__)
    except KeyboardInterrupt:
        print()
