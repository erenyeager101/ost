import math
import subprocess
import threading
import time

import numpy as np
from rich.text import Text


class AudioVisualizer:
    BAR_COUNT = 32
    HEIGHT = 6

    def __init__(self):
        self.process = None
        self.thread = None
        self.running = False
        self.lock = threading.Lock()

        self.bars = np.zeros(self.BAR_COUNT)
        self.peaks = np.zeros(self.BAR_COUNT)
        self.peak_times = np.zeros(self.BAR_COUNT)

    def start(self):
        if self.running:
            return

        sink = subprocess.check_output(
            ["pactl", "get-default-sink"], text=True
        ).strip()

        self.process = subprocess.Popen(
            [
                "parec",
                "--raw",
                "--format=float32le",
                "--rate=48000",
                "--channels=2",
                f"--device={sink}.monitor",
            ],
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            bufsize=0,
        )

        self.running = True
        self.thread = threading.Thread(
            target=self._capture,
            daemon=True
        )
        self.thread.start()

    def _capture(self):
        rate = 48000
        frames = 4096
        byte_count = frames * 2 * 4

        frequencies = np.fft.rfftfreq(frames, 1 / rate)
        edges = np.geomspace(35, 16000, self.BAR_COUNT + 1)
        window = np.hanning(frames)

        while self.running:
            raw = self.process.stdout.read(byte_count)

            if len(raw) != byte_count:
                break

            audio = np.frombuffer(raw, dtype="<f4")
            audio = audio.reshape(-1, 2).mean(axis=1)

            spectrum = np.abs(
                np.fft.rfft(audio * window)
            ) / (frames / 2)

            levels = []

            for i in range(self.BAR_COUNT):
                mask = (
                    (frequencies >= edges[i]) &
                    (frequencies < edges[i + 1])
                )

                magnitude = (
                    np.sqrt(np.mean(spectrum[mask] ** 2))
                    if mask.any() else 0
                )

                db = 20 * math.log10(magnitude + 1e-9)

                # Gradually compensate for naturally quieter high frequencies.
                treble_boost = np.interp(
                    i, [0, 31], [0, 12]
                )

                level = np.clip(
                    (db + treble_boost + 72) / 42 * self.HEIGHT,
                    0,
                    self.HEIGHT
                )

                levels.append(level)

            now = time.monotonic()

            with self.lock:
                for i, level in enumerate(levels):
                    # Fast attack, smooth release.
                    if level > self.bars[i]:
                        self.bars[i] = (
                            self.bars[i] * 0.25 + level * 0.75
                        )
                    else:
                        self.bars[i] *= 0.84

                    # Peak hold and gradual fall.
                    if self.bars[i] >= self.peaks[i]:
                        self.peaks[i] = self.bars[i]
                        self.peak_times[i] = now

                    elif now - self.peak_times[i] > 0.35:
                        self.peaks[i] = max(
                            self.bars[i],
                            self.peaks[i] - 0.8
                        )

    def render(self, width=20):
        with self.lock:
            bars = self.bars.copy()
            peaks = self.peaks.copy()

        width = max(8, int(width))

        # Resize the spectrum to the available terminal width.
        positions = np.linspace(0, len(bars) - 1, width)
        display_bars = np.interp(
            positions, np.arange(len(bars)), bars
        )
        display_peaks = np.interp(
            positions, np.arange(len(peaks)), peaks
        )

        output = Text()
        colors = ["#22c55e", "#06b6d4", "#a855f7"]

        for row in range(self.HEIGHT, 0, -1):
            for i, value in enumerate(display_bars):
                height = value
                peak = round(display_peaks[i])

                color = colors[min(2, i * 3 // width)]

                if peak == row and peak > round(height):
                    output.append("━", style="#ffffff")
                elif height >= row:
                    output.append("▂" if height < row + 0.5 else "█",
                                  style=color)
                else:
                    output.append(" ", style="#172536")

            output.append("\n")

        # Centre divider.
        for i in range(width):
            color = colors[min(2, i * 3 // width)]
            output.append("·", style=color)

        output.append("\n")

        # Mirrored lower spectrum.
        for row in range(1, self.HEIGHT + 1):
            for i, value in enumerate(display_bars):
                height = value
                peak = round(display_peaks[i])

                color = colors[min(2, i * 3 // width)]

                if peak == row and peak > round(height):
                    output.append("━", style="#ffffff")
                elif height >= row:
                    output.append("▂" if height < row + 0.5 else "█",
                                  style=color)
                else:
                    output.append(" ", style="#172536")

            output.append("\n")

        output.append(
            "BASS    MID    TREBLE",
            style="bold #67e8f9"
        )

        return output

    def stop(self):
        self.running = False

        if self.process:
            self.process.terminate()

            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()

            self.process = None
