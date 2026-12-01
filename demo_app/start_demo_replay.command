#!/bin/zsh
# Double-click for the REPLAY-ONLY demo: the already tested board runs, nothing sent to the board.
cd "$(dirname "$0")"
( sleep 1.5; open "http://127.0.0.1:8765" ) &
exec env -u PYTHONPATH python3 server.py --replay
