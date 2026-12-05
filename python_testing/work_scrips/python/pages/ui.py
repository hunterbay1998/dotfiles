"""Shared helpers for the control scripts: an fzf wrapper and desktop notifications.

Not executable on purpose, so control.py doesn't list it in the menu.
Import it from a script in this folder with:  from ui import fzf, notify
"""
import os
import shutil
import signal
import subprocess

FZF_BASE = ["--reverse", "--cycle", "--no-sort"]


def fzf(items, prompt, *, header="", preview=None, preview_window="right,50%,wrap",
        expect=None, multi=False, keyed=False, bind=None, timeout=None, rank=False,
        height="60%", list_height=None):
    """Show items in fzf.

    keyed:  items are 'key<TAB>label'; only the label is shown and the key is returned.
    expect: comma-separated keys (e.g. "ctrl-o,ctrl-e") that also accept a choice.
    multi:  allow selecting several items; the choice is then a list.
    timeout: seconds before fzf is closed as if cancelled (used for "revert in 15s").
    rank:   best matches first while typing (the list keeps its order when the query is empty).
    height: how much of the window fzf uses (the control menu uses "100%").
    list_height: percent of the window the list may use, while the preview keeps
            the full height (pads the space under the list with a blank footer).

    Returns (pressed, choice): pressed is the expect key used ("" for Enter),
    choice is the selected item. Returns (None, None) if cancelled.
    """
    cmd = ["fzf", "--prompt", f"{prompt} > ", "--height", height,
           *(a for a in FZF_BASE if not (rank and a == "--no-sort"))]
    # control.py's search opens a page with CONTROL_QUERY set: type it into the page's
    # first menu so the setting you searched for is already picked out. Popped, so
    # submenus (and preview commands) don't inherit it.
    query = os.environ.pop("CONTROL_QUERY", "")
    if query:
        cmd += ["--query", query]
    if keyed:
        cmd += ["--delimiter", "\t", "--with-nth", "2"]
    if multi:
        cmd += ["--multi"]
    if header:
        cmd += ["--header", header]
    if expect:
        cmd += ["--expect", expect]
    for b in bind or []:
        cmd += ["--bind", b]
    if preview:
        cmd += ["--preview", preview, "--preview-window", preview_window]
    if list_height:
        rows = shutil.get_terminal_size().lines
        pad = rows - rows * list_height // 100
        if pad > 0:
            cmd += ["--footer", "\n".join([" "] * pad), "--footer-border", "none"]

    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    try:
        out, _ = p.communicate("\n".join(items), timeout=timeout)
    except subprocess.TimeoutExpired:
        p.terminate()  # SIGTERM: fzf restores the terminal before exiting
        p.communicate()
        return None, None
    if p.returncode != 0:
        return None, None
    lines = out.rstrip("\n").split("\n")
    pressed = lines.pop(0) if expect else ""
    chosen = [l.split("\t", 1)[0] if keyed else l for l in lines if l]
    if not chosen:
        return None, None
    return pressed, (chosen if multi else chosen[0])


def confirm(question, yes_label):
    """Yes/No menu, defaulting to No. True only if Yes was picked."""
    return fzf(["no\tNo, go back", f"yes\t{yes_label}"], question, keyed=True)[1] == "yes"


def notify(app, icon, title, body=""):
    """Desktop notification via notify-send, if it's installed."""
    if shutil.which("notify-send"):
        subprocess.run(["notify-send", "-a", app, "-i", icon, title, body])


def run_interruptible(cmd, **kw):
    """Run cmd in the foreground. Ctrl-C stops cmd (journalctl -f, less, pacman...)
    but not this script. A handler, not SIG_IGN, so cmd itself still gets the
    default Ctrl-C behaviour (ignored signals are inherited by child processes)."""
    old = signal.signal(signal.SIGINT, lambda *_: None)
    try:
        return subprocess.run(cmd, **kw)
    finally:
        signal.signal(signal.SIGINT, old)
