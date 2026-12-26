from pathlib import Path

base = Path.home() / "Documents" / "pathlib"


names = [
    "images", 
    "docs", 
    "data", 
    "music", 
    "videos",
    "archives",
    "code",
]
for name in names:
    folder = base / name
    folder.mkdir(exist_ok=True)
    print("ready", folder)

images = ["*.jpg", "*.png", "*.svg", "*.gif", "*.webp"]
docs = ["*.txt", "*.md", "*.pdf", "*.docx"]
data = ["*.csv", "*.json", "*.xlsx"]
music = ["*.mp3", "*.flac", "*.wav"]
videos = ["*.mp4", "*.mkv", "*.webm"]
archives = ["*.zip", "*.gz", "*.7z"]
code = ["*.py", "*.sh", "*.html"]

def move_files(patterns, folder_name):
    for pattern in patterns:
        for x in sorted(base.glob(pattern)):
            if x.name != "path.py":
                new = base / folder_name / x.name
                print("moving", x.name, "to", folder_name)
                x.rename(new)


move_files(images, "images")
move_files(docs, "docs")
move_files(data, "data")
move_files(music, "music")
move_files(videos, "videos")
move_files(archives, "archives")
move_files(code, "code")
