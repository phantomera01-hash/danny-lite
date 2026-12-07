# TEST_RESULTS — Danny Lite v0.2.0 (run in this VM, 2026-11-11)

Environment: Linux VM, Python 3.12.3, 4 CPUs, 8 GB total RAM
(only ~0.5 GB free at test time), no Ollama installed, no GPU,
ffmpeg IS installed here (found during testing), no Premiere Pro,
no Windows (so dictation / volume / brightness / SendKeys could not run).

## 1. What PASSED — 30/30 unit tests (v0.1: 14/14, v0.2: +16)

Command: `cd lite && python3 test_danny.py`

```
Ran 30 tests in 0.583s — OK
```

v0.1 tests (14): router time/date, allow-list open, denylist, file list/open,
fake-Ollama `/api/chat` (`num_ctx=2048`, `<think>` stripping), offline mode,
config check — all still pass.

v0.2 tests (16, new):
| Test | Result |
|---|---|
| URL builders: Google / YouTube / Facebook search URLs | PASS |
| Gmail compose URL (`tf=cm`, `to`/`su`/`body` encoded) | PASS |
| Phone normalise: `+92...`, `0300...` → `92300...` | PASS |
| WhatsApp URL: `web.whatsapp.com/send?phone=923001234567&text=hello+Anas` | PASS |
| SendKeys escape (`a+b` → `a{+}b`) | PASS |
| Router: google/youtube search → correct URL | PASS |
| Router: `send email to ...` → compose URL + "Send tum dabao" | PASS |
| Router: `whatsapp to ...` → pre-filled URL + "Enter dabao" | PASS |
| Router: `whatsapp send to ...` → AUTO-SEND + Risk warning present | PASS |
| Router: `dictate` (dry-run) / `type hello world` (dry-run) | PASS |
| Router: `type it` without dictation → "Pehle dictate karo" | PASS |
| Router: Premiere import (dry-run, 1 video found) | PASS |
| `build_premiere_jsx` contains `importFiles`, `createNewSequence`, `overwriteClip`, `#target premierepro` | PASS |
| Video trim command builds correctly (dry-run) + ffmpeg-missing path returns None (mocked) | PASS |
| Settings dry-run: volume up, brightness down, remind me, close notepad, set alarm | PASS |
| `list_videos` returns only video extensions | PASS |

## 2. What PASSED — manual / real smoke tests (v0.2)

| Test | Result |
|---|---|
| Real ffmpeg trim: generated 2-sec test clip → `video trim ... from 00:00:00 for 00:00:01` → `_trimmed.mp4` created (4,034 bytes) | PASS — real end-to-end |
| Real Premiere .jsx generation: folder with 1 mp4 → `premiere_import.jsx` written, contains importFiles/createNewSequence/overwriteClip | PASS — file verified on disk |
| `ask "google search lofi music"` / Gmail / WhatsApp (non-dry-run, Linux) | PASS — correct URLs opened (webbrowser) |
| `doctor` v0.2 | PASS — shows ffmpeg YES, pyautogui NO, dictate.ps1 YES, Premiere RAM note, 24.1 MB max RSS |
| `ask "dictate"` on Linux | PASS (correct behaviour) — "Dictation is Windows-only..." message |
| `ask "volume up"` on Linux | PASS (correct behaviour) — "Windows-only" message |

Two real bugs found by the v0.2 tests and fixed before finishing:
1. Premiere folder regex swallowed "into premiere" into the folder path — fixed by stripping the trailing phrase.
2. A test assumed ffmpeg was missing; ffmpeg IS present in this VM — test fixed to dry-run + mocked-missing cases (the app code was correct).

## 3. What was NOT tested — stated plainly, do NOT claim otherwise

| Not tested | Why | What covers it instead |
|---|---|---|
| Real Ollama + real `qwen3:1.7b` download and chat | No Ollama in this VM; 1.4 GB download + model load would need ~2 GB free RAM, VM had ~0.5 GB free. | Fake-Ollama HTTP server test (v0.1, still passing). Model sizes from ollama.com/library/qwen3. |
| Windows dictation (`dictate.ps1`), SendKeys typing, volume/brightness, Premiere open, pyautogui auto-send | Linux VM; no Windows, no Premiere, no mic, pyautogui not installed. | Code paths are dry-run tested; .ps1 files are short and use only built-in Windows APIs (System.Speech, WScript.Shell, WMI). Must be verified once on the real laptop. |
| Real Premiere Pro running the generated .jsx | No Premiere in this VM. | .jsx uses the documented API (`app.project.importFiles`, `createNewSequence`, `overwriteClip`) and was syntax-checked by reading; it is explicitly labelled best-effort / untested in Premiere. |
| Real Gmail/WhatsApp send (auto-send) | Needs the user's logged-in browser + pyautogui + real accounts — cannot test here, and should not be tested with real messages. | URL builders unit-tested; auto-send path is dry-run tested and documented as fragile. |
| Windows installer (`install-danny.ps1`) | Linux VM. | Straight translation of the tested Linux flow. |

## 4. Earlier results (v0.1, unchanged)

| Test | Result |
|---|---|
| Router: time (English + Roman Urdu: "time kya hai", "waqt kya hai") | PASS |
| Router: date ("date kya hai") | PASS |
| Router: open app on allow-list ("notepad kholo", dry-run) | PASS |
| Router: app NOT on allow-list ("open photoshop") → polite refusal + allowed list | PASS |
| Router: open missing path → "nahi mila" | PASS |
| Router: open existing path (dry-run) | PASS |
| Router: list files in a temp folder (found `notes.txt`) | PASS |
| Router: dangerous `run rm -rf /`, `run format C:`, `run shutdown` → blocked | PASS |
| Router: unknown question → not handled (goes to model) | PASS |
| Router: "exit" → `__EXIT__` | PASS |
| Ollama client vs fake local HTTP server: `/api/chat` with `num_ctx=2048`, strips `<think>` → "Hello, Anas!" | PASS |
| Ollama client: `is_up()` / `has_model()` vs fake server | PASS |
| Assistant with fake Ollama → model reply; offline assistant → commands work + offline message | PASS |
| Config: `config-danny.toml` has `qwen3:1.7b`, telemetry/learning off, no vLLM/GLM default | PASS |

(One test initially failed on an over-strict assertion — it checked the whole
config file for the string "GLM", which appears in a comment explaining what
was removed. Fixed the test to check the active setting lines instead;
re-ran: 14/14 OK. The config itself was never wrong.)

## 2. What PASSED — manual smoke tests (real CLI, no mocks)

| Command | Output (verbatim, trimmed) | Result |
|---|---|---|
| `python3 danny_lite.py --help` | Full help, 4 subcommands (`ask/chat/run/doctor`) | PASS |
| `python3 danny_lite.py doctor` | `Ollama running: NO`, RAM estimate printed, `This process right now: 22.8 MB max RSS` | PASS |
| `python3 danny_lite.py --no-model ask "time kya hai"` | `Time: 06:06 AM, 11 November 2026` | PASS |
| `python3 danny_lite.py --no-model ask "notepad kholo"` (Linux VM, no gedit) | `Ye app is laptop par nahi mili: notepad.` — honest, not a fake success | PASS (behaviour correct) |
| `python3 danny_lite.py --no-model ask "open photoshop"` | Allow-list refusal + allowed list | PASS |
| `python3 danny_lite.py --no-model ask "run rm -rf /"` | `Ye command blocked hai (dangerous)` | PASS |
| Piped chat: `time kya hai` → `date kya hai` → `notepad kholo` → `exit` | All answered, clean exit, exit code 0 | PASS |
| RAM of offline `ask` (child max RSS via `resource`) | **20.9 MB** | PASS — offline mode is ~21 MB, not GBs |
| `python3 -m py_compile danny_lite.py test_danny.py` | `COMPILE OK` | PASS |
| Upstream import check: `PYTHONPATH=src python3 -c "import openjarvis.cli"` | `ModuleNotFoundError: No module named 'click'` — evidence for the wrapper decision in TRIM_NOTES.md | PASS (confirms claim) |

## 3. What was NOT tested — stated plainly, do NOT claim otherwise

| Not tested | Why | What covers it instead |
|---|---|---|
| Real Ollama + real `qwen3:1.7b` download and chat | No Ollama in this VM; 1.4 GB download + model load would need ~2 GB free RAM and this VM had ~0.5 GB free. Downloading it here risked OOM-killing the VM. | Fake-Ollama HTTP server test proves the exact request shape (`/api/chat`, model, `num_ctx=2048`, `<think>` stripping) and the reply parsing. Model file sizes are from Ollama's official library page (ollama.com/library/qwen3), re-read 2026-11-11: 0.6b = 523 MB, 1.7b = 1.4 GB, 4b = 2.5 GB. |
| Windows install (`install-danny.ps1`, `run-danny.bat`) | This VM is Linux; no Windows here. | Script is a straight translation of the tested Linux flow (check Python → check Ollama → `ollama pull` → `doctor` → offline `ask`). Must be run once on the real laptop. |
| Voice input / Urdu speech | Voice was deliberately removed (see README limits). | — |
| Total RAM with model on the real laptop | Depends on Ollama version + context. Estimate is ~1.9 GB; verify on the laptop with `doctor` + Task Manager. | `doctor` prints live max RSS of the Python process; Ollama's own RAM shows separately in Task Manager. |

## 4. Known bug found and fixed during testing

Linux "notepad" was first mapped to `xdg-open ""` (empty argument) — it
returned "OK" without opening anything. Fixed to `gedit` (real editor;
if missing, the router now honestly says "nahi mili"). Re-tested after fix.
