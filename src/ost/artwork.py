from io import BytesIO
from pathlib import Path
from urllib.parse import urlparse, parse_qs
from urllib.request import Request, urlopen

from PIL import Image
from rich.text import Text


CACHE = Path.home() / ".cache" / "ost" / "artwork"


def youtube_id(url):
    try:
        parsed = urlparse(url)

        if parsed.hostname in ("youtu.be", "www.youtu.be"):
            return parsed.path.strip("/").split("/")[0]

        if parsed.hostname and parsed.hostname.endswith("youtube.com"):
            if parsed.path == "/watch":
                return parse_qs(parsed.query).get("v", [None])[0]

            parts = parsed.path.strip("/").split("/")
            if len(parts) >= 2 and parts[0] in ("embed", "shorts", "live"):
                return parts[1]
    except (AttributeError, ValueError):
        pass

    return None


def render_thumbnail(url, width=28, height=14):
    video_id = youtube_id(url)
    if not video_id:
        return None

    CACHE.mkdir(parents=True, exist_ok=True)
    cache_file = CACHE / f"{video_id}.jpg"

    try:
        if cache_file.exists():
            data = cache_file.read_bytes()
        else:
            thumbnail_url = f"https://i.ytimg.com/vi/{video_id}/hqdefault.jpg"
            request = Request(
                thumbnail_url,
                headers={"User-Agent": "OST/1.0"}
            )

            with urlopen(request, timeout=8) as response:
                data = response.read()

            cache_file.write_bytes(data)

        image = Image.open(BytesIO(data)).convert("RGB")

        # Preserve the thumbnail's proportions and crop to fill the display.
        image_ratio = image.width / image.height
        target_ratio = width / height

        if image_ratio > target_ratio:
            new_width = int(image.height * target_ratio)
            left = (image.width - new_width) // 2
            image = image.crop((left, 0, left + new_width, image.height))
        else:
            new_height = int(image.width / target_ratio)
            top = (image.height - new_height) // 2
            image = image.crop((0, top, image.width, top + new_height))

        image = image.resize(
            (width, height),
            Image.Resampling.LANCZOS
        )

        output = Text()

        for y in range(height):
            for x in range(width):
                r, g, b = image.getpixel((x, y))
                output.append("  ", style=f"on rgb({r},{g},{b})")

            if y < height - 1:
                output.append("\n")

        return output

    except Exception:
        return None
