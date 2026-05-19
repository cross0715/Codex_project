from __future__ import annotations

from collections.abc import Callable

from .status import STATUS_TEXT, Status

COLORS = {
    Status.IDLE: (120, 120, 120),
    Status.RECORDING: (210, 50, 50),
    Status.TRANSCRIBING: (52, 112, 220),
    Status.OPTIMIZING: (140, 72, 190),
    Status.DONE: (60, 150, 90),
    Status.ERROR: (230, 140, 35),
}


class TrayIcon:
    def __init__(self, on_quit: Callable[[], None]):
        try:
            import pystray
        except ImportError as exc:
            raise RuntimeError("pystray and Pillow are required for the tray icon.") from exc

        self._pystray = pystray
        self._status = Status.IDLE
        self._icon = pystray.Icon(
            "offline_voice_ime",
            self._make_image(self._status),
            "Offline Voice IME - 待機",
            menu=pystray.Menu(pystray.MenuItem("結束", lambda icon, item: on_quit())),
        )

    def run(self) -> None:
        self._icon.run()

    def stop(self) -> None:
        self._icon.stop()

    def set_status(self, status: Status, detail: str | None = None) -> None:
        self._status = status
        title = f"Offline Voice IME - {STATUS_TEXT[status]}"
        if detail:
            title += f" ({detail})"
        self._icon.title = title
        self._icon.icon = self._make_image(status)

    @staticmethod
    def _make_image(status: Status):  # noqa: ANN205
        from PIL import Image, ImageDraw

        image = Image.new("RGBA", (64, 64), (0, 0, 0, 0))
        draw = ImageDraw.Draw(image)
        color = COLORS[status]
        draw.ellipse((8, 8, 56, 56), fill=color)
        draw.ellipse((20, 20, 44, 44), fill=(255, 255, 255, 220))
        return image
