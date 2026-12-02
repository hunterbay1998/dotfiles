#!/usr/bin/env python3
"""Search niri keybinds with fzf."""
import subprocess
from pathlib import Path

KEYBINDS_FILE = Path(__file__).resolve().parent.parent / "data" / "niri-keybinds.txt"

BLUE = "\033[34m"
YELLOW = "\033[33m"
GREY = "\033[90m"
RESET = "\033[0m"


def load_keybinds():
    """Return a list of (name, keys). Separators have keys set to None."""
    keybinds = []
    for line in KEYBINDS_FILE.read_text().splitlines():
        line = line.strip()
        if line.startswith("-----"):
            keybinds.append((line, None))
        elif " = " in line:
            name, keys = line.split(" = ", 1)
            alternatives = [k.strip().replace(" + ", "+") for k in keys.split(" / ")]
            keybinds.append((name.strip(), alternatives))
    return keybinds


def column_widths(keybinds):
    """Width of each column of alternatives, so they line up."""
    widths = []
    for _, alternatives in keybinds:
        for i, key in enumerate(alternatives or []):
            if i == len(widths):
                widths.append(0)
            widths[i] = max(widths[i], len(key))
    return widths


def format_line(name, alternatives, name_width, widths):
    if alternatives is None:  # separator
        return f"{GREY}{name}{RESET}"

    columns = []
    for i, key in enumerate(alternatives):
        is_last = i == len(alternatives) - 1
        padded = key if is_last else f"{key:<{widths[i]}}"
        columns.append(YELLOW + padded.replace("+", f"{GREY}+{YELLOW}"))

    keys = f"{GREY}  or  ".join(columns)
    return f"{BLUE}{name:<{name_width}}{GREY} = {keys}{RESET}"


def fzf(lines):
    result = subprocess.run(
        [
            "fzf",
            "--ansi",
            "--reverse",
            "--border=rounded",
            "--border-label= niri keybinds ",
            "--prompt=  ",
            "--pointer=▶",
            "--info=inline-right",
            "--no-scrollbar",
        ],
        input="\n".join(lines),
        stdout=subprocess.PIPE,
        text=True,
    )
    return result.stdout.strip()


def main():
    keybinds = load_keybinds()
    name_width = max(len(name) for name, keys in keybinds if keys)
    widths = column_widths(keybinds)
    print(fzf(format_line(name, keys, name_width, widths) for name, keys in keybinds))


if __name__ == "__main__":
    main()
