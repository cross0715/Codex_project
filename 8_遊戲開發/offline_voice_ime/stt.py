from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path
from typing import Protocol

from .config import STTConfig


class STTError(RuntimeError):
    pass


@dataclass(frozen=True)
class Transcript:
    text: str
    engine: str


class STTProvider(Protocol):
    def transcribe(self, wav_path: Path) -> Transcript:
        ...


class FasterWhisperProvider:
    def __init__(self, config: STTConfig):
        self.config = config
        self._model = None

    def transcribe(self, wav_path: Path) -> Transcript:
        try:
            from faster_whisper import WhisperModel
        except ImportError as exc:
            raise STTError("faster-whisper is not installed. Run: python -m pip install -r requirements.txt") from exc

        if self._model is None:
            self._model = WhisperModel(
                self.config.model_size,
                device=self.config.device,
                compute_type=self.config.compute_type,
            )
        segments, _info = self._model.transcribe(str(wav_path), language=self.config.language, vad_filter=True)
        text = "".join(segment.text for segment in segments).strip()
        return Transcript(text=text, engine="faster_whisper")


class WhisperCppProvider:
    def __init__(self, config: STTConfig):
        self.config = config

    def transcribe(self, wav_path: Path) -> Transcript:
        command = [
            self.config.whisper_cpp_binary,
            "-m",
            self.config.whisper_cpp_model,
            "-f",
            str(wav_path),
            "-l",
            self.config.language,
            "-nt",
        ]
        try:
            completed = subprocess.run(command, capture_output=True, text=True, check=True, timeout=300)
        except (OSError, subprocess.SubprocessError) as exc:
            raise STTError(f"whisper.cpp failed: {exc}") from exc
        return Transcript(text=completed.stdout.strip(), engine="whisper_cpp")


def create_stt_provider(config: STTConfig) -> STTProvider:
    engine = config.engine.lower().replace("-", "_")
    if engine == "faster_whisper":
        return FasterWhisperProvider(config)
    if engine in {"whisper_cpp", "whispercpp"}:
        return WhisperCppProvider(config)
    raise ValueError(f"Unsupported STT engine: {config.engine}")
