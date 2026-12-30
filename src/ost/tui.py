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
from . import playlists, favorites, search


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


class OSTApp(App):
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

    #visualizer {
        color: #4ade80;
        text-align: center;
        height: 10;
        margin-top: 2;
        margin-bottom: 2;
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
        ("q", "focus_queue", "Queue"),
        ("space", "toggle_pause", "Play/Pause"),
        ("n", "next_track", "Next"),
        ("b", "previous_track", "Previous"),
        ("s", "shuffle", "Shuffle"),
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

    def compose(self) -> ComposeResult:
        yield Header()

        with Horizontal(id="main"):
            with Vertical(id="sidebar"):
                yield Label("◈ YOUR PLAYLISTS", classes="heading")
                yield ListView(id="playlist-list")

            with Vertical(id="center"):
                yield Label("NOW PLAYING", classes="heading")
                yield Static("♪ Nothing playing", id="track")
                yield Static("OST AUDIO SPECTRUM · 32 BANDS", id="artist")
                yield Static("", id="visualizer")
                yield Static("● WAITING FOR AUDIO", id="status")
                yield Static("", id="progress")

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
        self.query_one("#track", Static).update(f"♪ {title}")

        if status["playing"]:
            state = "Ⅱ PAUSED" if status["paused"] else "▶ PLAYING"
        else:
            state = "● IDLE"

        self.query_one("#status", Static).update(state)

        position = status["position"]
        duration = status["duration"]

        if isinstance(position, (int, float)) and isinstance(duration, (int, float)) and duration > 0:
            width = 24
            filled = min(width, int(width * position / duration))
            bar = "━" * filled + "●" + "─" * (width - filled)
            progress = (
                f"{self.format_time(position)} {bar} "
                f"{self.format_time(duration)}"
            )
        else:
            progress = "TIME --:--"

        self.query_one("#progress", Static).update(progress)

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

    def refresh_visualizer(self):
        self.query_one("#visualizer", Static).update(
            self.visualizer.render()
        )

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

    def action_previous_track(self):
        self.player.previous()
        self.refresh_player()

    def action_shuffle(self):
        self.player.shuffle()
        self.refresh_player()
        self.notify("Queue shuffled.")

    def on_unmount(self):
        self.visualizer.stop()
        self.player.close()


def main():
    OSTApp().run()


if __name__ == "__main__":
    main()
