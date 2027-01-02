from pathlib import Path

base = Path.home() / "Documents"

folder = base / "images"
folder.mkdir(exist_ok=True)

text = folder / "sky.jpg"
text.touch(exist_ok=True)

for item in sorted(folder.rglob("*")):
    print(item.name)


for item in base.iterdir():
    if item.is_dir():
        print(item.name)

