Set-Location $PSScriptRoot
# Runs only the image watcher (no browser). Safe to leave running.
Start-Process -FilePath "py" -ArgumentList "-u", "watch_images.py" -WorkingDirectory $PSScriptRoot -WindowStyle Minimized
Write-Host "Image watcher started in a minimized window."
Write-Host "Drop photos into: $PSScriptRoot\raw-images"
Write-Host "They appear on destination cards after ~1 second (keep the site preview open)."
