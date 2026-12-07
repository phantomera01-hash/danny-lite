# dictate.ps1 — Windows built-in speech dictation (System.Speech).
# No extra install, no model download, no extra RAM worth naming.
# Listens ~15 seconds, writes recognised text to %TEMP%\danny-dictation.txt
# and prints it. Recognition is en-US: English works best; Roman Urdu will
# be transcribed approximately, as English-sounding words.
# Run from danny_lite.py (`dictate` command) or manually in PowerShell.

Add-Type -AssemblyName System.Speech
$rec = New-Object System.Speech.Recognition.SpeechRecognitionEngine
$rec.SetInputToDefaultAudioDevice()
$rec.LoadGrammar((New-Object System.Speech.Recognition.DictationGrammar))
$rec.InitialSilenceTimeout = [TimeSpan]::FromSeconds(5)
$rec.BabbleTimeout = [TimeSpan]::FromSeconds(5)
$rec.EndSilenceTimeout = [TimeSpan]::FromSeconds(2)
Write-Host "Bolna shuru karo... (15 second sun raha hoon, mic on hona chahiye)"
try {
    $result = $rec.Recognize([TimeSpan]::FromSeconds(15))
    if ($result -and $result.Text) {
        $text = $result.Text.Trim()
        $out = Join-Path $env:TEMP "danny-dictation.txt"
        Set-Content -Path $out -Value $text -Encoding UTF8
        Write-Host $text
    } else {
        Write-Host "Kuch suna nahi gaya."
    }
} catch {
    Write-Host "Dictation error: $($_.Exception.Message)"
}
