"""Build the app for the system it runs on.

    python scripts/build.py

Windows: dist/<App>-Setup-Windows.exe   (a single self-installing .exe)
macOS  : dist/<App>-macOS-<AppleSilicon|Intel>.dmg
Linux  : dist/<App>-Linux.tar.gz   (with an installer.sh)

No version number in the names: the README's "releases/latest/download/<file>" links stay valid
for every new version.

The engines (FFmpeg, FFprobe, Pandoc, Typst) must be in tools/:
scripts/download_tools.ps1 (Windows) or scripts/download_tools.sh (macOS, Linux).
"""

from __future__ import annotations

import os
import platform
import shutil
import subprocess
import sys
import tarfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
from mutatio import APP_NAME, VERSION  # noqa: E402
from mutatio.engine import OPTIONAL_MODULES  # noqa: E402

SEP = os.pathsep  # ";" on Windows, ":" elsewhere
DIST = ROOT / "dist"


def pyinstaller() -> None:
    tools = ROOT / "tools"
    missing = [n for n in ("ffmpeg", "ffprobe", "pandoc", "typst")
                 if not (tools / f"{n}.exe").exists() and not (tools / n).exists()]
    if missing:
        print(f"Warning: engines missing from the tools/ folder: {', '.join(missing)}")

    icon = ROOT / "assets" / ("logo.ico" if sys.platform == "win32" else "logo.png")
    command = [sys.executable, "-m", "PyInstaller", "--noconfirm", "--clean", "--windowed",
                "--name", APP_NAME, "--icon", str(icon),
                "--add-data", f"{ROOT / 'mutatio' / 'web'}{SEP}mutatio/web",
                "--collect-submodules", "webview",
                "--distpath", str(DIST), "--workpath", str(ROOT / "build"),
                "--specpath", str(ROOT / "build")]
    # Modules the engine imports by name: bundle them with all their parts (code, data, DLLs)
    for module in OPTIONAL_MODULES:
        command += ["--hidden-import", module, "--collect-submodules", module]
    command += ["--collect-binaries", "pypdfium2_raw", "--collect-data", "rawpy"]
    if sys.platform == "darwin":
        command += ["--osx-bundle-identifier", f"io.github.mortalhammer92.{APP_NAME.lower()}"]
    if tools.is_dir() and any(tools.iterdir()):
        command += ["--add-data", f"{tools}{SEP}tools"]
    command.append(str(ROOT / "main.py"))
    print("PyInstaller…")
    subprocess.run(command, check=True, cwd=ROOT)


def windows() -> Path:
    """A single setup .exe, like Pocket Book (no Inno Setup):
    the app is zipped, then embedded in a small program that installs it."""
    archive = ROOT / "build" / "app.zip"
    archive.unlink(missing_ok=True)
    print("Zipping the app…")
    shutil.make_archive(str(archive.with_suffix("")), "zip", DIST / APP_NAME)
    name = f"{APP_NAME}-Setup-Windows"
    page = ROOT / "installer" / "page"
    print("Installer…")
    subprocess.run([sys.executable, "-m", "PyInstaller", "--noconfirm", "--onefile", "--windowed",
                    "--name", name, "--icon", str(ROOT / "assets" / "logo.ico"),
                    "--add-data", f"{archive}{SEP}.",
                    "--add-data", f"{page}{SEP}page",
                    "--collect-submodules", "webview",
                    "--paths", str(ROOT),
                    "--distpath", str(DIST), "--workpath", str(ROOT / "build" / "installer"),
                    "--specpath", str(ROOT / "build"),
                    str(ROOT / "installer" / "windows_installer.py")], check=True, cwd=ROOT)
    return DIST / f"{name}.exe"


def macos() -> Path:
    arch = "AppleSilicon" if platform.machine() == "arm64" else "Intel"
    dmg = DIST / f"{APP_NAME}-macOS-{arch}.dmg"
    dmg.unlink(missing_ok=True)
    # A disk image with the app and a shortcut to Applications: drag one onto the other
    content = ROOT / "build" / "dmg"
    shutil.rmtree(content, ignore_errors=True)
    content.mkdir(parents=True)
    shutil.copytree(DIST / f"{APP_NAME}.app", content / f"{APP_NAME}.app", symlinks=True)
    (content / "Applications").symlink_to("/Applications")
    print("Disk image…")
    subprocess.run(["hdiutil", "create", "-volname", APP_NAME, "-srcfolder", str(content),
                    "-ov", "-format", "UDZO", str(dmg)], check=True)
    return dmg


def linux() -> Path:
    folder = DIST / APP_NAME
    shutil.copy2(ROOT / "assets" / "logo.png", folder / "logo.png")
    install = folder / "installer.sh"
    shutil.copy2(ROOT / "installer" / "linux" / "installer.sh", install)
    install.chmod(0o755)
    archive = DIST / f"{APP_NAME}-Linux.tar.gz"
    print("Archive…")
    with tarfile.open(archive, "w:gz") as t:
        t.add(folder, arcname=APP_NAME)
    return archive


def main() -> int:
    pyinstaller()
    if sys.platform == "win32":
        result = windows()
    elif sys.platform == "darwin":
        result = macos()
    else:
        result = linux()
    if result:
        print(f"Ready: {result.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
