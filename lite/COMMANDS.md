# COMMANDS — Danny Lite v0.2.0 (full list)

Sab commands `danny_lite.py chat` me, ya `ask "..."` se chalte hain.
"Auto-send" wale commands ke saath ⚠️ likha hai — wo best-effort hain.

## 1. Voice dictation — bolo, Danny likhega

| Command | Kya hoga |
|---|---|
| `dictate` / `sun ke likho` | Windows Speech 15 sec sunega, text dikhayega. Phir `type it` likho. |
| `type it` | Last dictated text focused app me type karega. |
| `type hello world` / `likh do hello` | Ye text focused app me type karega. |

Limit: Windows-only, English (en-US) recognition. Roman Urdu approximate aayegi. Mic on hona chahiye. Pehle jis app me likhna hai us par click karo, phir `type it`.

## 2. Browser control

| Command | Kya hoga |
|---|---|
| `google search cats` / `search cats` | Google search kholega. |
| `youtube search lofi music` | YouTube search kholega. |
| `facebook search Bilal` | Facebook search kholega (login zaroori). |
| `open youtube` / `open facebook` / `open google` | Site kholega. |

## 3. Gmail

| Command | Kya hoga |
|---|---|
| `open gmail` / `gmail kholo` | Gmail inbox kholega (login zaroori). |
| `send email to ali@example.com subject Hello body How are you?` | Compose window pre-filled kholega. **Send tum dabao ge** (Ctrl+Enter). |
| `email send now to ali@example.com subject Hi body Hello` ⚠️ | Compose + auto-send try (pyautogui Ctrl+Enter). Fragile — check karo email gaya ya nahi. |

Reliable tareeqa: Gmail API (OAuth) — [GMAIL_API_SETUP.md](lite/GMAIL_API_SETUP.md).

## 4. WhatsApp

| Command | Kya hoga |
|---|---|
| `open whatsapp` / `whatsapp kholo` | WhatsApp Web kholega (QR login zaroori). |
| `whatsapp to 923001234567 hello Anas` | Chat kholega, message pre-filled — **Enter tum dabao ge**. |
| `whatsapp send to 923001234567 hello` ⚠️ | Chat + auto-send try (pyautogui Enter). Fragile — risk dekho README. |

Number: international format, digits only. Pakistan: `03XX...` → `92XX...` auto-convert hota hai. Naam se chat nahi khulta — number chahiye.

## 5. Premiere Pro (best-effort)

| Command | Kya hoga |
|---|---|
| `open premiere pro` / `premiere kholo` | Premiere Pro kholega (agar installed hai). |
| `import videos from C:\Users\Anas\Videos into premiere` | `premiere_import.jsx` banayega. Phir Premiere me: project kholo → File > Scripts > Run Script File → jsx select karo. |

Limit: import + sequence + clips V1 par. Colour/effects/export manual. Premiere khud 3-4 GB se bahut zyada RAM lega.

## 6. Video editing (basic, ffmpeg chahiye)

| Command | Kya hoga |
|---|---|
| `video trim C:\Videos\clip.mp4 from 00:00:10 for 00:00:30` | Pehle 10 sec skip, 30 sec clip banayega (`_trimmed.mp4`). |
| `video convert C:\Videos\clip.mov to mp4` | MP4 me convert karega. |

ffmpeg nahi hai to: https://ffmpeg.org/download.html

## 7. Settings / small tasks

| Command | Kya hoga |
|---|---|
| `volume up` / `volume down` / `volume mute` | Volume keys (Windows). |
| `brightness up` / `brightness down` | Brightness (Windows, laptop support par depend). |
| `remind me in 10 minutes call Ammi` | 10 min baad is chat me reminder (chat khuli rahe to). |
| `set alarm` / `alarm lagao` | Clock app kholega — alarm wahan set karo (Danny khud alarm set nahi kar sakta). |
| `close notepad` / `band karo chrome` | App band karega (taskkill). |
| `lock screen` / `lock karo` | Screen lock. |
| `time kya hai` / `date kya hai` | Time / date. |
| `open notepad` / `calculator kholo` / `open settings` | App kholega. |
| `file kholo <path>` / `files dikhao` | File/folder kholo / list karo. |

## 8. Chat (model)

Koi bhi aur sawal — jaise `aaj mausam kaisa hai?` — Ollama model (`qwen3:1.7b`) ko jayega. Model off ho (`--no-model`) to offline message aayega, laptop commands phir bhi chalenge.
