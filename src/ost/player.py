import json
import os
import shutil
import socket
import subprocess
import time


class Player:
    def __init__(self):
        self.socket_path = f"/tmp/ost-{os.getuid()}.sock"
        self.process = None

    def start(self):
        if os.path.exists(self.socket_path):
            try:
                os.unlink(self.socket_path)
            except OSError:
                pass

        command = [
            "mpv",
            "--no-video",
            "--volume=66",
            "--idle=yes",
            "--force-window=no",
            f"--input-ipc-server={self.socket_path}",
            "--ytdl=yes",
            "--ytdl-format=bestaudio/best",
        ]

        yt_dlp = shutil.which("yt-dlp")
        if yt_dlp:
            command.append(f"--script-opts=ytdl_hook-ytdl_path={yt_dlp}")

        self.process = subprocess.Popen(
            command,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        for _ in range(50):
            if os.path.exists(self.socket_path):
                return True
            if self.process.poll() is not None:
                return False
            time.sleep(0.1)

        return False

    def command(self, command):
        try:
            with socket.socket(socket.AF_UNIX, socket.SOCK_STREAM) as s:
                s.settimeout(3)
                s.connect(self.socket_path)

                s.sendall(
                    (json.dumps({
                        "command": command,
                        "request_id": 1
                    }) + "\n").encode()
                )

                response = s.makefile("r").readline()
                if not response:
                    return None

                result = json.loads(response)
                if result.get("error") != "success":
                    return None

                return result.get("data")

        except (OSError, ValueError, json.JSONDecodeError):
            return None

    def load_playlist(self, path):
        return self.command(["loadlist", str(path), "replace"])

    def load_file(self, source):
        return self.command(["loadfile", str(source), "replace"])

    def play(self):
        self.command(["set_property", "pause", False])

    def pause(self):
        self.command(["cycle", "pause"])

    def stop(self):
        self.command(["stop"])

    def next(self):
        self.command(["playlist-next", "force"])

    def previous(self):
        self.command(["playlist-prev", "force"])

    def shuffle(self):
        self.command(["playlist-shuffle"])

    def play_index(self, index):
        self.command(["playlist-play-index", index])

    def volume(self, value):
        self.command(["set_property", "volume", value])

    def seek(self, seconds):
        self.command(["seek", seconds, "relative"])

    def get(self, property_name):
        return self.command(["get_property", property_name])

    def queue(self):
        return self.get("playlist") or []

    def status(self):
        return {
            "title": self.get("media-title"),
            "metadata": self.get("metadata") or {},
            "playing": not self.get("idle-active"),
            "paused": self.get("pause"),
            "position": self.get("time-pos"),
            "duration": self.get("duration"),
        }

    def current_track(self):
        for item in self.queue():
            if item.get("current"):
                return {
                    "title": item.get("title") or self.get("media-title"),
                    "url": item.get("filename"),
                }

        return None

    def close(self):
        # Stop audio first, then ask our MPV instance to quit.
        if self.process is not None:
            if self.process.poll() is None:
                self.command(["stop"])
                self.command(["quit"])

                try:
                    self.process.wait(timeout=3)
                except subprocess.TimeoutExpired:
                    self.process.terminate()

                    try:
                        self.process.wait(timeout=2)
                    except subprocess.TimeoutExpired:
                        self.process.kill()
                        self.process.wait()

            self.process = None

        # Remove only our own IPC socket.
        try:
            if os.path.exists(self.socket_path):
                os.unlink(self.socket_path)
        except OSError:
            pass

