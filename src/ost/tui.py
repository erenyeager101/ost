from urllib.parse import urlparse, parse_qs

from textual.app import App, ComposeResult
from textual.containers import Horizontal, Vertical
from textual.widgets import Header, Footer, Static, ListView, ListItem, Label

from .player import Player
from .visualizer import AudioVisualizer
from . import playlists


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
        height: auto;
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
        color: #cbd5e1;
        height: 1fr;
    }

    #queue-title {
        color: #f8fafc;
        text-style: bold;
    }
    """

    BINDINGS = [
        ("space", "toggle_pause", "Play/Pause"),
        ("n", "next_track", "Next"),
        ("b", "previous_track", "Previous"),
        ("s", "shuffle", "Shuffle"),
        ("q", "quit", "Quit"),
    ]

    def __init__(self):
        super().__init__()
        self.player = Player()
        self.visualizer = AudioVisualizer()
        self.playlist_paths = []

    def compose(self) -> ComposeResult:
        yield Header()

        with Horizontal(id="main"):
            with Vertical(id="sidebar"):
                yield Label("◈ YOUR PLAYLISTS", classes="heading")
                yield ListView(id="playlist-list")

            with Vertical(id="center"):
                yield Label("NOW PLAYING", classes="heading")
                yield Static("♪ Nothing playing", id="track")
                yield Static("OST AUDIO SPECTRUM", id="artist")
                yield Static("", id="visualizer")
                yield Static("● WAITING FOR AUDIO", id="status")
                yield Static("", id="progress")

            with Vertical(id="right"):
                yield Label("UP NEXT", classes="heading")
                yield Static("Queue is empty", id="queue")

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
        index = event.index

        if index is None or index >= len(self.playlist_paths):
            return

        path = self.playlist_paths[index]
        self.player.load_playlist(path)
        self.player.play()
        self.refresh_player()

    @staticmethod
    def queue_title(item):
        title = item.get("title")
        filename = item.get("filename", "")

        if title and not title.startswith("http"):
            return title

        if "youtube.com" in filename or "youtu.be" in filename:
            video_id = (
                parse_qs(urlparse(filename).query).get("v", [None])[0]
            )

            if not video_id:
                video_id = urlparse(filename).path.strip("/").split("/")[-1]

            return f"YouTube track · {video_id[:12]}"

        return filename or "Unknown track"

    @staticmethod
    def format_time(seconds):
        if not isinstance(seconds, (int, float)):
            return "--:--"

        seconds = max(0, int(seconds))
        return f"{seconds // 60:02d}:{seconds % 60:02d}"

    def refresh_player(self):
        status = self.player.status()
        title = status["title"] or "Nothing playing"
        paused = status["paused"]

        self.query_one("#track", Static).update(f"♪ {title}")

        if status["playing"]:
            state = "Ⅱ PAUSED" if paused else "▶ PLAYING"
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
            progress = "TIME  --:--"

        self.query_one("#progress", Static).update(progress)

        queue = self.player.queue()
        lines = []

        for i, item in enumerate(queue[:14], 1):
            marker = "▶" if item.get("current") else " "
            title = self.queue_title(item)
            lines.append(f"{marker} {i:02d}. {title[:23]}")

        self.query_one("#queue", Static).update(
            "\n".join(lines) if lines else "Queue is empty"
        )

    def refresh_visualizer(self):
        self.query_one("#visualizer", Static).update(
            self.visualizer.render()
        )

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

    def on_unmount(self):
        self.visualizer.stop()
        self.player.close()


def main():
    OSTApp().run()


if __name__ == "__main__":
    main()
