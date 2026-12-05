#!/bin/zsh
# M9-S203 / S203b: set up the ALFWorld harness on a laptop (Python 3.12 venv via uv; TextWorld fails on 3.13). Deletes nothing.
# Checks that the 20 games are the registered ones (sha256 of their sorted relative paths = 552e819276eb373c9f23286d73c0ce7c45147650b8d7cb7270d287cff3de7c2c).
#   zsh bench/setup_alfworld.sh
set -eu
cd "${0:A:h}/.."
command -v uv > /dev/null || { echo "needs uv (brew install uv)"; exit 1; }
V=$HOME/alfworld-venv312; export ALFWORLD_DATA=$HOME/alfworld-data
[ -x $V/bin/python ] || uv venv -q --python 3.12 $V
uv pip install -q --python $V/bin/python cmake wheel
PATH=$V/bin:$PATH uv pip install -q --python $V/bin/python alfworld
mkdir -p $ALFWORLD_DATA; [ -d $ALFWORLD_DATA/json_2.1.1/valid_unseen ] || PATH=$V/bin:$PATH alfworld-download
got=$(env -u PYTHONPATH $V/bin/python -c "
import os,hashlib; from bench.nd_s203 import games
d=os.environ['ALFWORLD_DATA']; g=[os.path.relpath(x,d) for x in games(d)]
print(len(g), hashlib.sha256('\n'.join(g).encode()).hexdigest())")
[[ $got == "20 552e819276eb373c9f23286d73c0ce7c45147650b8d7cb7270d287cff3de7c2c" ]] && echo "ALFWorld ready: 20 registered games" || { echo "game list differs: $got"; exit 1; }
