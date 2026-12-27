# Python subprocess

subprocess lets Python run terminal commands, like `pacman` or `lsblk`, and use what they print.

```python
import subprocess
```

Don't name your script `subprocess.py`, it breaks the import.

## Start here

This counts the packages you've installed:

```python
import subprocess

result = subprocess.run(
    ["pacman", "-Qeq"],
    capture_output=True,
    text=True,
    check=True,
)

packages = result.stdout.split()
print(f"{len(packages)} packages")
```

1. `subprocess.run()` runs `pacman -Qeq` and waits for it to finish
2. `result` holds everything about how it went
3. `result.stdout` is the text the command printed
4. `.split()` turns that text into a list, one package per item

The three options are explained below. You'll nearly always want all three when you use the output.

## 1. Run a command

Write the command as a **list**, with each part as its own item:

```python
subprocess.run(["echo", "hello there"])    # like typing: echo "hello there"
```

- You split it up where the spaces would be in the terminal
- A filename with spaces in it stays as one item, no extra quotes needed
- You may see `shell=True` online. Avoid it: if a filename or something typed in has special characters, it can run commands you didn't mean

With no options, it prints straight to your terminal, as if you'd typed it yourself.

## 2. Use the output: capture_output and text

```python
result = subprocess.run(["echo", "hello"], capture_output=True, text=True)

print(result.stdout)    # hello
```

| Option | With it | Without it |
|--------|---------|------------|
| `capture_output=True` | The output goes into `result` | It goes to the screen, and `result.stdout` is `None` |
| `text=True` | You get normal text | You get bytes, like `b'hello\n'` |

**Want to use the output? Capture it. Only want to see it? Don't.**

What's in `result`:

- `result.stdout`: the normal output
- `result.stderr`: the error messages, kept separate
- `result.returncode`: `0` means it worked, anything else usually means it failed

## 3. Stop if it fails: check

Without `check=True`, a failed command is ignored and your script carries on.

With it, you get a `CalledProcessError` you can catch:

```python
try:
    subprocess.run(
        ["ls", "/not/a/folder"],
        capture_output=True,
        text=True,
        check=True,
    )
except subprocess.CalledProcessError as e:
    print("It failed:", e.stderr)
```

> **Careful:** always use `check=True` in scripts that delete, move or mount things. You want it to stop, not carry on.

## 4. Turn the output into a list

```python
"firefox\nneovim\n".split()          # ['firefox', 'neovim']
"my file\nother\n".splitlines()      # ['my file', 'other']
```

- `.split()` splits on every space and new line
- `.splitlines()` only splits on new lines. Use it if a line could have spaces in it

## 5. Better than splitting: JSON

Output with columns is made for people to read, and splitting it breaks easily. An empty column or a name with a space puts everything in the wrong place.

Many commands can give you JSON instead, which Python turns into dicts and lists:

```python
import json

result = subprocess.run(
    ["lsblk", "-J", "-o", "NAME,SIZE"],
    capture_output=True,
    text=True,
    check=True,
)

data = json.loads(result.stdout)

for device in data["blockdevices"]:
    print(device["name"], device["size"])
```

| Command | JSON option |
|---------|-------------|
| `lsblk` | `-J` |
| `ip addr` | `ip -j addr` |
| `journalctl` | `-o json` (one JSON object per line) |

Check `man <command>` for a JSON option before you split anything.

**`data` is only a copy.** Changing it doesn't change your system. To do that, run another command:

1. **Read:** run a command to see what's there
2. **Decide:** use Python to pick what you want
3. **Act:** run a command that does it

## 6. Shell or Python?

| Use a shell alias or function for | Use Python for |
|-----------------------------------|----------------|
| Shortcuts for one command | Lots of `if`s and loops |
| Changing folder with `cd` | Working with JSON |
| Setting environment variables | Handling errors properly |

- A Python script can't change your terminal's folder. It runs separately, so its `cd` ends when it does

## When it goes wrong

| What happened | Why | Fix |
|---------------|-----|-----|
| `FileNotFoundError` with the command's name | It isn't installed, or the whole command is one string | `["pacman", "-Qeq"]`, not `"pacman -Qeq"` |
| `result.stdout` is `None` | You didn't capture it | `capture_output=True` |
| The output looks like `b'...'` | It's bytes | `text=True` |
| `result.stdout` is empty | The command failed, or printed to stderr | Add `check=True`, and print `result.stderr` |
| `CalledProcessError` | The command failed | Print `e.stderr` to see why |
| `~` or `*` doesn't work | The shell normally fills those in | Use `Path.home()` and `.glob()` from pathlib |

## Full example: are these installed?

```python
import subprocess

wanted = ["git", "neovim", "not-a-real-package"]

result = subprocess.run(
    ["pacman", "-Qq"],
    capture_output=True,
    text=True,
    check=True,
)
installed = result.stdout.split()

for package in wanted:
    if package in installed:
        print(package, "is installed")
    else:
        print(package, "is missing")
```

## Cheat sheet

| I want | Use |
|--------|-----|
| Run a command | `subprocess.run(["ls", "-l"])` |
| Keep the output | `capture_output=True, text=True` |
| Stop if it fails | `check=True` |
| The output | `result.stdout` |
| The error messages | `result.stderr` |
| Did it work? | `result.returncode == 0` |
| Output to a list | `result.stdout.splitlines()` |
| JSON to a dict | `json.loads(result.stdout)` |
