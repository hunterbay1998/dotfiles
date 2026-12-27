# Python pathlib

pathlib lets Python work with files and folders: find them, check them, make them, move them.

Put this at the top of every script that uses it:

```python
from pathlib import Path
```

Don't name your script `pathlib.py`, it breaks the import.

## Start here

This prints the name of every file in a folder:

```python
from pathlib import Path

base = Path.home() / "Documents" / "pathlib"

for item in base.iterdir():
    if item.is_file():
        print(item.name)
```

1. `base` is the folder to look in
2. `base.iterdir()` gives you each thing in that folder, one at a time
3. `item.is_file()` skips anything that isn't a file
4. `item.name` is just the filename, not the whole path

The rest of these notes use the same `base`. Pretend the folder looks like this:

```
pathlib/
├── cat.png
├── notes.txt
└── docs/
```

## 1. Make a path

- `Path.home()` is your home folder, `/home/<user>`
- `/` joins the parts together

```python
base = Path.home() / "Documents" / "pathlib"
file = base / "notes.txt"

print(file)    # /home/<user>/Documents/pathlib/notes.txt
```

A path is only a location, like an address. Writing one doesn't create the file, and it can point to something that doesn't exist.

**Quotes or no quotes?** Quotes mean that exact text. No quotes means a variable.

```python
name = "docs"

base / name      # .../pathlib/docs
base / "name"    # .../pathlib/name
```

## 2. Get part of a path

No brackets on these:

```python
file = base / "notes.txt"

file.name      # notes.txt
file.stem      # notes
file.suffix    # .txt
file.parent    # /home/<user>/Documents/pathlib
```

- `.suffix` includes the dot, so compare with `".txt"`, not `"txt"`

## 3. Check what's there

These need brackets, and give you `True` or `False`:

```python
file.exists()     # is anything there?
file.is_file()    # is it there, and a file?
file.is_dir()     # is it there, and a folder?
```

"dir" is short for directory, which means folder.

## 4. Look inside a folder

### Everything: .iterdir()

```python
for item in base.iterdir():
    print(item.name)
```

Prints `cat.png`, `notes.txt` and `docs`, in any order. It doesn't look inside `docs`.

### Only some files: .glob()

`*` means "anything", so `"*.txt"` is anything ending in `.txt`:

```python
for item in sorted(base.glob("*.txt")):
    print(item.name)    # notes.txt
```

- `sorted()` puts them in order. Use it when moving files too, so the full list is made before anything moves
- `.rglob("*.txt")` also looks inside subfolders
- It takes one pattern at a time. For several, loop over a list of them

## 5. Make a folder

```python
folder = base / "images"
folder.mkdir(exist_ok=True)
```

- `exist_ok=True` means no error if the folder is already there
- `parents=True` also makes any missing folders above it
- Always write the option's name. `mkdir(True)` runs, but sets the wrong permissions on the folder

## 6. Move or rename a file

Both use `.rename()`. Give it the full new path:

```python
old = base / "cat.png"
new = base / "images" / "cat.png"

print(old, "to", new)    # check it first
old.rename(new)
```

- Same folder, new name: renames it
- Different folder: moves it. That folder has to exist already

> **Careful:** on Linux, if a file with the new name already exists, it gets replaced without asking.

## When it goes wrong

| What happened | Why | Fix |
|---------------|-----|-----|
| Nothing prints | `is_dir()` skips files, `is_file()` skips folders | Use the other one, or remove the `if` |
| `NameError: name 'Path' is not defined` | Missing import | Add `from pathlib import Path` |
| `FileNotFoundError` | The path is wrong or not there | `print(base)` and `print(base.exists())` |
| `FileExistsError` from `mkdir` | The folder is already there | Add `exist_ok=True` |
| The `if` always runs | Missing brackets, `item.is_file` | `item.is_file()` |

## Full example: file organiser

Sorts the files in a folder into `images`, `docs` and `code`.

```python
from pathlib import Path

base = Path.home() / "Documents" / "pathlib"

# folder name: which files go in it
folders = {
    "images": ["*.jpg", "*.png", "*.svg"],
    "docs": ["*.txt", "*.md", "*.pdf", "*.docx"],
    "code": ["*.py", "*.sh", "*.html"],
}

for folder_name, patterns in folders.items():    # one folder at a time
    folder = base / folder_name
    folder.mkdir(exist_ok=True)

    for pattern in patterns:                     # one file type at a time
        for x in sorted(base.glob(pattern)):     # each file of that type
            if x.name != "path.py":              # don't move this script
                print("moving", x.name, "to", folder_name)
                x.rename(folder / x.name)
```

- `folders` is a **dict**. It stores pairs: a key (the folder name) and its value (the list of patterns)
- `.items()` gives you both at once, so `folder_name` is `"images"` and `patterns` is its list
- To add another folder, add one line to the dict: `"music": ["*.mp3", "*.flac"],`

## Cheat sheet

| I want | Use |
|--------|-----|
| The filename | `p.name` |
| The filename without the extension | `p.stem` |
| The extension | `p.suffix` |
| The folder it's in | `p.parent` |
| Is it there? | `p.exists()` |
| Is it a file / folder? | `p.is_file()` / `p.is_dir()` |
| Everything in a folder | `p.iterdir()` |
| Only some files | `p.glob("*.txt")` |
| Same, plus subfolders | `p.rglob("*.txt")` |
| Make a folder | `p.mkdir(exist_ok=True)` |
| Move or rename | `p.rename(new)` |
