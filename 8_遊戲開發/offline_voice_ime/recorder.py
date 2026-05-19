from __future__ import annotations

import queue
import wave
from datetime import datetime
from pathlib import Path

import numpy as np

from .config import AudioConfig


class RecorderError(RuntimeError):
    pass


class Recorder:
    def __init__(self, config: AudioConfig):
        self.config = config
        self.config.temp_dir.mkdir(parents=True, exist_ok=True)
        self._stream = None
        self._frames: queue.Queue[np.ndarray] = queue.Queue()

    def start(self) -> None:
        try:
            import sounddevice as sd
        except ImportError as exc:
            raise RecorderError("sounddevice is not installed. Run: python -m pip install -r requirements.txt") from exc

        if self._stream is not None:
            return
        self._clear_frames()

        def callback(indata, frames, time, status):  # noqa: ANN001
            if status:
                pass
            self._frames.put(indata.copy())

        self._stream = sd.InputStream(
            samplerate=self.config.sample_rate,
            channels=self.config.channels,
            dtype="float32",
            callback=callback,
        )
        self._stream.start()

    def stop(self) -> Path:
        if self._stream is None:
            raise RecorderError("Recorder is not running.")
        self._stream.stop()
        self._stream.close()
        self._stream = None

        frames = []
        while not self._frames.empty():
            frames.append(self._frames.get())
        if not frames:
            raise RecorderError("No audio was captured.")

        audio = np.concatenate(frames, axis=0)
        audio = np.clip(audio, -1.0, 1.0)
        pcm = (audio * 32767).astype(np.int16)

        filename = datetime.now().strftime("voice_%Y%m%d_%H%M%S.wav")
        path = self.config.temp_dir / filename
        with wave.open(str(path), "wb") as wav:
            wav.setnchannels(self.config.channels)
            wav.setsampwidth(2)
            wav.setframerate(self.config.sample_rate)
            wav.writeframes(pcm.tobytes())
        return path

    def _clear_frames(self) -> None:
        while not self._frames.empty():
            self._frames.get()
