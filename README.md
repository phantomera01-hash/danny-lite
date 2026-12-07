# Danny Lite v0.2.0 — OpenJarvis, trimmed for a 16 GB laptop (Intel UHD 620)

**Name:** Danny — iska naam Jarvis se badal kar Danny rakha gaya hai. Voice waisi hi hai, kyunki iski koi apni bolne wali voice (TTS) hai hi nahi — sirf Windows dictation hai, jo text type karta hai.

**GitHub:** Isko apni repository par dalne ke liye [PUSH_TO_GITHUB.md](PUSH_TO_GITHUB.md) dekho. Credit: OpenJarvis (Apache 2.0) — original project ka naam aur license hataya nahi gaya hai.

**For:** Muhammad Anas Daniyal — laptop: Intel UHD Graphics 620 (no discrete GPU), 16 GB RAM.
**Goal:** Sirf simple laptop control — chhoti commands se apps/files kholo, time/date dekho, simple sawal poochho. No heavy tasks.

> **Short version (Roman Urdu):** Ye full OpenJarvis nahi hai. Ye uska chhota, halka version hai jo tumhare laptop par chalega. Isme sirf chat + laptop commands hain. Bhaari cheezein (GUI, voice model, research, monitoring, bade models) nikaal di gayi hain. RAM target: **max 2.5 GB, kabhi 3–4 GB se zyada nahi — ye budget sirf Danny ka hai.**

## ⚠️ PEHLE YE PADHO — kya nikala gaya (removed-vs-kept, install se pehle)

Ye list **install karne se pehle** hai — tumne kaha tha pehle bataya jaye ke kya remove ho raha hai. Poori detail: [TRIM_NOTES.md](TRIM_NOTES.md).

| Removed (kyun) | Kept (kyun) |
|---|---|
| **GUI / frontend / desktop app (74 MB)** — browser GUI, Tauri app, Node 22+ chahiye | **Chat-simple agent** — single-turn chat, model khud tool nahi chalata |
| **Voice model (faster-whisper + Kokoro TTS)** — ~1 GB+ models, RAM budget tod deta | **Voice DICTATION (Windows built-in System.Speech)** — no model download, `dictate` → `type it` |
| **Default model GLM-4.7-Flash + vLLM** — 8× A100 datacenter setup | **Ollama `qwen3:1.7b`** (1.4 GB) — chhota local model |
| **Heavy agents:** morning_digest, deep_research, monitor_operative, operative, orchestrator, native_react, native_openhands | **Simple agent + deterministic command router** — laptop commands model se nahi, router se (hamesha kaam kare) |
| **Skills catalog (~150 skills), memory/FAISS, evals, learning** | **Allow-listed apps/files + `run` denylist** |
| **Server (FastAPI), channels (WhatsApp/Telegram bots), connectors (Gmail/Calendar/Drive OAuth)** | **Browser URL commands** — Google/YouTube/Facebook search, Gmail compose URL, WhatsApp Web link (neeche limits dekho) |
| **Telemetry / traces / scheduled agents / daemon** | **Offline mode** (`--no-model`, ~21 MB) |
| **Cloud engines (OpenAI/Anthropic/Google), vLLM, SGLang** | **Local Ollama only** — no API keys, no cloud |

**Jo isme NAHI hai (aur kyun):** Muse jaise connectors nahi hain (neeche "Connectors" dekho). Full Premiere editing nahi hai (neeche "Premiere" dekho). Voice *reply* (bol kar jawab) nahi hai — sirf dictation hai. WhatsApp/Gmail **auto-send ki guarantee nahi** hai (neeche "Honesty notes" dekho).

## Folder — kya kya hai

| Path | Kya hai |
|---|---|
| [lite/danny_lite.py](lite/danny_lite.py) | **The app.** Single file, Python stdlib only, no pip install needed (v0.2.0). |
| [lite/COMMANDS.md](lite/COMMANDS.md) | Full command list (dictation, browser, Gmail, WhatsApp, Premiere, video, settings). |
| [lite/dictate.ps1](lite/dictate.ps1) + [lite/type_text.ps1](lite/type_text.ps1) | Windows dictation (System.Speech) + typing (SendKeys) — no extra install. |
| [lite/premiere_import.jsx](lite/premiere_import.jsx) | Sample Premiere ExtendScript (Danny generates a fresh one per folder). |
| [lite/GMAIL_API_SETUP.md](lite/GMAIL_API_SETUP.md) | Gmail API / OAuth setup — reliable sending ka recommended tareeqa. |
| [lite/config-danny.toml](lite/config-danny.toml) | Trimmed config (upstream `chat-simple.toml` se). Model `qwen3:1.7b`, telemetry/learning OFF. |
| [lite/install-danny.ps1](lite/install-danny.ps1) | Windows installer (Ollama check + model pull + test). |
| [lite/install-danny.sh](lite/install-danny.sh) | Linux / WSL2 installer. |
| [lite/run-danny.bat](lite/run-danny.bat) | Windows: double-click to start chat. |
| [lite/test_danny.py](lite/test_danny.py) | 14 automated tests (no Ollama needed). |
| [lite/TEST_RESULTS.md](lite/TEST_RESULTS.md) | Test evidence — kya pass hua, kya nahi test kiya. |
| [TRIM_NOTES.md](TRIM_NOTES.md) | Kya nikala / kya rakha, aur kyun in-place trim nahi kiya. |
| Upstream source | https://github.com/open-jarvis/OpenJarvis.git (Apache 2.0) — Danny Lite is a trimmed re-implementation of its chat-simple part only. |

## Model chosen — RAM numbers (invented nahi, sourced)

| Model | Ollama download size (ollama.com/library/qwen3) | Total RAM estimate |
|---|---|---|
| **qwen3:1.7b — DEFAULT** | **1.4 GB** | **~1.9 GB** (1.4 GB model + ~0.4 GB Ollama + ~0.05 GB this program) |
| qwen3:0.6b — fallback | 523 MB | ~1.0 GB total |
| qwen3:4b — DO NOT USE | 2.5 GB | ~3.0 GB+ — budget tod deta hai |

Ollama library page ke mutabiq: `qwen3:0.6b 523MB`, `qwen3:1.7b 1.4GB`, `qwen3:4b 2.5GB` — 40K context window. Qwen3 "Support of 100+ languages" bhi likhta hai, lekin 1.7B chhota model hai: English theek samajhta hai, Roman Urdu basic level par samajhta hai, lambi/complex Urdu mushkil hogi. Ye limit hai, chhupaya nahi.

**RAM ka hisaab:** Offline mode (no model) me is program ka measured max RSS **~21 MB** hai (is VM me test kiya). Model ke saath total ~1.9 GB estimate hai — model file ka size Ollama se verified hai, Ollama overhead ~0.4 GB estimate hai (Ollama ke apne docs me fixed number nahi diya). Apne laptop par `danny_lite.py doctor` se check karo; agar 2.5 GB se zyada jaye to `qwen3:0.6b` par switch karo.

## Install — Windows (tumhara laptop)

1. Python 3.10+ install karo: https://www.python.org/downloads/ — install karte waqt **"Add Python to PATH"** tick karna.
2. Ollama install karo: https://ollama.com/download/windows — install ke baad Ollama start karo.
3. Is folder `lite/` ko laptop par copy karo.
4. PowerShell me: `powershell -ExecutionPolicy Bypass -File install-danny.ps1`
   (Ye `ollama pull qwen3:1.7b` karega — 1.4 GB download, ek dafa.)
5. Phir `run-danny.bat` par double-click karo.

## Install — WSL2 / Linux

```bash
bash install-danny.sh --with-ollama   # Ollama bhi install karega
# ya, agar Ollama pehle se hai:
bash install-danny.sh
```

## Run — kaise chalao

```bash
python danny_lite.py chat                              # interactive chat
python danny_lite.py ask "time kya hai"                # ek sawal
python danny_lite.py ask "notepad kholo"               # ek command
python danny_lite.py --no-model chat                   # OFFLINE: no LLM, sirf laptop commands (~40 MB RAM)
python danny_lite.py -m qwen3:0.6b chat                # fallback chhota model
python danny_lite.py doctor                            # Ollama + model + RAM check
python test_danny.py                                     # 14 tests chalao
```

## Example commands (English + Roman Urdu)

| Tum likho | Kya hoga |
|---|---|
| `notepad kholo` / `open notepad` | Notepad khulega |
| `calculator kholo` | Calculator khulega |
| `browser kholo` | Browser khulega |
| `file kholo C:\Users\Anas\Desktop\notes.txt` | Wo file khulegi |
| `files dikhao` / `list files in C:\Users\Anas\Desktop` | Folder ki list (max 50) |
| `time kya hai` / `date kya hai` | Time / date |
| `screen lock karo` | Screen lock (Windows) |
| `run ipconfig` | Ye ek command chalega (denylist: `rm -rf`, `format`, `shutdown` blocked hain) |
| `exit` | Band |

## Kya nikala gaya (short list)

GUI / frontend / desktop app (74 MB), Rust extension, voice model (faster-whisper + Kokoro TTS), skills catalog (~150 skills), memory (FAISS), evals, learning/optimisation, server, channels (WhatsApp/Telegram), heavy agents (morning_digest, deep_research, monitor_operative, orchestrator, operative, native_openhands, native_react), vLLM + GLM-4.7-Flash default config (8× A100 setup), cloud engines, telemetry/traces. Full list with reasons: [TRIM_NOTES.md](TRIM_NOTES.md) — aur upar wali table bhi dekho.

## v0.2.0 — naya kya hai

Full command list: [lite/COMMANDS.md](lite/COMMANDS.md)

- **Voice dictation:** `dictate` (Windows built-in System.Speech, 15 sec sunega) → `type it` (focused app me English me type karega). Koi Whisper model download nahi.
- **Browser control:** `google search ...`, `youtube search ...`, `facebook search ...` — URL se khulta hai, login hona chahiye.
- **Gmail:** `send email to ... subject ... body ...` — compose window pre-filled kholega; Send tum dabao ge. Auto-send (`email send now to ...`) sirf best-effort pyautogui Ctrl+Enter hai. Reliable tareeqa: Gmail API — [lite/GMAIL_API_SETUP.md](lite/GMAIL_API_SETUP.md).
- **WhatsApp:** `whatsapp to 03001234567 hello` — chat pre-filled kholega; Enter tum dabao ge. `whatsapp send to ...` auto-send try karta hai (pyautogui Enter). Neeche risk dekho.
- **Premiere Pro:** `open premiere pro`, `import videos from <folder> into premiere` — `.jsx` script banayega, tum Premiere me File > Scripts > Run Script File se chalao ge.
- **Video editing (basic):** `video trim <file> from ... for ...`, `video convert <file> to mp4` — ffmpeg chahiye (agar installed hai).
- **Settings / small tasks:** `volume up/down/mute`, `brightness up/down`, `remind me in 10 minutes ...`, `set alarm` (Clock app kholega), `close notepad`, `lock screen`.

## Honesty notes — ye zaroor padho (koi guarantee nahi)

1. **WhatsApp / Gmail URL sirf PRE-FILL karte hain, send nahi karte.** WhatsApp link ke baare me: "The message is only pre-filled, never sent automatically." Auto-send (pyautogui Enter / Ctrl+Enter) tabhi kaam karega jab: pyautogui installed ho, sahi browser tab focused ho, tum logged in ho, aur page load ho chuka ho. Sites apna layout badal dein to ye toot jayega. **Hamesha check karo ke message/email gaya ya nahi.**
2. **WhatsApp risk:** WhatsApp Web automation detect ho sakta hai / toot sakta hai, aur tumhe logged in rehna padega (QR scan). Ye Muse ke connected WhatsApp jaisa **nahi** hai — Muse ke paas connected account hota hai, yahan tumhara browser hai.
3. **Gmail:** Bina login ke compose nahi khulega. Asli reliable sending Gmail API / OAuth se hai — setup guide: [lite/GMAIL_API_SETUP.md](lite/GMAIL_API_SETUP.md). Usme koi key repo me nahi hai; setup tumhe khud karna hai.
4. **Premiere Pro:** Import + sequence + clips V1 par — bas. Colour, effects, transitions, export manual karna padega. ExtendScript legacy hai (Premiere 25.6+ me UXP aa raha hai) — future me toot sakta hai. **Premiere Pro khud 3-4 GB se bahut zyada RAM lega. 3-4 GB budget sirf Danny ka hai — Danny + Premiere mil kar 4 GB ke andar kabhi nahi rahenge.**
5. **Dictation:** Windows-only, English (en-US). Roman Urdu approximate aayegi. Voice *reply* (Danny bol kar jawab de) is version me nahi hai.
6. **Reminder:** `remind me in ...` sirf jab tak chat khuli hai tab tak kaam karega. Asli alarm Windows Clock app me set hota hai.
7. **Brightness/volume:** Laptop/monitor support par depend — desktop par brightness kaam nahi karegi.

## Connectors — Muse jaisa kyun nahi?

Muse me connectors hote hain (Gmail, Calendar, Drive, Spotify, WhatsApp) kyunki Muse ke paas tumhara connected account hota hai. **Local OpenJarvis me aisa kuch nahi hai.** Har app ko alag se login / API / OAuth chahiye:

| App | Lite me kya hai | Kya nahi hai |
|---|---|---|
| Gmail | Compose URL (browser, login zaroori) | Auto-send guarantee nahi; API ke liye OAuth setup tumhe karna hai (guide di hai) |
| WhatsApp | Web link (browser, QR login zaroori) | Muse jaisa connected send nahi; auto-send fragile hai |
| Google Calendar / Drive | Kuch nahi | OAuth setup ke baghair nahi — abhi shamil nahi |
| Spotify / Facebook / YouTube | Sirf browser search/open | Account connect nahi |

Isliye lite me sirf wo cheezein hain jo bina account ke, browser URL se ho sakti hain. Baaki har connector ke liye alag OAuth/API setup chahiye — wo heavy kaam hai aur is lite scope me nahi hai.

## Kya rakha gaya

- SimpleAgent ka behaviour: single-turn query → model → jawab, model khud koi tool nahi chalata.
- Ollama engine: local `localhost:11434` `/api/chat`, `num_ctx=2048` (chhota KV cache = kam RAM).
- Laptop control: allow-listed apps + file open/list + time/date + lock, aur `run ...` escape hatch (denylist ke saath).
- Safety: model kabhi command execute nahi karta — router pehle check karta hai, phir model ko bhejta hai.

## Known limits — seedha seedha

1. **Voice nahi hai.** Bol kar command dena is version me nahi — text likhna padega. Voice ke liye faster-whisper + Kokoro chahiye, wo RAM budget tod deta hai.
2. **Kaggle par nahi chalega laptop control.** Ye laptop par chalta hai, usi laptop ko control karta hai. Kaggle notebook tumhare laptop ki files/mic nahi dekh sakta, aur session 12 ghante me band ho jata hai.
3. **Chhota model = chhoti aqal.** 1.7B model lambi reasoning, complex Urdu, aur mushkil sawalon me galti karega. Laptop commands isliye deterministic router se hain, model se nahi — taake "notepad kholo" hamesha kaam kare.
4. **Model download pehli dafa 1.4 GB hai.** Uske baad offline chalta hai.
5. **Intel UHD 620 par model CPU par chalega** (Ollama CPU mode) — jawab aayenge, lekin 8B model jitne tez nahi; chhote sawalon ke liye theek hai.
6. **Real Ollama + model run is VM me test nahi hua** (neeche dekho) — laptop par pehli dafa `doctor` aur `ask` se verify karna.

## Test results (is VM me)

30/30 tests pass — `python test_danny.py` — details: [lite/TEST_RESULTS.md](lite/TEST_RESULTS.md). (v0.1: 14/14; v0.2: +16 naye tests.)
Real ffmpeg trim bhi test kiya (generated clip trim hua). Real Ollama + model aur Windows-only cheezein (dictation, Premiere, volume) is VM me test nahi hui — TEST_RESULTS.md me saaf likha hai.
