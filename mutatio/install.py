"""Windows install and uninstall, without Inno Setup (same idea as Pocket Book).

- The installer (installer/windows_installer.py) unpacks the app into
  %LOCALAPPDATA%\\Programs\\<App>, creates the shortcuts (Desktop + Start menu)
  and registers the app in Settings > Apps.
- The installed app uninstalls itself: <App>.exe --uninstall
No administrator rights are needed: everything happens in the user's profile.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
import zipfile
from datetime import datetime
from pathlib import Path
from typing import Callable

from . import APP_NAME, VERSION

PUBLISHER = "Louis Hautefort-Ferber"
UNINSTALL_KEY = rf"Software\Microsoft\Windows\CurrentVersion\Uninstall\{APP_NAME}"
NO_WINDOW = 0x08000000  # CREATE_NO_WINDOW


def special_folder(number: int, fallback: Path) -> Path:
    """Windows special folder: Desktop = 0x10, Start menu Programs = 0x02."""
    try:
        import ctypes
        from ctypes import wintypes
        buffer = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        if ctypes.windll.shell32.SHGetFolderPathW(None, number, None, 0, buffer) == 0:
            return Path(buffer.value)
    except Exception:
        pass
    return fallback


def paths() -> dict[str, Path]:
    base = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local"))
    folder = base / "Programs" / APP_NAME
    return {
        "folder": folder,
        "exe": folder / f"{APP_NAME}.exe",
        "desktop": special_folder(0x10, Path.home() / "Desktop") / f"{APP_NAME}.lnk",
        "menu": special_folder(0x02, Path.home()) / f"{APP_NAME}.lnk",
    }


def already_installed() -> bool:
    return paths()["exe"].exists()


# ------------------------------------------------------------------ copying files

def unpack(archive: Path, destination: Path, progress: Callable[[float], None] | None = None) -> None:
    """Unpack the app into `destination`, replacing a previous version.

    It is unpacked next to it first (.new folder), then swapped: if anything fails,
    the old version stays intact. Raises PermissionError if the app is still open.
    """
    progress = progress or (lambda _p: None)
    new = destination.with_name(destination.name + ".new")
    old = destination.with_name(destination.name + ".old")
    shutil.rmtree(new, ignore_errors=True)
    shutil.rmtree(old, ignore_errors=True)
    new.mkdir(parents=True)
    with zipfile.ZipFile(archive) as z:
        members = z.infolist()
        root = new.resolve()
        for i, member in enumerate(members, 1):
            if not (new / member.filename).resolve().is_relative_to(root):
                raise ValueError(f"Invalid path in the archive: {member.filename}")
            z.extract(member, new)
            if i % 25 == 0 or i == len(members):
                progress(i / len(members))
    if destination.exists():
        destination.rename(old)  # PermissionError here if the app is open
    new.rename(destination)
    shutil.rmtree(old, ignore_errors=True)


def size_kb(folder: Path) -> int:
    return max(1, sum(f.stat().st_size for f in folder.rglob("*") if f.is_file()) // 1024)


# ------------------------------------------------------------------ shortcuts and registry

def create_shortcut(link: Path, target: Path) -> None:
    """A .lnk shortcut, created with the tool built into Windows (WScript.Shell)."""
    link.parent.mkdir(parents=True, exist_ok=True)
    script = ("$r = (New-Object -ComObject WScript.Shell).CreateShortcut($env:MUTATIO_LINK);"
              "$r.TargetPath = $env:MUTATIO_TARGET;"
              "$r.WorkingDirectory = Split-Path $env:MUTATIO_TARGET;"
              "$r.IconLocation = $env:MUTATIO_TARGET + ',0';"
              f"$r.Description = '{APP_NAME}';"
              "$r.Save()")
    env = dict(os.environ, MUTATIO_LINK=str(link), MUTATIO_TARGET=str(target))
    subprocess.run(["powershell", "-NoProfile", "-NonInteractive", "-ExecutionPolicy", "Bypass",
                    "-Command", script], env=env, check=True, timeout=30, creationflags=NO_WINDOW)


def register_in_windows(exe: Path) -> None:
    """Show the app in Settings > Apps, with an Uninstall button."""
    import winreg
    with winreg.CreateKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY) as key:
        for name, value in {
            "DisplayName": APP_NAME,
            "DisplayVersion": VERSION,
            "Publisher": PUBLISHER,
            "DisplayIcon": f"{exe},0",
            "InstallLocation": str(exe.parent),
            "UninstallString": f'"{exe}" --uninstall',
            "InstallDate": datetime.now().strftime("%Y%m%d"),
        }.items():
            winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
        for name, value in (("NoModify", 1), ("NoRepair", 1), ("EstimatedSize", size_kb(exe.parent))):
            winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, value)


def install(archive: Path, progress: Callable[[float], None] | None = None) -> Path:
    """Full install. Returns the path of the installed program."""
    c = paths()
    unpack(archive, c["folder"], progress)
    for link in (c["menu"], c["desktop"]):
        try:
            create_shortcut(link, c["exe"])
        except Exception:
            pass  # a missing shortcut does not stop the app from working
    try:
        register_in_windows(c["exe"])
    except Exception:
        pass
    return c["exe"]


# ------------------------------------------------------------------ uninstall

def uninstall() -> None:
    """Remove shortcuts, registration and program. Converted files are never touched."""
    c = paths()
    for link in (c["desktop"], c["menu"]):
        try:
            link.unlink(missing_ok=True)
        except OSError:
            pass
    try:
        import winreg
        winreg.DeleteKey(winreg.HKEY_CURRENT_USER, UNINSTALL_KEY)
    except (OSError, ImportError):
        pass
    # The program is running: its folder is deleted a few seconds after it closes.
    subprocess.Popen(f'cmd /c ping 127.0.0.1 -n 4 > nul & rmdir /s /q "{c["folder"]}"',
                     creationflags=NO_WINDOW, cwd=str(Path.home()))


def message_box(message: str, title: str = APP_NAME, question: bool = False, careful: bool = False) -> bool:
    """Native Windows message box (no dependency). Returns True for Yes/OK.

    prudente: question with a warning icon and "No" selected by default.
    """
    import ctypes
    if careful:
        style = 0x04 | 0x30 | 0x100  # MB_YESNO | MB_ICONWARNING | MB_DEFBUTTON2
    else:
        style = (0x04 | 0x20) if question else 0x40  # MB_YESNO|MB_ICONQUESTION, sinon MB_ICONINFORMATION
    return ctypes.windll.user32.MessageBoxW(None, message, title, style | 0x10000) in (1, 6)


def contains_files(folder: Path) -> bool:
    return folder.is_dir() and any(f.is_file() for f in folder.rglob("*"))


def clean_converted_folder(folder: Path, ask: Callable[[Path], bool]) -> bool:
    """Downloads/<App>: removed straight away if empty, otherwise only if the user agrees.

    Returns True if the folder was removed.
    """
    if not folder.is_dir():
        return False
    if contains_files(folder) and not ask(folder):
        return False
    shutil.rmtree(folder, ignore_errors=True)
    return not folder.exists()


def uninstall_if_requested() -> bool:
    """Call at start-up. Returns True if the app must stop (uninstall)."""
    # "--desinstaller" is what version 1.0.0 wrote in Windows' Apps list: still accepted
    if not {"--uninstall", "--desinstaller"} & set(sys.argv) or sys.platform != "win32":
        return False
    from .folders import downloads_folder
    from .i18n import _
    if not message_box(_("Uninstall {name}?", name=APP_NAME), question=True):
        return True
    converted = downloads_folder() / APP_NAME
    clean_converted_folder(converted, lambda d: message_box(
        _("Also delete your converted files?\n\n{path}\n\nThey will be permanently deleted.",
          path=d), careful=True))
    # Settings (language, theme…): useless without the app
    settings = Path(os.environ.get("LOCALAPPDATA") or (Path.home() / "AppData" / "Local")) / APP_NAME
    shutil.rmtree(settings, ignore_errors=True)
    uninstall()
    message_box(_("{name} has been uninstalled.", name=APP_NAME))
    return True
