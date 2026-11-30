#!/usr/bin/env python3
import subprocess
from pathlib import Path

KEYBINDS_FILE = Path(__file__).parent / "niri-keybinds.txt"


def fzf(items):
    result = subprocess.run(
        ["fzf", "--prompt=Keybinds> "],
        input="\n".join(items),
        stdout=subprocess.PIPE,
        text=True
    )
    return result.stdout.strip()


with open(KEYBINDS_FILE) as f:
    keybinds = [line.strip() for line in f if " = " in line]

choice = fzf(keybinds)
print(choice)
