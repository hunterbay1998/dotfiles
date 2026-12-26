"""Shared helpers for the control scripts: an fzf wrapper and desktop notifications.

Not executable on purpose, so control.py doesn't list it in the menu.
Import it from a script in this folder with:  from ui import fzf, notify
"""
import os
import re
import shlex
import shutil
import signal
import subprocess
import sys
from pathlib import Path

FZF_BASE = ["--reverse", "--cycle", "--no-sort"]

# ---------- look: the Omarchy menu (Super+Space) ----------

ROOMY_MAX = 40  # longer lists drop the blank line between rows


def _palette():
    """Colours of the current Omarchy theme, with Tokyo Night as the fallback."""
    c = {"background": "#1a1b26", "foreground": "#a9b1d6", "accent": "#7aa2f7", "red": "#f7768e"}
    try:
        text = (Path.home() / ".local/state/omarchy/current/theme/colors.toml").read_text()
    except OSError:
        return c
    found = dict(re.findall(r"""^\s*(\w+)\s*=\s*["'](#[0-9a-fA-F]{6})["']""", text, re.M))
    return {k: found.get(k, v) for k, v in c.items()}


def _mix(over, under, amount):
    """over at the given opacity on top of under, as #rrggbb."""
    a, b = ([int(h[i:i + 2], 16) for i in (1, 3, 5)] for h in (over, under))
    return "#" + "".join(f"{round(x * amount + y * (1 - amount)):02x}" for x, y in zip(a, b))


def _style(roomy, multi):
    c = _palette()
    bg, fg, accent = c["background"], c["foreground"], c["accent"]
    dim, selected = _mix(fg, bg, 0.58), _mix(fg, bg, 0.08)
    colors = {
        "fg": fg, "bg": bg, "gutter": bg, "hl": accent,
        "fg+": accent + ":regular", "bg+": selected, "hl+": accent + ":underline",
        "query": fg + ":regular", "prompt": dim, "pointer": accent, "marker": accent,
        "header": dim, "info": dim, "spinner": dim, "border": bg, "label": fg,
        "list-border": bg, "list-label": fg, "scrollbar": dim, "separator": bg,
        "preview-fg": dim, "preview-bg": bg, "preview-border": selected, "footer": dim,
    }
    opts = ["--color", ",".join(f"{k}:{v}" for k, v in colors.items()),
            "--border", "none", "--padding", "0,1", "--pointer", " ", "--gutter", " ",
            "--highlight-line", "--no-separator", "--no-scrollbar", "--ellipsis", "…",
            "--list-label-pos", "2", "--info", "inline-right" if multi else "hidden"]
    if roomy:
        opts.append("--gap")
    return opts

# Vim-style keys while holding Alt: j/k move, l goes in (like Enter), h goes back (like Esc).
# They work in both modes below.
VIM_KEYS = ["alt-j:down", "alt-k:up", "alt-l:accept", "alt-h:abort"]

# Neovim-style modes. Menus open in NORMAL mode: the search box is hidden and
# j/k move, l goes in (like Enter), h goes back (like Esc). i or / switches to
# INSERT mode to type a search; Esc there returns to NORMAL instead of closing.
NORMAL_KEYS = "j,k,l,h,i,/"


def _mode_binds(prompt, enter_action, start_insert):
    """fzf bindings and options for the NORMAL/INSERT modes."""
    normal = f" {prompt}… "
    insert = f" {prompt} · search "
    to_insert = f"show-input+unbind({NORMAL_KEYS})+change-list-label:{insert}"
    to_normal = f"hide-input+rebind({NORMAL_KEYS})+change-list-label:{normal}"
    opts = ["--list-border", "top", "--list-label", insert if start_insert else normal]
    if not start_insert:
        opts.append("--no-input")
    binds = [
        "j:down", "k:up", "h:abort", f"l:{enter_action}",
        f"i:{to_insert}", f"/:{to_insert}",
        # Esc: back to NORMAL while typing, otherwise go back a menu as usual.
        "esc:transform:[ \"$FZF_INPUT_STATE\" = hidden ] && echo abort || echo "
        + shlex.quote(to_normal),
    ]
    if start_insert:
        binds.append(f"start:unbind({NORMAL_KEYS})")
    return opts, binds


def fzf(items, prompt, *, header="", preview=None, preview_window="right,50%,wrap",
        expect=None, multi=False, keyed=False, bind=None, timeout=None, rank=False,
        names_only=False,
        height="90%", list_height=None):
    """Show items in fzf.

    keyed:  items are 'key<TAB>label'; only the label is shown and the key is returned.
    expect: comma-separated keys (e.g. "ctrl-o,ctrl-e") that also accept a choice.
    multi:  allow selecting several items; the choice is then a list.
    timeout: seconds before fzf is closed as if cancelled (used for "revert in 15s").
    rank:   best matches first while typing (the list keeps its order when the query is empty).
    names_only: with keyed items as 'key<TAB>name<TAB>description', search only the
            name, and only for the exact letters typed (no fuzzy matching).
    height: how much of the window fzf uses (the control menu uses "100%").
    list_height: percent of the window the list may use, while the preview keeps
            the full height (pads the space under the list with a blank footer).

    Returns (pressed, choice): pressed is the expect key used ("" for Enter),
    choice is the selected item. Returns (None, None) if cancelled.
    """
    bind = list(bind or [])
    # Alt+L does whatever Enter does on this page (some pages give Enter their own action).
    enter = next((b[len("enter:"):] for b in bind if b.startswith("enter:")), "accept")
    # control.py's search opens a page with CONTROL_QUERY set: type it into the page's
    # first menu so the setting you searched for is already picked out. Popped, so
    # submenus (and preview commands) don't inherit it. Such a page opens in INSERT mode.
    query = os.environ.pop("CONTROL_QUERY", "")
    mode_opts, mode_binds = _mode_binds(prompt, enter, start_insert=bool(query))
    bind = VIM_KEYS + mode_binds + bind + ["alt-l:" + enter]
    cmd = ["fzf", "--prompt", "› ", "--height", height, *mode_opts,
           *_style(roomy=len(items) <= ROOMY_MAX, multi=multi),
           *(a for a in FZF_BASE if not (rank and a == "--no-sort"))]
    if query:
        cmd += ["--query", query]
    if keyed:
        cmd += ["--delimiter", "\t", "--with-nth", "2.." if names_only else "2"]
    if names_only:
        cmd += ["--nth", "1", "--exact"]
    if multi:
        cmd += ["--multi"]
    if header:
        cmd += ["--header", header]
    if expect:
        cmd += ["--expect", expect]
    for b in bind or []:
        cmd += ["--bind", b]
    if preview:
        # Wrap previews at word boundaries (not mid-word), and drop the "1/16" scroll
        # counter that sits on top of the first line; the scrollbar still shows position.
        opts = ["wrap-word" if o == "wrap" else o for o in preview_window.split(",")]
        opts.append("border-left")
        if "wrap-word" in opts and not any(o in ("info", "noinfo") for o in opts):
            opts.append("noinfo")
        cmd += ["--preview", preview, "--preview-window", ",".join(opts)]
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


def close_all():
    """Leave the page (e.g. after opening something in another window)."""
    sys.exit(0)


def quick_notify(app, icon, title):
    """A notification that disappears on its own and stays out of the history."""
    if shutil.which("notify-send"):
        subprocess.run(["notify-send", "-a", app, "-i", icon, "-t", "3000", "-e", title])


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
