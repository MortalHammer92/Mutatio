#!/usr/bin/env bash
# Installs (or uninstalls with --uninstall) the app for the current user, without sudo:
#   ~/.local/share/<App>/            the files
#   ~/.local/bin/<app>               the command
#   ~/.local/share/applications/     the applications menu entry
set -euo pipefail

here="$(cd "$(dirname "$0")" && pwd)"
name="$(basename "$(find "$here" -maxdepth 1 -type f -perm -u+x ! -name '*.sh' | head -n 1)")"
target="$HOME/.local/share/$name"
cli="$HOME/.local/bin/$(echo "$name" | tr '[:upper:]' '[:lower:]')"
launcher="$HOME/.local/share/applications/$(echo "$name" | tr '[:upper:]' '[:lower:]').desktop"
desktop="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
on_desktop="$desktop/$(basename "$launcher")"

# --desinstaller is still accepted: it was the option of version 1.0.0
if [ "${1:-}" = "--uninstall" ] || [ "${1:-}" = "--desinstaller" ]; then
  rm -rf "$target" "$cli" "$launcher" "$on_desktop"
  echo "$name has been uninstalled. (Your converted files stay in Downloads.)"
  exit 0
fi

rm -rf "$target"
mkdir -p "$target" "$(dirname "$cli")" "$(dirname "$launcher")"
cp -a "$here/." "$target/"
ln -sf "$target/$name" "$cli"
cat > "$launcher" <<DESKTOP
[Desktop Entry]
Type=Application
Name=$name
Comment=Convert any file, 100% offline
Comment[fr]=Convertis n'importe quel fichier, 100 % hors ligne
Comment[es]=Convierte cualquier archivo, 100 % sin conexión
Comment[de]=Wandle jede Datei um, 100 % offline
Comment[it]=Converti qualsiasi file, 100% offline
Exec="$target/$name" %F
Icon=$target/logo.png
Terminal=false
Categories=Utility;AudioVideo;Graphics;Office;
DESKTOP
# Desktop shortcut
if [ -d "$desktop" ]; then
  cp "$launcher" "$on_desktop"
  chmod +x "$on_desktop"
  command -v gio >/dev/null && gio set "$on_desktop" metadata::trusted true 2>/dev/null || true
fi
command -v update-desktop-database >/dev/null && update-desktop-database "$HOME/.local/share/applications" || true
echo "$name is installed: find it in the applications menu, or type $(basename "$cli")."
