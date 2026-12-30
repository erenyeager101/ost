import math
import subprocess
import threading

import numpy as np


class AudioVisualizer:
    def __init__(self):
        self.process = None
        self.thread = None
        self.running = False
        self.lock = threading.Lock()
        self.bars = [0.0] * 16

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
            target=self._capture, daemon=True
        )
        self.thread.start()

    def _capture(self):
        sample_rate = 48000
        frames = 2048
        byte_count = frames * 2 * 4

        frequencies = np.fft.rfftfreq(frames, 1 / sample_rate)
        edges = np.geomspace(45, 14000, 17)
        window = np.hanning(frames)

        while self.running:
            raw = self.process.stdout.read(byte_count)

            if len(raw) != byte_count:
                break

            audio = np.frombuffer(raw, dtype="<f4")
            audio = audio.reshape(-1, 2).mean(axis=1)

            spectrum = np.abs(np.fft.rfft(audio * window))
            spectrum = spectrum / (frames / 2)

            values = []

            for i in range(16):
                mask = (
                    (frequencies >= edges[i]) &
                    (frequencies < edges[i + 1])
                )

                if mask.any():
                    magnitude = np.sqrt(
                        np.mean(spectrum[mask] ** 2)
                    )
                else:
                    magnitude = 0

                db = 20 * math.log10(magnitude + 1e-9)
                level = max(0, min(8, (db + 65) * 8 / 45))
                values.append(level)

            with self.lock:
                self.bars = [
                    max(new, old * 0.72)
                    for old, new in zip(self.bars, values)
                ]

    def render(self):
        height = 8

        with self.lock:
            bars = [round(value) for value in self.bars]

        rows = []

        for level in range(height, 0, -1):
            row = " ".join(
                "█" if value >= level else " "
                for value in bars
            )
            rows.append(row)

        return "\n".join(rows)

    def stop(self):
        self.running = False

        if self.process:
            self.process.terminate()
            self.process.wait()
            self.process = None
