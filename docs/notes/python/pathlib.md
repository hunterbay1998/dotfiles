# Python pathlib

```python
from pathlib import Path
```

- A `Path` is just a location. Making one doesn't create anything on disk
- Don't name a script `pathlib.py`, it breaks the import

## Building paths

### Path.home()
- Your home folder, `/home/<user>`

### /
- Joins paths together

```python
base = Path.home() / "Documents" / "pathlib"
name = "docs"

base / name      # variable, no quotes: .../pathlib/docs
base / "name"    # text, quotes: .../pathlib/name
```

## Attributes (no brackets, tell me something)

### .name
- The full filename, `notes.txt`

### .stem
- The filename without the suffix, `notes`

### .suffix
- The file extension with the dot, `.txt`
- `backup.tar.gz` only gives `.gz`

### .parent
- The folder it's in

## Methods (brackets, do something)

### .exists()
- `True` if anything is there, file or folder

### .is_dir() / .is_file()
- `True` if it's there and is a folder / a file

### .mkdir()
- Makes one folder. The path goes before the dot, only options go in the brackets
- `exist_ok=True`: no error if the folder already exists
- `parents=True`: also makes any missing folders above it
- Always name the option. `mkdir(True)` sets the permissions instead and breaks the folder

```python
folder = base / "docs"
folder.mkdir(exist_ok=True)
```

### .iterdir()
- Everything directly inside a folder, files and folders

### .glob()
- Finds files by name, `"*.txt"` means anything ending in `.txt`
- Takes one pattern at a time, not a list, so loop over the list
- `"*.txt"` doesn't look in subfolders, use `.rglob()` for that
- `sorted()` puts the results in order, and finds every match before any get moved

```python
for x in sorted(base.glob("*.txt")):
    print(x.name)
```

### .rename()
- Renames a file, or moves it if the new path is in another folder
- **On Linux it replaces a file with the same name without asking**
- Print the new path first to check it before moving anything

```python
old = base / "cat.png"
new = base / "images" / "cat.png"
old.rename(new)
```

## Example: file organiser

```python
from pathlib import Path

base = Path.home() / "Documents" / "pathlib"

names = ["images", "docs", "code"]

for name in names:
    folder = base / name
    folder.mkdir(exist_ok=True)

images = ["*.jpg", "*.png", "*.svg"]
docs = ["*.txt", "*.md", "*.pdf", "*.docx"]
code = ["*.py", "*.sh", "*.html"]


def move_files(patterns, folder_name):
    for pattern in patterns:
        for x in sorted(base.glob(pattern)):
            if x.name != "path.py":  # don't move this script
                new = base / folder_name / x.name
                print("moving", x.name, "to", folder_name)
                x.rename(new)


move_files(images, "images")
move_files(docs, "docs")
move_files(code, "code")
```
