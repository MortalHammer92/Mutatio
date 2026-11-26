# Downloads the conversion engines for Windows into the tools/ folder:
#   - FFmpeg + FFprobe (audio, video, subtitles): BtbN's GPL builds, hosted on GitHub (fast)
#     with gyan.dev's "essentials" build as a fallback
#   - Pandoc (documents): latest official release on GitHub
#   - Typst (PDF output): latest official release on GitHub
# Used by build_windows.bat and by GitHub Actions.
#
# Uses curl.exe and tar.exe (shipped with Windows 10/11): they show progress
# and are much faster than Invoke-WebRequest and Expand-Archive.

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$root = Split-Path -Parent $PSScriptRoot
$tools = Join-Path $root "tools"
$temp = Join-Path $env:TEMP ("mutatio_tools_" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $tools, $temp | Out-Null

function Download([string]$url, [string]$file) {
    if (Get-Command curl.exe -ErrorAction SilentlyContinue) {
        & curl.exe -L --fail --retry 3 --progress-bar -o $file $url
        if ($LASTEXITCODE -ne 0) { throw "Download failed: $url" }
    } else {
        Invoke-WebRequest $url -OutFile $file
    }
}

function Extract([string]$zip, [string]$destination) {
    New-Item -ItemType Directory -Force -Path $destination | Out-Null
    if (Get-Command tar.exe -ErrorAction SilentlyContinue) {
        & tar.exe -xf $zip -C $destination
        if ($LASTEXITCODE -ne 0) { throw "Extraction failed: $zip" }
    } else {
        Expand-Archive $zip -DestinationPath $destination
    }
}

try {
    Write-Host "FFmpeg (about 150 MB)..."
    $zip = Join-Path $temp "ffmpeg.zip"
    try {
        Download "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip" $zip
    } catch {
        Write-Host "GitHub unavailable, trying gyan.dev..."
        Download "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip" $zip
    }
    Write-Host "Extracting..."
    Extract $zip (Join-Path $temp "ffmpeg")
    foreach ($name in "ffmpeg.exe", "ffprobe.exe") {
        $exe = Get-ChildItem (Join-Path $temp "ffmpeg") -Recurse -Filter $name | Select-Object -First 1
        Copy-Item $exe.FullName $tools -Force
    }
    $licence = Get-ChildItem (Join-Path $temp "ffmpeg") -Recurse -Filter "LICENSE*" | Select-Object -First 1
    if ($licence) { Copy-Item $licence.FullName (Join-Path $tools "LICENCE-FFmpeg.txt") -Force }

    Write-Host "Pandoc (about 40 MB)..."
    $headers = @{ "User-Agent" = "download-tools" }
    if ($env:GITHUB_TOKEN) { $headers["Authorization"] = "Bearer $env:GITHUB_TOKEN" }
    $release = Invoke-RestMethod "https://api.github.com/repos/jgm/pandoc/releases/latest" -Headers $headers
    $asset = $release.assets | Where-Object { $_.name -like "*windows-x86_64.zip" } | Select-Object -First 1
    $zip = Join-Path $temp "pandoc.zip"
    Download $asset.browser_download_url $zip
    Extract $zip (Join-Path $temp "pandoc")
    $exe = Get-ChildItem (Join-Path $temp "pandoc") -Recurse -Filter "pandoc.exe" | Select-Object -First 1
    Copy-Item $exe.FullName $tools -Force
    $licence = Get-ChildItem (Join-Path $temp "pandoc") -Recurse -Filter "COPYING*" | Select-Object -First 1
    if ($licence) { Copy-Item $licence.FullName (Join-Path $tools "LICENCE-Pandoc.txt") -Force }

    Write-Host "Typst (PDF engine, about 15 MB)..."
    $release = Invoke-RestMethod "https://api.github.com/repos/typst/typst/releases/latest" -Headers $headers
    $asset = $release.assets | Where-Object { $_.name -eq "typst-x86_64-pc-windows-msvc.zip" } | Select-Object -First 1
    $zip = Join-Path $temp "typst.zip"
    Download $asset.browser_download_url $zip
    Extract $zip (Join-Path $temp "typst")
    $exe = Get-ChildItem (Join-Path $temp "typst") -Recurse -Filter "typst.exe" | Select-Object -First 1
    Copy-Item $exe.FullName $tools -Force
    $licence = Get-ChildItem (Join-Path $temp "typst") -Recurse -Filter "LICENSE*" | Select-Object -First 1
    if ($licence) { Copy-Item $licence.FullName (Join-Path $tools "LICENCE-Typst.txt") -Force }

    Write-Host "Engines ready in ${tools}:"
    Get-ChildItem $tools | ForEach-Object { Write-Host ("  " + $_.Name) }
}
finally {
    Remove-Item $temp -Recurse -Force -ErrorAction SilentlyContinue
}
