import time

from .player import Player
from . import playlists, search


HELP = """
╭────────────── OST 3.1 ──────────────╮
 search <name>     Search YouTube
 save              Save selected song
 save new <name>   Create playlist and save
 playlists         List playlists
 select <name>     Switch playlist
 new <name>        Create playlist
 play              Resume playback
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

    def show_now(self):
        title = self.player.get("media-title") or "Nothing playing"
        paused = self.player.get("pause")
        print("\n♪", title)
        print("Ⅱ Paused" if paused else "▶ Playing")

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
            print("\n✨ Welcome to OST 3.1!")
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
                    if self.player.get("idle-active"):
                        self.load_playlist(self.current)
                    else:
                        self.player.play()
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
