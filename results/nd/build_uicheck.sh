#!/bin/zsh
# Web-UI check (G, 2026-11-27 laptop clock; not a run): rebuild pin-qunlock's commit d1089f97d with HF_UI_VERSION=b11371 (the pin's UI version)
# to test whether libllama-server-impl.so then equals the pin's (2057820a...). Label pin-qunlock-ui71; nothing goes to any board.
cd "${0:A:h}/../.."
open -a Docker; for i in {1..60}; do docker info >/dev/null 2>&1 && break; sleep 3; done
echo "$(date '+%F %T') ui check: start"
HF_UI_VERSION=b11371 ND_JOBS=2 ND_DOCKER_MEM=8g zsh bench/nd_build_m3.sh d1089f97d0e2400b205f115af880093404f6cc1e pin-qunlock-ui71; rc=$?
osascript -e 'quit app "Docker"' 2>/dev/null; sleep 20; pkill -f 'Docker.app/Contents/MacOS/com.docker.backend' 2>/dev/null
echo "$(date '+%F %T') ui check: done rc=$rc"; exit $rc
