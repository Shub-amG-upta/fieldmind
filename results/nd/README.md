# results/nd — nondeterminism paper run folders (branch `nd-paper`)

All plant data behind these prompts is synthetic (`data/generator/`). Agent code runs on the
laptop; only model calls run on the board. No energy figures exist (the board has no power sensor).

## Layout
One folder per run: `results/nd/m<k>_<name>/` (module number, short name), e.g.
`results/nd/m1_repeat/npu_s1.jsonl`. A new server start is a new session name (`s1`, `s2`, ...).
Scratch files go in `<run folder>/tmp/`, which is not tracked.

Every run is listed in `reports/nd/INDEX.md`, kept or rejected.

## Required README.md in every run folder
| field | note |
|---|---|
| date | laptop time (the board clock is wrong) |
| board serial | `adb get-serialno` |
| build | llama.cpp tag and commit, as printed by `llama-server --version` on the board |
| model | GGUF file name and sha256 (board value, checked against the laptop value) |
| lane flags | full `llama-server` command line per lane |
| session | session names and when each server was started |
| chip temperature | before and after every run, laptop time |
| other load | which other lanes or processes were running on the board |
| exact command | every command run on the laptop, verbatim |
