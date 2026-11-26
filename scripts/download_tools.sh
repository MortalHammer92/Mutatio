#!/usr/bin/env bash
# Downloads FFmpeg, FFprobe, Pandoc and Typst for macOS or Linux into the tools/ folder.
#   macOS: static builds from ffmpeg.martin-riedl.de (Apple Silicon or Intel)
#   Linux: BtbN's GPL builds on GitHub (x86_64)
#   Pandoc and Typst (PDF): latest official releases on GitHub
set -euo pipefail

root="$(cd "$(dirname "$0")/.." && pwd)"
tools="$root/tools"
temp="$(mktemp -d)"
trap 'rm -rf "$temp"' EXIT
mkdir -p "$tools"

system="$(uname -s)"
processor="$(uname -m)"
download() { curl -L --fail --retry 3 --progress-bar -o "$2" "$1"; }

echo "FFmpeg..."
if [ "$system" = "Darwin" ]; then
  arch="amd64"; [ "$processor" = "arm64" ] && arch="arm64"
  for name in ffmpeg ffprobe; do
    download "https://ffmpeg.martin-riedl.de/redirect/latest/macos/$arch/release/$name.zip" "$temp/$name.zip"
    unzip -o -q "$temp/$name.zip" -d "$temp/$name"
    cp "$(find "$temp/$name" -type f -name "$name" | head -n 1)" "$tools/$name"
  done
  pandoc_asset="$( [ "$arch" = "arm64" ] && echo "arm64-macOS.zip" || echo "x86_64-macOS.zip" )"
else
  download "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-linux64-gpl.tar.xz" "$temp/ffmpeg.tar.xz"
  mkdir -p "$temp/ffmpeg" && tar -xf "$temp/ffmpeg.tar.xz" -C "$temp/ffmpeg"
  for name in ffmpeg ffprobe; do
    cp "$(find "$temp/ffmpeg" -type f -name "$name" | head -n 1)" "$tools/$name"
  done
  licence="$(find "$temp/ffmpeg" -type f -name 'LICENSE*' | head -n 1)"
  [ -n "$licence" ] && cp "$licence" "$tools/LICENCE-FFmpeg.txt"
  pandoc_asset="linux-amd64.tar.gz"
fi

echo "Pandoc..."
headers=()
[ -n "${GITHUB_TOKEN:-}" ] && headers=(-H "Authorization: Bearer $GITHUB_TOKEN")
url="$(curl -sL "${headers[@]}" https://api.github.com/repos/jgm/pandoc/releases/latest \
  | python3 -c "import json,sys; print(next(a['browser_download_url'] for a in json.load(sys.stdin)['assets'] if a['name'].endswith('$pandoc_asset')))")"
download "$url" "$temp/pandoc.archive"
mkdir -p "$temp/pandoc"
case "$pandoc_asset" in
  *.zip) unzip -o -q "$temp/pandoc.archive" -d "$temp/pandoc" ;;
  *) tar -xzf "$temp/pandoc.archive" -C "$temp/pandoc" ;;
esac
cp "$(find "$temp/pandoc" -type f -name pandoc | head -n 1)" "$tools/pandoc"
licence="$(find "$temp/pandoc" -type f -name 'COPYING*' | head -n 1)"
[ -n "$licence" ] && cp "$licence" "$tools/LICENCE-Pandoc.txt"

echo "Typst (PDF engine)..."
if [ "$system" = "Darwin" ]; then
  [ "$arch" = "arm64" ] && typst_asset="typst-aarch64-apple-darwin.tar.xz" || typst_asset="typst-x86_64-apple-darwin.tar.xz"
else
  typst_asset="typst-x86_64-unknown-linux-musl.tar.xz"
fi
url="$(curl -sL "${headers[@]}" https://api.github.com/repos/typst/typst/releases/latest \
  | python3 -c "import json,sys; print(next(a['browser_download_url'] for a in json.load(sys.stdin)['assets'] if a['name'] == '$typst_asset'))")"
download "$url" "$temp/typst.tar.xz"
mkdir -p "$temp/typst" && tar -xf "$temp/typst.tar.xz" -C "$temp/typst"
cp "$(find "$temp/typst" -type f -name typst | head -n 1)" "$tools/typst"
licence="$(find "$temp/typst" -type f -name 'LICENSE*' | head -n 1)"
[ -n "$licence" ] && cp "$licence" "$tools/LICENCE-Typst.txt"

chmod +x "$tools/ffmpeg" "$tools/ffprobe" "$tools/pandoc" "$tools/typst"
# macOS: remove the quarantine flag set on downloaded files
[ "$system" = "Darwin" ] && xattr -dr com.apple.quarantine "$tools" 2>/dev/null || true
echo "Engines ready in $tools:"
ls -1 "$tools"
