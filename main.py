"""Entry point: opens the app window."""

from __future__ import annotations

import json
import sys
from pathlib import Path

import webview

from mutatio import APP_NAME
from mutatio.api import Api
from mutatio.folders import app_folder
from mutatio.install import uninstall_if_requested


def web_folder() -> Path:
    base = Path(getattr(sys, "_MEIPASS", Path(__file__).resolve().parent))
    return base / "mutatio" / "web"


def bind_drag_and_drop(window, api: Api) -> None:
    """Gets the real paths of dropped files (a browser alone does not give them)."""
    try:
        from webview.dom import DOMEventHandler
    except ImportError:  # pywebview too old: the "Choose files" button still works
        return

    def dropped(event):
        files = (event.get("dataTransfer") or {}).get("files") or []
        paths = [f.get("pywebviewFullPath") for f in files if f.get("pywebviewFullPath")]
        added = api.add(paths)
        window.evaluate_js(f"window.app && window.app.received({json.dumps(added)})")

    def nothing(_event):
        pass

    document = window.dom.document
    document.events.dragenter += DOMEventHandler(nothing, True, True)
    document.events.dragover += DOMEventHandler(nothing, True, True)
    document.events.drop += DOMEventHandler(dropped, True, True)


def main() -> None:
    api = Api()  # reads the settings, including the language
    if uninstall_if_requested():  # started by Settings > Apps > Uninstall
        return
    app_folder()  # creates Downloads/<App> on first launch
    window = webview.create_window(
        APP_NAME, str(web_folder() / "index.html"), js_api=api,
        width=1120, height=760, min_size=(920, 640),
        background_color="#111318" if api.read_settings().get("theme") != "light" else "#F4F4F7",
    )
    api._window = window
    window.events.loaded += lambda: bind_drag_and_drop(window, api)
    # Linux: Qt WebEngine ships with the app, so nothing else to install
    gui = "qt" if sys.platform.startswith("linux") else None
    webview.start(gui=gui, debug="--debug" in sys.argv)


if __name__ == "__main__":
    main()
