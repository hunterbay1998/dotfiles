from pathlib import path

base = Path.home() / "Documents"

for item in base.iterdir():
    if item.is_file():
        print(item.name)



