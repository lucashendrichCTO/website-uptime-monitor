#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" &> /dev/null && pwd)"
cd "$SCRIPT_DIR"

if [[ -f ".env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source ".env"
  set +a
fi

if [[ -n "${PYTHON_EXECUTABLE:-}" ]]; then
  PYTHON_CMD="$PYTHON_EXECUTABLE"
else
  if command -v python3 >/dev/null 2>&1; then
    PYTHON_CMD="python3"
  elif command -v python >/dev/null 2>&1; then
    PYTHON_CMD="python"
  else
    echo "Python 3 is required but was not found in PATH." >&2
    exit 1
  fi
fi

if [[ ! -d "venv" ]]; then
  echo "Creating virtual environment..."
  "$PYTHON_CMD" -m venv venv
fi

if [[ -f "venv/bin/activate" ]]; then
  # shellcheck disable=SC1091
  source "venv/bin/activate"
elif [[ -f "venv/Scripts/activate" ]]; then
  # shellcheck disable=SC1091
  source "venv/Scripts/activate"
else
  echo "Unable to locate the virtual environment activation script." >&2
  exit 1
fi

echo "Installing dependencies..."
python -m pip install --disable-pip-version-check -r requirements.txt

cleanup() {
  if [[ -n "${SERVER_PID:-}" ]]; then
    if kill -0 "$SERVER_PID" >/dev/null 2>&1; then
      kill "$SERVER_PID" >/dev/null 2>&1 || true
      wait "$SERVER_PID" 2>/dev/null || true
    fi
  fi
}
trap cleanup EXIT
trap 'echo; echo "Stopping server..."; cleanup; exit 0' INT TERM

if [[ -z "${FLASK_APP:-}" ]]; then
  export FLASK_APP="app:app"
fi
: "${FLASK_RUN_HOST:=127.0.0.1}"
: "${FLASK_RUN_PORT:=5000}"
export FLASK_RUN_HOST FLASK_RUN_PORT

BROWSER_HOST="$FLASK_RUN_HOST"
if [[ "$BROWSER_HOST" == "0.0.0.0" ]]; then
  BROWSER_HOST="127.0.0.1"
fi
APP_URL="http://${BROWSER_HOST}:${FLASK_RUN_PORT}"

python -m flask run &
SERVER_PID=$!

echo "Waiting for the server to be ready at ${APP_URL}..."
if ! python - "$BROWSER_HOST" "$FLASK_RUN_PORT" <<'PY'
import socket
import sys
import time

host = sys.argv[1]
port = int(sys.argv[2])
end_time = time.time() + 20
while time.time() < end_time:
    try:
        with socket.create_connection((host, port), timeout=1):
            sys.exit(0)
    except OSError:
        time.sleep(0.5)
print(f"Failed to connect to {host}:{port} after waiting for 20 seconds.")
sys.exit(1)
PY
then
  echo "The server did not start successfully. Check the console output above for errors." >&2
  cleanup
  exit 1
fi

python -m webbrowser "$APP_URL" >/dev/null 2>&1 || true

echo
echo "Website Uptime Monitor is running at $APP_URL"
echo "Keep this terminal open while running your tests. Press Ctrl+C to stop the server."

wait "$SERVER_PID"
