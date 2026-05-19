from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path
from collections.abc import Callable

from .config import Config
from .injector import TextInjector
from .llm import create_llm_provider
from .optimizer import PolishOutcome, TextOptimizer
from .recorder import Recorder
from .status import Status
from .stt import STTProvider, Transcript, create_stt_provider
from .vocab import VocabularyStore


@dataclass(frozen=True)
class PipelineResult:
    raw_text: str
    final_text: str
    stt_engine: str
    used_llm: bool
    llm_backend: str
    audio_path: Path | None = None
    error: str | None = None


class VoicePipeline:
    def __init__(
        self,
        config: Config,
        stt_provider: STTProvider | None = None,
        injector: TextInjector | None = None,
    ):
        self.config = config
        self.recorder = Recorder(config.audio)
        self.stt = stt_provider or create_stt_provider(config.stt)
        self.llm = create_llm_provider(config.llm)
        self.optimizer = TextOptimizer(self.llm, config.app.language_style)
        self.vocab = VocabularyStore(config.vocabulary)
        self.injector = injector or TextInjector(config.app.paste_restore_delay_seconds)

    def start_recording(self) -> None:
        self.recorder.start()

    def stop_recording_and_process(
        self,
        paste: bool = True,
        status_callback: Callable[[Status], None] | None = None,
    ) -> PipelineResult:
        audio_path = self.recorder.stop()
        return self.process_audio(audio_path, paste=paste, status_callback=status_callback)

    def process_audio(
        self,
        wav_path: Path,
        paste: bool = True,
        status_callback: Callable[[Status], None] | None = None,
    ) -> PipelineResult:
        if status_callback:
            status_callback(Status.TRANSCRIBING)
        transcript: Transcript = self.stt.transcribe(wav_path)
        return self.process_text(
            transcript.text,
            transcript.engine,
            audio_path=wav_path,
            paste=paste,
            status_callback=status_callback,
        )

    def process_text(
        self,
        raw_text: str,
        stt_engine: str = "manual",
        audio_path: Path | None = None,
        paste: bool = True,
        status_callback: Callable[[Status], None] | None = None,
    ) -> PipelineResult:
        vocab_terms = self.vocab.top_terms(self.config.llm.max_vocab_terms)
        if status_callback:
            status_callback(Status.OPTIMIZING)
        outcome: PolishOutcome = self.optimizer.polish(raw_text, vocab_terms)
        if outcome.text:
            self.vocab.record_text(outcome.text, source="output")
            if paste:
                self.injector.paste_text(outcome.text)
        return PipelineResult(
            raw_text=raw_text,
            final_text=outcome.text,
            stt_engine=stt_engine,
            used_llm=outcome.used_llm,
            llm_backend=outcome.backend,
            audio_path=audio_path,
            error=outcome.error,
        )
