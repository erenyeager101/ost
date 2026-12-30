import json
from pathlib import Path

FAVORITES_FILE = Path.home() / "Music" / "OST" / "favorites.json"


def all_favorites():
    if not FAVORITES_FILE.exists():
        return []

    try:
        data = json.loads(FAVORITES_FILE.read_text())
        return data if isinstance(data, list) else []
    except (json.JSONDecodeError, OSError):
        return []


def add(title, url):
    if not url:
        return False

    items = all_favorites()

    if any(item.get("url") == url for item in items):
        return False

    items.append({"title": title or url, "url": url})
    FAVORITES_FILE.parent.mkdir(parents=True, exist_ok=True)
    FAVORITES_FILE.write_text(json.dumps(items, indent=2))
    return True


def remove(index):
    items = all_favorites()

    if index < 1 or index > len(items):
        return None

    removed = items.pop(index - 1)
    FAVORITES_FILE.write_text(json.dumps(items, indent=2))
    return removed
