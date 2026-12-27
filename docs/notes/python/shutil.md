# Python shutil

shutil copies, moves and deletes files and whole folders. It fills in what pathlib doesn't do.

```python
import shutil
from pathlib import Path
```

Don't name your script `shutil.py`, it breaks the import.

## Start here

This makes a backup copy of a file:

```python
import shutil
from pathlib import Path

base = Path.home() / "Documents" / "shutil"

shutil.copy2(base / "notes.txt", base / "notes_backup.txt")
```

1. The first path is the file to copy
2. The second is where the copy goes
3. The original stays where it is

The rest of these notes use the same `base`. Pretend it looks like this:

```
shutil/
├── notes.txt
├── backups/
└── photos/
    └── cat.png
```

## 1. Copy a file

```python
shutil.copy2(base / "notes.txt", base / "backups")
```

- If the second path is a folder, the copy goes inside it with the same name
- The folder has to exist already
- `copy2` keeps the date the file was last changed. `copy` doesn't

> **Careful:** if there's already a file with that name, it gets replaced without asking.

## 2. Copy a whole folder

```python
shutil.copytree(base / "photos", base / "photos_backup")
```

- The new folder must not exist yet
- To copy into one that does, add `dirs_exist_ok=True`. Files with the same name get replaced

## 3. Move something

```python
shutil.move(base / "notes_backup.txt", base / "backups")
```

**Why not `.rename()`?** `.rename()` fails if the new place is on another drive, like a USB stick. `shutil.move()` works anywhere.

## 4. Delete a folder

```python
shutil.rmtree(base / "photos_backup")
```

> **Careful:** this deletes the folder and everything in it, for good. It doesn't go to the bin. Print the path and check it first.

To delete one file, use pathlib: `file.unlink()`

## 5. Useful extras

### Is a program installed?

```python
shutil.which("a-fake-program")    # None, not installed
```

If it is installed, you get its path, like `/usr/bin/git`.

### How much space is left?

```python
usage = shutil.disk_usage("/")
print(f"{usage.free / 1024**3:.1f} GiB free")
```

### Make a zip

```python
shutil.make_archive(base / "photos", "zip", base / "photos")
```

- Name of the zip without `.zip`, then the type, then the folder to zip up
- This makes `photos.zip`

## When it goes wrong

| What happened | Why | Fix |
|---------------|-----|-----|
| `FileNotFoundError` | The file isn't there, or the folder you're copying to isn't | `print()` both paths, and `.mkdir()` the folder first |
| `FileExistsError` from `copytree` | The new folder already exists | `dirs_exist_ok=True` |
| `IsADirectoryError` | `copy2` on a folder | `copytree` |
| `NotADirectoryError` from `rmtree` | It's a file | `file.unlink()` |
| A file called `backups` appeared | The folder didn't exist, so it became the file's name | `.mkdir()` the folder first |

## Full example: backup with the date

```python
import shutil
from datetime import date
from pathlib import Path

base = Path.home() / "Documents" / "shutil"

source = base / "photos"
target = base / "backups" / f"photos_{date.today()}"    # photos_2026-12-27

if target.exists():
    print("Already backed up today")
else:
    shutil.copytree(source, target)
    print("Backed up to", target)
```

## Cheat sheet

| I want | Use |
|--------|-----|
| Copy a file | `shutil.copy2(old, new)` |
| Copy a folder | `shutil.copytree(old, new)` |
| Move anything | `shutil.move(old, new)` |
| Delete a folder and everything in it | `shutil.rmtree(folder)` |
| Delete a file | `file.unlink()` (pathlib) |
| Is it installed? | `shutil.which("git")` |
| Free space | `shutil.disk_usage("/").free` |
| Make a zip | `shutil.make_archive(name, "zip", folder)` |
