"""ndguard command line (phase P4).

    python -m ndguard stress run   --url http://127.0.0.1:8080 --session D --out out/D.jsonl [--reps 25] [--prompts file.json]
    python -m ndguard stress analyse out/D.jsonl [out/C.jsonl ...] [--report report.json]
    python -m ndguard race-test --default out/D_a.jsonl out/D_b.jsonl --fixed out/C_a.jsonl out/C_b.jsonl [--report report.json]
    python -m ndguard phone probe|plan|temps|run <adb serial>
    python -m ndguard replay <stored guard run dir>            (the P1 policy over a stored run)
Every command prints a text report; --report also writes the JSON document.
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from . import phone, racetest, report, replay, stress


def _rows(paths) -> list[dict]:
    return [json.loads(x) for p in paths for x in open(p) if x.strip()]


def _emit(rep: dict, path: str | None) -> None:
    print(report.to_text(rep))
    if path:
        Path(path).write_text(json.dumps(rep, indent=1))


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(prog="ndguard", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    s = sub.add_parser("stress"); s.add_argument("what", choices=["run", "analyse"]); s.add_argument("files", nargs="*")
    s.add_argument("--url"); s.add_argument("--session", default="S"); s.add_argument("--out"); s.add_argument("--reps", type=int, default=25)
    s.add_argument("--prompts"); s.add_argument("--report")
    t = sub.add_parser("race-test"); t.add_argument("--default", required=True, nargs="+"); t.add_argument("--fixed", required=True, nargs="+"); t.add_argument("--report")
    p = sub.add_parser("phone"); p.add_argument("what", choices=["probe", "plan", "temps", "run"]); p.add_argument("serial")
    p.add_argument("--calls", type=int, default=60); p.add_argument("--report")
    r = sub.add_parser("replay"); r.add_argument("dir")
    a = ap.parse_args(argv)
    if a.cmd == "stress":
        if a.what == "run":
            if not (a.url and a.out):
                ap.error("stress run needs --url and --out")
            counts = stress.run(stress.load_prompts(a.prompts), a.url, a.session, a.reps, a.out)
            print("calls:", counts)
            files = [a.out]
        else:
            files = a.files
        if not files:
            ap.error("stress analyse needs at least one jsonl file")
        _emit(report.build("stress", stress.analyse(_rows(files))), a.report)
    elif a.cmd == "race-test":
        _emit(report.build("race-test", racetest.race_test(_rows(a.default), _rows(a.fixed))), a.report)
    elif a.cmd == "phone":
        if a.what == "run":
            try:
                return phone.run_screening(a.serial, a.calls)
            except phone.PhoneRunUnavailable as e:
                print(f"ndguard phone run: {e}", file=sys.stderr)
                return 2
        pr = phone.probe(a.serial)
        if a.what == "probe":
            _emit(report.build("phone-probe", pr), a.report)
        elif a.what == "plan":
            _emit(report.build("phone-plan", phone.plan(pr["props"]), {"chip": pr["props"].get("ro.soc.model", "")}), a.report)
        else:
            _emit(report.build("phone-temps", phone.temps(pr["zones"])), None)
    else:
        print(json.dumps(replay.replay(Path(a.dir)), indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
