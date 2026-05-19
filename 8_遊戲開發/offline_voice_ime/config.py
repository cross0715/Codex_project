from __future__ import annotations

import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any


@dataclass(frozen=True)
class AppConfig:
    hotkey: str = "<ctrl>+<alt>+<space>"
    language_style: str = "traditional_zh_tw"
    paste_restore_delay_seconds: float = 0.35


@dataclass(frozen=True)
class AudioConfig:
    sample_rate: int = 16000
    channels: int = 1
    temp_dir: Path = Path(".voice_tmp")


@dataclass(frozen=True)
class STTConfig:
    engine: str = "faster_whisper"
    model_size: str = "small"
    device: str = "cuda"
    compute_type: str = "float16"
    language: str = "zh"
    whisper_cpp_binary: str = "whisper-cli.exe"
    whisper_cpp_model: str = "models/ggml-small.bin"


@dataclass(frozen=True)
class OllamaConfig:
    base_url: str = "http://127.0.0.1:11434"
    model: str = "qwen2.5:7b"


@dataclass(frozen=True)
class LMStudioConfig:
    base_url: str = "http://127.0.0.1:1234/v1"
    model: str = "local-model"


@dataclass(frozen=True)
class LLMConfig:
    backend: str = "ollama"
    timeout_seconds: float = 45
    warmup_on_start: bool = False
    max_vocab_terms: int = 40
    ollama: OllamaConfig = OllamaConfig()
    lmstudio: LMStudioConfig = LMStudioConfig()


@dataclass(frozen=True)
class VocabularyConfig:
    database_path: Path = Path("data/vocabulary.sqlite3")
    min_term_length: int = 2
    max_terms_per_output: int = 30


@dataclass(frozen=True)
class Config:
    app: AppConfig = AppConfig()
    audio: AudioConfig = AudioConfig()
    stt: STTConfig = STTConfig()
    llm: LLMConfig = LLMConfig()
    vocabulary: VocabularyConfig = VocabularyConfig()
    base_dir: Path = Path(".")


def load_config(path: str | Path = "config.toml") -> Config:
    config_path = Path(path)
    base_dir = config_path.resolve().parent if config_path.exists() else Path.cwd()
    data: dict[str, Any] = {}
    if config_path.exists():
        with config_path.open("rb") as file:
            data = tomllib.load(file)

    app = _section(data, "app")
    audio = _section(data, "audio")
    stt = _section(data, "stt")
    llm = _section(data, "llm")
    vocab = _section(data, "vocabulary")

    ollama = _section(llm, "ollama")
    lmstudio = _section(llm, "lmstudio")

    return Config(
        app=AppConfig(
            hotkey=str(app.get("hotkey", AppConfig.hotkey)),
            language_style=str(app.get("language_style", AppConfig.language_style)),
            paste_restore_delay_seconds=float(
                app.get("paste_restore_delay_seconds", AppConfig.paste_restore_delay_seconds)
            ),
        ),
        audio=AudioConfig(
            sample_rate=int(audio.get("sample_rate", AudioConfig.sample_rate)),
            channels=int(audio.get("channels", AudioConfig.channels)),
            temp_dir=_resolve(base_dir, audio.get("temp_dir", AudioConfig.temp_dir)),
        ),
        stt=STTConfig(
            engine=str(stt.get("engine", STTConfig.engine)),
            model_size=str(stt.get("model_size", STTConfig.model_size)),
            device=str(stt.get("device", STTConfig.device)),
            compute_type=str(stt.get("compute_type", STTConfig.compute_type)),
            language=str(stt.get("language", STTConfig.language)),
            whisper_cpp_binary=str(stt.get("whisper_cpp_binary", STTConfig.whisper_cpp_binary)),
            whisper_cpp_model=str(stt.get("whisper_cpp_model", STTConfig.whisper_cpp_model)),
        ),
        llm=LLMConfig(
            backend=str(llm.get("backend", LLMConfig.backend)),
            timeout_seconds=float(llm.get("timeout_seconds", LLMConfig.timeout_seconds)),
            warmup_on_start=bool(llm.get("warmup_on_start", LLMConfig.warmup_on_start)),
            max_vocab_terms=int(llm.get("max_vocab_terms", LLMConfig.max_vocab_terms)),
            ollama=OllamaConfig(
                base_url=str(ollama.get("base_url", OllamaConfig.base_url)).rstrip("/"),
                model=str(ollama.get("model", OllamaConfig.model)),
            ),
            lmstudio=LMStudioConfig(
                base_url=str(lmstudio.get("base_url", LMStudioConfig.base_url)).rstrip("/"),
                model=str(lmstudio.get("model", LMStudioConfig.model)),
            ),
        ),
        vocabulary=VocabularyConfig(
            database_path=_resolve(base_dir, vocab.get("database_path", VocabularyConfig.database_path)),
            min_term_length=int(vocab.get("min_term_length", VocabularyConfig.min_term_length)),
            max_terms_per_output=int(vocab.get("max_terms_per_output", VocabularyConfig.max_terms_per_output)),
        ),
        base_dir=base_dir,
    )


def _section(data: dict[str, Any], name: str) -> dict[str, Any]:
    value = data.get(name, {})
    if not isinstance(value, dict):
        raise ValueError(f"Config section [{name}] must be a table.")
    return value


def _resolve(base_dir: Path, value: object) -> Path:
    path = value if isinstance(value, Path) else Path(str(value))
    return path if path.is_absolute() else base_dir / path
