from __future__ import annotations

from enum import Enum


class Status(str, Enum):
    IDLE = "idle"
    RECORDING = "recording"
    TRANSCRIBING = "transcribing"
    OPTIMIZING = "optimizing"
    DONE = "done"
    ERROR = "error"


STATUS_TEXT = {
    Status.IDLE: "待機",
    Status.RECORDING: "錄音中",
    Status.TRANSCRIBING: "辨識中",
    Status.OPTIMIZING: "LLM 優化中",
    Status.DONE: "完成",
    Status.ERROR: "錯誤",
}
