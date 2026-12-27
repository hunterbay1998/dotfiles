# Python argparse

argparse lets you give your script information when you run it, like `python greet.py Bailey --loud`.

```python
import argparse
```

Don't name your script `argparse.py`, it breaks the import.

## Start here

Save this as `greet.py`:

```python
import argparse

parser = argparse.ArgumentParser(description="Say hello")
parser.add_argument("name", help="who to greet")
args = parser.parse_args()

print(f"Hello {args.name}")
```

Run it:

```
$ python greet.py Bailey
Hello Bailey
```

1. `parser` is the thing that reads what you typed
2. `add_argument("name")` says your script needs a name
3. `parse_args()` reads it. This goes after all the `add_argument` lines
4. `args.name` is what you typed

You get a help page for free with `python greet.py --help`.

**Why not `input()`?** `input()` stops and waits for you. With argparse you can put the script in an alias or another script, and it just runs.

## 1. Must have, or optional?

The dashes decide:

```python
parser.add_argument("name")       # no dashes: you must give it
parser.add_argument("--title")    # dashes: optional, None if left out
```

```
$ python greet.py Bailey --title Sir
```

### Short versions

```python
parser.add_argument("-t", "--title")
```

Now `-t Sir` works too. You still use `args.title`.

## 2. On or off

```python
parser.add_argument("--loud", action="store_true")
```

- `args.loud` is `True` if you type `--loud`, and `False` if you don't

## 3. Numbers

What you type is text, unless you say otherwise:

```python
parser.add_argument("--times", type=int, default=1)
```

- `type=int` turns it into a whole number, and gives a clear error if it isn't one
- `default=1` is used when you leave it out

## 4. Files

```python
from pathlib import Path

parser.add_argument("folder", type=Path)
```

- `args.folder` is now a `Path`, so `args.folder.iterdir()` works
- It doesn't check that the folder exists, do that yourself

## 5. Only allow some answers

```python
parser.add_argument("--size", choices=["small", "big"], default="small")
```

## 6. More than one

```python
parser.add_argument("files", nargs="+")
```

- `args.files` is a list
- `"+"` means one or more. `"*"` means none or more

## When it goes wrong

| What happened | Why | Fix |
|---------------|-----|-----|
| `the following arguments are required: name` | You left it out | Type it after the script name |
| `unrecognized arguments` | A typo, or no `add_argument` for it | Check `--help` |
| `invalid int value: 'abc'` | `type=int` got text | Give it a number |
| `args` has no attribute `dry-run` | Dashes turn into underscores | `--dry-run` is `args.dry_run` |
| Adding 1 to a number fails | It's still text | `type=int` |
| Text with a space gets split up | The shell splits on spaces | Put quotes round it: `"Bailey J"` |

## Full example: list files

Save this as `list_files.py`:

```python
import argparse
from pathlib import Path

parser = argparse.ArgumentParser(description="List the files in a folder")
parser.add_argument("folder", type=Path, help="folder to look in")
parser.add_argument("-e", "--ending", default="", help="only this type, like .txt")
parser.add_argument("-c", "--count", action="store_true", help="show how many")
args = parser.parse_args()

if not args.folder.is_dir():
    parser.error(f"{args.folder} is not a folder")    # shows this and stops

total = 0

for item in sorted(args.folder.iterdir()):
    if item.is_file() and item.name.endswith(args.ending):
        print(item.name)
        total += 1

if args.count:
    print(total, "files")
```

```
$ python list_files.py ~/Documents --ending .txt --count
```

## Cheat sheet

| I want | Use |
|--------|-----|
| Something you must give | `add_argument("name")` |
| Something optional | `add_argument("--title")` |
| A short version | `add_argument("-t", "--title")` |
| On or off | `action="store_true"` |
| A number | `type=int` |
| A path | `type=Path` |
| A value if left out | `default=1` |
| Only some answers | `choices=["a", "b"]` |
| A list | `nargs="+"` |
| Text for the help page | `help="..."` |
