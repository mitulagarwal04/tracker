#!/usr/bin/env bash
# ─────────────────────────────────────────────────────
# AI/ML Roadmap Tracker — startup script
# Usage: ./run.sh
# ─────────────────────────────────────────────────────
set -e
DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$DIR"

VENV="$DIR/.venv"
PORT="${PORT:-8000}"

# create venv if it doesn't exist
if [ ! -d "$VENV" ]; then
  echo "→ Creating virtual environment..."
  python3 -m venv "$VENV"
fi

source "$VENV/bin/activate"

# install / upgrade deps silently
echo "→ Checking dependencies..."
pip install -q -r requirements.txt

echo ""
echo "  Roadmap Tracker"
echo "  ───────────────────────────────"
echo "  URL   : http://localhost:$PORT"
echo "  Data  : $DIR/topics.yaml"
echo "  Ctrl+C to stop"
echo ""

uvicorn server:app --host 0.0.0.0 --port "$PORT" --reload --reload-include "*.yaml"
