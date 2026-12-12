#!/usr/bin/env python3
"""Keybinds: look up the keys for Umbriel, Neovim, kitty, tmux and anything else you add.

Pick a program, then search its binds. All of them are read live, so they
always match your current setup:
  umbriel  .config/umbriel/keybinds.toml (sections from its "# ─── Name ───"
           comments). Enter on one runs it.
  nvim     every keymap with a description, asked from Neovim itself
           (LazyVim, plugins, lua/config/keymaps.lua). Binds that only appear
           once a language server attaches (gd, K, ...) are not listed.
  kitty    kitty's built-in shortcuts for Linux, plus any `map` lines in
           kitty.conf.
  tmux     every bind from the running tmux server, or from tmux.conf if tmux
           isn't running. Binds that differ from stock tmux are listed first.

To add another program, put a function in SOURCES below that returns
[(section, [(name, keys, action or None), ...]), ...].

Keys:  Enter = run the bind (umbriel)   Esc = back
"""
import json
import re
import subprocess
import tomllib
from pathlib import Path

import ui

TITLE = "Keys"
REPO = Path(__file__).resolve().parents[5]  # .config/umbriel/scripts/control-panel/pages -> dotfiles
UMBRIEL_BINDS = REPO / ".config" / "umbriel" / "keybinds.toml"


def pretty_keys(keys):
    """'Mod+Shift+E' -> 'Super+Shift+E'."""
    return "+".join("Super" if k == "Mod" else k for k in keys.split("+"))


# ---------- sources: each returns [(section, [(name, keys, action or None), ...]), ...] ----------

def umbriel():
    """keybinds.toml, grouped by its '# ─── Section ───' comments."""
    text = UMBRIEL_BINDS.read_text()
    binds = tomllib.loads(text)["keybinds"]
    sections, current = [], None
    for line in text.splitlines():
        heading = re.match(r"#\s*─+\s*(.+?)\s*─+\s*$", line)
        if heading:
            current = (heading.group(1), [])
            sections.append(current)
            continue
        key = re.match(r'\s*"([^"]+)"\s*=', line)
        if not key or key.group(1) not in binds:
            continue
        if current is None:
            current = ("General", [])
            sections.append(current)
        value = binds[key.group(1)]
        action = value["action"] if isinstance(value, dict) else value
        name = action[len("spawn "):] if action.startswith("spawn ") else action
        if len(name) > 70:
            name = name[:67] + "..."
        current[1].append((name, pretty_keys(key.group(1)), action))
    return [s for s in sections if s[1]]


NVIM_DUMP = r"""
local out = {}
for _, mode in ipairs({ "n", "v", "x", "o", "i", "t", "c" }) do
  for _, m in ipairs(vim.api.nvim_get_keymap(mode)) do
    if m.desc and m.desc ~= "" then
      table.insert(out, { mode = mode, lhs = m.lhs, desc = m.desc })
    end
  end
end
io.stdout:write(vim.json.encode({ leader = vim.g.mapleader or "\\", maps = out }))
"""

NVIM_MODES = {"n": "Normal", "v": "Visual", "x": "Visual", "o": "Operator pending",
              "i": "Insert", "t": "Terminal", "c": "Command line"}


def nvim_keys(lhs, leader):
    """Neovim stores <leader> already expanded (' ff'); show it as 'Space ff'."""
    if leader and lhs.startswith(leader):
        rest = lhs[len(leader):].replace(" ", "Space")
        return ("Space" if leader == " " else leader) + " " + rest
    return lhs


def nvim():
    """Every described keymap, straight from a headless Neovim with your config."""
    result = subprocess.run(["nvim", "--headless", "-c", "lua " + NVIM_DUMP.replace("\n", " "), "-c", "qa!"],
                            capture_output=True, text=True, timeout=30)
    data = json.loads(result.stdout or result.stderr)
    leader = data["leader"]
    sections, seen = {}, set()
    for m in sorted(data["maps"], key=lambda m: m["lhs"].lower()):
        mode = NVIM_MODES[m["mode"]]
        if (mode, m["lhs"]) in seen:  # 'v' and 'x' often hold the same map
            continue
        seen.add((mode, m["lhs"]))
        sections.setdefault(mode, []).append((m["desc"], nvim_keys(m["lhs"], leader), None))
    order = ["Normal", "Visual", "Operator pending", "Insert", "Terminal", "Command line"]
    return [(mode, sections[mode]) for mode in order if mode in sections]


KITTY_DUMP = r"""
import json, sys
from kitty.options.definition import definition
defaults = [dict(group=m.group.title, name=m.short_text, keys=m.key_text, action=m.action_def)
            for m in definition.iter_all_maps() if m.only in ('', None, 'linux')]
sys.stdout.write(json.dumps(defaults))
"""


def kitty_mod():
    """kitty_mod from kitty.conf (kitty's default is ctrl+shift)."""
    mod = "ctrl+shift"
    conf = Path.home() / ".config" / "kitty" / "kitty.conf"
    if conf.exists():
        for line in conf.read_text().splitlines():
            parts = line.split()
            if len(parts) >= 2 and parts[0] == "kitty_mod":
                mod = parts[1]
    return mod


def kitty_pretty(keys, mod):
    keys = keys.replace("kitty_mod", mod)
    return " ".join("+".join(k[:1].upper() + k[1:] for k in chord.split("+")) for chord in keys.split())


def kitty():
    """kitty's documented Linux shortcuts, then your own `map` lines from kitty.conf."""
    result = subprocess.run(["kitty", "+runpy", KITTY_DUMP], capture_output=True, text=True, timeout=30)
    mod = kitty_mod()
    sections = {}
    for m in json.loads(result.stdout):
        sections.setdefault(m["group"], []).append((m["name"], kitty_pretty(m["keys"], mod), None))
    custom = []
    for conf in sorted((Path.home() / ".config" / "kitty").glob("*.conf")):
        for line in conf.read_text().splitlines():
            parts = line.split(maxsplit=2)
            if len(parts) == 3 and parts[0] == "map":
                custom.append((parts[2], kitty_pretty(parts[1], mod), None))
    out = [("Your maps (kitty.conf)", custom)] if custom else []
    return out + list(sections.items())


TMUX_CONF = Path.home() / ".config" / "tmux" / "tmux.conf"
TMUX_KEYS = {"PPage": "PageUp", "NPage": "PageDown", "DC": "Delete", "IC": "Insert",
             "BSpace": "Backspace", "BTab": "Shift+Tab"}
TMUX_MODS = {"C": "Ctrl", "M": "Alt", "S": "Shift"}
# The first section whose pattern matches the start of a bind's command gets it.
TMUX_SECTIONS = [
    ("Copy and paste", r"copy-mode|paste-buffer|choose-buffer|list-buffers|delete-buffer"),
    ("Sessions", r"switch-client -[lnp]|choose-client|choose-tree -Zs|detach-client|suspend-client"
                 r"|.*rename-session|.*switch-mode -ks"),
    ("Layouts and resizing", r"next-layout|select-layout|rotate-window|resize-pane -[UDLR]|if-shell.*\{ resize-pane"),
    ("Windows", r"new-window|next-window|previous-window|last-window|select-window|choose-tree -Zw"
                r"|.*(rename|move|find|kill)-window|.*select-window|.*switch-mode -kw"),
    ("Panes", r".*(-pane|split-window|display-panes)|switch-client -T move"),
]


def tmux_pretty(key):
    """'C-b' -> 'Ctrl+b', 'M-Up' -> 'Alt+Up'. Letters keep their case: c and C differ."""
    mods = []
    while len(key) > 2 and key[1] == "-" and key[0] in TMUX_MODS:
        mods.append(TMUX_MODS[key[0]])
        key = key[2:]
    return "+".join(mods + [TMUX_KEYS.get(key, key)])


def tmux_copy_name(command):
    """Copy mode binds have no notes: 'send-keys -X next-word' -> 'next word'."""
    prompt = re.search(r'-p "\((.+?)\)"', command)
    if prompt:
        return prompt.group(1)
    action = re.match(r"send-keys -F?X ([a-z-]+)(.*)", command)
    if not action:
        return command
    return action.group(1).replace("-", " ") + (" (word under cursor)" if "cursor_word" in action.group(2) else "")


def tmux_run(server, *args):
    return subprocess.run(["tmux", *server, *args], capture_output=True, text=True, timeout=10)


def tmux_binds(server):
    """{(table, key): (note, command)} for every bind on a tmux server."""
    result = tmux_run(server, "start-server", ";", "list-keys", "-F",
                      "#{key_table}\t#{key_string}\t#{key_note}\t#{key_command}")
    rows = (line.split("\t", 3) for line in result.stdout.splitlines())
    return {(table, key): (note, command) for table, key, note, command in rows}


def tmux():
    """Binds from your tmux, with the ones you changed from stock tmux on top."""
    # Both -L servers are private and have no sessions, so they exit straight away.
    stock = tmux_binds(["-L", "keybinds-stock", "-f", "/dev/null"])
    running = tmux_run([], "list-sessions").returncode == 0
    server = [] if running else ["-L", "keybinds-conf", "-f", str(TMUX_CONF)]
    binds = tmux_binds(server)
    prefix, mode_keys = tmux_run(server, "start-server", ";", "show-options", "-gv", "prefix", ";",
                                 "show-options", "-gwv", "mode-keys").stdout.split()
    copy_table = "copy-mode-vi" if mode_keys == "vi" else "copy-mode"

    sections = {name: [] for name in ["Your binds (tmux.conf)", "Panes", "Windows", "Sessions",
                                      "Layouts and resizing", "Copy and paste", "Other",
                                      "No prefix", "Copy mode"]}
    for (table, key), (note, command) in binds.items():
        if "Mouse" in key or "Wheel" in key or "Click" in key:
            continue
        if table == copy_table and re.search(r"-p \(repeat\)", command):
            continue  # 1-9 just type a repeat count
        name = note or tmux_copy_name(command)
        if len(name) > 70:
            name = name[:67] + "..."
        keys = tmux_pretty(key)
        if table == "prefix":
            keys = f"{tmux_pretty(prefix)} {keys}"
            section = next((s for s, pattern in TMUX_SECTIONS if re.match(pattern, command)), "Other")
        elif table == "root":
            section = "No prefix"
        elif table == copy_table:
            section = "Copy mode"
        else:
            continue
        if stock.get((table, key), ("", ""))[1] != command:
            section = "Your binds (tmux.conf)"
        sections[section].append((name, keys, None))
    return [s for s in sections.items() if s[1]]


SOURCES = {
    "umbriel": umbriel,
    "nvim": nvim,
    "kitty": kitty,
    "tmux": tmux,
}


# ---------- menus ----------

def run_bind(action):
    """Run a bind once the menu has gone, so it acts on the window you were in.

    action is an Umbriel action string.
    """
    if action.startswith("spawn "):
        command = action[len("spawn "):]
    else:
        command = "umbriel msg " + action
    subprocess.Popen(["sh", "-c", f"sleep 0.3; {command}"], start_new_session=True,
                     stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    ui.close_all()


def show(name):
    sections = SOURCES[name]()
    # Keys first, so they stay visible however long the names are.
    # Pad to the longest keys, but no more than 28 so names keep their room.
    width = min(max(len(b[1]) for _, binds in sections for b in binds), 28)
    items, actions = [], {}
    for section, binds in sections:
        items.append(f"-\t── {section} ──")
        for bind_name, keys, action in binds:
            key = str(len(actions))
            actions[key] = action
            items.append(f"{key}\t{keys:<{width}}  {bind_name}")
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
