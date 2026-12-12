#!/usr/bin/env python3
"""Startup apps: what Umbriel launches when you log in (its autostart list).

Switching one off comments its line out (so it's easy to switch back on);
removing deletes it. Add an installed app or type any command. Every change
is checked with `umbriel config validate`, and applies from your next login.
Login services are in the services menu (Ctrl-T there for user services).

Keys:  Enter = on/off   Ctrl-D = remove   Ctrl-R = run it now   Esc = quit
"""
import json
import os
import re
import shlex
import shutil
import subprocess
import sys
import tomllib

import ui
import umbrielcfg as cfg

SELF = f"{shlex.quote(sys.executable)} {shlex.quote(os.path.abspath(__file__))}"
HELP = "Enter: on/off · Ctrl-D: remove · Ctrl-R: run now · Esc: quit"
TABLE = ["general"]
START = re.compile(r"^\s*autostart\s*=\s*\[")
# one entry per line inside the array:  "cmd",   or switched off:  # "cmd",
ENTRY = re.compile(r'^(?P<indent>\s*)(?P<off>#\s*)?(?P<str>"(?:\\.|[^"\\])*")\s*,?\s*(?:#.*)?$')


def array_lines(lines):
    """(first, last) line numbers of the autostart array in [general], or None."""
    span = cfg.table_span(lines, TABLE)
    if not span:
        return None
    for i in range(span[0] + 1, span[1]):
        if START.match(lines[i]):
            return i, cfg._value_end(lines, i)
    return None


def load():
    """(file, lines, (first, last) or None). A one-line array is spread over lines first."""
    f = cfg.find_file(TABLE)
    lines = f.read_text().split("\n")
    span = array_lines(lines)
    if span and span[0] == span[1]:  # autostart = ["a", "b"]: one entry per line, please
        indent = re.match(r"\s*", lines[span[0]])[0]
        values = tomllib.loads("x = " + lines[span[0]].split("=", 1)[1].split("#")[0])["x"]
        lines[span[0]:span[0] + 1] = ([f"{indent}autostart = ["]
                                      + [f"{indent}    {json.dumps(v)}," for v in values] + [f"{indent}]"])
        span = array_lines(lines)
    return f, lines, span


def entries():
    """[{key, lineno, on, cmd}] for every autostart entry, switched off ones included."""
    _, lines, span = load()
    out = []
    if span:
        for i in range(span[0] + 1, span[1]):
            m = ENTRY.match(lines[i])
            if m:
                out.append({"key": str(i), "lineno": i, "on": not m["off"], "cmd": json.loads(m["str"])})
    return out


def label(e):
    return f"{'●' if e['on'] else '○'} {e['cmd'][:80]}" + ("" if e["on"] else "  (off)")


def rows():
    return [f"{e['key']}\t{label(e)}" for e in entries()] + ["__add\t  Add a startup app…"]


def edit_line(key, change):
    """change(line) -> new line, or None to delete it. Validated before keeping."""
    f, lines, _ = load()
    e = next((e for e in entries() if e["key"] == key), None)
    if not e:
        return False, "That entry changed, try again"
    new = change(lines[e["lineno"]])
    if new is None:
        del lines[e["lineno"]]
    else:
        lines[e["lineno"]] = new
    return cfg.write({f: "\n".join(lines)})


def toggle(key):
    def flip(line):
        m = ENTRY.match(line)
        if m["off"]:
            return m["indent"] + line[len(m["indent"]) + len(m["off"]):]
        return m["indent"] + "# " + line[len(m["indent"]):]
    e = next((e for e in entries() if e["key"] == key), None)
    ok, msg = edit_line(key, flip)
    return (f"{e['cmd'][:50]}: {'off' if e['on'] else 'on'} (from next login)" if ok and e else msg)


def run_now(key):
    e = next((e for e in entries() if e["key"] == key), None)
    if not e:
        return "Not found"
    subprocess.run(["umbriel", "msg", "spawn", e["cmd"]], capture_output=True)
    return f"Started {e['cmd'][:50]}"


def press(key, row):
    if row == "__add":
        return "accept" if key == "enter" else "ignore"
    if key == "enter":
        msg = toggle(row)
    elif key == "ctrl-r":
        msg = run_now(row)
    else:
        return "ignore"
    return f"reload({SELF} --rows)+change-header:{msg.replace(':', ' -')} · {HELP}"


# ---------- adding ----------

def desktop_apps():
    """(name, command) for installed apps, from their .desktop files."""
    import defaults  # reuse the .desktop reader from the default-apps menu
    out = []
    for did, a in defaults.apps().items():
        if a["hidden"] or not a["exec"]:
            continue
        try:
            args = [x for x in shlex.split(re.sub(r"%[fFuUdDnNickvm]", "", a["exec"])) if x]
        except ValueError:
            continue
        if args:
            out.append((a["name"], shlex.join(args)))
    return sorted(out, key=lambda na: na[0].lower())


def add():
    apps = desktop_apps()
    items = ["__type\t  Type a command…"] + [f"{i}\t{n}  ({c[:60]})" for i, (n, c) in enumerate(apps)]
    _, choice = ui.fzf(items, "Add", keyed=True, header="Enter: add · Esc: back")
    if choice is None:
        return ""
    if choice == "__type":
        try:
            cmd = input("Command to run at login: ").strip()
        except EOFError:
            return ""
        if not cmd:
            return ""
    else:
        cmd = apps[int(choice)][1]
    f, lines, span = load()
    if span:  # before the closing ], indented like the other entries
        last = next((l for l in reversed(lines[span[0] + 1:span[1]]) if ENTRY.match(l)), None)
        indent = ENTRY.match(last)["indent"] if last else "    "
        lines.insert(span[1], f"{indent}{json.dumps(cmd)},")
        text = "\n".join(lines)
    else:
        text = cfg.set_line("\n".join(lines), TABLE, "autostart", f"[\n    {json.dumps(cmd)},\n]")
    ok, msg = cfg.write({f: text})
    return f"Added {cmd[:60]} (from next login)" if ok else msg


def main():
    for tool in ("fzf", "umbriel"):
        if not shutil.which(tool):
            sys.exit(f"{tool} not found in PATH")
    status = ""
    while True:
        header = f"{status}\n{HELP}" if status else HELP
        key, choice = ui.fzf(rows(), "Startup", keyed=True, header=header, expect="ctrl-d",
                             bind=[f"{k}:transform({SELF} --press {k} {{1}})"
                                   for k in ("enter", "ctrl-r")])
        if choice is None:
            return
        status = ""
        if choice == "__add":
            status = add()
        elif key == "ctrl-d":
            e = next((e for e in entries() if e["key"] == choice), None)
            if e and ui.confirm(f"Remove {e['cmd'][:40]}?", "Yes, remove it from startup"):
                ok, msg = edit_line(choice, lambda line: None)
                status = "Removed" if ok else msg


# Shown in the control menu's search; picking one opens this page with it typed in.
SEARCH = ['Add a startup app']


if __name__ == "__main__":
    try:
        args = sys.argv[1:]
        if args[:1] == ["--rows"]:
            print("\n".join(rows()))
        elif args[:1] == ["--press"]:
            print(press(args[1], args[2]))
        else:
            main()
    except KeyboardInterrupt:
        print()
