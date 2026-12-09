#!/usr/bin/env python3
"""Dotfiles: see what changed in ~/dotfiles, stage, commit, push and pull.

The preview shows each file's diff. Enter stages or unstages a file in
place. Pushing and pulling only happen when you pick them; pull is
fast-forward only, so it never makes a merge for you. Discarding an
untracked file moves it to the trash rather than deleting it.

Keys:  Enter  = stage / unstage (or run the action row)
       Ctrl-O = full diff in less
       Ctrl-X = discard changes to the file
"""
import os
import shlex
import shutil
import subprocess
import sys
from pathlib import Path

import ui

HERE = Path(__file__).resolve().parent
REPO = Path(os.environ.get("DOTFILES_REPO", HERE.parents[4]))  # .config/umbriel/scripts/control-panel/pages -> dotfiles
SELF = f"{shlex.quote(sys.executable)} {shlex.quote(os.path.abspath(__file__))}"
HELP = "Enter: stage/unstage · Ctrl-O: full diff · Ctrl-X: discard"


def git(*args, check=False):
    r = subprocess.run(["git", "-C", str(REPO), *args], capture_output=True, text=True)
    return r.stdout if (r.returncode == 0 or not check) else None


def run_git(*args):
    """Run git in the terminal (for push/pull/commit, which may ask for things)."""
    return ui.run_interruptible(["git", "-C", str(REPO), *args]).returncode == 0


# ---------- status ----------

def changes():
    """[(path, X, Y)] from `git status --porcelain -z` (X = staged, Y = not staged)."""
    out = git("status", "--porcelain=v1", "-z")
    parts, result, i = out.split("\0"), [], 0
    while i < len(parts):
        entry = parts[i]
        if len(entry) > 3:
            x, y, path = entry[0], entry[1], entry[3:]
            result.append((path, x, y))
            if x in "RC":  # renames carry the old path in the next field
                i += 1
        i += 1
    return result


def branch_line():
    first = (git("status", "-sb").splitlines() or ["## ?"])[0][3:]
    return first.replace("...", " ↔ ")


def ahead_behind():
    out = git("rev-list", "--left-right", "--count", "@{u}...HEAD", check=True)
    try:
        behind, ahead = map(int, out.split())
        return ahead, behind
    except (AttributeError, ValueError):
        return 0, 0


def plural(n, word):
    return f"{n} {word}{'s' if n != 1 else ''}"


MARK = {"M": "modified", "A": "added", "D": "deleted", "R": "renamed", "C": "copied",
        "?": "new", "U": "conflict", "T": "type changed"}


def rows():
    ch = changes()
    staged = [c for c in ch if c[1] not in " ?"]
    ahead, behind = ahead_behind()
    out = []
    for path, x, y in ch:
        state = ("●" if y in " " else "◐") if x not in " ?" else "○"
        kind = MARK.get(x if x not in " ?" else y, x + y)
        out.append(f"{path}\t{state} {kind:<9} {path}")
    out += [f"__commit\t  Commit {plural(len(staged), 'staged file')}…",
            "__stageall\t  Stage everything",
            f"__push\t  Push  ({plural(ahead, 'commit') + ' to send' if ahead else 'nothing to send'})",
            f"__pull\t  Pull" + (f"  ({plural(behind, 'new commit')} on the remote)" if behind else ""),
            "__log\t  Recent commits…"]
    return out


# ---------- preview ----------

def preview(key):
    if key.startswith("__"):
        texts = {
            "__commit": git("diff", "--cached", "--stat", "--color=always") or "Nothing staged yet: press Enter on files to stage them.",
            "__stageall": git("status", "--short") or "Nothing to stage.",
            "__push": git("log", "--oneline", "--color=always", "@{u}..HEAD") or "Nothing to push.",
            "__pull": "Fetches and fast-forwards. If your branch and the remote have both moved on,\nit stops and tells you instead of making a merge.",
            "__log": git("log", "--oneline", "--color=always", "-15"),
        }
        print(texts.get(key, ""))
        return
    path = REPO / key
    tracked = git("ls-files", "--error-unmatch", "--", key, check=True) is not None
    if not tracked:
        print(f"New, not tracked yet: {key}\n")
        if path.is_dir():
            subprocess.run(["find", str(path), "-maxdepth", "2", "-not", "-path", "*/.git*"], cwd=REPO)
        else:
            try:
                print(path.read_text(errors="replace")[:4000])
            except OSError:
                print("(can't read it)")
        return
    staged = git("diff", "--cached", "--color=always", "--", key)
    unstaged = git("diff", "--color=always", "--", key)
    if staged:
        print("── staged ──\n" + staged)
    if unstaged:
        print("── not staged ──\n" + unstaged)


# ---------- actions ----------

def toggle(path):
    x = next((c[1] for c in changes() if c[0] == path), " ")
    if x not in " ?":
        git("restore", "--staged", "--", path)
        return f"Unstaged {path}"
    git("add", "--", path)
    return f"Staged {path}"


def press(key, row):
    if row.startswith("__"):
        if row == "__stageall" and key == "enter":
            git("add", "-A")
            msg = "Staged everything"
        else:
            return "accept"
    elif key == "enter":
        msg = toggle(row)
    else:
        return "ignore"
    return f"reload({SELF} --rows)+change-header:{msg} · {HELP}"


def commit():
    staged = [c for c in changes() if c[1] not in " ?"]
    if not staged:
        return "Nothing staged: Enter on a file stages it"
    print(git("diff", "--cached", "--stat"))
    try:
        msg = input("Commit message (empty = cancel): ").strip()
    except EOFError:
        return ""
    if not msg:
        return ""
    return "Committed" if run_git("commit", "-m", msg) else "Commit failed (error above)"


def discard(path):
    tracked = git("ls-files", "--error-unmatch", "--", path, check=True) is not None
    if not tracked:
        if not ui.confirm(f"Move {path} to the trash?", "Yes, it's not tracked, trash it"):
            return ""
        ok = subprocess.run(["gio", "trash", str(REPO / path)]).returncode == 0
        return f"Moved {path} to the trash" if ok else f"Couldn't trash {path}"
    if not ui.confirm(f"Discard all changes to {path}?", "Yes, throw away my changes (can't be undone)"):
        return ""
    git("restore", "--staged", "--worktree", "--", path)
    return f"Discarded changes to {path}"


def log_page():
    items = [f"{l.split()[0]}\t{l}" for l in git("log", "--oneline", "-100").splitlines() if l]
    ui.fzf(items, "Commits", keyed=True, header="Esc: back",
           preview=f"git -C {shlex.quote(str(REPO))} show --stat --color=always {{1}}",
           preview_window="right,60%,wrap")


# ---------- main ----------

def main():
    if not shutil.which("git"):
        sys.exit("git not found")
    if git("rev-parse", "--is-inside-work-tree", check=True) is None:
        sys.exit(f"{REPO} isn't a git repository (set DOTFILES_REPO to point somewhere else)")
    status = ""
    while True:
        header = f"{REPO.name}: {branch_line()}\n" + (f"{status} · {HELP}" if status else HELP)
        key, choice = ui.fzf(rows(), "Dotfiles", keyed=True, header=header, expect="ctrl-o,ctrl-x",
                             preview=f"{SELF} --preview {{1}}", preview_window="right,60%,wrap",
                             bind=[f"enter:transform({SELF} --press enter {{1}})"])
        if choice is None:
            return
        status = ""
        if key == "ctrl-o" and not choice.startswith("__"):
            diff = git("diff", "HEAD", "--color=always", "--", choice) or f"No diff for {choice}\n"
            ui.run_interruptible(["less", "-R"], input=diff, text=True)
        elif key == "ctrl-x" and not choice.startswith("__"):
            status = discard(choice)
        elif choice == "__commit":
            status = commit()
        elif choice == "__push":
            status = "Pushed" if run_git("push") else "Push failed (error above)"
        elif choice == "__pull":
            status = "Up to date with the remote" if run_git("pull", "--ff-only") else "Pull stopped (see above)"
        elif choice == "__log":
            log_page()


# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ["Commit", "Stage everything", "Push", "Pull", "Recent commits"]

if __name__ == "__main__":
    try:
        args = sys.argv[1:]
        if args[:1] == ["--rows"]:
            print("\n".join(rows()))
        elif args[:1] == ["--press"]:
            print(press(args[1], args[2]))
        elif args[:1] == ["--preview"]:
            preview(args[1])
        else:
            main()
    except KeyboardInterrupt:
        print()
