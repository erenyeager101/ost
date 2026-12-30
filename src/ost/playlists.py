from pathlib import Path

PLAYLIST_DIR = Path.home() / "Music" / "OST" / "Playlists"


def ensure_directory():
    PLAYLIST_DIR.mkdir(parents=True, exist_ok=True)


def all_playlists():
    ensure_directory()
    return sorted(PLAYLIST_DIR.glob("*.txt"))


def display_name(path):
    return path.stem.replace("-", " ")


def create(name):
    name = name.strip().replace("/", "-").replace("\\", "-")
    if not name:
        raise ValueError("Playlist name cannot be empty.")

    path = PLAYLIST_DIR / (name.replace(" ", "-") + ".txt")
    path.touch(exist_ok=True)
    return path


def count_tracks(path):
    return sum(
        1 for line in path.read_text(errors="ignore").splitlines()
        if line.strip() and not line.strip().startswith("#")
    )


def choose():
    items = all_playlists()

    print("\n╔══════════════════════════════════╗")
    print("║          🎧 OST LIBRARY          ║")
    print("╚══════════════════════════════════╝")

    for i, path in enumerate(items, 1):
        print(f" {i}. {display_name(path)} ({count_tracks(path)} tracks)")

    print("\nEnter a number, 'new <name>' or 'quit'.")

    while True:
        value = input("🎵 library > ").strip()

        if value.lower() in ("quit", "q", "exit"):
            return None

        if value.lower().startswith("new "):
            return create(value[4:])

        if value.isdigit() and 1 <= int(value) <= len(items):
            return items[int(value) - 1]

        print("Invalid choice.")


def save(path, url):
    existing = path.read_text(errors="ignore").splitlines()

    if url in existing:
        return False

    with path.open("a") as file:
        file.write(url + "\n")

    return True


def find(name):
    matches = [
        path for path in all_playlists()
        if name.lower() in display_name(path).lower()
    ]
    return matches[0] if matches else None
