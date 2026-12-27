from pathlib import Path

base = Path.home() / "Downloads"

names = ["images", "docs", "torrents", "archives", "installers", "bambu"]


for name in names:
    folder = base / name 
    folder.mkdir(exist_ok=True)


FILE_TYPES = {
    "images": {".jpg", ".jpg", ".png", ".svg"},
    "docs": {".txt", ".md", ".pdf", ".docx"},
    "torrents": {".torrent"},
    "archives": {".zip"},
    "installers": {".exe"},
    "bambu": {".3mf"},
}

for file in base.iterdir():
    for name in names:
        if file.is_file() and file.suffix.lower() in FILE_TYPES[name]:
            new_path = base / name / file.name

            if new_path.exists():
                print("Already there:", file.name)
            else:
                print("Moving", file.name, "to", name)
                file.rename(new_path)
