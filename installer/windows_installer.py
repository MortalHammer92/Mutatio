"""Mutatio's Windows installer (built as a single .exe by scripts/build.py).

Same idea as Pocket Book, without Inno Setup: a small "Install" window,
then a copy into %LOCALAPPDATA%\\Programs, Desktop + Start menu shortcuts,
and an entry in Settings > Apps. No administrator rights needed.
"""

from __future__ import annotations

import json
import subprocess
import sys
import threading
from pathlib import Path

import webview

from mutatio import APP_NAME, VERSION, install, i18n
from mutatio.folders import settings_folder

RESOURCES = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))


class InstallerApi:
    def __init__(self):
        self._window = None
        self._state = {"step": "welcome", "pct": 0, "error": None}
        self._language = i18n.system_language()

    def info(self) -> dict:
        return {"name": APP_NAME, "version": VERSION, "already": install.already_installed(),
                "language": self._language, "languages": i18n.LANGUAGES}

    def choose_language(self, code: str) -> str:
        self._language = code if code in i18n.LANGUAGES else self._language
        return self._language

    def install(self) -> bool:
        if self._state["step"] == "in_progress":
            return False
        self._state = {"step": "in_progress", "pct": 0, "error": None}
        threading.Thread(target=self._install, daemon=True).start()
        return True

    def _install(self) -> None:
        def advance(p: float):
            self._state["pct"] = round(p * 95)
        try:
            install.install(RESOURCES / "app.zip", advance)
            self._remember_language()
            self._state = {"step": "finished", "pct": 100, "error": None}
        except PermissionError:
            self._state = {"step": "error", "pct": 0, "error": "app_open"}
        except Exception as exc:
            self._state = {"step": "error", "pct": 0, "error": str(exc)}

    def _remember_language(self) -> None:
        """The app will open in the language chosen here."""
        file = settings_folder() / "settings.json"
        try:
            settings = json.loads(file.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            settings = {}
        settings["language"] = self._language
        file.write_text(json.dumps(settings, ensure_ascii=False, indent=2), encoding="utf-8")

    def state(self) -> dict:
        return dict(self._state)

    def launch(self) -> None:
        exe = install.paths()["exe"]
        subprocess.Popen([str(exe)], cwd=str(exe.parent))
        self.close()

    def close(self) -> None:
        if self._window:
            self._window.destroy()


def main() -> None:
    api = InstallerApi()
    window = webview.create_window(f"{APP_NAME} {VERSION}", str(RESOURCES / "page" / "install.html"),
                                    js_api=api, width=600, height=470, resizable=False,
                                    background_color="#111318")
    api._window = window
    webview.start()


if __name__ == "__main__":
    main()
