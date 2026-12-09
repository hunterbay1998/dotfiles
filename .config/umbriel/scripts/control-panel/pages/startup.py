#!/usr/bin/env python3
"""Startup apps: what niri launches when you log in.

Switching one off comments the line out (so it's easy to switch back on);
removing deletes it. Add an installed app or type any command. Every change
is checked with `niri validate`. Login services are in the services menu
(Ctrl-T there for user services).

Keys:  Enter = on/off   Ctrl-D = remove   Ctrl-R = run it now   Esc = quit
"""
import os
import re
import shlex
import shutil
import subprocess
import sys

import niricfg
import ui

SELF = f"{shlex.quote(sys.executable)} {shlex.quote(os.path.abspath(__file__))}"
HELP = "Enter: on/off · Ctrl-D: remove · Ctrl-R: run now · Esc: quit"
LINE = re.compile(r"^(?P<off>//\s*)?(?P<cmd>spawn(?:-sh)?-at-startup)\s+(?P<args>\S.*?)\s*$")
STRING = re.compile(r'"((?:\\.|[^"\\])*)"')


def kdl_quote(s):
    return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'


def entries():
    """[{key, file, lineno, on, sh, args}] for every top-level startup line in the niri config."""
    out = []
    for f in niricfg.files():
        try:
            lines = f.read_text().splitlines()
        except OSError:
            continue
        for i, line in enumerate(lines):
            m = LINE.match(line)  # top level only: no indentation
            if not m:
                continue
            args = [re.sub(r"\\(.)", r"\1", a) for a in STRING.findall(m["args"])]
            if args:
                out.append({"key": f"{f}:{i}", "file": f, "lineno": i, "on": not m["off"],
                            "sh": m["cmd"] == "spawn-sh-at-startup", "args": args})
    return out


def label(e):
    cmd = e["args"][0] if e["sh"] else shlex.join(e["args"])
    return f"{'●' if e['on'] else '○'} {cmd[:80]}" + ("" if e["on"] else "  (off)")


def rows():
    out = [f"{e['key']}\t{label(e)}" for e in entries()]
    return out + ["__add\t  Add a startup app…"]


def edit_line(key, change):
    """change(line) -> new line, or None to delete it. Validated before keeping."""
    e = next((e for e in entries() if e["key"] == key), None)
    if not e:
        return False, "That entry changed, try again"
    lines = e["file"].read_text().split("\n")
    new = change(lines[e["lineno"]])
    if new is None:
        del lines[e["lineno"]]
    else:
        lines[e["lineno"]] = new
    return niricfg.write(e["file"], "\n".join(lines))


def toggle(key):
    def flip(line):
        return line.split("//", 1)[1].lstrip() if line.lstrip().startswith("//") else "// " + line
    ok, msg = edit_line(key, flip)
    e = next((e for e in entries() if e["key"] == key), None)
    return (f"{shlex.join(e['args'])[:50]}: {'on' if e['on'] else 'off'} (from next login)"
            if ok and e else msg)


def run_now(key):
    e = next((e for e in entries() if e["key"] == key), None)
    if not e:
        return "Not found"
    cmd = ["niri", "msg", "action", "spawn-sh" if e["sh"] else "spawn", "--", *e["args"]]
    subprocess.run(cmd, capture_output=True)
    return f"Started {e['args'][0][:50]}"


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
    """(name, args) for installed apps, from their .desktop files."""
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
            out.append((a["name"], args))
    return sorted(out, key=lambda na: na[0].lower())


def add():
    apps = desktop_apps()
    items = ["__type\t  Type a command…"] + [f"{i}\t{n}  ({shlex.join(a)[:60]})"
                                            for i, (n, a) in enumerate(apps)]
    _, choice = ui.fzf(items, "Add", keyed=True, header="Enter: add · Esc: back")
    if choice is None:
        return ""
    if choice == "__type":
        try:
            text = input("Command to run at login: ").strip()
        except EOFError:
            return ""
        try:
            args = shlex.split(text)
        except ValueError as err:
            return f"Couldn't read that command: {err}"
        if not args:
            return ""
    else:
        args = apps[int(choice)][1]
    line = "spawn-at-startup " + " ".join(kdl_quote(a) for a in args)
    f = niricfg.MAIN
    lines = f.read_text().split("\n")
    # after the last startup line in config.kdl, else at the end
    last = max((i for i, l in enumerate(lines) if LINE.match(l)), default=len(lines) - 1)
    lines.insert(last + 1, line)
    ok, msg = niricfg.write(f, "\n".join(lines))
    return f"Added {shlex.join(args)[:60]} (from next login)" if ok else msg


def main():
    for tool in ("fzf", "niri"):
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
            if e and ui.confirm(f"Remove {e['args'][0][:40]}?", "Yes, remove it from startup"):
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
