from __future__ import annotations

import logging
import threading
from pathlib import Path

from .config import Config
from .hotkey import HotkeyListener
from .pipeline import VoicePipeline
from .status import Status
from .tray import TrayIcon

LOGGER = logging.getLogger(__name__)


class VoiceImeApp:
    def __init__(self, config: Config):
        self.config = config
        self.pipeline = VoicePipeline(config)
        self.tray = TrayIcon(self.shutdown)
        self.hotkey = HotkeyListener(config.app.hotkey, self.toggle_recording)
        self._recording = False
        self._busy = False
        self._lock = threading.Lock()

    def run(self) -> None:
        if self.config.llm.warmup_on_start:
            threading.Thread(target=self._warmup_llm, daemon=True).start()
        self.hotkey.start()
        self.tray.set_status(Status.IDLE, self.config.app.hotkey)
        self.tray.run()

    def shutdown(self) -> None:
        self.hotkey.stop()
        self.tray.stop()

    def toggle_recording(self) -> None:
        with self._lock:
            if self._busy:
                return
            if not self._recording:
                self._start_recording()
                return
            self._busy = True
            self._recording = False
        threading.Thread(target=self._stop_and_process, daemon=True).start()

    def _start_recording(self) -> None:
        try:
            self.pipeline.start_recording()
            self._recording = True
            self.tray.set_status(Status.RECORDING)
        except Exception:
            LOGGER.exception("Failed to start recording")
            self.tray.set_status(Status.ERROR, "錄音啟動失敗")

    def _stop_and_process(self) -> None:
        try:
            result = self.pipeline.stop_recording_and_process(paste=True, status_callback=self.tray.set_status)
            if result.used_llm:
                self.tray.set_status(Status.DONE, "已貼上")
            else:
                detail = "LLM 回退" if result.error else "已貼上"
                self.tray.set_status(Status.DONE, detail)
        except Exception:
            LOGGER.exception("Failed to process voice input")
            self.tray.set_status(Status.ERROR, "處理失敗")
        finally:
            with self._lock:
                self._busy = False

    def _warmup_llm(self) -> None:
        try:
            self.pipeline.llm.health()
        except Exception:
            LOGGER.info("LLM warmup failed", exc_info=True)


def run_app(config: Config) -> None:
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s %(levelname)s %(name)s: %(message)s",
        handlers=[
            logging.FileHandler(Path(config.base_dir) / "offline_voice_ime.log", encoding="utf-8"),
            logging.StreamHandler(),
        ],
    )
    VoiceImeApp(config).run()
