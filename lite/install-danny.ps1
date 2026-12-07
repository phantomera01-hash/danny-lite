# install-danny.ps1 — Danny Lite on Windows (PowerShell, run as normal user)
# Usage:  powershell -ExecutionPolicy Bypass -File install-danny.ps1
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

Write-Host "== Danny Lite installer (Windows) =="

$py = Get-Command python -ErrorAction SilentlyContinue
if (-not $py) { Write-Host "Python 3.10+ chahiye: https://www.python.org/downloads/ (Add to PATH tick karna)"; exit 1 }
python --version

$ollama = Get-Command ollama -ErrorAction SilentlyContinue
if (-not $ollama) {
  Write-Host "Ollama nahi mila. Pehle install karo: https://ollama.com/download/windows"
  Write-Host "Install ke baad ye script dobara chalao."
  exit 1
}

# Start Ollama if not running
try { Invoke-RestMethod -Uri http://localhost:11434/api/tags -TimeoutSec 3 | Out-Null }
catch { Start-Process ollama -ArgumentList "serve" -WindowStyle Hidden; Start-Sleep -Seconds 3 }

Write-Host "Model pull kar raha hoon: qwen3:1.7b (1.4 GB download)..."
ollama pull qwen3:1.7b

Write-Host "== Test =="
python danny_lite.py doctor
python danny_lite.py --no-model ask "time kya hai"
Write-Host ""
Write-Host "Done! Chalane ke liye:  run-danny.bat  (double-click)  ya:  python danny_lite.py chat"
