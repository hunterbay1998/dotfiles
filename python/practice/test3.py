from pathlib import Path

base = Path.home() / "Documents"

folder = base / "bubba"
folder.mkdir(exist_ok=True)

file = folder / "notes.txt"
file.write_text("My first file\n")

for item in folder.iterdir():
    if item.is_file():
        print(item.name)






