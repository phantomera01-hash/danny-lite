# type_text.ps1 — type text into the currently focused window (Windows).
# Uses built-in WScript.Shell SendKeys — no extra install.
# Usage: powershell -ExecutionPolicy Bypass -File type_text.ps1 -Text "hello"
# Called by danny_lite.py (`type ...` / `type it` commands).
# Warning: it types wherever the focus is — click the right app first.
param([Parameter(Mandatory=$true)][string]$Text)
$shell = New-Object -ComObject WScript.Shell
# SendKeys special chars (+ ^ % ~ ( ) { } [ ]) must be escaped.
$escaped = $Text -replace '([+\^%~(){}\[\]])', '{$1}'
$escaped = $escaped -replace "`r`n|`n", "{ENTER}"
$shell.SendKeys($escaped)
