$ScriptDir = $PSScriptRoot
$TargetFile = Join-Path $ScriptDir "run_digest_gui.bat"

if (-not (Test-Path $TargetFile)) {
    Write-Error "Doelbestand niet gevonden: $TargetFile"
    Read-Host "Druk op Enter om te sluiten..."
    exit 1
}

# Get the actual Desktop path (handles OneDrive etc.)
$DesktopPath = [Environment]::GetFolderPath("Desktop")
$ShortcutFile = Join-Path $DesktopPath "AI News Digest.lnk"

try {
    $WScriptShell = New-Object -ComObject WScript.Shell
    $Shortcut = $WScriptShell.CreateShortcut($ShortcutFile)
    $Shortcut.TargetPath = $TargetFile
    $Shortcut.WorkingDirectory = $ScriptDir
    # Use a generic icon, shell32.dll index 14 is commonly a globe/internet icon.
    $Shortcut.IconLocation = "shell32.dll,14"
    $Shortcut.Save()
    
    Write-Host "Snelkoppeling succesvol aangemaakt op: $ShortcutFile" -ForegroundColor Green
} catch {
    Write-Error "Fout bij aanmaken snelkoppeling: $_"
}

Start-Sleep -Seconds 3
