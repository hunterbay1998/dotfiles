"""Small, safe edits to the niri config (used by display.py, input.py, startup.py).

Not executable on purpose, so control.py doesn't list it in the menu.

Blocks are addressed by a path of block headers, e.g. ["input", "touchpad"] or
['output "eDP-1"']. Every write is checked with `niri validate` and undone if
niri rejects it, so a bad edit can't break your config. niri reloads the
config by itself when the file changes.
"""
import os
import re
import subprocess
from pathlib import Path

CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "niri"
MAIN = CONFIG_DIR / "config.kdl"


# ---------- reading ----------

def files():
    """config.kdl plus the files it includes, in order."""
    out = [MAIN]
    try:
        for m in re.finditer(r'^\s*include\s+"([^"]+)"', MAIN.read_text(), re.M):
            out.append((CONFIG_DIR / m[1]).resolve())
    except OSError:
        pass
    return out


def match_brace(text, i):
    """Index of the '}' closing the '{' at i (skips strings and // comments)."""
    depth, in_str = 0, False
    while i < len(text):
        c = text[i]
        if in_str:
            if c == "\\":
                i += 1
            elif c == '"':
                in_str = False
        elif c == '"':
            in_str = True
        elif text.startswith("//", i):
            i = text.find("\n", i)
            if i == -1:
                break
        elif c == "{":
            depth += 1
        elif c == "}":
            depth -= 1
            if depth == 0:
                return i
        i += 1
    return -1


def span(text, path):
    """(open_brace, close_brace) of the block at path, or None."""
    lo, hi = 0, len(text)
    for name in path:
        m = re.compile(r"^[ \t]*" + re.escape(name) + r"[ \t]*\{", re.M).search(text, lo, hi)
        if not m:
            return None
        lo = m.end() - 1
        hi = match_brace(text, lo)
        if hi == -1:
            return None
    return lo, hi


def direct_lines(text, sp):
    """[(start, end, stripped)] for lines directly inside the block (not nested deeper)."""
    out, depth, pos = [], 0, sp[0] + 1
    for line in text[sp[0] + 1:sp[1]].split("\n"):
        code = re.sub(r'"(?:\\.|[^"\\])*"', '""', line).split("//")[0]
        if depth == 0 and code.strip():
            out.append((pos, pos + len(line), line.strip()))
        depth += code.count("{") - code.count("}")
        pos += len(line) + 1
    return out


def find_file(path):
    """The config file that holds the top-level block path[0] (else config.kdl)."""
    for f in files():
        try:
            if span(f.read_text(), path[:1]):
                return f
        except OSError:
            pass
    return MAIN


def get(path, key):
    """Value text of `key ...` directly in the block, "" for a bare flag, None if absent."""
    f = find_file(path)
    text = f.read_text()
    sp = span(text, path)
    if not sp:
        return None
    for _, _, line in direct_lines(text, sp):
        if line == key or line.startswith(key + " ") or line.startswith(key + "\t"):
            return line[len(key):].strip()
    return None


def has_block(path):
    f = find_file(path)
    return span(f.read_text(), path) is not None


# ---------- editing (pure text functions) ----------

def indent_of(text, brace):
    line_start = text.rfind("\n", 0, brace) + 1
    return re.match(r"[ \t]*", text[line_start:])[0]


def ensure_block(text, path):
    """Make sure every block on path exists. A bare `touchpad` line becomes `touchpad {}`."""
    for depth in range(1, len(path) + 1):
        if span(text, path[:depth]):
            continue
        name = path[depth - 1]
        if depth == 1:
            text = text.rstrip("\n") + f"\n\n{name} {{\n}}\n"
            continue
        parent = span(text, path[:depth - 1])
        ind = indent_of(text, parent[0]) + "    "
        bare = next((l for l in direct_lines(text, parent) if l[2] == name), None)
        if bare:
            text = text[:bare[0]] + f"{ind}{name} {{\n{ind}}}" + text[bare[1]:]
        else:
            close_line = text.rfind("\n", 0, parent[1]) + 1
            text = text[:close_line] + f"{ind}{name} {{\n{ind}}}\n" + text[close_line:]
    return text


def set_line(text, path, key, value):
    """Set `key value` in the block (value "" = bare flag), or remove it (value None)."""
    if value is None and not span(text, path):
        return text
    text = ensure_block(text, path)
    sp = span(text, path)
    lines = [l for l in direct_lines(text, sp)
             if l[2] == key or l[2].startswith(key + " ") or l[2].startswith(key + "\t")]
    if value is None:
        for start, end, _ in reversed(lines):
            text = text[:start] + text[end + 1:]  # drop the line and its newline
        return text
    new = f"{key} {value}".rstrip()
    if lines:
        start, end, _ = lines[0]
        ind = re.match(r"[ \t]*", text[start:end])[0]
        return text[:start] + ind + new + text[end:]
    ind = indent_of(text, sp[0]) + "    "
    close_line = text.rfind("\n", 0, sp[1]) + 1
    if close_line <= sp[0]:  # `name { }` on one line
        return text[:sp[1]] + f"\n{ind}{new}\n{indent_of(text, sp[0])}" + text[sp[1]:]
    return text[:close_line] + f"{ind}{new}\n" + text[close_line:]


# ---------- writing ----------

def validate():
    r = subprocess.run(["niri", "validate"], capture_output=True, text=True)
    err = [l for l in (r.stdout + r.stderr).splitlines() if "ERROR" in l or "error" in l.lower()]
    return r.returncode == 0, (re.sub(r"\x1b\[[0-9;]*m", "", err[-1]) if err else "")


def write(f, new):
    """Write f, check it with `niri validate`, put the old text back if it fails.
    Returns (ok, message)."""
    old = f.read_text()
    if new == old:
        return True, "No change"
    f.write_text(new)
    ok, err = validate()
    if not ok:
        f.write_text(old)
        return False, f"niri rejected the change, nothing saved: {err}"
    return True, f"Saved to {f.name}"


def update(path, changes):
    """Apply {key: value or None} to the block at path, in the file that holds it."""
    f = find_file(path)
    text = f.read_text()
    for key, value in changes.items():
        text = set_line(text, path, key, value)
    return write(f, text)
