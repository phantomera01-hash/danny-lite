# TRIM_NOTES — what was removed, what was kept, and why a wrapper (not an in-place trim)

Upstream: https://github.com/open-jarvis/OpenJarvis.git — cloned fresh 2026-11-11
(`--depth 1`, commit e6b71376d031219530049e50593f780b76d8814f, 14,341 stars,
Apache 2.0, Stanford Hazy Research / Scaling Intelligence Lab).
Local copy: `upstream/` — 148 MB with `.git`, 106 MB without. Reference only;
the lite app does NOT import it. Delete `upstream/` to save disk if you want.

## Why NOT trim upstream in place

I tried the honest route first and stopped, for verifiable reasons:

1. **The CLI imports everything eagerly.** `src/openjarvis/cli/__init__.py`
   imports `click`, then `scan_cmd`, `_bootstrap`, and ~40 command modules
   (`ask.py` 1,248 lines, `serve.py`, `skill_cmd.py`, `mine_cmd.py`, …).
   In this VM `PYTHONPATH=src python3 -c "import openjarvis.cli"` fails
   immediately with `ModuleNotFoundError: No module named 'click'` — and
   after click it would need httpx, rich, openai, datasets, posthog,
   python-telegram-bot, websockets, nvidia-ml-py, etc. Deleting any one
   subsystem (evals, learning, skills, server…) breaks an import somewhere
   else in that graph. A "delete random files" trim would hand back a
   non-running copy — exactly what the user said not to do.
2. **The default config is a datacenter config.** `configs/openjarvis/config.toml`
   is literally headed "GLM-4.7-Flash eval on 8x A100-80GB", `preferred_engine
   = "vllm"`, `quantization = "none"`, `default_agent = "native_openhands"`.
   That is the opposite of a 16 GB Intel-UHD-620 laptop.
3. **Heavy optional deps are wired into pyproject extras:** `inference-vllm`
   (vLLM, needs datacenter GPU + many GB), `memory-colbert` (torch),
   `memory-faiss` (faiss + sentence-transformers), `voice` (kokoro + spacy),
   `desktop` (faster-whisper + onnxruntime + sounddevice), `openhands-sdk`.
   Installing the upstream package would pull GBs and blow the RAM budget
   before a model is even loaded.

So the lite version is a **standalone re-implementation of the one agent
that matters** (see "Kept"), in one stdlib-only file. It talks to Ollama
over HTTP exactly like upstream `engine/ollama.py` does. If the user later
wants the full OpenJarvis, the trimmed `lite/config-danny.toml` can be copied
to `~/.openjarvis/config.toml` — it is a valid upstream config.

## Upstream inventory (measured 2026-11-11)

| Area | Size / lines | Verdict |
|---|---|---|
| `desktop/` (Tauri GUI + installers) | 74 MB | REMOVED — GUI, Node 22+, desktop app |
| `frontend/` (web chat UI) | 6.4 MB | REMOVED — browser GUI |
| `rust/` (Rust extension, maturin) | 1.3 MB | REMOVED — optional accelerator, needs Rust toolchain |
| `src/openjarvis/evals/` | 2.4 MB | REMOVED — benchmarks, not a user feature |
| `src/openjarvis/learning/` | 680 K | REMOVED — routing/optimisation/training |
| `src/openjarvis/cli/` (40+ commands) | 696 K, 1,429 .py files in repo total | REMOVED — replaced by 4 lite commands (`ask/chat/run/doctor`) |
| `src/openjarvis/agents/` | 10,485 lines total | REMOVED except `simple.py` (36 lines) — see below |
| `src/openjarvis/skills/` (+ ~150-skill catalog) | 212 K | REMOVED |
| `src/openjarvis/memory/` (FAISS/ColBERT) | 44 K + torch/faiss deps | REMOVED |
| `src/openjarvis/speech/` + `voice` extra (Kokoro, faster-whisper) | 72 K + ~1 GB models | REMOVED — voice not in RAM budget |
| `src/openjarvis/server/` (FastAPI) | 480 K | REMOVED — no server, local CLI only |
| `src/openjarvis/channels/` (WhatsApp/Telegram) | 344 K | REMOVED |
| `src/openjarvis/connectors/` (Gmail/Calendar/Drive…) | 536 K | REMOVED — no OAuth, no keys |
| `src/openjarvis/telemetry/` + `traces/` | 196 K + 44 K | REMOVED — explicitly disabled in config |
| `src/openjarvis/scheduler/` + `daemon/` | 36 K + daemon | REMOVED — no background/scheduled agents |
| `src/openjarvis/mining/`, `bench/`, `operators/`, `workflow/`, `sandbox/` | — | REMOVED |
| `docs/`, `examples/`, `tests/` (upstream) | 1.6 MB + 344 K + 6.1 MB | REMOVED (kept in `upstream/` for reference) |
| `deploy/`, `render.yaml` | 92 K | REMOVED — cloud deploy |

## Agents — removed vs kept

| Agent (upstream file, lines) | Verdict |
|---|---|
| `simple.py` (36) — single-turn, no tools | **KEPT (re-implemented)** — this IS danny-lite's chat path |
| `morning_digest.py` (243) — daily briefing, email/calendar/health, TTS | REMOVED — needs connectors + voice |
| `deep_research.py` (382) + `research_loop.py` (885) | REMOVED — multi-hop web research |
| `monitor_operative.py` (758) — continuous monitoring | REMOVED — 24/7 agent, RAM + quota |
| `operative.py` (328) — persistent autonomous agent | REMOVED |
| `orchestrator.py` (544) + `native_react.py` (367) | REMOVED — multi-turn tool loops |
| `native_openhands.py` (439) + `openhands.py` | REMOVED — CodeAct, needs openhands-sdk |
| `proactive_agent.py` (693), `scheduler.py` (325), `manager.py` (872), `executor.py` (991) | REMOVED |
| `claude_code.py` / `opencode.py` / `rlm.py` | REMOVED — external CLIs / heavy |

## Tools — removed vs kept

| Upstream tool | Verdict |
|---|---|
| `shell_exec.py` (sanitised env, 30 s default timeout, 100 KB cap) | **KEPT, concept + limits copied** — lite router: allow-list + `run` denylist, 15 s timeout, 4 KB cap |
| `file_read.py` / file open-list | **KEPT, simplified** — open existing path / list folder (max 50) |
| `calculator.py`, `think.py` | KEPT in spirit — time/date + model chat cover them |
| `web_search.py`, `browser.py`, `weather.py`, `pdf_tool.py`, `image_tool.py`, `audio_tool.py`, `text_to_speech.py`, `knowledge_search.py`, `db_query.py`, `docker_shell_exec.py`, `code_interpreter*.py`, `git_tool.py`, `mcp_adapter.py`, `channel_tools.py`, `digest_collect.py` | REMOVED |

## Engines / models — removed vs kept

| Upstream | Verdict |
|---|---|
| `engine/ollama.py` (HTTP `/api/chat`) | **KEPT, concept copied** — lite uses urllib, same endpoint, `num_ctx=2048` |
| vLLM, SGLang, llama.cpp, Exo, Nexa, Uzu, Apple FM, MLX, LiteLLM, cloud (OpenAI/Anthropic/Google) | REMOVED — vLLM needs datacenter GPU; cloud needs API keys (forbidden by task) |
| Default model GLM-4.7-Flash (MoE, full precision) | REMOVED |
| `chat-simple.toml` default `qwen3.5:4b` | REMOVED — 2.5 GB file breaks the 2.5 GB RAM target |
| **Chosen: `qwen3:1.7b`** (Ollama library: 1.4 GB, 40K context) | KEPT as default |
| Fallback `qwen3:0.6b` (Ollama library: 523 MB, 40K context) | KEPT as fallback |

## v0.2.0 additions (2026-11-11) — kept, with reasons

| Added | Why / limit |
|---|---|
| Windows dictation (`dictate.ps1`, System.Speech) + typing (`type_text.ps1`, SendKeys) | No model download, no extra RAM. Windows-only; English en-US. No local Whisper — would break RAM budget. |
| Browser search URLs (Google/YouTube/Facebook) | Deterministic URLs, no GUI clicking. Login required. |
| Gmail compose URL (`tf=cm`) + optional pyautogui Ctrl+Enter auto-send | URL only pre-fills. Auto-send fragile, opt-in. Reliable path documented separately (GMAIL_API_SETUP.md, OAuth). |
| WhatsApp Web URL (`web.whatsapp.com/send?phone=&text=`) + optional pyautogui Enter auto-send | URL only pre-fills. Auto-send fragile + detection risk — stated in README. No Muse-style connected send. |
| Premiere Pro: open + generated `.jsx` (importFiles / createNewSequence / overwriteClip) | Best-effort only. Project must be open; CEP legacy, UXP coming. Premiere RAM is NOT in the 3-4 GB budget. |
| ffmpeg trim/convert (if ffmpeg installed) | Basic video editing only. No ffmpeg → honest "install karo" message. |
| Settings: volume (SendKeys), brightness (WMI), in-chat reminder, Clock app for alarm, close app (taskkill) | Small tasks only. Real Windows alarm Danny set nahi kar sakta — Clock app khulta hai. |
| `pyautogui` | OPTIONAL dependency, only for auto-send. Core still stdlib-only. |

## What is STILL not included (v0.2 scope ke baad bhi)

Muse-style connectors (Gmail/Calendar/Drive/Spotify as connected accounts),
voice reply / TTS, WhatsApp sending guarantee, full Premiere editing,
cloud/API keys in the repo, Kaggle/server use. Reasons are in the README
"Connectors" and "Honesty notes" sections.

## What the lite app is, line by line

`lite/danny_lite.py` (435 lines, stdlib only):
- `OllamaClient` — `POST /api/chat`, `GET /api/tags`, strips `<think>` blocks
  (upstream `BaseAgent._strip_think_tags` behaviour).
- `Router` — deterministic laptop control, English + Roman Urdu, allow-list
  apps per OS, `run` denylist, 15 s timeout.
- `LiteAssistant` — router first, model second, offline message third.
  This mirrors upstream SimpleAgent: one turn, no tool calling by the model.
- `doctor` — checks Python / Ollama / model, prints RAM estimate + live max RSS.
