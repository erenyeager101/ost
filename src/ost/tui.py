from urllib.parse import urlparse, parse_qs

from textual import work
from textual.app import App, ComposeResult
from textual.screen import ModalScreen
from textual.containers import Horizontal, Vertical
from textual.widgets import (
    Header, Footer, Static, ListView, ListItem, Label, Input
)

from .player import Player
from .visualizer import AudioVisualizer
from . import playlists, favorites, search, artwork


class SearchScreen(ModalScreen):
    CSS = """
    SearchScreen {
        align: center middle;
        background: #000000 70%;
    }

    #search-box {
        width: 75%;
        height: 80%;
        border: round #22d3ee;
        background: #0b1422;
        padding: 2;
    }

    #search-results {
        height: 1fr;
        margin-top: 1;
    }

    #search-message {
        color: #94a3b8;
        margin: 1;
    }
    """

    BINDINGS = [("escape", "cancel", "Close")]

    def __init__(self):
        super().__init__()
        self.results = []

    def compose(self) -> ComposeResult:
        with Vertical(id="search-box"):
            yield Label("◈ SEARCH YOUTUBE")
            yield Input(placeholder="Enter soundtrack or song name...")
            yield Static("Type a query and press Enter", id="search-message")
            yield ListView(id="search-results")

    def on_mount(self):
        self.query_one(Input).focus()

    def on_input_submitted(self, event: Input.Submitted):
        query = event.value.strip()
        if query:
            self.query_one("#search-message", Static).update(
                "Searching YouTube..."
            )
            self.query_one("#search-results", ListView).clear()
            self.do_search(query)

    @work(thread=True)
    def do_search(self, query):
        results = search.search_youtube(query, limit=10)
        self.app.call_from_thread(self.show_results, results)

    def show_results(self, results):
        self.results = results
        view = self.query_one("#search-results", ListView)
        view.clear()

        for item in results:
            view.append(ListItem(Label(item["title"][:65])))

        message = (
            "↑ ↓ Navigate    ENTER Play    ESC Close"
            if results else "No results found. Try another search."
        )
        self.query_one("#search-message", Static).update(message)

        if results:
            self.call_after_refresh(view.focus)
            view.index = 0

    def on_list_view_selected(self, event: ListView.Selected):
        if event.index is not None and event.index < len(self.results):
            self.dismiss(self.results[event.index])

    def action_cancel(self):
        self.dismiss(None)




class FavoritesScreen(ModalScreen):
    CSS = """
    FavoritesScreen {
        align: center middle;
        background: #000000 70%;
    }

    #favorites-box {
        width: 75%;
        height: 80%;
        border: round #a855f7;
        background: #0b1422;
        padding: 2;
    }

    #favorites-list {
        height: 1fr;
        margin-top: 1;
    }

    #favorites-help {
        color: #94a3b8;
        margin-top: 1;
    }
    """

    BINDINGS = [
        ("escape", "cancel", "Close"),
        ("delete", "remove_selected", "Remove"),
    ]

    def __init__(self):
        super().__init__()
        self.items = []

    def compose(self) -> ComposeResult:
        with Vertical(id="favorites-box"):
            yield Label("★ YOUR FAVOURITES")
            yield ListView(id="favorites-list")
            yield Static("↑ ↓ Navigate   ENTER Play   DEL Remove   ESC Close",
                         id="favorites-help")

    def on_mount(self):
        self.reload_items()

    def reload_items(self):
        self.items = favorites.all_favorites()
        view = self.query_one("#favorites-list", ListView)
        view.clear()

        for item in self.items:
            view.append(ListItem(Label(
                item.get("title", "Unknown track")[:60]
            )))

        if self.items:
            view.index = 0
            view.focus()
        else:
            self.query_one("#favorites-help", Static).update(
                "No favourites saved yet. Press ESC to return."
            )

    def on_list_view_selected(self, event: ListView.Selected):
        if event.index is not None and event.index < len(self.items):
            self.dismiss(self.items[event.index])

    def action_remove_selected(self):
        view = self.query_one("#favorites-list", ListView)
        index = view.index

        if index is None or index >= len(self.items):
            return

        favorites.remove(index + 1)
        self.reload_items()
        self.notify("Favourite removed.")

    def action_cancel(self):
        self.dismiss(None)


class OSTApp(App):
    TITLE = "OST"
    SUB_TITLE = "OPEN SOUNDTRACK TERMINAL"

    CSS = """
    Screen {
        background: #080d18;
        color: #dbeafe;
    }

    Header {
        background: #10243a;
        color: #67e8f9;
    }

    Footer {
        background: #10243a;
        color: #93c5fd;
    }

    #main {
        height: 1fr;
        padding: 1;
    }

    #sidebar {
        width: 25%;
        min-width: 20;
        border: round #164e63;
        background: #0c1726;
        padding: 1;
    }

    #center {
        width: 48%;
        min-width: 30;
        border: round #2563a6;
        background: #0b1422;
        padding: 2;
    }

    #right {
        width: 27%;
        min-width: 20;
        border: round #164e63;
        background: #0c1726;
        padding: 1;
    }

    .heading {
        color: #38bdf8;
        text-style: bold;
        margin-bottom: 1;
    }

    ListView {
        background: transparent;
        border: none;
        height: 1fr;
    }

    ListItem {
        padding: 0 1;
    }

    ListItem.--highlight {
        background: #075985;
        color: white;
        text-style: bold;
    }

    #track {
        color: #f8fafc;
        text-style: bold;
        text-align: center;
        margin-top: 3;
        margin-bottom: 1;
        height: auto;
    }

    #artist {
        color: #94a3b8;
        text-align: center;
    }

    #artwork {
        width: 100%;
        height: 16;
        content-align: center middle;
        margin-top: 1;
        margin-bottom: 1;
    }

    #visualizer {
        color: #4ade80;
        text-align: center;
        height: 17;
        width: 100%;
        margin-top: 1;
        margin-bottom: 1;
    }

    #status {
        color: #fbbf24;
        text-style: bold;
        text-align: center;
        margin-top: 1;
    }

    #progress {
        color: #67e8f9;
        text-align: center;
        margin-top: 1;
    }

    #queue {
        height: 1fr;
    }
    """

    BINDINGS = [
        ("/", "search", "Search"),
        ("f", "favorite", "Favourite"),
        ("l", "open_favorites", "Favourites"),
        ("q", "focus_queue", "Queue"),
        ("space", "toggle_pause", "Play/Pause"),
        ("n", "next_track", "Next"),
        ("b", "previous_track", "Previous"),
        ("left", "seek_back", "Back 5s"),
        ("right", "seek_forward", "Forward 5s"),
        ("shift+left", "seek_back_large", "Back 10s"),
        ("shift+right", "seek_forward_large", "Forward 10s"),
        ("s", "shuffle", "Shuffle"),
        ("]", "volume_up", "Volume +"),
        ("[", "volume_down", "Volume -"),
        ("m", "toggle_mute", "Mute"),
        ("v", "show_volume", "Volume"),
        ("escape", "focus_playlists", "Back"),
        ("ctrl+q", "quit", "Quit"),
    ]

    def __init__(self):
        super().__init__()
        self.player = Player()
        self.visualizer = AudioVisualizer()
        self.playlist_paths = []
        self.queue_items = []
        self.queue_signature = None
        self.previous_volume = 100
        self.artwork_source = None

    def compose(self) -> ComposeResult:
        yield Header()

        with Horizontal(id="main"):
            with Vertical(id="sidebar"):
                yield Label("◈ YOUR PLAYLISTS", classes="heading")
                yield ListView(id="playlist-list")

            with Vertical(id="center"):
                yield Label("NOW PLAYING", classes="heading")
                yield Static("♪ Nothing playing", id="track")
                yield Static("Unknown artist · Unknown album", id="artist")
                yield Static("♪", id="artwork")
                yield Static("", id="visualizer")
                yield Static("● WAITING FOR AUDIO", id="status")
                yield Static("", id="progress")
                yield Static("🔊 VOLUME 100%", id="volume")

            with Vertical(id="right"):
                yield Label("UP NEXT · Q TO FOCUS", classes="heading")
                yield ListView(id="queue")

        yield Footer()

    def on_mount(self):
        if not self.player.start():
            self.query_one("#status", Static).update("MPV FAILED TO START")
            return

        self.playlist_paths = playlists.all_playlists()
        view = self.query_one("#playlist-list", ListView)

        for path in self.playlist_paths:
            view.append(ListItem(Label(playlists.display_name(path))))

        try:
            self.visualizer.start()
        except Exception as error:
            self.query_one("#status", Static).update(
                f"VISUALIZER ERROR: {error}"
            )

        self.set_interval(1, self.refresh_player)
        self.set_interval(0.08, self.refresh_visualizer)

    def on_list_view_selected(self, event: ListView.Selected):
        if event.index is None:
            return

        if event.control.id == "playlist-list":
            if event.index < len(self.playlist_paths):
                path = self.playlist_paths[event.index]
                self.player.load_playlist(path)
                self.player.play()
                self.refresh_player()

        elif event.control.id == "queue":
            if event.index < len(self.queue_items):
                self.player.command([
                    "playlist-play-index", event.index
                ])
                self.refresh_player()

    @staticmethod
    def queue_title(item):
        title = item.get("title")
        filename = item.get("filename", "")

        if title and not title.startswith("http"):
            return title

        parsed = urlparse(filename)
        video_id = parse_qs(parsed.query).get("v", [None])[0]

        if not video_id and parsed.netloc.endswith("youtu.be"):
            video_id = parsed.path.strip("/")

        return f"YouTube · {video_id[:12]}" if video_id else "Unknown track"

    @staticmethod
    def format_time(seconds):
        if not isinstance(seconds, (int, float)):
            return "--:--"

        seconds = max(0, int(seconds))
        return f"{seconds // 60:02d}:{seconds % 60:02d}"

    def refresh_player(self):
        status = self.player.status()
        title = status["title"] or "Nothing playing"
        metadata = status.get("metadata") or {}
        description = metadata.get("ytdl_description", "")

        artist = ""
        album = ""
        release = ""

        if description:
            lines = [
                line.strip()
                for line in description.splitlines()
                if line.strip()
            ]

            if len(lines) >= 2:
                details = lines[1].split(" · ")
                if len(details) >= 2:
                    artist = details[1]

            if len(lines) >= 3:
                album = lines[2]

            for line in lines:
                if line.startswith("Released on:"):
                    release = line.replace("Released on:", "").strip()

        info = [value for value in (artist, album, release) if value]

        self.query_one("#track", Static).update(f"♪ {title}")
        self.query_one("#artist", Static).update(" · ".join(info))

        # Load artwork whenever the playing track changes.
        track = self.player.current_track()
        artwork_source = track.get("url") if track else None

        if artwork_source != self.artwork_source:
            self.artwork_source = artwork_source

            if artwork_source:
                self.load_artwork(artwork_source, 36, 14)
            else:
                self.query_one("#artwork", Static).update("♪")


        if status["playing"]:
            state = "Ⅱ PAUSED" if status["paused"] else "▶ PLAYING"
        else:
            state = "● IDLE"

        self.query_one("#status", Static).update(state)

        position = status["position"]
        duration = status["duration"]

        if isinstance(position, (int, float)) and isinstance(duration, (int, float)) and duration > 0:
            widget = self.query_one("#progress", Static)
            available = max(12, widget.size.width - 24)
            width = min(available, 60)

            ratio = max(0.0, min(1.0, position / duration))
            filled = min(width, int(width * ratio))

            bar = "━" * filled + "●" + "─" * max(0, width - filled - 1)

            remaining = max(0, duration - position)
            progress = (
                f"{self.format_time(position)} {bar} "
                f"{self.format_time(duration)}"
                f"  (-{self.format_time(remaining)})"
            )
        else:
            progress = "TIME --:--"

        self.query_one("#progress", Static).update(progress)

        volume = self.player.get("volume")
        if isinstance(volume, (int, float)):
            self.query_one("#volume", Static).update(
                f"🔊 VOLUME {int(volume)}%"
            )

        queue = self.player.queue()
        signature = tuple(
            (item.get("filename"), item.get("current"))
            for item in queue
        )

        if signature != self.queue_signature:
            self.queue_signature = signature
            self.queue_items = queue
            view = self.query_one("#queue", ListView)
            view.clear()

            for i, item in enumerate(queue[:30], 1):
                marker = "▶ " if item.get("current") else "  "
                title = self.queue_title(item)
                view.append(ListItem(Label(
                    f"{marker}{i:02d}. {title[:25]}"
                )))

    @work(thread=True, exclusive=True, group="artwork")
    def load_artwork(self, source, width, height):
        try:
            rendered = artwork.render_thumbnail(source, width, height)
        except Exception:
            rendered = None

        self.call_from_thread(self.show_artwork, source, rendered)

    def show_artwork(self, source, rendered):
        if source != self.artwork_source:
            return

        widget = self.query_one("#artwork", Static)
        widget.update(rendered if rendered else "♪ ARTWORK UNAVAILABLE")

    def refresh_visualizer(self):
        widget = self.query_one("#visualizer", Static)
        width = max(8, widget.size.width - 2)
        self.visualizer.HEIGHT = max(5, min(10, (widget.size.height - 3) // 2))
        widget.update(self.visualizer.render(width=width))

    def action_search(self):
        self.push_screen(SearchScreen(), self.on_search_result)

    def on_search_result(self, result):
        if not result:
            return

        self.player.load_file(result["url"])
        self.player.play()
        self.refresh_player()

    def action_favorite(self):
        track = self.player.current_track()

        if not track or not track.get("url"):
            self.notify("No current track to favourite.")
            return

        if favorites.add(track.get("title"), track["url"]):
            self.notify("⭐ Added to favourites!")
        else:
            self.notify("Already in favourites.")


    def action_open_favorites(self):
        self.push_screen(FavoritesScreen(), self.on_favorite_selected)

    def on_favorite_selected(self, result):
        if not result or not result.get("url"):
            return

        self.player.load_file(result["url"])
        self.player.play()
        self.refresh_player()
        self.notify(f"Now playing: {result.get('title', 'Favourite')}")

    def action_focus_queue(self):
        self.query_one("#queue", ListView).focus()

    def action_focus_playlists(self):
        self.query_one("#playlist-list", ListView).focus()

    def action_toggle_pause(self):
        self.player.pause()
        self.refresh_player()

    def action_next_track(self):
        self.player.next()
        self.refresh_player()

    def action_seek_back(self):
        self.player.seek(-5)
        self.refresh_player()

    def action_seek_forward(self):
        self.player.seek(5)
        self.refresh_player()

    def action_seek_back_large(self):
        self.player.seek(-10)
        self.refresh_player()

    def action_seek_forward_large(self):
        self.player.seek(10)
        self.refresh_player()

    def action_previous_track(self):
        self.player.previous()
        self.refresh_player()

    def action_shuffle(self):
        self.player.shuffle()
        self.refresh_player()
        self.notify("Queue shuffled.")


    def action_volume_up(self):
        volume = self.player.get("volume")
        if isinstance(volume, (int, float)):
            self.player.volume(min(100, volume + 5))
            self.refresh_player()

    def action_volume_down(self):
        volume = self.player.get("volume")
        if isinstance(volume, (int, float)):
            self.player.volume(max(0, volume - 5))
            self.refresh_player()

    def action_toggle_mute(self):
        volume = self.player.get("volume")
        if not isinstance(volume, (int, float)):
            return

        if volume > 0:
            self.previous_volume = volume
            self.player.volume(0)
        else:
            self.player.volume(self.previous_volume or 50)

        self.refresh_player()

    def action_show_volume(self):
        volume = self.player.get("volume")
        self.notify(f"Current volume: {int(volume)}%" if isinstance(volume, (int, float)) else "Volume unavailable")

    def on_unmount(self):
        self.visualizer.stop()
        self.player.close()


def main():
    OSTApp().run()


if __name__ == "__main__":
    main()
