#!/bin/bash
# Double-click to start A11y Agent. The first time, it installs what the agent needs
# (a few minutes). It needs Python 3.11 or newer from https://www.python.org/downloads/.
# Close this window (or press Ctrl-C) to stop the agent.

cd "$(dirname "$0")" || exit 1
PAGE="$PWD/a11yagent.html"
HEALTH="http://127.0.0.1:5001/health"

pause_and_exit() { echo; read -r -p "Press Return to close this window." _; exit "${1:-1}"; }

if curl -s --max-time 1 "$HEALTH" >/dev/null 2>&1; then
  echo "A11y Agent is already running. Opening the page."
  open "$PAGE"
  exit 0
fi

# A Python 3.11+ to run setup with. Apple's /usr/bin/python3 is too old, and asking it
# for its version can pop up an install prompt, so it is skipped.
find_python() {
  local p
  for p in /Library/Frameworks/Python.framework/Versions/3.*/bin/python3 \
           /opt/homebrew/bin/python3 /usr/local/bin/python3 $(command -v -a python3 2>/dev/null); do
    [ "$p" = /usr/bin/python3 ] && continue
    [ -x "$p" ] || continue
    if "$p" -c 'import sys; sys.exit(sys.version_info < (3, 11))' 2>/dev/null; then
      echo "$p"; return 0
    fi
  done
  return 1
}

FIRST_RUN=0
if [ -x .venv/bin/python ]; then
  PY=.venv/bin/python
else
  FIRST_RUN=1
  PY=$(find_python) || {
    echo "A11y Agent needs Python 3.11 or newer, and it isn't installed yet."
    echo "Opening python.org: download Python, install it, then double-click this file again."
    open "https://www.python.org/downloads/"
    pause_and_exit 1
  }
fi

if [ "$FIRST_RUN" = 1 ]; then
  "$PY" setup_agent.py --report || pause_and_exit 1
  echo
else
  "$PY" setup_agent.py || pause_and_exit 1
fi

# Open the page as soon as the agent answers (up to 15 seconds).
(
  for _ in $(seq 1 30); do
    if curl -s --max-time 1 "$HEALTH" >/dev/null 2>&1; then open "$PAGE"; exit 0; fi
    sleep 0.5
  done
  echo "The agent didn't start. See the messages above."
) &

echo "Starting A11y Agent. Keep this window open while you use it; close it to stop the agent."
exec .venv/bin/python audit_server.py
