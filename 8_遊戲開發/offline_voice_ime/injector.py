from __future__ import annotations

import time


class TextInjectorError(RuntimeError):
    pass


class TextInjector:
    def __init__(self, restore_delay_seconds: float = 0.35):
        self.restore_delay_seconds = restore_delay_seconds

    def paste_text(self, text: str) -> None:
        if not text:
            return
        try:
            import pyperclip
            from pynput.keyboard import Controller, Key
        except ImportError as exc:
            raise TextInjectorError("pyperclip and pynput are required for text injection.") from exc

        keyboard = Controller()
        old_clipboard = _safe_paste(pyperclip)
        pyperclip.copy(text)
        time.sleep(0.05)
        with keyboard.pressed(Key.ctrl):
            keyboard.press("v")
            keyboard.release("v")
        time.sleep(self.restore_delay_seconds)
        if old_clipboard is not None:
            pyperclip.copy(old_clipboard)


def _safe_paste(pyperclip_module):  # noqa: ANN001
    try:
        return pyperclip_module.paste()
    except Exception:
        return None
