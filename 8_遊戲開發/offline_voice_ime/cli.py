from __future__ import annotations

import argparse
from pathlib import Path

from .app import run_app
from .config import load_config
from .llm import LLMError, create_llm_provider
from .pipeline import VoicePipeline


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="offline-voice-ime")
    parser.add_argument("--config", default="config.toml", help="Path to config.toml")
    subparsers = parser.add_subparsers(dest="command", required=True)

    subparsers.add_parser("run", help="Run background tray app")
    subparsers.add_parser("health", help="Check local LLM API")

    transcribe = subparsers.add_parser("transcribe", help="Transcribe and polish a WAV file")
    transcribe.add_argument("wav_path")
    transcribe.add_argument("--no-paste", action="store_true")

    polish = subparsers.add_parser("polish", help="Polish existing text and update vocabulary")
    polish.add_argument("text")
    polish.add_argument("--paste", action="store_true")

    args = parser.parse_args(argv)
    config = load_config(args.config)

    if args.command == "run":
        run_app(config)
        return 0

    if args.command == "health":
        provider = create_llm_provider(config.llm)
        try:
            print(provider.health())
            return 0
        except LLMError as exc:
            print(f"error: {exc}")
            return 2

    pipeline = VoicePipeline(config)
    if args.command == "transcribe":
        result = pipeline.process_audio(Path(args.wav_path), paste=not args.no_paste)
        _print_result(result)
        return 0 if not result.error else 1

    if args.command == "polish":
        result = pipeline.process_text(args.text, paste=args.paste)
        _print_result(result)
        return 0 if not result.error else 1

    return 1


def _print_result(result) -> None:  # noqa: ANN001
    print("RAW:")
    print(result.raw_text)
    print()
    print("FINAL:")
    print(result.final_text)
    print()
    print(f"STT: {result.stt_engine}")
    print(f"LLM: {result.llm_backend} used={result.used_llm}")
    if result.error:
        print(f"WARNING: {result.error}")
