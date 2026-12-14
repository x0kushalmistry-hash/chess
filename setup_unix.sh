#!/usr/bin/env bash
set -e
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
echo
echo "Setup complete. Optional: install Stockfish (brew/apt) or drop it into ./engines"
echo "Start with: bash run_unix.sh"
