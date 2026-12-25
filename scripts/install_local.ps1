param(
    [string]$AddonFolderName = "hitsuji_auto_audio"
)

$ErrorActionPreference = "Stop"

$RepoRoot = Split-Path -Parent $PSScriptRoot
$SourceDir = Join-Path $RepoRoot "addon"
$TargetDir = Join-Path $env:APPDATA "Anki2\addons21\$AddonFolderName"

if (-not (Test-Path $SourceDir)) {
    throw "Source add-on directory not found: $SourceDir"
}

$MetaBackup = $null
$MetaPath = Join-Path $TargetDir "meta.json"
if (Test-Path $MetaPath) {
    $MetaBackup = Get-Content $MetaPath -Raw -Encoding UTF8
}

if (Test-Path $TargetDir) {
    Remove-Item -Path $TargetDir -Recurse -Force
}

New-Item -ItemType Directory -Path $TargetDir -Force | Out-Null

Get-ChildItem -Path $SourceDir -Recurse | ForEach-Object {
    $rel = $_.FullName.Substring($SourceDir.Length).TrimStart('\', '/')
    if ($rel -match '(^|[\\/])__pycache__([\\/]|$)' -or $_.Extension -in @('.pyc', '.pyo')) {
        return
    }
    $dest = Join-Path $TargetDir $rel
    if ($_.PSIsContainer) {
        New-Item -ItemType Directory -Path $dest -Force | Out-Null
    } else {
        $parent = Split-Path -Parent $dest
        if (-not (Test-Path $parent)) {
            New-Item -ItemType Directory -Path $parent -Force | Out-Null
        }
        Copy-Item -Path $_.FullName -Destination $dest -Force
    }
}

if ($null -ne $MetaBackup) {
    Set-Content -Path $MetaPath -Value $MetaBackup -Encoding UTF8 -NoNewline
}

Write-Host "Installed Hitsuji Auto Audio to: $TargetDir" -ForegroundColor Green
Write-Host "Restart Anki to load the add-on."
