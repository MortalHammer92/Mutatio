# Télécharge les moteurs de conversion pour Windows dans le dossier outils/ :
#   - FFmpeg + FFprobe (audio, vidéo, sous-titres) : builds GPL de BtbN, hébergés sur GitHub (rapide)
#     et, en secours, le build "essentials" de gyan.dev
#   - Pandoc (documents) : dernière version officielle sur GitHub
#   - Typst (fabrication des PDF) : dernière version officielle sur GitHub
# Utilisé par build_windows.bat et par GitHub Actions.
#
# On passe par curl.exe et tar.exe (fournis avec Windows 10/11) : ils affichent la progression
# et sont bien plus rapides qu'Invoke-WebRequest et Expand-Archive.

$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$racine = Split-Path -Parent $PSScriptRoot
$outils = Join-Path $racine "outils"
$temp = Join-Path $env:TEMP ("outils_" + [guid]::NewGuid().ToString("N"))
New-Item -ItemType Directory -Force -Path $outils, $temp | Out-Null

function Telecharger([string]$url, [string]$fichier) {
    if (Get-Command curl.exe -ErrorAction SilentlyContinue) {
        & curl.exe -L --fail --retry 3 --progress-bar -o $fichier $url
        if ($LASTEXITCODE -ne 0) { throw "Téléchargement impossible : $url" }
    } else {
        Invoke-WebRequest $url -OutFile $fichier
    }
}

function Extraire([string]$zip, [string]$destination) {
    New-Item -ItemType Directory -Force -Path $destination | Out-Null
    if (Get-Command tar.exe -ErrorAction SilentlyContinue) {
        & tar.exe -xf $zip -C $destination
        if ($LASTEXITCODE -ne 0) { throw "Extraction impossible : $zip" }
    } else {
        Expand-Archive $zip -DestinationPath $destination
    }
}

try {
    Write-Host "FFmpeg (environ 150 Mo)..."
    $zip = Join-Path $temp "ffmpeg.zip"
    try {
        Telecharger "https://github.com/BtbN/FFmpeg-Builds/releases/download/latest/ffmpeg-master-latest-win64-gpl.zip" $zip
    } catch {
        Write-Host "GitHub indisponible, essai sur gyan.dev..."
        Telecharger "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip" $zip
    }
    Write-Host "Extraction..."
    Extraire $zip (Join-Path $temp "ffmpeg")
    foreach ($nom in "ffmpeg.exe", "ffprobe.exe") {
        $exe = Get-ChildItem (Join-Path $temp "ffmpeg") -Recurse -Filter $nom | Select-Object -First 1
        Copy-Item $exe.FullName $outils -Force
    }
    $licence = Get-ChildItem (Join-Path $temp "ffmpeg") -Recurse -Filter "LICENSE*" | Select-Object -First 1
    if ($licence) { Copy-Item $licence.FullName (Join-Path $outils "LICENCE-FFmpeg.txt") -Force }

    Write-Host "Pandoc (environ 40 Mo)..."
    $entetes = @{ "User-Agent" = "telecharger-outils" }
    if ($env:GITHUB_TOKEN) { $entetes["Authorization"] = "Bearer $env:GITHUB_TOKEN" }
    $version = Invoke-RestMethod "https://api.github.com/repos/jgm/pandoc/releases/latest" -Headers $entetes
    $actif = $version.assets | Where-Object { $_.name -like "*windows-x86_64.zip" } | Select-Object -First 1
    $zip = Join-Path $temp "pandoc.zip"
    Telecharger $actif.browser_download_url $zip
    Extraire $zip (Join-Path $temp "pandoc")
    $exe = Get-ChildItem (Join-Path $temp "pandoc") -Recurse -Filter "pandoc.exe" | Select-Object -First 1
    Copy-Item $exe.FullName $outils -Force
    $licence = Get-ChildItem (Join-Path $temp "pandoc") -Recurse -Filter "COPYING*" | Select-Object -First 1
    if ($licence) { Copy-Item $licence.FullName (Join-Path $outils "LICENCE-Pandoc.txt") -Force }

    Write-Host "Typst (moteur PDF, environ 15 Mo)..."
    $version = Invoke-RestMethod "https://api.github.com/repos/typst/typst/releases/latest" -Headers $entetes
    $actif = $version.assets | Where-Object { $_.name -eq "typst-x86_64-pc-windows-msvc.zip" } | Select-Object -First 1
    $zip = Join-Path $temp "typst.zip"
    Telecharger $actif.browser_download_url $zip
    Extraire $zip (Join-Path $temp "typst")
    $exe = Get-ChildItem (Join-Path $temp "typst") -Recurse -Filter "typst.exe" | Select-Object -First 1
    Copy-Item $exe.FullName $outils -Force
    $licence = Get-ChildItem (Join-Path $temp "typst") -Recurse -Filter "LICENSE*" | Select-Object -First 1
    if ($licence) { Copy-Item $licence.FullName (Join-Path $outils "LICENCE-Typst.txt") -Force }

    Write-Host "Moteurs prets dans $outils :"
    Get-ChildItem $outils | ForEach-Object { Write-Host ("  " + $_.Name) }
}
finally {
    Remove-Item $temp -Recurse -Force -ErrorAction SilentlyContinue
}
