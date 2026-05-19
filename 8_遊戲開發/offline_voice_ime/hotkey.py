from __future__ import annotations

from collections.abc import Callable


class HotkeyListener:
    def __init__(self, hotkey: str, callback: Callable[[], None]):
        self.hotkey = hotkey
        self.callback = callback
        self._listener = None

    def start(self) -> None:
        try:
            from pynput import keyboard
        except ImportError as exc:
            raise RuntimeError("pynput is required for global hotkeys.") from exc
        self._listener = keyboard.GlobalHotKeys({self.hotkey: self.callback})
        self._listener.start()

    def stop(self) -> None:
        if self._listener is not None:
            self._listener.stop()
            self._listener = None
