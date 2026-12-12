"""Small, safe edits to the Umbriel config (used by display.py, input.py, startup.py, appearance.py).

Not executable on purpose, so control.py doesn't list it in the menu.

Settings are addressed by dotted keys, the same ones `umbriel config get` takes:
'input.touchpad.tap', 'layout.gap', 'output."eDP-1".scale'. Two ways to change one:

  preview(key, value)   a runtime override (`umbriel config set`): applies at once,
                        forgotten at logout. unpreview(key) drops it again.
  save({key: value})    writes the value into the config file that holds its table
                        (config.toml or one of the files it includes). Every write is
                        checked with `umbriel config validate` and undone if Umbriel
                        rejects it. Umbriel reloads the file by itself when it changes.

Values are Python values (True, 1.5, "flat", [0, 0]); None removes the line so the
default applies again. Only the one line changes: comments and layout are kept.
"""
import json
import os
import re
import subprocess
import time
import tomllib
from pathlib import Path

CONFIG_DIR = Path(os.environ.get("XDG_CONFIG_HOME", Path.home() / ".config")) / "umbriel"
MAIN = CONFIG_DIR / "config.toml"
# where a new table goes when no file has it yet (top-level name -> file)
HOME_FILE = {"output": "display.toml", "appearance": "appearance.toml", "colors": "appearance.toml"}


# ---------- keys ----------

def split_key(key):
    """'output."eDP-1".scale' -> ['output', 'eDP-1', 'scale'] (dots inside quotes kept)."""
    parts, cur, quote = [], "", None
    for ch in key:
        if quote:
            if ch == quote:
                quote = None
            else:
                cur += ch
        elif ch in "\"'":
            quote = ch
        elif ch == ".":
            parts.append(cur.strip())
            cur = ""
        else:
            cur += ch
    return parts + [cur.strip()]


def quote_part(p):
    return p if re.fullmatch(r"[A-Za-z0-9_-]+", p) else json.dumps(p)


def join_key(parts):
    return ".".join(quote_part(p) for p in parts)


def toml_value(v):
    """A Python value as a TOML literal."""
    if isinstance(v, bool):
        return "true" if v else "false"
    if isinstance(v, (int, float)):
        return repr(v)
    if isinstance(v, (list, tuple)):
        return "[" + ", ".join(toml_value(x) for x in v) + "]"
    return json.dumps(str(v))  # a TOML basic string


# ---------- the running compositor ----------

def umbriel(*args):
    try:
        return subprocess.run(["umbriel", *args], capture_output=True, text=True, timeout=5)
    except (OSError, subprocess.TimeoutExpired) as e:
        return subprocess.CompletedProcess(args, 1, "", str(e))


def get(key, default=None):
    """The active value (file, override or Umbriel's default), or default if unset."""
    r = umbriel("config", "get", "--json", key)
    try:
        v = json.loads(r.stdout)["value"]
    except (ValueError, KeyError, TypeError):
        return default
    return default if v is None else v


def overridden(key):
    r = umbriel("config", "get", "--json", key)
    try:
        return bool(json.loads(r.stdout).get("override"))
    except (ValueError, AttributeError):
        return False


def preview(key, value):
    """Apply value now, for this session only. Returns (ok, message)."""
    r = umbriel("config", "set", key, toml_value(value))
    out = (r.stderr or r.stdout).strip().splitlines()
    return r.returncode == 0, out[-1] if out else ""


def unpreview(key):
    umbriel("config", "unset", key)


# ---------- reading the files ----------

def files():
    """config.toml plus the files it includes, in order."""
    out = [MAIN]
    try:
        inc = tomllib.loads(MAIN.read_text()).get("include", {})
    except (OSError, tomllib.TOMLDecodeError):
        return out
    for name in inc.get("files", []) + inc.get("optional", {}).get("files", []):
        p = (CONFIG_DIR / name).resolve()
        if p.exists():
            out.append(p)
    return out


HEADER = re.compile(r"^\s*\[(?!\[)([^\[\]]+)\]\s*(#.*)?$")
ANY_HEADER = re.compile(r"^\s*\[")


def _norm(parts):
    """Output names match case-insensitively; everything else exactly."""
    return [p.lower() if parts[0] == "output" and n == 1 else p for n, p in enumerate(parts)]


def table_span(lines, parts):
    """(header line, end line) of the [table] named by parts, or None.
    end is the line of the next header (or len(lines))."""
    for i, line in enumerate(lines):
        m = HEADER.match(line)
        if m and _norm(split_key(m[1])) == _norm(parts):
            end = next((j for j in range(i + 1, len(lines)) if ANY_HEADER.match(lines[j])), len(lines))
            return i, end
    return None


def find_file(parts):
    """The config file that has the table (else the file it belongs in)."""
    for f in files():
        try:
            if table_span(f.read_text().split("\n"), parts):
                return f
        except OSError:
            pass
    home = CONFIG_DIR / HOME_FILE.get(parts[0], "")
    return home if home.is_file() and home.resolve() in files() else MAIN


def has_table(parts):
    f = find_file(parts)
    return table_span(f.read_text().split("\n"), parts) is not None


def _value_end(lines, i):
    """Last line of the value starting on line i (arrays may span lines)."""
    depth = 0
    for j in range(i, len(lines)):
        code = re.sub(r'"(?:\\.|[^"\\])*"', '""', lines[j]).split("#")[0]
        if j == i:
            code = code.split("=", 1)[1]
        depth += code.count("[") - code.count("]")
        if depth <= 0:
            return j
    return len(lines) - 1


def set_line(text, parts, leaf, raw):
    """Set `leaf = raw` (raw TOML text) in [parts], or remove it (raw None). Pure text."""
    lines = text.split("\n")
    span = table_span(lines, parts)
    key_re = re.compile(r"^\s*" + re.escape(quote_part(leaf)) + r"\s*=")
    if span:
        start, end = span
        hit = next((i for i in range(start + 1, end) if key_re.match(lines[i])), None)
        if hit is not None:
            last = _value_end(lines, hit)
            indent = re.match(r"\s*", lines[hit])[0]
            new = [] if raw is None else [f"{indent}{quote_part(leaf)} = {raw}"]
            lines[hit:last + 1] = new
            return "\n".join(lines)
        if raw is None:
            return text
        at = end  # after the table's last setting, before blank lines / comments for the next one
        while at > start + 1 and (not lines[at - 1].strip() or lines[at - 1].lstrip().startswith("#")):
            at -= 1
        lines.insert(at, f"{quote_part(leaf)} = {raw}")
        return "\n".join(lines)
    if raw is None:
        return text
    return text.rstrip("\n") + f"\n\n[{join_key(parts)}]\n{quote_part(leaf)} = {raw}\n"


# ---------- writing ----------

def validate():
    r = umbriel("config", "validate", "--json")
    try:
        d = json.loads(r.stdout)
    except ValueError:
        return r.returncode == 0, (r.stderr or r.stdout).strip()
    errors = [x for x in d.get("diagnostics", []) if x.get("severity") == "error"]
    if d.get("valid") and not errors:
        return True, ""
    e = errors[0] if errors else {}
    where = f"{Path(e['file']).name}:{e['line']}: " if e.get("file") and e.get("line") else ""
    return False, where + e.get("message", "invalid config")


def write(new_texts):
    """{file: new text}. Writes them all, validates once, puts every old text back if
    Umbriel rejects the result. Returns (ok, message)."""
    old = {f: f.read_text() for f in new_texts}
    changed = {f: t for f, t in new_texts.items() if t != old[f]}
    if not changed:
        return True, "No change"
    for f, t in changed.items():
        f.write_text(t)  # writes through a symlink into the dotfiles, doesn't replace it
    ok, err = validate()
    if not ok:
        for f in changed:
            f.write_text(old[f])
        return False, f"Umbriel rejected the change, nothing saved: {err}"
    return True, "Saved to " + ", ".join(sorted(f.name for f in changed))


def wait_for(changes, limit=1.5):
    """Wait until Umbriel has reloaded, so menus that read back see the new values."""
    end = time.monotonic() + limit
    want = {k: v for k, v in changes.items() if v is not None}
    while want and time.monotonic() < end:
        want = {k: v for k, v in want.items() if get(k) != (list(v) if isinstance(v, tuple) else v)}
        if want:
            time.sleep(0.05)


def save(changes):
    """{key: value or None} -> write each into the file holding its table.
    Drops any runtime override on those keys, so the saved value is what applies."""
    texts = {}
    for key, value in changes.items():
        *parts, leaf = split_key(key)
        f = find_file(parts)
        texts[f] = set_line(texts.get(f, f.read_text()), parts, leaf,
                            None if value is None else toml_value(value))
    ok, msg = write(texts)
    if ok:
        for key in changes:
            if overridden(key):
                unpreview(key)
        wait_for(changes)
    return ok, msg
