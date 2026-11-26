#!/usr/bin/env bash
# Télécharge FFmpeg, FFprobe et Pandoc pour macOS ou Linux dans le dossier outils/.
#   macOS : builds statiques de ffmpeg.martin-riedl.de (Apple Silicon ou Intel)
#   Linux : builds GPL de BtbN sur GitHub (x86_64)
#   Pandoc et Typst (PDF) : dernières versions officielles sur GitHub
set -euo pipefail

racine="$(cd "$(dirname "$0")/.." && pwd)"
outils="$racine/outils"
temp="$(mktemp -d)"
trap 'rm -rf "$temp"' EXIT
mkdir -p "$outils"

systeme="$(uname -s)"
processeur="$(uname -m)"
telecharger() { curl -L --fail --retry 3 --progress-bar -o "$2" "$1"; }

echo "FFmpeg..."
if [ "$systeme" = "Darwin" ]; then
  archi="amd64"; [ "$processeur" = "arm64" ] && archi="arm64"
  for nom in ffmpeg ffprobe; do
    telecharger "https://ffmpeg.martin-riedl.de/redirect/latest/macos/$archi/release/$nom.zip" "$temp/$nom.zip"
    unzip -o -q "$temp/$nom.zip" -d "$temp/$nom"
    cp "$(find "$temp/$nom" -type f -name "$nom" | head -n 1)" "$outils/$nom"
  done
  motif_pandoc="$( [ "$archi" = "arm64" ] && echo "arm64-macOS.zip" || echo "x86_64-macOS.zip" )"
else
  telecharger "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linux64-gpl.tar.xz" "$temp/ffmpeg.tar.xz"
  mkdir -p "$temp/ffmpeg" && tar -xf "$temp/ffmpeg.tar.xz" -C "$temp/ffmpeg"
  for nom in ffmpeg ffprobe; do
    cp "$(find "$temp/ffmpeg" -type f -name "$nom" | head -n 1)" "$outils/$nom"
  done
  licence="$(find "$temp/ffmpeg" -type f -name 'LICENSE*' | head -n 1)"
  [ -n "$licence" ] && cp "$licence" "$outils/LICENCE-FFmpeg.txt"
  motif_pandoc="linux-amd64.tar.gz"
fi

echo "Pandoc..."
entete=()
[ -n "${GITHUB_TOKEN:-}" ] && entete=(-H "Authorization: Bearer $GITHUB_TOKEN")
url="$(curl -sL "${entete[@]}" https://api.github.com/repos/jgm/pandoc/releases/latest \
  | python3 -c "import json,sys; print(next(a['browser_download_url'] for a in json.load(sys.stdin)['assets'] if a['name'].endswith('$motif_pandoc')))")"
telecharger "$url" "$temp/pandoc.archive"
mkdir -p "$temp/pandoc"
case "$motif_pandoc" in
  *.zip) unzip -o -q "$temp/pandoc.archive" -d "$temp/pandoc" ;;
  *) tar -xzf "$temp/pandoc.archive" -C "$temp/pandoc" ;;
esac
cp "$(find "$temp/pandoc" -type f -name pandoc | head -n 1)" "$outils/pandoc"
licence="$(find "$temp/pandoc" -type f -name 'COPYING*' | head -n 1)"
[ -n "$licence" ] && cp "$licence" "$outils/LICENCE-Pandoc.txt"

echo "Typst (moteur PDF)..."
if [ "$systeme" = "Darwin" ]; then
  [ "$archi" = "arm64" ] && motif_typst="typst-aarch64-apple-darwin.tar.xz" || motif_typst="typst-x86_64-apple-darwin.tar.xz"
else
  motif_typst="typst-x86_64-unknown-linux-musl.tar.xz"
fi
url="$(curl -sL "${entete[@]}" https://api.github.com/repos/typst/typst/releases/latest \
  | python3 -c "import json,sys; print(next(a['browser_download_url'] for a in json.load(sys.stdin)['assets'] if a['name'] == '$motif_typst'))")"
telecharger "$url" "$temp/typst.tar.xz"
mkdir -p "$temp/typst" && tar -xf "$temp/typst.tar.xz" -C "$temp/typst"
cp "$(find "$temp/typst" -type f -name typst | head -n 1)" "$outils/typst"
licence="$(find "$temp/typst" -type f -name 'LICENSE*' | head -n 1)"
[ -n "$licence" ] && cp "$licence" "$outils/LICENCE-Typst.txt"

chmod +x "$outils/ffmpeg" "$outils/ffprobe" "$outils/pandoc" "$outils/typst"
# macOS : retire la quarantaine posée sur les fichiers téléchargés
[ "$systeme" = "Darwin" ] && xattr -dr com.apple.quarantine "$outils" 2>/dev/null || true
echo "Moteurs prêts dans $outils :"
ls -1 "$outils"
