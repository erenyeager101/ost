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
        self.bars = [0.0] * 32

    def start(self):
        if self.running:
            return

        sink = subprocess.check_output(
            ["pactl", "get-default-sink"], text=True
        ).strip()

        self.process = subprocess.Popen(
            [
                "parec", "--raw",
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
        rate = 48000
        frames = 4096
        byte_count = frames * 2 * 4

        frequencies = np.fft.rfftfreq(frames, 1 / rate)
        edges = np.geomspace(35, 16000, 33)
        window = np.hanning(frames)

        while self.running:
            raw = self.process.stdout.read(byte_count)

            if len(raw) != byte_count:
                break

            audio = np.frombuffer(raw, dtype="<f4")
            audio = audio.reshape(-1, 2).mean(axis=1)

            spectrum = np.abs(np.fft.rfft(audio * window))
            spectrum /= frames / 2

            values = []

            for i in range(32):
                mask = (
                    (frequencies >= edges[i]) &
                    (frequencies < edges[i + 1])
                )

                magnitude = (
                    np.sqrt(np.mean(spectrum[mask] ** 2))
                    if mask.any() else 0
                )

                db = 20 * math.log10(magnitude + 1e-9)
                level = max(0, min(8, (db + 65) * 8 / 45))
                values.append(level)

            with self.lock:
                self.bars = [
                    max(new, old * 0.78)
                    for old, new in zip(self.bars, values)
                ]

    def render(self):
        with self.lock:
            bars = [round(value) for value in self.bars]

        rows = []

        for level in range(8, 0, -1):
            rows.append(" ".join(
                "█" if value >= level else " "
                for value in bars
            ))

        return "\n".join(rows)

    def stop(self):
        self.running = False

        if self.process:
            self.process.terminate()
            try:
                self.process.wait(timeout=2)
            except subprocess.TimeoutExpired:
                self.process.kill()
            self.process = None
