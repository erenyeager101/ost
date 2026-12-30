from pathlib import Path

LIBRARY_DIR = Path.home() / "Music" / "OST" / "Library"

SUPPORTED_FORMATS = {
    ".mp3",
    ".flac",
    ".wav",
    ".m4a",
    ".ogg",
    ".opus",
}


def ensure_directory():
    LIBRARY_DIR.mkdir(parents=True, exist_ok=True)


def categories():
    ensure_directory()
    return sorted(
        path for path in LIBRARY_DIR.iterdir()
        if path.is_dir()
    )


def tracks(category=None):
    ensure_directory()

    folder = LIBRARY_DIR / category if category else LIBRARY_DIR

    if not folder.exists():
        return []

    return sorted(
        path for path in folder.rglob("*")
        if path.is_file()
        and path.suffix.lower() in SUPPORTED_FORMATS
    )


def search(query):
    query = query.lower().strip()

    if not query:
        return []

    return [
        path for path in tracks()
        if query in path.stem.lower()
    ]


def display_name(path):
    return path.stem.replace("_", " ")
