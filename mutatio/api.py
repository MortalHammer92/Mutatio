"""The bridge between the interface (JavaScript) and the engine (Python).

Every public method of `Api` can be called from the page: `await pywebview.api.info()`.
They always return plain dictionaries or lists (JSON-serialisable).
"""

from __future__ import annotations

import json
import os
import subprocess
import sys
import threading
import uuid
from pathlib import Path

from . import APP_NAME, VERSION, formats, tools
from . import i18n
from .folders import SUBFOLDERS, app_folder, settings_folder, output_folder
from .i18n import _
from .engine import ConversionError, Options, combine_pdf, convert

DEFAULT_SETTINGS = {"theme": "dark", "language": None, "text_size": 1, "quality": 82, "max_width": 0, "strip_metadata": True,
                       "auto_open": False,
                       "targets": {}}


# Settings saved by Mutatio 1.0.0 (French names) -> current names
_OLD_SETTINGS_FILE = "reglages.json"
_OLD_KEYS = {"theme": "theme", "langue": "language", "taille_texte": "text_size", "qualite": "quality",
             "largeur_max": "max_width", "retirer_meta": "strip_metadata", "ouvrir_auto": "auto_open", "cibles": "targets"}
_OLD_VALUES = {"sombre": "dark", "clair": "light", "donnees": "data", "soustitre": "subtitle", "police": "font"}


def _upgrade_old_settings(old: dict) -> dict:
    """Mutatio 1.0.0 stored its settings with French names: keep the user's choices."""
    settings = {}
    for key, value in old.items():
        if key not in _OLD_KEYS:
            continue
        if isinstance(value, str):
            value = _OLD_VALUES.get(value, value)
        if isinstance(value, dict):
            value = {_OLD_VALUES.get(k, k): v for k, v in value.items()}
        settings[_OLD_KEYS[key]] = value
    return settings


def _readable_size(size: float) -> str:
    """1234567 -> "1.2 MB" (French: "1,2 Mo")."""
    for unit in ("B", "KB", "MB", "GB"):
        if size < 1024 or unit == "GB":
            text = f"{size:.0f} {_(unit)}" if unit == "B" else f"{size:.1f} {_(unit)}"
            return text.replace(".", ",") if i18n.current() != "en" else text
        size /= 1024
    return ""


class Api:
    def __init__(self, base: Path | None = None, config_folder: Path | None = None):
        self._base = base                    # Downloads folder (replaceable in tests)
        self._config = config_folder
        self._files: dict[str, dict] = {}
        self._order: list[str] = []
        self._lock = threading.Lock()
        self._job: threading.Thread | None = None
        self._window = None                 # set by main.py
        self._latest: list[Path] = []     # files produced by the last conversion
        self._open = _open               # replaceable in tests
        self._settings = self.read_settings()
        i18n.choose(self._settings.get("language"))

    # ------------------------------------------------------------ information

    def info(self) -> dict:
        return {
            "name": APP_NAME,
            "version": VERSION,
            "format_count": formats.format_count(),
            "families": [
                {"id": f, "label": formats.FAMILIES[f],
                 "outputs": [{"id": s, "label": formats.label(s)} for s in formats.OUTPUTS[f]]}
                for f in formats.OUTPUTS
            ],
            "folder": str(app_folder(self._base)),
            "subfolders": [i18n.folder_name(d) for d in SUBFOLDERS],
            "language": i18n.current(),
            "languages": i18n.LANGUAGES,
            "engines": tools.available_engines(),
            "settings": self._settings,
        }

    # ------------------------------------------------------------ settings

    def _settings_file(self) -> Path:
        return (self._config or settings_folder()) / "settings.json"

    def read_settings(self) -> dict:
        settings = dict(DEFAULT_SETTINGS)
        file = self._settings_file()
        try:
            if file.exists():
                settings.update(json.loads(file.read_text(encoding="utf-8")))
            elif (file.parent / _OLD_SETTINGS_FILE).exists():
                old = json.loads((file.parent / _OLD_SETTINGS_FILE).read_text(encoding="utf-8"))
                settings.update(_upgrade_old_settings(old))
        except (OSError, ValueError):
            pass
        return settings

    def save_settings(self, new: dict) -> dict:
        self._settings.update({k: v for k, v in (new or {}).items() if k in DEFAULT_SETTINGS})
        path = self._settings_file()
        try:
            path.parent.mkdir(parents=True, exist_ok=True)
            temporary = path.with_suffix(".tmp")
            temporary.write_text(json.dumps(self._settings, ensure_ascii=False, indent=2), encoding="utf-8")
            os.replace(temporary, path)
        except OSError:
            pass
        return self._settings

    # ------------------------------------------------------------ queue

    def choose_language(self, code: str) -> dict:
        i18n.choose(code)
        self.save_settings({"language": i18n.current()})
        return self.info()

    def _public(self, f: dict) -> dict:
        public = {k: f[k] for k in ("id", "name", "ext", "family", "size", "target", "targets", "status",
                                    "pct", "output", "error")}
        public["folder"] = i18n.folder_name(f["folder"]) if f["folder"] else None
        return public

    def add(self, paths: list[str]) -> list[dict]:
        added = []
        with self._lock:
            already = {f["path"] for f in self._files.values() if f["status"] != "done"}
            for path in paths or []:
                if not path:
                    continue
                p = Path(path)
                if p.is_dir():
                    for child in sorted(p.rglob("*")):
                        if child.is_file():
                            added += self._add_one(child, already)
                elif p.is_file():
                    added += self._add_one(p, already)
        return [self._public(f) for f in added]

    def _add_one(self, p: Path, already: set) -> list[dict]:
        if str(p) in already:
            return []
        family = formats.input_family(p)
        targets = formats.possible_outputs(p)
        preferred = self._settings.get("targets", {}).get(family or "")
        target = preferred if preferred in targets else (targets[0] if targets else None)
        f = {
            "id": uuid.uuid4().hex[:10], "path": str(p), "name": p.name,
            "ext": formats.extension(p).upper() or "?", "family": family,
            "size": _readable_size(p.stat().st_size), "target": target, "targets": targets,
            "status": "waiting" if family else "unsupported", "pct": 0, "output": None,
            "folder": formats.storage_folder(target) if target else None,
            "error": None if family else _(".{ext} files are not supported yet.", ext=formats.extension(p) or "?"),
        }
        self._files[f["id"]] = f
        self._order.append(f["id"])
        already.add(str(p))
        return [f]

    def choose_files(self) -> list[dict]:
        if self._window is None:
            return []
        import webview
        mode = getattr(getattr(webview, "FileDialog", None), "OPEN", None) or webview.OPEN_DIALOG
        paths = self._window.create_file_dialog(mode, allow_multiple=True) or []
        return self.add(list(paths))

    def set_target(self, family: str, target: str) -> list[dict]:
        """Change the output format of every waiting file of the same family."""
        with self._lock:
            for f in self._files.values():
                if f["family"] == family and f["status"] in ("waiting", "error") and target in f["targets"]:
                    f.update(target=target, folder=formats.storage_folder(target), status="waiting",
                             error=None)
        targets = dict(self._settings.get("targets", {}), **{family: target})
        self.save_settings({"targets": targets})
        return self.state()["files"]

    def set_target_all(self, target: str) -> list[dict]:
        """"All" button: every waiting file that can go to this format does."""
        with self._lock:
            for f in self._files.values():
                if f["status"] in ("waiting", "error") and target in f["targets"]:
                    f.update(target=target, folder=formats.storage_folder(target), status="waiting", error=None)
        return self.state()["files"]

    def set_file_target(self, identifier: str, target: str) -> dict | None:
        with self._lock:
            f = self._files.get(identifier)
            if f and target in f["targets"] and f["status"] != "in_progress":
                f.update(target=target, folder=formats.storage_folder(target), status="waiting",
                         error=None, pct=0, output=None)
            return self._public(f) if f else None

    def remove(self, identifier: str) -> bool:
        with self._lock:
            f = self._files.get(identifier)
            if not f or f["status"] == "in_progress":
                return False
            del self._files[identifier]
            self._order.remove(identifier)
            return True

    def clear(self) -> int:
        with self._lock:
            keep = [i for i in self._order if self._files[i]["status"] == "in_progress"]
            removed = len(self._order) - len(keep)
            self._files = {i: self._files[i] for i in keep}
            self._order = keep
            return removed

    def state(self) -> dict:
        with self._lock:
            files = [self._public(self._files[i]) for i in self._order]
        return {"files": files, "busy": bool(self._job and self._job.is_alive())}

    # ------------------------------------------------------------ conversion

    def convert(self, options: dict | None = None) -> int:
        options = options or {}
        self.save_settings({k: options[k] for k in ("quality", "max_width", "strip_metadata", "auto_open")
                              if k in options})
        opts = Options(quality=int(self._settings["quality"]),
                       max_width=int(self._settings["max_width"]) or None,
                       strip_metadata=bool(self._settings["strip_metadata"]))
        with self._lock:
            for i in self._order:  # failed files are tried again (e.g. after closing the app that blocked them)
                if self._files[i]["status"] == "error":
                    self._files[i].update(status="waiting", error=None, pct=0)
            to_do = [i for i in self._order if self._files[i]["status"] == "waiting"]
            if self._job and self._job.is_alive():
                return len(to_do)  # the running job will pick up the new ones too
        self._latest = []
        self._job = threading.Thread(target=self._loop, args=(opts,), daemon=True)
        self._job.start()
        return len(to_do)

    def _loop(self, opts: Options) -> None:
        while True:
            with self._lock:
                next_file = next((self._files[i] for i in self._order
                                 if self._files[i]["status"] == "waiting"), None)
                if next_file is None:
                    break
                next_file.update(status="in_progress", pct=0, error=None)

            def advance(p: float, f=next_file):
                f["pct"] = round(p * 100)

            try:
                output = convert(next_file["path"], next_file["target"], opts, self._base, advance)
                with self._lock:
                    next_file.update(status="done", pct=100, output=str(output))
                    self._latest.append(output)
            except ConversionError as exc:
                with self._lock:
                    next_file.update(status="error", pct=0, error=str(exc))
            except Exception as exc:  # safety net: the app never crashes
                with self._lock:
                    next_file.update(status="error", pct=0, error=_("Unexpected error: {error}", error=exc))

        if self._latest and self._settings.get("auto_open"):
            self.open_results()

    def results_folder(self) -> Path | None:
        """Folder holding the latest files (the app folder if they are spread out)."""
        if not self._latest:
            return None
        parents = {Path(s).parent for s in self._latest}
        return parents.pop() if len(parents) == 1 else app_folder(self._base)

    def open_results(self) -> bool:
        folder = self.results_folder()
        return bool(folder) and self._open(folder)

    def combine_pdf(self) -> dict:
        """Every image in the queue (in order) -> one PDF."""
        with self._lock:
            images = [self._files[i]["path"] for i in self._order
                      if self._files[i]["family"] == "image"]
        try:
            output = combine_pdf(images, self._base)
            return {"ok": True, "output": str(output)}
        except ConversionError as exc:
            return {"ok": False, "error": str(exc)}
        except Exception as exc:
            return {"ok": False, "error": _("Couldn't combine the images: {error}", error=exc)}

    # ------------------------------------------------------------ file explorer

    def open_folder(self, subfolder: str | None = None) -> bool:
        folder = output_folder(subfolder, self._base) if subfolder in SUBFOLDERS \
            else app_folder(self._base)
        return _open(folder)

    def show_file(self, identifier: str) -> bool:
        f = self._files.get(identifier)
        if not f or not f["output"] or not Path(f["output"]).exists():
            return False
        if sys.platform == "win32":
            subprocess.Popen(["explorer", "/select,", f["output"]])
            return True
        return _open(Path(f["output"]).parent)


def _open(path: Path) -> bool:
    try:
        if sys.platform == "win32":
            os.startfile(path)  # type: ignore[attr-defined]
        elif sys.platform == "darwin":
            subprocess.Popen(["open", str(path)])
        else:
            subprocess.Popen(["xdg-open", str(path)])
        return True
    except OSError:
        return False
