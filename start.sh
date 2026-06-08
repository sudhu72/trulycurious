#!/bin/bash
# Start backend and frontend in parallel

ROOT="$(cd "$(dirname "$0")" && pwd)"
BACKEND="$ROOT/backend"
FRONTEND="$ROOT/frontend"

# ── Backend ──────────────────────────────────────────────────────────────────
echo "Starting backend..."
cd "$BACKEND"

if [ ! -d ".venv" ]; then
  echo "Creating Python virtual environment..."
  python3 -m venv .venv
fi

source .venv/bin/activate
pip install -q -r requirements.txt
.venv/bin/uvicorn main:app --host 0.0.0.0 --port 8000 --reload &
BACKEND_PID=$!

# ── Frontend ──────────────────────────────────────────────────────────────────
echo "Starting frontend..."
cd "$FRONTEND"
npm install --silent
npm run dev &
FRONTEND_PID=$!

echo ""
echo "✅  Backend:  http://localhost:8000"
echo "✅  Frontend: http://localhost:5173"
echo "    API docs: http://localhost:8000/docs"
echo ""
echo "Press Ctrl+C to stop both services."

trap "kill $BACKEND_PID $FRONTEND_PID 2>/dev/null; exit" INT TERM
wait
