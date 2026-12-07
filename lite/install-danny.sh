#!/usr/bin/env bash
# install-danny.sh — Danny Lite on Linux / WSL2. No sudo needed for the app itself.
# Usage:  bash install-danny.sh            (checks only, pulls model if Ollama is up)
#         bash install-danny.sh --with-ollama   (also installs Ollama — needs curl)
set -e
cd "$(dirname "$0")"

echo "== Danny Lite installer =="
python3 --version || { echo "Python 3.10+ chahiye: https://www.python.org/downloads/"; exit 1; }
python3 -c "import sys; assert sys.version_info >= (3,10), 'Python 3.10+ required'"

if ! command -v ollama >/dev/null 2>&1; then
  echo "Ollama nahi mila."
  if [ "$1" = "--with-ollama" ]; then
    echo "Ollama install kar raha hoon (official installer)..."
    curl -fsSL https://ollama.com/install.sh | sh
  else
    echo "Pehle Ollama install karo: https://ollama.com/download"
    echo "Phir dobara chalao: bash install-danny.sh"
    echo "Ya auto-install ke liye: bash install-danny.sh --with-ollama"
    exit 1
  fi
fi

# Start Ollama if it is not running (background, harmless if already up)
if ! curl -s -m 3 http://localhost:11434/api/tags >/dev/null 2>&1; then
  echo "Ollama start kar raha hoon..."
  (ollama serve >/tmp/danny-lite-ollama.log 2>&1 &) || true
  sleep 3
fi

echo "Model pull kar raha hoon: qwen3:1.7b (1.4 GB download)..."
ollama pull qwen3:1.7b

echo "== Test =="
python3 danny_lite.py doctor
python3 danny_lite.py --no-model ask "time kya hai"
echo
echo "Done! Chalane ke liye:"
echo "  python3 danny_lite.py chat            # chat + laptop commands"
echo "  python3 danny_lite.py ask 'notepad kholo'"
