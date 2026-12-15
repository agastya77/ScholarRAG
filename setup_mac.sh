#!/bin/bash
# One-time setup for ScholarRAG on macOS. Run from the project folder:  bash setup_mac.sh
set -e
cd "$(dirname "$0")"

if ! command -v python3.12 >/dev/null 2>&1; then
  if command -v brew >/dev/null 2>&1; then
    echo "Installing Python 3.12 with Homebrew..."
    brew install python@3.12
  else
    echo "Python 3.12 not found and Homebrew isn't installed."
    echo "Install Homebrew from https://brew.sh, then run this script again."
    exit 1
  fi
fi

if [ ! -d venv ]; then
  echo "Creating virtual environment..."
  python3.12 -m venv venv
fi
source venv/bin/activate
pip install --upgrade pip
pip install -r requirements-mac.txt

mkdir -p data/papers db

if [ ! -f .env ]; then
  read -r -p "Paste your Groq API key (from console.groq.com): " KEY
  echo "GROQ_API_KEY=$KEY" > .env
fi

echo
echo "Setup done. Next:"
echo "  1. Copy your PDFs into data/papers/"
echo "  2. source venv/bin/activate"
echo "  3. python main.py index"
echo "  4. python main.py"
