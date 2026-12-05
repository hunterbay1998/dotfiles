#!/usr/bin/env python3
"""Web links: open your bookmarked sites in the browser, add or remove them.

The list is ~/.config/quickshell/weblinks.json, shared with the Quickshell
launcher, so a link added here shows up there too. Opening a link closes the
menu.

Keys:  Enter  = open in the browser
       Ctrl-D = remove the link
"""
import json
import subprocess
import sys
from pathlib import Path

import ui

TITLE = "Web"
LINKS = Path(__file__).resolve().parents[3] / ".config" / "quickshell" / "weblinks.json"
ADD = "__add"


def load():
    try:
        return json.loads(LINKS.read_text())["links"]
    except (OSError, ValueError, KeyError):
        return []


def save(links):
    """One link per line, like the hand-written file."""
    rows = ",\n".join("    " + json.dumps(l, ensure_ascii=False) for l in links)
    LINKS.write_text('{\n  "links": [\n' + rows + "\n  ]\n}\n")


def ask(prompt):
    try:
        return input(prompt).strip()
    except (EOFError, KeyboardInterrupt):
        return ""


def add(links):
    name = ask("Name: ")
    if not name:
        return
    url = ask("URL: ")
    if not url:
        return
    if "://" not in url:
        url = "https://" + url
    links.append({"name": name, "url": url, "glyph": "", "tags": ""})
    save(links)


def open_link(url):
    if ui.ROFI:
        ui.rofi_mode.SESSION.close()  # get the menu out of the way before the browser shows
    subprocess.Popen(["xdg-open", url], stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL,
                     stderr=subprocess.DEVNULL, start_new_session=True)
    ui.close_all()


def main():
    while True:
        links = load()
        items = [f"{i}\t{l.get('glyph') or chr(0xf0ac)}  {l['name']}" for i, l in enumerate(links)]
        items.append(f"{ADD}\t+  Add a link…")
        key, choice = ui.fzf(items, "Web", keyed=True, expect="ctrl-d",
                             header="Enter: open · Ctrl+D: remove · Esc: back")
        if choice is None:
            return
        if choice == ADD:
            add(links)
            continue
        link = links[int(choice)]
        if key == "ctrl-d":
            if ui.confirm(f"Remove {link['name']}?", "Yes, remove it"):
                del links[int(choice)]
                save(links)
            continue
        open_link(link["url"])


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        print()
