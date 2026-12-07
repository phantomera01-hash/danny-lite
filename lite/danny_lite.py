#!/usr/bin/env python3
"""
danny-lite — a tiny, local-first laptop assistant.

What it is
----------
A minimal, standalone re-implementation of the *one* part of OpenJarvis
(https://github.com/open-jarvis/OpenJarvis, Apache 2.0) that this laptop
needs:

  * upstream ``src/openjarvis/agents/simple.py`` — SimpleAgent:
    single-turn query -> model -> response, NO tool calling by the model.
  * upstream ``src/openjarvis/engine/ollama.py`` — talk to a local Ollama
    server on http://localhost:11434 (same /api/chat endpoint).
  * upstream ``src/openjarvis/tools/shell_exec.py`` / ``file_read.py`` —
    run a command / open a file, but ONLY through a small allow-list
    (see ALLOWED_APPS below) plus an explicit ``run ...`` escape hatch
    with a denylist. The model never executes anything itself.

What it is NOT
--------------
* Not the full OpenJarvis. No GUI, no Rust extension, no built-in voice
  model (no faster-whisper / Kokoro), no skills catalog, no memory/FAISS,
  no evals, no learning, no server, no scheduled/monitoring agents,
  no vLLM / cloud engines, and NO Muse-style connectors (see README
  "Connectors" section). See TRIM_NOTES.md for the full removed-vs-kept list.
* Not a Kaggle program. It runs ON your laptop and controls THAT laptop.
  A Kaggle notebook cannot see your laptop's files, screen or mic.

v0.2.0 adds (best-effort, see README "Honesty notes" — read them first):
  * Voice dictation: Windows built-in speech (System.Speech, no extra
    model download) listens, Danny types the result in English into the
    focused app. No local Whisper model — that would break the RAM budget.
  * Browser control: Google / YouTube / Facebook search by URL (works if
    you are logged in). Gmail / WhatsApp: compose/chat URLs pre-fill the
    fields; auto-send is an OPTIONAL pyautogui attempt (fragile, see below).
  * Premiere Pro: open it, generate a .jsx (ExtendScript) that imports
    videos from a folder and builds a sequence. You run the .jsx inside
    Premiere yourself. Full multi-step editing is NOT guaranteed.
  * Small tasks: alarm/reminder (in-chat), volume, brightness, open/close
    apps, basic video trim/convert via ffmpeg (if installed).
  * HONESTY: WhatsApp/Gmail URL links only PRE-FILL — they never send by
    themselves. Auto-send needs pyautogui + the right page loaded + you
    logged in, and it can break when sites change. Premiere Pro itself
    uses far more than 3-4 GB RAM when it runs — the 3-4 GB budget is for
    DANNY ONLY, never Danny + Premiere together.

Dependencies: NONE for the core. Python 3.10+ standard library only.
Optional (only for auto-send / typing): pyautogui (`pip install pyautogui`).
Model: local Ollama, default ``qwen3:1.7b`` (1.4 GB download).
Offline mode: ``--no-model`` — the command router still works, the
chat part answers with a short offline message. RAM then is ~40 MB.

RAM budget (measured / sourced, see README.md):
  model file qwen3:1.7b ......... 1.4 GB  (ollama.com/library/qwen3)
  Ollama server overhead ........ ~0.4 GB (estimate, varies)
  this Python program ........... ~0.05 GB (measured, see TEST_RESULTS.md)
  TOTAL with model .............. ~1.9 GB  -> inside the 2.5 GB ideal target
  TOTAL offline (no model) ...... ~0.05 GB
  Fallback qwen3:0.6b (523 MB) .. ~1.0 GB total
  DO NOT use qwen3:4b (2.5 GB file) — it alone breaks the budget.
"""
from __future__ import annotations

import argparse
import datetime
import glob
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
import webbrowser

__version__ = "0.2.0-lite"
DEFAULT_MODEL = "qwen3:1.7b"
FALLBACK_MODEL = "qwen3:0.6b"
DEFAULT_HOST = "http://localhost:11434"
# Small context = small KV cache = less RAM. 2048 is plenty for short commands.
DEFAULT_NUM_CTX = 2048

SYSTEM_PROMPT = (
    "You are Danny Lite, a small helpful laptop assistant. "
    "Answer briefly, in the same language the user used "
    "(English or Roman Urdu). Keep answers to 2-3 short sentences."
)

# ---------------------------------------------------------------------------
# Laptop-control allow-list. Only these apps can be opened by name.
# Nothing else is launched, ever, except an explicit `run ...` command
# (see DENYLIST) or opening a file/folder that already exists.
# ---------------------------------------------------------------------------
ALLOWED_APPS = {
    "windows": {
        "notepad": ["notepad.exe"],
        "calculator": ["calc.exe"],
        "calc": ["calc.exe"],
        "browser": ["cmd", "/c", "start", "", "https://www.google.com"],
        "chrome": ["cmd", "/c", "start", "", "chrome"],
        "edge": ["cmd", "/c", "start", "", "msedge"],
        "explorer": ["explorer.exe"],
        "file explorer": ["explorer.exe"],
        "paint": ["mspaint.exe"],
        "terminal": ["cmd.exe"],
        "cmd": ["cmd.exe"],
        "settings": ["cmd", "/c", "start", "", "ms-settings:"],
        "task manager": ["taskmgr.exe"],
        "clock": ["cmd", "/c", "start", "", "ms-clock:"],
        "whatsapp": ["cmd", "/c", "start", "", "https://web.whatsapp.com"],
    },
    "linux": {
        "notepad": ["gedit"],
        "text editor": ["gedit"],
        "calc": ["gnome-calculator"],
        "browser": ["xdg-open", "https://www.google.com"],
        "chrome": ["google-chrome"],
        "firefox": ["firefox"],
        "explorer": ["xdg-open", os.path.expanduser("~")],
        "file explorer": ["xdg-open", os.path.expanduser("~")],
        "terminal": ["x-terminal-emulator"],
    },
    "darwin": {
        "notepad": ["open", "-a", "TextEdit"],
        "calculator": ["open", "-a", "Calculator"],
        "calc": ["open", "-a", "Calculator"],
        "browser": ["open", "https://www.google.com"],
        "chrome": ["open", "-a", "Google Chrome"],
        "safari": ["open", "-a", "Safari"],
        "explorer": ["open", os.path.expanduser("~")],
        "file explorer": ["open", os.path.expanduser("~")],
        "terminal": ["open", "-a", "Terminal"],
    },
}

# Commands that are NEVER run, even with `run ...`.
DENYLIST = (
    "rm -rf", "rm -r /", "format", "shutdown", "reboot", "del /f",
    "rmdir /s", "mkfs", "dd if=", ":(){", "shutdown.exe", "reg delete",
    "net user", "cipher /w", "takeown", "icacls",
)

EXIT_WORDS = {"exit", "quit", "band karo", "band kar do", "stop", "bye", "allah hafiz"}


# ---------------------------------------------------------------------------
# Ollama client (stdlib urllib — same /api/chat shape as upstream)
# ---------------------------------------------------------------------------
def strip_think(text: str) -> str:
    """Remove <think>...</think> blocks, like upstream BaseAgent does."""
    return re.sub(r"<think>.*?</think>", "", text, flags=re.DOTALL).strip()


# ---------------------------------------------------------------------------
# URL builders — pure functions (easy to test). These OPEN pages; they do
# NOT log you in and do NOT send anything by themselves.
#   WhatsApp: a wa.me / web.whatsapp.com link only PRE-FILLS the message —
#   "The message is only pre-filled, never sent automatically."
#   Gmail: a compose URL only OPENS a pre-filled compose window.
#   Auto-send (pyautogui Enter / Ctrl+Enter) is a separate, fragile,
#   opt-in step — see try_auto_send() below.
# ---------------------------------------------------------------------------
def google_search_url(query: str) -> str:
    return "https://www.google.com/search?q=" + urllib.parse.quote_plus(query)


def youtube_search_url(query: str) -> str:
    return "https://www.youtube.com/results?search_query=" + urllib.parse.quote_plus(query)


def facebook_search_url(query: str) -> str:
    return "https://www.facebook.com/search/top?q=" + urllib.parse.quote_plus(query)


def gmail_compose_url(to: str, subject: str = "", body: str = "") -> str:
    # Modern pattern: tf=cm forces the compose window.
    params = {"to": to, "su": subject, "body": body, "tf": "cm"}
    return "https://mail.google.com/mail/u/0/?" + urllib.parse.urlencode(params)


def normalise_phone(raw: str) -> str:
    """Digits only, international format. 03XX (Pakistan) -> 92XX."""
    digits = re.sub(r"\D", "", raw or "")
    if digits.startswith("00"):
        digits = digits[2:]
    if len(digits) == 11 and digits.startswith("03"):
        digits = "92" + digits[1:]
    return digits


def whatsapp_url(phone: str, text: str = "") -> str:
    # Desktop-first: jumps straight into WhatsApp Web.
    base = "https://web.whatsapp.com/send?phone=" + normalise_phone(phone)
    if text:
        base += "&text=" + urllib.parse.quote_plus(text)
    return base


def open_url(url: str, dry_run: bool = False) -> str:
    if dry_run:
        return f"[dry-run] would open in browser: {url}"
    try:
        webbrowser.open(url)
        return f"OK — browser me khol diya: {url}"
    except Exception as exc:  # noqa: BLE001
        return f"Browser nahi khula: {exc}\nLink khud kholo: {url}"


def try_auto_send(keys: str, wait_s: int = 8, dry_run: bool = False) -> str:
    """Best-effort auto-send via pyautogui. Returns a status string.

    Only works if pyautogui is installed AND the right browser tab is
    focused AND you are logged in AND the page has finished loading.
    This is GUI automation — it WILL break when sites change their layout.
    Never rely on it for anything important; always check the message
    actually sent.
    """
    if dry_run:
        return f"[dry-run] would wait {wait_s}s then press {keys} via pyautogui (if installed)"
    try:
        import pyautogui  # type: ignore  # optional, not a core dependency
    except ImportError:
        return ("pyautogui install nahi hai — auto-send nahi hua. "
                "Install: pip install pyautogui — ya browser me khud Enter dabao.")
    try:
        time.sleep(wait_s)
        if keys == "enter":
            pyautogui.press("enter")
        elif keys == "ctrl+enter":
            pyautogui.hotkey("ctrl", "enter")
        return "Auto-send try kiya (Enter dabayi). Browser me check karo ke message/email gaya ya nahi — guarantee nahi hai."
    except Exception as exc:  # noqa: BLE001
        return f"Auto-send nahi hua: {exc}"


# ---------------------------------------------------------------------------
# Typing into the focused app (dictation result / `type ...` command)
# Windows: built-in WScript SendKeys via PowerShell — no extra install.
# Linux: xdotool if present, else pyautogui, else clipboard hint.
# ---------------------------------------------------------------------------
def _sendkeys_escape(text: str) -> str:
    # WScript SendKeys: + ^ % ~ ( ) { } [ ] have special meaning.
    out = []
    for ch in text:
        if ch in "+^%~(){}[]":
            out.append("{" + ch + "}")
        elif ch == "\n":
            out.append("{ENTER}")
        else:
            out.append(ch)
    return "".join(out)


def type_text(text: str, dry_run: bool = False) -> str:
    if not text.strip():
        return "Type karne ke liye kuch likho: `type hello world`"
    if dry_run:
        return f"[dry-run] would type into focused window: {text!r}"
    if os.name == "nt":
        script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "type_text.ps1")
        try:
            subprocess.run(["powershell", "-ExecutionPolicy", "Bypass",
                            "-File", script, "-Text", text],
                           check=False, timeout=30, capture_output=True, text=True)
            return "OK — type kar diya (focused window me check karo)."
        except Exception as exc:  # noqa: BLE001
            return f"Type nahi hua: {exc}"
    if shutil.which("xdotool"):
        subprocess.run(["xdotool", "type", "--", text], check=False, timeout=30)
        return "OK — type kar diya (focused window me check karo)."
    return ("Linux par typing ke liye xdotool ya pyautogui chahiye. "
            "Install: sudo apt install xdotool — ya pip install pyautogui.")


def dictate_once(dry_run: bool = False) -> tuple[bool, str]:
    """Listen once (Windows built-in speech) and return recognised text.

    Uses System.Speech (Windows 10/11 built-in, no model download, no
    extra RAM). Listens ~15 seconds. English (en-US) recognition — Roman
    Urdu will be transcribed approximately, as English-sounding words.
    Returns (ok, text_or_error).
    """
    if dry_run:
        return True, "[dry-run] would listen 15s via Windows Speech (System.Speech)"
    if os.name != "nt":
        return False, ("Dictation is Windows-only is lite version me. Linux par: "
                       "pip install SpeechRecognition PyAudio — phir Google Web "
                       "Speech use hoga (internet chahiye).")
    script = os.path.join(os.path.dirname(os.path.abspath(__file__)), "dictate.ps1")
    if not os.path.exists(script):
        return False, "dictate.ps1 nahi mili (lite folder me honi chahiye)."
    try:
        subprocess.run(["powershell", "-ExecutionPolicy", "Bypass",
                        "-File", script], check=False, timeout=60,
                       capture_output=True, text=True)
        out_file = os.path.join(os.environ.get("TEMP", ""), "danny-dictation.txt")
        if os.path.exists(out_file):
            with open(out_file, encoding="utf-8") as fh:
                text = fh.read().strip()
            if text:
                return True, text
        return False, "Kuch suna nahi gaya — mic check karo aur dobara bolo (15 sec)."
    except Exception as exc:  # noqa: BLE001
        return False, f"Dictation nahi chali: {exc}"


# ---------------------------------------------------------------------------
# Premiere Pro — best-effort ExtendScript (.jsx) generation.
# Real API: app.project.importFiles([paths], false, bin) and
# sequence.videoTracks[0].overwriteClip(clip, time). A project MUST already
# be open in Premiere before the script can do anything. Scripts are run
# inside Premiere via File > Scripts > Run Script File. CEP is superseded
# by UXP in Premiere 25.6+, so this is a legacy path and may stop working.
# ---------------------------------------------------------------------------
VIDEO_EXTS = {".mp4", ".mov", ".mkv", ".avi", ".m4v", ".webm", ".wmv"}

PREMIERE_PATHS = [
    r"C:\Program Files\Adobe\Adobe Premiere Pro 2025\Adobe Premiere Pro.exe",
    r"C:\Program Files\Adobe\Adobe Premiere Pro 2024\Adobe Premiere Pro.exe",
    r"C:\Program Files\Adobe\Adobe Premiere Pro 2023\Adobe Premiere Pro.exe",
]


def find_premiere_exe() -> str | None:
    for p in PREMIERE_PATHS:
        if os.path.exists(p):
            return p
    for p in glob.glob(r"C:\Program Files\Adobe\Adobe Premiere Pro *\Adobe Premiere Pro.exe"):
        return p
    return shutil.which("Adobe Premiere Pro.exe")


def build_premiere_jsx(video_files: list[str], sequence_name: str = "Danny Sequence") -> str:
    """Return ExtendScript (ES3 — no const/let/arrows) that imports files,
    creates a sequence from the first clip, and drops clips on V1 in order."""
    def jsx_str(s: str) -> str:
        return '"' + s.replace("\\", "\\\\").replace('"', '\\"') + '"'

    lines = [
        "// Danny Lite — generated Premiere Pro ExtendScript (best-effort)",
        "// HOW TO RUN: Premiere me project kholo, phir File > Scripts >",
        "// Run Script File... > ye .jsx file select karo.",
        "#target premierepro",
        "app.enableQE();",
        "if (!app.project) { alert('Pehle Premiere me ek project kholo!'); } else {",
        "  var files = [",
    ]
    for f in video_files:
        lines.append("    " + jsx_str(f) + ",")
    lines += [
        "  ];",
        "  var imported = app.project.importFiles(files, false, app.project.getInsertionBin());",
        "  if (imported && imported.length > 0) {",
        "    var seq = app.project.createNewSequence(" + jsx_str(sequence_name) + ", imported[0]);",
        "    if (seq) {",
        "      var t = 0;",
        "      for (var i = 1; i < imported.length; i++) {",
        "        var clip = imported[i];",
        "        var vTrack = seq.videoTracks[0];",
        "        var item = vTrack.overwriteClip(clip, t);",
        "        if (item) { t = item.end.seconds; }",
        "      }",
        "      alert('Danny Lite: ' + imported.length + ' clips import ho gaye. Sequence: " + sequence_name + "');",
        "    }",
        "  } else { alert('Import nahi hua — file paths check karo.'); }",
        "}",
    ]
    return "\n".join(lines) + "\n"


def list_videos(folder: str) -> list[str]:
    if not os.path.isdir(folder):
        return []
    out = []
    for name in sorted(os.listdir(folder)):
        if os.path.splitext(name)[1].lower() in VIDEO_EXTS:
            out.append(os.path.join(folder, name))
    return out


# ---------------------------------------------------------------------------
# ffmpeg helpers (basic video editing — only if ffmpeg is installed)
# ---------------------------------------------------------------------------
def ffmpeg_cmd_trim(src: str, start: str, duration: str, dst: str) -> list[str] | None:
    if not shutil.which("ffmpeg"):
        return None
    return ["ffmpeg", "-y", "-ss", start, "-i", src, "-t", duration, "-c", "copy", dst]


def ffmpeg_cmd_convert(src: str, dst: str) -> list[str] | None:
    if not shutil.which("ffmpeg"):
        return None
    return ["ffmpeg", "-y", "-i", src, "-c:v", "libx264", "-c:a", "aac", dst]



class OllamaClient:
    def __init__(self, host: str = DEFAULT_HOST, model: str = DEFAULT_MODEL,
                 timeout: int = 120):
        self.host = host.rstrip("/")
        self.model = model
        self.timeout = timeout

    def _post(self, path: str, payload: dict) -> dict:
        req = urllib.request.Request(
            self.host + path,
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
            method="POST",
        )
        with urllib.request.urlopen(req, timeout=self.timeout) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def _get(self, path: str) -> dict:
        with urllib.request.urlopen(self.host + path, timeout=10) as resp:
            return json.loads(resp.read().decode("utf-8"))

    def is_up(self) -> bool:
        try:
            self._get("/api/tags")
            return True
        except Exception:
            return False

    def has_model(self, model: str | None = None) -> bool:
        try:
            tags = self._get("/api/tags").get("models", [])
            return any(m.get("name", "").startswith(model or self.model)
                       for m in tags)
        except Exception:
            return False

    def chat(self, user_text: str) -> str:
        """SimpleAgent behaviour: one turn, query -> model -> response."""
        payload = {
            "model": self.model,
            "messages": [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": user_text},
            ],
            "stream": False,
            "options": {"num_ctx": DEFAULT_NUM_CTX, "temperature": 0.2},
        }
        data = self._post("/api/chat", payload)
        content = data.get("message", {}).get("content", "")
        return strip_think(content) or "(empty reply from model)"


# ---------------------------------------------------------------------------
# Laptop-control router — deterministic, no LLM involved.
# Returns (handled: bool, reply: str).
# ---------------------------------------------------------------------------
class Router:
    def __init__(self, dry_run: bool = False):
        self.dry_run = dry_run
        self.os_key = {"Windows": "windows", "Linux": "linux",
                       "Darwin": "darwin"}.get(platform.system(), "linux")
        self.last_dictated = ""   # last voice-dictation result, for `type it`
        self.reminders: list[threading.Timer] = []

    # -- helpers ------------------------------------------------------------
    def _launch(self, argv: list[str], label: str) -> str:
        if self.dry_run:
            return f"[dry-run] would launch: {' '.join(argv)}"
        try:
            subprocess.Popen(argv, stdout=subprocess.DEVNULL,
                             stderr=subprocess.DEVNULL,
                             start_new_session=(os.name != "nt"))
            return f"OK — {label} khol diya / opened."
        except FileNotFoundError:
            return f"Ye app is laptop par nahi mili: {label}."
        except Exception as exc:  # noqa: BLE001 - show the real error
            return f"Open nahi hua ({label}): {exc}"

    def _open_path(self, path: str) -> str:
        path = os.path.expanduser(path.strip().strip('"').strip("'"))
        if not os.path.exists(path):
            return f"Ye file/folder nahi mila: {path}"
        if self.dry_run:
            return f"[dry-run] would open: {path}"
        try:
            if os.name == "nt":
                os.startfile(path)  # noqa: S606 - user-typed local path only
            elif sys.platform == "darwin":
                subprocess.Popen(["open", path])
            else:
                subprocess.Popen(["xdg-open", path])
            return f"OK — khol diya: {path}"
        except Exception as exc:  # noqa: BLE001
            return f"Open nahi hua: {exc}"

    # -- main entry ---------------------------------------------------------
    def handle(self, text: str) -> tuple[bool, str]:
        t = text.strip()
        low = t.lower()

        if low in EXIT_WORDS:
            return True, "__EXIT__"

        if low in ("time", "time kya hai", "time kya he", "time batao",
                   "waqt kya hai", "what is the time"):
            return True, "Time: " + datetime.datetime.now().strftime("%I:%M %p, %d %B %Y")

        if low in ("date", "date kya hai", "aaj ki date", "today's date",
                   "aaj konsi date hai"):
            return True, "Date: " + datetime.date.today().strftime("%A, %d %B %Y")

        if low in ("lock screen", "lock karo", "screen lock karo", "lock kar do"):
            if self.dry_run:
                return True, "[dry-run] would lock the screen"
            if os.name == "nt":
                subprocess.run(["rundll32.exe", "user32.dll,LockWorkStation"],
                               check=False)
                return True, "OK — screen lock kar di."
            return True, "Screen lock is Windows-only is lite version me."

        # ---- voice dictation: suno, phir English me type karo -----------
        if low in ("dictate", "dictation", "dictation shuru karo", "sun ke likho",
                   "bolo main likhta hoon", "suno aur likho", "start dictation"):
            ok, text = dictate_once(dry_run=self.dry_run)
            if not ok:
                return True, text
            self.last_dictated = text
            return True, (f"Suna: \"{text}\"\nAb jis app me likhna hai us par click karo, "
                         f"phir likho: `type it` — ya `type {text}`")

        if low in ("type it", "likh do", "type kar do", "ye likh do"):
            if not self.last_dictated:
                return True, "Pehle `dictate` karo — abhi kuch suna hua nahi hai."
            return True, type_text(self.last_dictated, dry_run=self.dry_run)

        m = re.match(r"^(?:type|likh do|type karo)\s+(.+)$", t, re.IGNORECASE)
        if m:
            return True, type_text(m.group(1).strip(), dry_run=self.dry_run)

        # ---- browser search: google / youtube / facebook -----------------
        m = re.match(r"^(?:google search|google par search karo|google karo)\s+(.+)$", low)
        if m:
            return True, open_url(google_search_url(m.group(1)), dry_run=self.dry_run) + \
                "\nNote: Google me login hona chahiye agar personal results chahiye."
        m = re.match(r"^(?:youtube search|youtube par search karo|youtube karo)\s+(.+)$", low)
        if m:
            return True, open_url(youtube_search_url(m.group(1)), dry_run=self.dry_run)
        m = re.match(r"^(?:facebook search|facebook par search karo|facebook karo)\s+(.+)$", low)
        if m:
            return True, open_url(facebook_search_url(m.group(1)), dry_run=self.dry_run)
        m = re.match(r"^(?:search|search karo)\s+(.+)$", low)
        if m:
            return True, open_url(google_search_url(m.group(1)), dry_run=self.dry_run)
        if low in ("open youtube", "youtube kholo", "open facebook", "facebook kholo",
                   "open google", "google kholo"):
            url = {"open youtube": "https://www.youtube.com",
                   "youtube kholo": "https://www.youtube.com",
                   "open facebook": "https://www.facebook.com",
                   "facebook kholo": "https://www.facebook.com",
                   "open google": "https://www.google.com",
                   "google kholo": "https://www.google.com"}[low]
            return True, open_url(url, dry_run=self.dry_run)

        # ---- Gmail --------------------------------------------------------
        # Recommended reliable path is the Gmail API (OAuth) — see GMAIL_API_SETUP.md.
        # The commands below only OPEN a pre-filled compose window in the browser.
        if low in ("open gmail", "gmail kholo", "gmail open karo"):
            return True, open_url("https://mail.google.com", dry_run=self.dry_run) + \
                "\nNote: Gmail me login hona zaroori hai."
        m = re.match(r"^(?:email send now to|send email now to|email abhi bhejo)\s+(\S+@\S+)"
                     r"(?:\s+subject\s+(.+?))?(?:\s+body\s+(.+))?$", t, re.IGNORECASE)
        if m:
            url = gmail_compose_url(m.group(1), m.group(2) or "", m.group(3) or "")
            base = open_url(url, dry_run=self.dry_run)
            auto = try_auto_send("ctrl+enter", dry_run=self.dry_run)
            return True, (base + "\nAUTO-SEND (best-effort, fragile): " + auto +
                         "\nGmail me Ctrl+Enter = Send. Browser me check karo ke email gaya ya nahi.")
        m = re.match(r"^(?:send email to|email bhejo|email send karo)\s+(\S+@\S+)"
                     r"(?:\s+subject\s+(.+?))?(?:\s+body\s+(.+))?$", t, re.IGNORECASE)
        if m:
            url = gmail_compose_url(m.group(1), m.group(2) or "", m.group(3) or "")
            return True, (open_url(url, dry_run=self.dry_run) +
                         "\nCompose window khul gaya hai (To/Subject/Body pre-filled). "
                         "Send karne ke liye Gmail me Send dabao (ya Ctrl+Enter). "
                         "Bina login ke ye kaam nahi karega. Reliable tareeqa: Gmail API — GMAIL_API_SETUP.md dekho.")

        # ---- WhatsApp ------------------------------------------------------
        # URL links only PRE-FILL. Auto-send = optional pyautogui Enter press.
        if low in ("open whatsapp", "whatsapp kholo", "whatsapp open karo"):
            return True, open_url("https://web.whatsapp.com", dry_run=self.dry_run) + \
                "\nNote: WhatsApp Web me login (QR scan) hona zaroori hai."
        m = re.match(r"^(?:whatsapp send to|whatsapp bhej do)\s+(\+?[\d\s\-]+)"
                     r"(?:\s+(.+))?$", t, re.IGNORECASE)
        if m:
            phone, msg = m.group(1).strip(), (m.group(2) or "").strip()
            if not re.sub(r"\D", "", phone):
                return True, "Number nahi mila. Jaise: whatsapp send to 923001234567 hello"
            base = open_url(whatsapp_url(phone, msg), dry_run=self.dry_run)
            auto = try_auto_send("enter", wait_s=10, dry_run=self.dry_run)
            return True, (base + "\nAUTO-SEND (best-effort, fragile): " + auto +
                         "\nRisk: WhatsApp Web automation detect ho sakta hai / toot sakta hai. "
                         "Message gaya ya nahi, WhatsApp Web me khud check karo.")
        m = re.match(r"^(?:whatsapp to|whatsapp)\s+(\+?[\d\s\-]+)(?:\s+(.+))?$", t, re.IGNORECASE)
        if m:
            phone, msg = m.group(1).strip(), (m.group(2) or "").strip()
            if not re.sub(r"\D", "", phone):
                return True, "Number nahi mila. Jaise: whatsapp to 923001234567 hello"
            return True, (open_url(whatsapp_url(phone, msg), dry_run=self.dry_run) +
                         "\nChat khul gaya, message pre-filled hai — bhejne ke liye Enter dabao. "
                         "(Ye link khud send nahi karta.)")

        # ---- Premiere Pro (best-effort) ------------------------------------
        if low in ("open premiere pro", "premiere kholo", "premiere pro kholo",
                   "open premiere", "premiere open karo"):
            exe = None if self.dry_run else find_premiere_exe()
            if self.dry_run:
                return True, "[dry-run] would open Adobe Premiere Pro (if installed)"
            if not exe:
                return True, ("Premiere Pro nahi mili is laptop par. Common jagah: "
                             "C:\\Program Files\\Adobe\\Adobe Premiere Pro 2025\\Adobe Premiere Pro.exe")
            return True, self._launch([exe], "Premiere Pro")
        m = re.match(r"^(?:import videos from|premiere me videos import karo|import videos into premiere from)\s+(.+)$", low)
        if m:
            folder = os.path.expanduser(m.group(1).strip().strip('"'))
            folder = re.sub(r"\s+(into|in)\s+premiere\s*$", "", folder)
            videos = list_videos(folder)
            if not videos:
                return True, f"Is folder me koi video nahi mili (.mp4/.mov/.mkv/.avi): {folder}"
            jsx = build_premiere_jsx(videos)
            out_path = os.path.join(folder, "premiere_import.jsx")
            if self.dry_run:
                return True, (f"[dry-run] would write {out_path} for {len(videos)} videos "
                             f"and tell you to run it in Premiere (File > Scripts > Run Script File).")
            try:
                with open(out_path, "w", encoding="utf-8") as fh:
                    fh.write(jsx)
            except OSError as exc:
                return True, f".jsx file nahi likh saka: {exc}"
            return True, (f"OK — {len(videos)} videos ke liye script bana di: {out_path}\n"
                         "Ab Premiere me ye karo (Danny ye khud nahi kar sakta):\n"
                         "1) Premiere me project kholo (project open hona LAZMI hai).\n"
                         "2) File > Scripts > Run Script File... > premiere_import.jsx select karo.\n"
                         "3) Videos import ho kar 'Danny Sequence' ban jayegi, clips V1 par lagenge.\n"
                         "Limit: ye best-effort hai — Premiere 25.6+ me CEP/ExtendScript purana ho raha hai (UXP aa raha hai), "
                         "aur full multi-step editing ki guarantee nahi. Premiere khud 3-4 GB se bahut zyada RAM lega — "
                         "3-4 GB budget sirf Danny ka hai, Danny + Premiere ka nahi.")

        # ---- basic video editing (ffmpeg, if installed) --------------------
        m = re.match(r"^video trim\s+(.+?)\s+from\s+(\S+)\s+(?:for|duration)\s+(\S+)$", low)
        if m:
            src, start, dur = m.group(1).strip(), m.group(2), m.group(3)
            dst = os.path.splitext(src)[0] + "_trimmed.mp4"
            cmd = ffmpeg_cmd_trim(src, start, dur, dst)
            if cmd is None:
                return True, "ffmpeg install nahi hai. Install karo: https://ffmpeg.org/download.html — phir dobara try karo."
            if self.dry_run:
                return True, "[dry-run] would run: " + " ".join(cmd)
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=300)
            return True, (f"OK — trimmed video: {dst}" if out.returncode == 0
                         else f"Trim nahi hua: {out.stderr[-500:]}")
        m = re.match(r"^video convert\s+(.+?)\s+to\s+mp4$", low)
        if m:
            src = m.group(1).strip()
            dst = os.path.splitext(src)[0] + "_converted.mp4"
            cmd = ffmpeg_cmd_convert(src, dst)
            if cmd is None:
                return True, "ffmpeg install nahi hai. Install karo: https://ffmpeg.org/download.html"
            if self.dry_run:
                return True, "[dry-run] would run: " + " ".join(cmd)
            out = subprocess.run(cmd, capture_output=True, text=True, timeout=600)
            return True, (f"OK — converted: {dst}" if out.returncode == 0
                         else f"Convert nahi hua: {out.stderr[-500:]}")

        # ---- settings / small tasks ---------------------------------------
        m = re.match(r"^volume\s+(up|down|mute|unmute)$", low)
        if m:
            if self.dry_run:
                return True, f"[dry-run] would send volume-{m.group(1)} key"
            if os.name == "nt":
                key = {"up": "{VOLUME_UP}", "down": "{VOLUME_DOWN}",
                       "mute": "{VOLUME_MUTE}", "unmute": "{VOLUME_MUTE}"}[m.group(1)]
                subprocess.run(["powershell", "-Command",
                                f"$s=New-Object -ComObject WScript.Shell; $s.SendKeys('{key}')"],
                               capture_output=True, timeout=15)
                return True, f"OK — volume {m.group(1)}."
            return True, "Volume keys is lite version me Windows-only hain."
        m = re.match(r"^brightness\s+(up|down)$", low)
        if m:
            if self.dry_run:
                return True, f"[dry-run] would change brightness {m.group(1)} via WMI"
            if os.name == "nt":
                ps = ("(Get-WmiObject -Namespace root/WMI -Class WmiMonitorBrightnessMethods)"
                      ".WmiSetBrightness(1," +
                      ("90" if m.group(1) == "up" else "30") + ")")
                out = subprocess.run(["powershell", "-Command", ps],
                                     capture_output=True, text=True, timeout=15)
                return True, ("OK — brightness change ki koshish ki." if out.returncode == 0
                             else "Brightness change nahi hui (laptop/monitor support nahi karta ho sakta hai).")
            return True, "Brightness is lite version me Windows-only hai."
        m = re.match(r"^remind me in\s+(\d+)\s+minutes?\s+(.+)$", low)
        if m:
            mins, msg = int(m.group(1)), m.group(2).strip()
            if self.dry_run:
                return True, f"[dry-run] would remind in {mins} min: {msg}"
            timer = threading.Timer(mins * 60, lambda: print(
                f"\n⏰ REMINDER: {msg}\nYou> ", flush=True))
            timer.daemon = True
            timer.start()
            self.reminders.append(timer)
            return True, (f"OK — {mins} minute me remind karunga: {msg}\n"
                         "Note: ye reminder sirf jab tak ye chat khuli hai tab tak kaam karega. "
                         "Asli Windows alarm ke liye Clock app kholo: `open clock` / Alarm lagao.")
        m = re.match(r"^(?:set alarm|alarm lagao|alarm set karo)(?:\s+(?:at|for|on)\s+(.+))?$", low)
        if m:
            if self.dry_run:
                return True, "[dry-run] would open Windows Clock app for alarm"
            if os.name == "nt":
                subprocess.Popen(["cmd", "/c", "start", "", "ms-clock:"])
                return True, ("Clock app khol di — wahan Alarm set karo. "
                             "Danny khud Windows alarm set nahi kar sakta (Windows iski ijazat nahi deta).")
            return True, "Alarm ke liye Windows Clock app chahiye — ye Linux par nahi hai."
        m = re.match(r"^(?:close|band karo)\s+(.+)$", low)
        if m:
            app = m.group(1).strip()
            if self.dry_run:
                return True, f"[dry-run] would close: {app}"
            if os.name == "nt":
                name = app if app.lower().endswith(".exe") else app + ".exe"
                if not re.fullmatch(r"[A-Za-z0-9 _.\-]+\.exe", name):
                    return True, "Ye app naam close karne ke liye safe nahi hai."
                out = subprocess.run(["taskkill", "/IM", name, "/F"],
                                     capture_output=True, text=True, timeout=15)
                return True, (f"OK — {app} band kar di." if out.returncode == 0
                             else f"{app} band nahi hui (chal nahi rahi ho sakti hai).")
            subprocess.run(["pkill", "-f", app], check=False, timeout=15)
            return True, f"OK — {app} band karne ki koshish ki."

        # open <app>  /  <app> kholo  (English + Roman Urdu)
        m = re.match(r"^(?:open|kholo|khol do)\s+(.+)$", low) or \
            re.match(r"^(.+?)\s+(?:kholo|khol do|open karo)$", low)
        if m:
            app = m.group(1).strip()
            apps = ALLOWED_APPS.get(self.os_key, {})
            if app in apps:
                return True, self._launch(list(apps[app]), app)
            return True, (f"'{app}' allow-list me nahi hai. Allowed: "
                         f"{', '.join(sorted(apps))}.")

        # open <path> / file kholo <path>
        m = re.match(r"^(?:open file|file kholo|open folder|folder kholo)\s+(.+)$", low)
        if m:
            return True, self._open_path(m.group(1))

        # list files: "files dikhao", "list files", "desktop dikhao"
        m = re.match(r"^(?:list files|files dikhao|folder dikhao|show files)"
                     r"(?:\s+(?:in|me|ka|ki)\s+(.+))?$", low)
        if m:
            folder = (m.group(1) or os.path.expanduser("~/Desktop"))
            folder = os.path.expanduser(folder.strip().strip('"'))
            if not os.path.isdir(folder):
                return True, f"Folder nahi mila: {folder}"
            try:
                items = sorted(os.listdir(folder))[:50]
            except Exception as exc:  # noqa: BLE001
                return True, f"List nahi kar saka: {exc}"
            if not items:
                return True, f"{folder} khaali hai."
            return True, f"{folder}:\n" + "\n".join(f"  - {i}" for i in items)

        # explicit shell escape hatch: `run <command>` — denylist enforced
        if low.startswith("run "):
            cmd = t[4:].strip()
            if any(bad in low for bad in DENYLIST):
                return True, "Ye command blocked hai (dangerous) — nahi chalayi."
            if self.dry_run:
                return True, f"[dry-run] would run: {cmd}"
            try:
                out = subprocess.run(cmd, shell=True, capture_output=True,
                                     text=True, timeout=15)
                body = (out.stdout + out.stderr)[:4000]
                return True, body or f"(command finished, exit {out.returncode})"
            except subprocess.TimeoutExpired:
                return True, "Command 15 second me complete nahi hua — rok di."
            except Exception as exc:  # noqa: BLE001
                return True, f"Command nahi chali: {exc}"

        return False, ""


# ---------------------------------------------------------------------------
# Assistant: router first, model second, offline fallback third
# ---------------------------------------------------------------------------
class LiteAssistant:
    def __init__(self, model: str = DEFAULT_MODEL, host: str = DEFAULT_HOST,
                 use_model: bool = True, dry_run: bool = False):
        self.router = Router(dry_run=dry_run)
        self.use_model = use_model
        self.client = OllamaClient(host=host, model=model) if use_model else None

    def answer(self, text: str) -> str:
        handled, reply = self.router.handle(text)
        if handled:
            return reply
        if not self.use_model or self.client is None:
            return ("Model off hai (offline mode). Laptop commands kaam karenge — "
                    "jaise 'notepad kholo', 'time kya hai'. Chat ke liye Ollama "
                    "chalao aur `ollama pull " + DEFAULT_MODEL + "` karo.")
        try:
            return self.client.chat(text)
        except urllib.error.URLError:
            return ("Ollama nahi chal raha (localhost:11434). Pehle Ollama start "
                    "karo, phir dobara try karo. Laptop commands phir bhi kaam karenge.")
        except Exception as exc:  # noqa: BLE001
            return f"Model se jawab nahi mila: {exc}"


def load_config_value(path: str, key: str, default: str) -> str:
    """Read one value from config-danny.toml without any dependency."""
    try:
        import tomllib
        with open(path, "rb") as fh:
            data = tomllib.load(fh)
        val = data.get("intelligence", {}).get("default_model", default)
        return str(val) if val else default
    except Exception:
        try:
            with open(path, encoding="utf-8") as fh:
                m = re.search(rf'{re.escape(key)}\s*=\s*"([^"]+)"', fh.read())
            return m.group(1) if m else default
        except OSError:
            return default


# ---------------------------------------------------------------------------
# CLI
# ---------------------------------------------------------------------------
def build_parser() -> argparse.ArgumentParser:
    p = argparse.ArgumentParser(
        prog="danny-lite",
        description="Danny Lite — tiny local laptop assistant (Ollama + allow-listed commands).")
    p.add_argument("--version", action="version", version=f"danny-lite {__version__}")
    p.add_argument("-m", "--model", default=None, help=f"Ollama model (default: {DEFAULT_MODEL})")
    p.add_argument("--host", default=DEFAULT_HOST, help="Ollama host")
    p.add_argument("--no-model", action="store_true",
                   help="Offline mode: no LLM, laptop commands only (~40 MB RAM)")
    p.add_argument("--config", default=None, help="Path to config-danny.toml")
    sub = p.add_subparsers(dest="cmd")

    pa = sub.add_parser("ask", help="One question, one answer")
    pa.add_argument("text", nargs="+", help="Your question / command")

    sub.add_parser("chat", help="Interactive chat (type exit to quit)")
    sub.add_parser("doctor", help="Check Python, Ollama, model, RAM estimate")

    pr = sub.add_parser("run", help="Run one laptop command through the router")
    pr.add_argument("text", nargs="+")
    return p


def _has_pyautogui() -> bool:
    try:
        import pyautogui  # type: ignore  # noqa: F401
        return True
    except ImportError:
        return False


def cmd_doctor(model: str, host: str) -> int:
    print(f"danny-lite {__version__}  |  Python {sys.version.split()[0]}  |  OS {platform.system()}")
    print(f"Model: {model}  |  Ollama: {host}")
    client = OllamaClient(host=host, model=model)
    print("Ollama running: " + ("YES" if client.is_up() else "NO — start Ollama first"))
    if client.is_up():
        print(f"Model downloaded: {'YES' if client.has_model() else 'NO — run: ollama pull ' + model}")
    print()
    print("RAM estimate (see README for sources):")
    print(f"  {model}: model file + Ollama + this program = "
          f"~1.9 GB (1.7b) / ~1.0 GB (0.6b fallback)")
    print("  --no-model (offline): ~0.05 GB — laptop commands only")
    print("  Target: max 2.5 GB ideal, 3-4 GB absolute max. Do NOT use qwen3:4b (2.5 GB file).")
    print("  NOTE: budget sirf Danny ka hai. Premiere Pro / Chrome / WhatsApp Web")
    print("  alag se RAM lenge — Premiere khud 3-4 GB se bahut zyada leta hai.")
    print("  Optional tools: ffmpeg " + ("YES" if shutil.which("ffmpeg") else "NO") +
          " | pyautogui (auto-send) " +
          ("YES" if _has_pyautogui() else "NO — pip install pyautogui") +
          " | dictate.ps1 " + ("YES" if os.path.exists(os.path.join(
              os.path.dirname(os.path.abspath(__file__)), "dictate.ps1")) else "NO"))
    try:
        import resource
        print(f"  This process right now: {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024:.1f} MB max RSS")
    except Exception:
        pass
    return 0


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    model = args.model
    if model is None and args.config:
        model = load_config_value(args.config, "default_model", DEFAULT_MODEL)
    model = model or DEFAULT_MODEL

    if args.cmd == "doctor":
        return cmd_doctor(model, args.host)

    assistant = LiteAssistant(model=model, host=args.host,
                              use_model=not args.no_model)

    if args.cmd == "ask":
        print(assistant.answer(" ".join(args.text)))
        return 0
    if args.cmd == "run":
        print(assistant.answer(" ".join(args.text)))
        return 0

    # default: chat
    print("Danny Lite — type a command or a question. 'exit' to quit.")
    print("Try:  notepad kholo  |  time kya hai  |  google search cats  |  dictate")
    print("      whatsapp to 923001234567 hello  |  premiere kholo  |  volume up")
    if args.no_model:
        print("(offline mode — no model, laptop commands only)")
    while True:
        try:
            text = input("You> ").strip()
        except (EOFError, KeyboardInterrupt):
            print("\nBye!")
            return 0
        if not text:
            continue
        reply = assistant.answer(text)
        if reply == "__EXIT__":
            print("Bye!")
            return 0
        print(reply)
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
