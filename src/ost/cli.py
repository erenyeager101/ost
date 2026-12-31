import time

from .player import Player
from . import playlists, search, library, favorites


HELP = """
╭────────────── OST 3.2.0 ──────────────╮
 library             Browse local music
 favorite            Save current track
 favorites           Show saved tracks
 playfav <n>         Play a favourite
 unfavorite <n>      Remove a favourite
 search <name>     Search YouTube
 save              Save selected song
 save new <name>   Create playlist and save
 playlists         List playlists
 select <name>     Switch playlist
 new <name>        Create playlist
 play              Resume playback\n play <n>          Play queue item\n seek <seconds>    Seek forward/backward\n status            Playback status
 pause             Pause / resume
 next              Next track
 prev              Previous track
 stop              Stop playback
 now               Current track
 queue             Show queue
 shuffle           Shuffle queue
 volume <0-100>    Set volume
 help              Show commands
 quit              Exit
╰─────────────────────────────────────╯
"""


class OST:
    def __init__(self):
        self.player = Player()
        self.current = None
        self.selected = None

    def load_playlist(self, path):
        self.current = path
        self.player.load_playlist(path)
        time.sleep(0.4)
        self.player.shuffle()
        self.player.play()
        print("🔀 Loaded:", playlists.display_name(path))

    @staticmethod
    def format_time(seconds):
        if seconds is None:
            return "--:--"
        seconds = max(0, int(seconds))
        return f"{seconds // 60:02d}:{seconds % 60:02d}"

    def show_now(self):
        idle = self.player.get("idle-active")

        if idle is True:
            print("\\n♪ Nothing playing")
            return

        title = (
            self.player.get("media-title")
            or self.player.get("filename")
            or "Unknown track"
        )

        paused = self.player.get("pause")
        position = self.player.get("time-pos")
        duration = self.player.get("duration")
        volume = self.player.get("volume")

        print("\\n╭────────────── NOW PLAYING ──────────────╮")
        print(f"│ ♪ {str(title)[:36]:<36} │")

        if self.current:
            name = playlists.display_name(self.current)
            print(f"│ 📀 {name[:36]:<36} │")

        if isinstance(position, (int, float)) and isinstance(duration, (int, float)) and duration > 0:
            width = 22
            filled = min(width, int(width * position / duration))
            bar = "━" * filled + "●" + "─" * (width - filled)
            progress = (
                f"{self.format_time(position)} "
                f"{bar} {self.format_time(duration)}"
            )
            print(f"│ {progress[:38]:<38} │")
        else:
            print("│ Progress unavailable                    │")

        state = "Ⅱ Paused" if paused else "▶ Playing"
        volume_text = f"🔊 Volume: {int(volume)}%" if isinstance(volume, (int, float)) else "🔊 Volume: --"
        print(f"│ {state:<15} {volume_text:<22} │")
        print("╰─────────────────────────────────────────╯")

    def favorite_song(self):
        track = self.player.current_track()

        if not track or not track.get("url"):
            print("No current track found.")
            return

        title = track.get("title") or track["url"]

        if favorites.add(title, track["url"]):
            print(f"⭐ Added to favourites: {title}")
        else:
            print("Already in favourites.")

    def show_favorites(self):
        items = favorites.all_favorites()

        if not items:
            print("No favourites saved yet. Play a song and type 'favorite'.")
            return

        print("\\n⭐ YOUR FAVOURITES")
        for i, item in enumerate(items, 1):
            print(f" {i}. {item.get('title', item.get('url', 'Unknown'))}")

    def play_favorite(self, argument):
        if not argument.isdigit():
            print("Usage: playfav <number>")
            return

        items = favorites.all_favorites()
        index = int(argument)

        if index < 1 or index > len(items):
            print("Favourite number not found.")
            return

        track = items[index - 1]
        title = track.get("title", "Unknown track")
        url = track.get("url")

        if not url:
            print("This favourite has no playable URL.")
            return

        self.player.load_file(url)
        self.player.play()
        self.selected = {"title": title, "url": url}
        print("⭐ Now playing:", title)

    def remove_favorite(self, argument):
        if not argument.isdigit():
            print("Usage: unfavorite <number>")
            return

        removed = favorites.remove(int(argument))

        if removed:
            print("Removed:", removed.get("title", removed.get("url")))
        else:
            print("Favourite number not found.")

    def browse_library(self):
        categories = library.categories()

        print("\\n╭────────── LOCAL MUSIC LIBRARY ──────────╮")
        print(f"│ Total local tracks: {len(library.tracks()):<20}│")
        print("╰─────────────────────────────────────────╯")

        if not categories:
            print("No library categories found.")
            return

        print("\\nCategories:")
        print(" 0. All tracks")

        for i, category in enumerate(categories, 1):
            count = len(library.tracks(category.name))
            print(f" {i}. {category.name} ({count} tracks)")

        choice = input("\\nChoose category (or q to cancel): ").strip()

        if choice.lower() in ("q", "quit", "cancel"):
            return

        if choice == "0":
            selected_category = None
        elif choice.isdigit() and 1 <= int(choice) <= len(categories):
            selected_category = categories[int(choice) - 1].name
        else:
            print("Invalid category.")
            return

        tracks = library.tracks(selected_category)

        if not tracks:
            print("No local tracks in this category.")
            return

        print("\\nTracks:")
        for i, track in enumerate(tracks, 1):
            print(f" {i}. {library.display_name(track)}")

        while True:
            choice = input("\\nSelect track number (or q to cancel): ").strip()

            if choice.lower() in ("q", "quit", "cancel"):
                return

            if choice.isdigit() and 1 <= int(choice) <= len(tracks):
                track = tracks[int(choice) - 1]
                self.player.load_file(str(track))
                self.player.play()
                print("\\n▶ Now playing:", library.display_name(track))
                return

            print("Choose a valid track number.")

    def search_song(self, query):
        print(f"\n🔎 Searching YouTube: {query}")
        results = search.search_youtube(query)

        if not results:
            print("No results found.")
            return

        for i, item in enumerate(results, 1):
            print(f" {i}. {item['title']}")

        while True:
            choice = input("\n🎵 choose number (or cancel): ").strip()

            if choice.lower() in ("cancel", "c", "q"):
                return

            if choice.isdigit() and 1 <= int(choice) <= len(results):
                self.selected = results[int(choice) - 1]
                self.player.load_file(self.selected["url"])
                self.player.play()
                print("\n▶ Now playing:", self.selected["title"])
                print("Use 'save' to add this song to a playlist.")
                return

            print("Choose a valid number.")

    def save_song(self, destination):
        if not self.selected:
            print("Search and select a song first.")
            return

        if playlists.save(destination, self.selected["url"]):
            print(f"💾 Saved '{self.selected['title']}' to "
                  f"{playlists.display_name(destination)}")
        else:
            print("Already saved in this playlist.")

    def run(self):
        self.current = playlists.choose()

        if self.current is None:
            return

        if not self.player.start():
            print("MPV failed to start. Check your installation.")
            return

        try:
            self.load_playlist(self.current)
            print("\n✨ Welcome to OST 3.2.0!")
            print(HELP)
            self.show_now()

            while True:
                try:
                    parts = input("\n🎵 ost > ").strip().split(maxsplit=1)
                except (KeyboardInterrupt, EOFError):
                    break

                if not parts:
                    continue

                command = parts[0].lower()
                argument = parts[1].strip() if len(parts) > 1 else ""

                if command in ("quit", "exit", "q"):
                    break

                elif command == "help":
                    print(HELP)

                elif command == "favorite":
                    self.favorite_song()

                elif command == "favorites":
                    self.show_favorites()

                elif command == "playfav":
                    self.play_favorite(argument)

                elif command == "unfavorite":
                    self.remove_favorite(argument)

                elif command == "library":
                    self.browse_library()

                elif command == "search":
                    self.search_song(argument)

                elif command == "save":
                    if argument.lower().startswith("new "):
                        try:
                            destination = playlists.create(argument[4:])
                            self.save_song(destination)
                        except ValueError as error:
                            print(error)
                    elif self.current:
                        self.save_song(self.current)

                elif command == "new":
                    try:
                        self.current = playlists.create(argument)
                        print("Current playlist:", playlists.display_name(self.current))
                    except ValueError as error:
                        print(error)

                elif command == "playlists":
                    for path in playlists.all_playlists():
                        marker = "▶ " if path == self.current else "  "
                        print(marker + playlists.display_name(path))

                elif command == "select":
                    path = playlists.find(argument)
                    if path:
                        self.load_playlist(path)
                    else:
                        print("Playlist not found.")

                elif command == "play":
                    if argument:
                        try:
                            index = int(argument)
                            queue = self.player.queue()
                            if 1 <= index <= len(queue):
                                self.player.play_index(index - 1)
                                time.sleep(0.3)
                                self.show_now()
                            else:
                                print("Queue item not found.")
                        except ValueError:
                            print("Usage: play <queue-number>")
                    elif self.player.get("idle-active"):
                        self.load_playlist(self.current)
                    else:
                        self.player.play()
                    if not argument:
                        self.show_now()

                elif command == "seek":
                    try:
                        seconds = float(argument)
                        self.player.seek(seconds)
                        print(f"⏩ Seeked {seconds:+g} seconds.")
                    except ValueError:
                        print("Usage: seek 60 or seek -10")

                elif command == "status":
                    self.show_now()

                elif command == "pause":
                    self.player.pause()
                    self.show_now()

                elif command == "next":
                    self.player.next()
                    time.sleep(0.3)
                    self.show_now()

                elif command == "prev":
                    self.player.previous()
                    time.sleep(0.3)
                    self.show_now()

                elif command == "stop":
                    self.player.stop()
                    print("⏹ Stopped.")

                elif command == "now":
                    self.show_now()

                elif command == "shuffle":
                    self.player.shuffle()
                    print("🔀 Shuffled.")

                elif command == "queue":
                    for i, item in enumerate(self.player.queue(), 1):
                        marker = "▶ " if item.get("current") else "  "
                        title = item.get("title") or item.get("filename")
                        print(f"{marker}{i}. {title}")

                elif command == "volume":
                    if not argument:
                        value = self.player.get("volume")
                        print(f"🔊 Volume: {int(value)}%" if isinstance(value, (int, float)) else "Volume unavailable.")
                    else:
                        try:
                            value = max(0, min(100, int(argument)))
                            self.player.volume(value)
                            print("🔊 Volume:", value)
                        except ValueError:
                            print("Usage: volume 50")

                else:
                    print("Unknown command. Type help.")

        finally:
            self.player.close()
            print("\n🎧 OST signing off.")


def main():
    OST().run()


if __name__ == "__main__":
    main()
