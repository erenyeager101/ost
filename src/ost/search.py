import subprocess


def search_youtube(query, limit=5):
    if not query.strip():
        return []

    try:
        result = subprocess.run(
            [
                "yt-dlp",
                "--flat-playlist",
                "--no-warnings",
                "--print", "%(title)s|||%(id)s",
                f"ytsearch{limit}:{query}"
            ],
            capture_output=True,
            text=True,
            timeout=90
        )
    except (subprocess.TimeoutExpired, FileNotFoundError) as error:
        print("Search error:", error)
        return []

    results = []

    for line in result.stdout.splitlines():
        if "|||" not in line:
            continue

        title, video_id = line.rsplit("|||", 1)
        video_id = video_id.strip()

        if video_id:
            results.append({
                "title": title.strip(),
                "url": f"https://www.youtube.com/watch?v={video_id}"
            })

    return results
