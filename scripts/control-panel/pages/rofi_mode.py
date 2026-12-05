"""Rofi mode: run a page's menus in rofi, and only open a terminal when one is needed.

A page started with --rofi (the control menu does this) gets everything below
switched on by ui.py, so the pages themselves hardly need changing:

  menus      ui.fzf() shows its menu in rofi. One rofi window stays open for the
             whole session (rofi script mode + ../rofi-client), so going into a
             submenu or back with Esc just swaps the list: no flicker, the blur
             stays. fzf key bindings that change things in place (←/→ for volume,
             Enter to toggle) refresh the list on the same row.
  previews   rofi has no preview pane, so Ctrl+I shows the preview text instead.
  print()    collected and shown at the top of the next menu, or as a
             notification when the page closes.
  input()    "Press Enter" pauses are skipped; other prompts become a rofi text box
             (hidden for passwords).
  sudo       asks for your password in rofi (SUDO_ASKPASS = ../rofi-askpass).
  commands   ui.run_interruptible() runs quietly, unless the command needs a
             terminal (pacman, ssh, less, journalctl…): then it opens in kitty.

The rofi window only closes when something else needs the keyboard: a kitty
window, a password box, or a menu with a time limit (display's auto-revert).

Not executable on purpose, so control.py doesn't list it as a page.
"""
import atexit
import builtins
import html
import io
import json
import os
import re
import select
import shlex
import shutil
import socket
import subprocess
import sys
import tempfile
import time
import unicodedata
from functools import lru_cache
from pathlib import Path

# colours, links (OSC 8) and kitty image codes
ANSI = re.compile(r"\x1b\[[0-9;?]*[A-Za-z]|\x1b\][^\x07\x1b]*(?:\x07|\x1b\\)|\x1b_G[^\x1b]*\x1b\\")
ASKPASS = Path(__file__).resolve().parent.parent / "rofi-askpass"
CLIENT = Path(__file__).resolve().parent.parent / "rofi-client"
DETAILS_KEY = "ctrl-i"
BLANK_ROW = "\u2800"  # an invisible row: rofi script mode closes on an empty list
MIN_WIDTH = 24        # narrowest window, in characters
EXTRA_WIDTH = 5       # room for the window's padding and border, in characters

# Hot keys the shared rofi window listens for (rofi allows 19). Every page key is
# here, so one window can serve every menu; each menu ignores the ones it doesn't use.
SESSION_KEYS = ["escape", "left", "right", DETAILS_KEY, "ctrl-d", "ctrl-t", "ctrl-k",
                "ctrl-o", "ctrl-e", "ctrl-x", "ctrl-r", "ctrl-l", "ctrl-s", "ctrl-u"]

# Commands that need a real terminal (they prompt, page or stream output)
TERMINAL = {"pacman", "paru", "yay", "makepkg", "flatpak", "journalctl", "less", "ssh",
            "ssh-copy-id", "ssh-keygen", "bluetoothctl", "smbpasswd", "yazi",
            "nvim", "vim", "nano", "btop", "top"}
# ...and of those, the ones you leave yourself (no "Press Enter to close")
NO_PAUSE = {"less", "ssh", "yazi", "nvim", "vim", "nano", "btop", "top", "journalctl"}

_output = io.StringIO()   # what the page printed since the last menu


# ---------- printed output ----------

class _Capture(io.TextIOBase):
    """Stands in for sys.stdout: keeps what's printed for the next menu."""
    def write(self, text):
        _output.write(text)
        return len(text)

    def isatty(self):
        return False


def take_output(max_lines=6):
    """The last few printed lines (colours removed), and clear them."""
    text = ANSI.sub("", _output.getvalue())
    _output.seek(0)
    _output.truncate()
    lines = [l.rstrip() for l in text.splitlines() if l.strip()]
    return "\n".join(lines[-max_lines:])


def _notify_leftover_output():
    text = take_output(4)
    if text and shutil.which("notify-send"):
        subprocess.run(["notify-send", "-a", "Control", "-i", "preferences-system",
                        "-t", "5000", text.split("\n")[-1], text])


# ---------- rofi key names ----------

def rofi_key(fzf_key):
    """fzf key name -> rofi: 'ctrl-s' -> 'Control+s', 'left' -> 'Left', 'alt-x' -> 'Alt+x'."""
    mods = {"ctrl": "Control", "alt": "Alt", "shift": "Shift"}
    *mod, key = fzf_key.split("-")
    key = {"escape": "Escape", "left": "Left", "right": "Right", "up": "Up", "down": "Down",
           "enter": "Return", "space": "space", "tab": "Tab"}.get(key, key)
    return "+".join([mods.get(m, m) for m in mod] + [key])


@lru_cache(maxsize=1)
def _rofi_bindings():
    """rofi's own bindings: {'kb-move-end': ['Control+e'], ...}."""
    out = subprocess.run(["rofi", "-list-keybindings"], capture_output=True, text=True).stdout
    bindings = {}
    for line in out.splitlines():
        name, sep, keys = line.strip().partition(" - ")
        if sep:
            bindings[name] = [k for k in keys.split(",") if k]
    return bindings


def _free_keys(keys):
    """rofi refuses to start if a custom key is already one of its own (Ctrl+D deletes a
    character, Ctrl+E jumps to the end…). Returns options that unbind those."""
    opts = []
    for name, bound in _rofi_bindings().items():
        keep = [k for k in bound if k not in keys]
        if len(keep) != len(bound):
            opts += [f"-{name}", ",".join(keep)]
    return opts


# ---------- fzf actions (for in-place key bindings) ----------

def _parse_actions(spec):
    """'execute-silent(cmd)+reload(cmd)+change-header:text' -> [(name, arg), ...]."""
    actions, i = [], 0
    while i < len(spec):
        m = re.match(r"[a-z-]+", spec[i:])
        if not m:
            break
        name = m.group()
        i += len(name)
        if spec[i:i + 1] == "(":
            depth, j = 0, i
            while j < len(spec):
                depth += {"(": 1, ")": -1}.get(spec[j], 0)
                if depth == 0:
                    break
                j += 1
            actions.append((name, spec[i + 1:j]))
            i = j + 1
        elif spec[i:i + 1] == ":":  # 'name:arg' takes the rest of the string
            actions.append((name, spec[i + 1:]))
            break
        else:
            actions.append((name, ""))
        if spec[i:i + 1] == "+":
            i += 1
    return actions


def _shell(command, line, capture=True):
    """Run an fzf-style command with {1} / {} filled in from the selected line."""
    first = line.split("\t", 1)[0]
    command = (command.replace("{1}", shlex.quote(first))
                      .replace("{}", shlex.quote(line))
                      .replace("{q}", "''"))
    env = dict(os.environ, FZF_PREVIEW_COLUMNS="90", FZF_PREVIEW_LINES="40")
    r = subprocess.run(["sh", "-c", command], env=env, text=True,
                       stdout=subprocess.PIPE if capture else subprocess.DEVNULL,
                       stderr=subprocess.DEVNULL)
    return r.stdout or ""


def _run_actions(spec, line, state):
    """Do what fzf would for a binding. Returns 'accept' if the menu should close."""
    for name, arg in _parse_actions(spec):
        if name == "transform":
            if _run_actions(_shell(arg, line).strip(), line, state) == "accept":
                return "accept"
        elif name in ("execute", "execute-silent"):
            _shell(arg, line, capture=False)
        elif name == "reload":
            state["items"] = [l for l in _shell(arg, line).splitlines() if l]
        elif name == "change-header":
            state["header"] = arg
        elif name == "pos":
            state["row"] = max(int(arg) - 1, 0)
        elif name == "accept":
            return "accept"
        # ignore, unbind, select-all…: nothing to do in rofi
    return ""


def _details(preview, line):
    """Ctrl+I: show what fzf's preview pane would, as a list (Esc goes back)."""
    text = ANSI.sub("", _shell(preview, line)).rstrip()
    rows = [l if l.strip() else " " for l in text.splitlines()] or ["(nothing to show)"]
    title = " ".join(line.split("\t")[-1].split())[:40] or "Details"
    menu(rows, title, mesg="Esc: back")


# ---------- the shared rofi window ----------

def text_width(text):
    """How many character cells text takes (wide emoji/CJK count as 2)."""
    return sum(2 if unicodedata.east_asian_width(c) in "WF" else 1 for c in text)


def fit_width(prompt, rows, message=""):
    """Window width (in characters) that fits the prompt, every row and the message."""
    widest = max([text_width(prompt) + len(" Search…") + 2]
                 + [text_width(r) for r in rows]
                 + [text_width(l) for l in message.splitlines()])
    return max(MIN_WIDTH, widest + EXTRA_WIDTH)


def width_theme(chars):
    """rofi theme snippet: this many characters wide, but never wider than the screen."""
    return f"window {{ width: calc( {chars}ch min 95% ); }}"


class _Session:
    """One rofi window (script mode) that stays open while menus come and go.

    rofi runs ../rofi-client on every action; the client connects to our socket,
    sends what was picked and waits for the next menu. `pending` is the client
    still waiting for its answer: replying to it swaps the list in place."""

    def __init__(self):
        self.proc = self.sock = self.pending = self.dir = None
        self.width = None  # rofi fixes the width when it opens, so it's per window

    def alive(self):
        return self.proc is not None and self.proc.poll() is None

    def start(self, width):
        self.width = width
        self.dir = tempfile.mkdtemp(prefix="control-rofi-")
        path = os.path.join(self.dir, "sock")
        self.sock = socket.socket(socket.AF_UNIX)
        self.sock.bind(path)
        self.sock.listen(4)
        keys = [rofi_key(k) for k in SESSION_KEYS]
        cmd = ["rofi", "-show", "control", "-modes", f"control:{CLIENT}",
               # Esc is a hot key (it means "back"); Ctrl+G still closes rofi outright
               *_free_keys(set(keys)), "-theme-str", width_theme(width)]
        for n, k in enumerate(keys, 1):
            cmd += [f"-kb-custom-{n}", k]
        self.proc = _RealPopen(cmd, env=dict(os.environ, CONTROL_ROFI_SOCK=path))
        self.pending = None

    def _accept(self, deadline=None):
        """Wait for rofi's client. (None, None) if rofi closed or time ran out."""
        while True:
            ready, _, _ = select.select([self.sock], [], [], 0.2)
            if ready:
                conn, _ = self.sock.accept()
                data = b""
                while not data.endswith(b"\n"):
                    chunk = conn.recv(65536)
                    if not chunk:
                        break
                    data += chunk
                try:
                    return conn, json.loads(data)
                except ValueError:
                    conn.close()
                    continue
            if not self.alive():
                return None, None
            if deadline and time.monotonic() > deadline:
                return None, None

    @staticmethod
    def _send(conn, obj):
        try:
            conn.sendall(json.dumps(obj).encode())
        except OSError:
            pass
        conn.close()

    def request(self, spec, width, timeout=None):
        """Show spec in a window `width` characters wide; return the next event
        (None if closed or timed out). rofi can't resize an open window, so a
        different width means a new window."""
        if self.alive() and width != self.width:
            self.close()
        if not self.alive():
            self.close()
            self.start(width)
        conn, self.pending = self.pending, None
        if conn is None:  # rofi's first call, right after starting
            conn, _ = self._accept()
            if conn is None:
                self.close()
                return None
        self._send(conn, spec)
        deadline = time.monotonic() + timeout if timeout else None
        conn, event = self._accept(deadline)
        if conn is None:  # rofi was closed, or the menu timed out
            self.close()
            return None
        self.pending = conn
        return event

    def close(self):
        """Close the window (before a terminal or password box needs the keyboard)."""
        if self.pending:
            self._send(self.pending, {"close": True})
            self.pending = None
        if self.proc:
            try:
                self.proc.wait(timeout=1)
            except subprocess.TimeoutExpired:
                self.proc.terminate()
        if self.sock:
            self.sock.close()
            shutil.rmtree(self.dir, ignore_errors=True)
        self.proc = self.sock = self.dir = None


SESSION = _Session()


# ---------- menus ----------

def menu(items, prompt, *, mesg="", multi=False, keyed=False, expect=None, query="",
         bind=None, preview=None, timeout=None):
    """A menu in the shared rofi window that behaves like ui.fzf(): returns
    (pressed, choice), or (None, None) for Esc. multi: picks one, returned as a list."""
    state = {"items": list(items), "header": mesg, "row": 0}
    expect_keys = [k for k in (expect or "").split(",") if k]
    binds = {}
    for b in bind or []:
        key, _, spec = b.partition(":")
        binds[key] = spec
    if "load" in binds:  # e.g. load:pos(3) — start on that row
        _run_actions(binds.pop("load"), "", state)
    if query:  # start on the first row matching what control.py's search typed
        state["row"] = next((i for i, l in enumerate(state["items"])
                             if query.lower() in l.lower()), 0)
    usable = set(expect_keys) | set(binds) | ({DETAILS_KEY} if preview else set())
    width = None

    while True:
        hint = "Ctrl+I: details" if preview else ""
        message = "\n".join(p for p in (take_output(), state["header"].strip(), hint) if p)
        rows = [l.split("\t", 1)[1] if keyed and "\t" in l else l for l in state["items"]]
        rows = [" ".join(r.split("\n")) or " " for r in rows] or [BLANK_ROW]
        # fit this menu; when the list reloads in place, only ever grow (no blink per keypress)
        needed = fit_width(prompt, rows, message)
        width = needed if width is None else max(width, needed)
        event = SESSION.request({
            "prompt": prompt, "message": html.escape(message, quote=False),
            "rows": rows, "row": state["row"]}, width, timeout=timeout)
        if event is None:
            return None, None
        retv, info = event["retv"], event["info"]
        if retv >= 10:
            pressed = SESSION_KEYS[retv - 10]
            if pressed == "escape":
                return None, None
            if pressed not in usable:
                continue  # a hot key this menu doesn't use
        elif retv == 1:
            pressed = "enter"
        else:
            continue  # typed text that matches nothing: ignore, like fzf
        if not info.isdigit() or int(info) >= len(state["items"]):
            continue  # nothing selected (empty list or no match)
        state["row"] = int(info)
        line = state["items"][state["row"]]

        if pressed == DETAILS_KEY and DETAILS_KEY not in expect_keys:
            _details(preview, line)
            continue
        if pressed in binds:
            if _run_actions(binds[pressed], line, state) != "accept":
                state["row"] = min(state["row"], max(len(state["items"]) - 1, 0))
                continue

        choice = line.split("\t", 1)[0] if keyed else line
        return ("" if pressed == "enter" else pressed), ([choice] if multi else choice)


def text_input(prompt="", password=False):
    """A text box. Returns what was typed ('' if cancelled). Passwords get a
    separate hidden rofi box (the shared window can't hide what you type)."""
    lines = [l for l in prompt.strip("\n").splitlines() if l.strip(" >")]
    label = (lines[-1] if lines else "Input").strip().rstrip(":").strip()
    message = "\n".join(p for p in (take_output(), "\n".join(lines[:-1])) if p)
    hint = "\n".join(p for p in (message, "Type, then Enter · Esc: cancel") if p)
    width = max(fit_width(label, [], hint), text_width(label) + 40)  # room to type
    if not password:
        event = SESSION.request({
            "prompt": label, "rows": [BLANK_ROW], "custom": True,
            "message": html.escape(hint, quote=False)}, width)
        return event["entry"] if event and event["retv"] == 2 else ""
    SESSION.close()
    cmd = ["rofi", "-dmenu", "-p", label, "-l", "0", "-password", "-theme-str", width_theme(width)]
    if message:
        cmd += ["-mesg", html.escape(message, quote=False)]
    r = subprocess.run(cmd, input="", text=True, stdout=subprocess.PIPE)
    return r.stdout.strip("\n") if r.returncode == 0 else ""


def _input(prompt=""):
    """Replaces input() in rofi mode."""
    if re.search(r"press enter", prompt, re.I):
        return ""  # nothing to wait for: what was printed shows in the next menu
    return text_input(prompt, password=bool(re.search(r"password|passphrase", prompt, re.I)))


# ---------- commands ----------

def in_terminal(cmd, input=None):
    """Run cmd in a kitty window and wait for it. Returns a CompletedProcess."""
    SESSION.close()  # kitty needs the keyboard; the next menu opens a new window
    prog = Path(cmd[1] if cmd[0] == "sudo" and len(cmd) > 1 else cmd[0]).name
    with tempfile.TemporaryDirectory(prefix="control-") as d:
        rc_file = Path(d) / "rc"
        script = shlex.join(cmd)
        if input is not None:
            stdin_file = Path(d) / "stdin"
            stdin_file.write_text(input if isinstance(input, str) else input.decode())
            script += f" < {shlex.quote(str(stdin_file))}"
        script += f"; echo $? > {shlex.quote(str(rc_file))}"
        if prog not in NO_PAUSE:
            script += '; printf "\\nPress Enter to close…"; read _'
        subprocess.run(["kitty", "-T", "control.py", "sh", "-c", script])
        try:
            rc = int(rc_file.read_text().strip())
        except (OSError, ValueError):
            rc = 130  # window closed early
    return subprocess.CompletedProcess(cmd, rc)


def run(cmd, **kw):
    """Replaces ui.run_interruptible() in rofi mode: a terminal only when needed."""
    prog = Path(cmd[1] if cmd[0] == "sudo" and len(cmd) > 1 else cmd[0]).name
    remote_git = prog == "git" and any(a in ("push", "pull", "fetch") for a in cmd)
    output_handled = "stdout" in kw or kw.get("capture_output")
    if (prog in TERMINAL or remote_git) and not output_handled:
        return in_terminal(cmd, kw.get("input"))
    if not output_handled:  # quiet command: keep its output for the next menu
        kw["stdout"], kw["stderr"] = subprocess.PIPE, subprocess.STDOUT
    r = subprocess.run(cmd, **kw)
    if not output_handled and r.stdout:
        _output.write(r.stdout if isinstance(r.stdout, str) else r.stdout.decode(errors="replace"))
    return r


_RealPopen = subprocess.Popen


def _sudo_needs_password():
    return _RealPopen(["sudo", "-n", "true"], stdout=subprocess.DEVNULL,
                      stderr=subprocess.DEVNULL).wait() != 0


class _SudoAskpass(_RealPopen):
    """subprocess.Popen that adds -A to sudo, so it asks for the password in rofi
    (closing the shared window first if a password will actually be asked)."""
    def __init__(self, args, *a, **kw):
        if isinstance(args, (list, tuple)) and args[:1] == ["sudo"] and "-A" not in args:
            if "-n" not in args and SESSION.alive() and _sudo_needs_password():
                SESSION.close()
            args = ["sudo", "-A", *args[1:]]
        super().__init__(args, *a, **kw)


def enable():
    """Switch the current page into rofi mode (ui.py calls this for --rofi)."""
    sys.stdout = _Capture()
    builtins.input = _input
    os.environ["SUDO_ASKPASS"] = str(ASKPASS)
    subprocess.Popen = _SudoAskpass
    atexit.register(_notify_leftover_output)
    atexit.register(SESSION.close)
