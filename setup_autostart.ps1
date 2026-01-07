$ScriptDir = $PSScriptRoot
$TargetFile = Join-Path $ScriptDir "run_digest_gui.bat"

if (-not (Test-Path $TargetFile)) {
    Write-Error "Doelbestand niet gevonden: $TargetFile"
    Read-Host "Druk op Enter om te sluiten..."
    exit 1
}

# Get the Startup folder path
$StartupPath = [Environment]::GetFolderPath("Startup")
$ShortcutFile = Join-Path $StartupPath "AI News Digest.lnk"

try {
    $WScriptShell = New-Object -ComObject WScript.Shell
    $Shortcut = $WScriptShell.CreateShortcut($ShortcutFile)
    $Shortcut.TargetPath = $TargetFile
    $Shortcut.WorkingDirectory = $ScriptDir
    # Use a generic icon, shell32.dll index 14 is commonly a globe/internet icon.
    $Shortcut.IconLocation = "shell32.dll,14"
    $Shortcut.Save()
    
    Write-Host "Snelkoppeling voor automatisch opstarten aangemaakt in: $StartupPath" -ForegroundColor Green
} catch {
    Write-Error "Fout bij aanmaken snelkoppeling: $_"
}

Start-Sleep -Seconds 3
