#!/bin/zsh
# Double-click to start the demo (recorded runs + live board features); it opens in the browser.
# Close this window to stop it. Flags pass through, e.g. ./start_demo.command --replay
cd "$(dirname "$0")"
( sleep 1.5; open "http://127.0.0.1:8765" ) &
exec env -u PYTHONPATH python3 server.py "$@"
