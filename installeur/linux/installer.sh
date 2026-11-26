#!/usr/bin/env bash
# Installe (ou désinstalle avec --desinstaller) l'appli pour l'utilisateur courant, sans sudo :
#   ~/.local/share/<Appli>/          les fichiers
#   ~/.local/bin/<appli>             la commande
#   ~/.local/share/applications/     l'entrée du menu des applications
set -euo pipefail

ici="$(cd "$(dirname "$0")" && pwd)"
nom="$(basename "$(find "$ici" -maxdepth 1 -type f -perm -u+x ! -name '*.sh' | head -n 1)")"
cible="$HOME/.local/share/$nom"
commande="$HOME/.local/bin/$(echo "$nom" | tr '[:upper:]' '[:lower:]')"
raccourci="$HOME/.local/share/applications/$(echo "$nom" | tr '[:upper:]' '[:lower:]').desktop"
bureau="$(xdg-user-dir DESKTOP 2>/dev/null || echo "$HOME/Desktop")"
sur_bureau="$bureau/$(basename "$raccourci")"

if [ "${1:-}" = "--desinstaller" ] || [ "${1:-}" = "--uninstall" ]; then
  rm -rf "$cible" "$commande" "$raccourci" "$sur_bureau"
  echo "$nom a été désinstallé. (Tes fichiers convertis restent dans Téléchargements.)"
  exit 0
fi

rm -rf "$cible"
mkdir -p "$cible" "$(dirname "$commande")" "$(dirname "$raccourci")"
cp -a "$ici/." "$cible/"
ln -sf "$cible/$nom" "$commande"
cat > "$raccourci" <<EOF
[Desktop Entry]
Type=Application
Name=$nom
Comment=Convert any file, 100% offline
Comment[fr]=Convertis n'importe quel fichier, 100 % hors ligne
Exec="$cible/$nom" %F
Icon=$cible/logo.png
Terminal=false
Categories=Utility;AudioVideo;Graphics;Office;
EOF
# Raccourci sur le Bureau
if [ -d "$bureau" ]; then
  cp "$raccourci" "$sur_bureau"
  chmod +x "$sur_bureau"
  command -v gio >/dev/null && gio set "$sur_bureau" metadata::trusted true 2>/dev/null || true
fi
command -v update-desktop-database >/dev/null && update-desktop-database "$HOME/.local/share/applications" || true
echo "$nom est installé : cherche-le dans le menu des applications, ou tape $(basename "$commande")."
