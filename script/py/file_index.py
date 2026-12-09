import os
import time
from pathlib import Path

EXTENSIONS = {
    "Documents": {".pdf", ".doc", ".docx", ".txt", ".rtf", ".odt"},
    "Excel": {".xls", ".xlsx", ".csv", ".ods"},
    "Photos": {".jpg", ".jpeg", ".png", ".webp", ".gif", ".bmp", ".tiff"},
    "Vidéos": {".mp4", ".mov", ".avi", ".mkv", ".wmv", ".webm"},
    "Archives": {".zip", ".rar", ".7z"},
}
EXCLUSIONS = {
    "appdata",
    "node_modules",
    ".git",
    ".venv",
    "venv",
    "__pycache__",
    "dist",
    "build",
    ".cache",
    ".gradle",
    ".android",
}
FILE_TYPES = {
    extension: category
    for category, extensions in EXTENSIONS.items()
    for extension in extensions
}


def scan_files(folders, stop, progress):
    entries = []
    skipped = 0
    last_update = time.monotonic()

    def unreadable(_error):
        nonlocal skipped
        skipped += 1

    for folder in folders:
        if stop.is_set():
            break
        for root, directories, filenames in os.walk(folder, onerror=unreadable):
            if stop.is_set():
                break
            directories[:] = [
                name
                for name in directories
                if name.casefold() not in EXCLUSIONS
                and not name.startswith(".")
                and not (Path(root) / name).is_symlink()
                and not (Path(root) / name).is_junction()
            ]
            for name in filenames:
                if stop.is_set():
                    break
                category = FILE_TYPES.get(Path(name).suffix.lower())
                if not category:
                    continue
                path = Path(root) / name
                try:
                    stat = path.stat()
                except OSError:
                    skipped += 1
                    continue
                entries.append(
                    dict(
                        type=category,
                        name=name,
                        size=stat.st_size,
                        path=str(path),
                        modified=stat.st_mtime,
                    )
                )
                if time.monotonic() - last_update >= 0.15:
                    progress(len(entries))
                    last_update = time.monotonic()
    return entries, skipped
