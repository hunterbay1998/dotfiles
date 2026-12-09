#!/usr/bin/env python3
"""Keybinds: look up the keys for niri, Neovim and anything else you add.

Pick a program, then search its binds. niri's come straight from
.config/niri/keybinds.kdl, and Enter on one runs it. Neovim's come from
.config/nvim/KEYBINDINGS.md.

To add another program, put a line in SOURCES below. A Markdown file in the
same style as KEYBINDINGS.md ("## Section", then "keys — what it does")
needs nothing else.

Keys:  Enter = run the bind (niri)   Esc = back
"""
import re
import shlex
import subprocess
from importlib.machinery import SourceFileLoader
from pathlib import Path

import ui

TITLE = "Keys"
REPO = Path(__file__).resolve().parents[5]  # .config/umbriel/scripts/control-panel/pages -> dotfiles
NIRI_SCRIPT = REPO / ".config" / "niri" / "scripts" / "niri-keybinds"  # reads keybinds.kdl


# ---------- sources: each returns [(section, [(name, keys, action or None), ...]), ...] ----------

def niri():
    nk = SourceFileLoader("niri_keybinds", str(NIRI_SCRIPT)).load_module()
    rows = nk.merge(nk.read_binds())
    nk.MD_FILE.write_text(nk.build_markdown(rows))  # keep keybinds.md (the cheatsheet) current
    sections = []
    for group in nk.GROUPS:
        binds = []
        for name, row in rows[group].items():
            bind = row["binds"][0]
            runnable = not bind["collapsed"] and "keybinds" not in bind["action"]
            action = nk.niri_command(bind["action"]) if runnable else None
            binds.append((name, ", ".join(row["keys"]), action))
        if binds:
            sections.append((group, binds))
    return sections


def markdown(path):
    """A KEYBINDINGS.md-style file: '## Section' headings, then 'keys — what it does' lines."""
    def read():
        sections, current = [], None
        for line in Path(path).read_text().splitlines():
            if line.startswith("## "):
                current = (line[3:].strip(), [])
                sections.append(current)
            elif " — " in line and current:
                keys, what = line.split(" — ", 1)
                current[1].append((what.strip(), keys.strip(), None))
        return [s for s in sections if s[1]]
    return read


SOURCES = {
    "niri": niri,
    "nvim": markdown(REPO / ".config" / "nvim" / "KEYBINDINGS.md"),
}


# ---------- menus ----------

def run_bind(command):
    """Run a niri bind once the menu has gone, so it acts on the window you were in."""
    if ui.ROFI:
        ui.rofi_mode.SESSION.close()
    subprocess.Popen(["sh", "-c", f"sleep 0.3; {shlex.join(command)}"], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ui.close_all()


def show(name):
    sections = SOURCES[name]()
    width = max(len(b[0]) for _, binds in sections for b in binds)
    items, actions = [], {}
    for section, binds in sections:
        items.append(f"-\t── {section} ──")
        for bind_name, keys, action in binds:
            key = str(len(actions))
            actions[key] = action
            items.append(f"{key}\t{bind_name:<{width}}  {keys}")
    header = "Enter: run · Esc: back" if any(actions.values()) else "Esc: back"
    while True:
        _, choice = ui.fzf(items, name, keyed=True, header=header, bind=["load:pos(2)"])
        if choice is None:
            return
        if actions.get(choice):
            run_bind(actions[choice])


def main():
    while True:
        _, choice = ui.fzf([f"{n}\t{n}" for n in SOURCES], "Keybinds", keyed=True)
        if choice is None:
            return
        show(choice)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
