#!/bin/zsh
# M9-S192 build (G, 2026-11-27 laptop clock): bench/nd_build_m3.sh for commit d1089f97d0e2 (pin 99b95488c + S191's 0001 + S192's 0002),
# label pin-qunlock, ND_JOBS=2 ND_DOCKER_MEM=8g (the settings that built pin-qorder; host load only). Quits Docker after the build.
cd "${0:A:h}/../.."
SHA=d1089f97d0e2400b205f115af880093404f6cc1e
echo "$(date '+%F %T') s192 build: start"
ND_JOBS=2 ND_DOCKER_MEM=8g zsh bench/nd_build_m3.sh $SHA pin-qunlock; rc=$?
osascript -e 'quit app "Docker"' 2>/dev/null
echo "$(date '+%F %T') s192 build: done rc=$rc"; exit $rc
