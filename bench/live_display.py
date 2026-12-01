#!/usr/bin/env python3
"""
=============================================================================
 LIVE DISPLAY  --  the stage monitor as a web page, for the board's own screen
=============================================================================

A demonstration tool, not a benchmark. The laptop serves a page; the board's
browser opens it through `adb reverse`, so http://localhost:8090 on the board
is the laptop's port 8090 over USB (no network). Two views on one page:

  stage    big text for an audience: plant state, the code-written headline,
           the published top cause with its shown confidence, the actions,
           the compute units (NPU, CPU, bev-decide, the laptop's code path)
           busy or idle, the chip, the running score and a strip of every tick
  monitor  the terminal stage monitor itself, the same lines and colours

Live, during a board run (the runner serves the page and opens it on the board):

  scripts/benchmark.sh demo1 ep_A01_fcv_seize --arch bev --demo

  The run goes to results/demo/<time>/ (ignored by git), never to
  results/benchmarks/ or its RUN_LOG: a demo run is not a benchmark result.

On the laptop, before the board is there (a saved board run, replayed):

  .venv/bin/python -m bench.live_display preview \\
      results/benchmarks/bev3_armB/ep_A01_fcv_seize_multi.run.json.gz

  opens http://localhost:8090/preview: the page at phone sizes, side by side.
  --phone also opens it on the board's screen (a replay, labelled REPLAY).

Only the page's reader changes: the tick file, the lanes' /slots and /health,
and the board samples are read exactly as the terminal monitor reads them.

Host-side tool; imports fieldmind/ read-only (through the monitor).
=============================================================================
"""

from __future__ import annotations

import argparse
import gzip
import html
import json
import re
import sys
import threading
import time
import urllib.parse
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bench import board                                            # noqa: E402
from bench.stage_monitor_multi import (COLS, LABEL, TICK_S_AGENT, Screen, arch_of,  # noqa: E402
                                       lane_now, lane_of, render)

PAGE_DIR = ROOT / "bench/display"
DEFAULT_PORT = 8090
DEMO_DIR = ROOT / "results/demo"        # gitignored (results/*): demo runs and replay scratch
PARTS_TTL_S = 0.5                       # one read of the run serves every request this recent
STRIP_MAX = 400                         # ticks drawn in the strip (longest episode is 310)


# ===========================================================================
#  Terminal colours -> HTML
# ===========================================================================
SGR = re.compile(r"\x1b\[([0-9;]*)m")
CLASS = {"1": "b", "2": "dim", "32": "green", "33": "yellow", "35": "magenta", "36": "cyan"}


def ansi_to_html(line: str) -> str:
    """One monitor line: text HTML-escaped, each SGR code as a <span class>.
    Codes the monitor does not use are dropped (no class)."""
    out, on, pos = [], [], 0

    def text(t):
        if not t:
            return
        out.append(f'<span class="{" ".join(on)}">{html.escape(t)}</span>' if on
                   else html.escape(t))
    for m in SGR.finditer(line):
        text(line[pos:m.start()])
        pos = m.end()
        codes = (m.group(1) or "0").split(";")
        i = 0
        while i < len(codes):
            c = codes[i]
            if c in ("0", ""):
                on = []
            elif c == "38" and i + 2 < len(codes) and codes[i + 1] == "5":
                on = [x for x in on if not x.startswith("c")] + [f"c{codes[i + 2]}"]
                i += 2
            elif c in CLASS and CLASS[c] not in on:
                on = on + [CLASS[c]]
            i += 1
    text(line[pos:])
    return "".join(out)


def strip_ansi(line: str) -> str:
    return SGR.sub("", line)


# ===========================================================================
#  The stage view's data
# ===========================================================================
def _case_titles() -> dict:
    titles = {}
    lib = json.loads((ROOT / "data/kb/case_library.json").read_text())
    for c in lib["cases"]:
        titles[c["case_id"]] = {"title": c["title"], "held_out": False}
    for c in json.loads((ROOT / "data/kb/holdout.json").read_text()).get("holdout", []):
        titles[c["case_id"]] = {"title": c["title"], "held_out": True}
    return titles


TITLES = _case_titles()


def case_info(case_ref: str | None, cause: str = "") -> dict:
    """A case's title, split at its first ' - ' into the symptom and the mechanism."""
    t = TITLES.get(case_ref or "")
    title = t["title"] if t else (cause.split(".")[0][:120] if cause else (case_ref or ""))
    sym, _, mech = title.partition(" - ")
    return {"id": case_ref, "title": title, "symptom": sym, "mechanism": mech,
            "held_out": bool(t and t["held_out"])}


def _last_decider(recs: list[dict], rows: list[dict]) -> dict | None:
    """The newest decider call recorded by the gate (it is asked only when its
    evidence changes, so this is the decision standing now), with the monitor's
    `dec` mark of its tick."""
    for d, r in zip(reversed(recs), reversed(rows)):
        for c in (d.get("multi") or {}).get("compact", []):
            if c.get("agent") == "decider":
                probs = c.get("probabilities") or {}
                pick = c.get("choice") or ((c.get("ranking") or [None])[0])
                return {"tick": c.get("evidence_tick", d["tick"]), "pick": case_info(pick),
                        "p": probs.get(pick) if pick else None, "mark": r.get("dec", ""),
                        "status": c.get("status") or ("ok" if c.get("ranking") else "bad")}
    return None


def _evidence(d: dict, h: dict) -> list[dict]:
    """The facts a hypothesis cites (L1's own text), in its order. Citations may
    carry their tick (t84.F1); the record's facts are that tick's."""
    facts = {f.get("id"): f for f in d.get("facts") or []}
    out = []
    for ref in h.get("supports") or []:
        f = facts.get(str(ref).split(".")[-1])
        if f is not None:
            out.append({"id": ref, "detail": f.get("detail", ""), "severity": f.get("severity")})
    return out


def stage(p: dict) -> dict:
    """Everything the stage view shows, from the same parts the terminal frame
    is drawn from (Screen.parts). Plain data; the page lays it out."""
    model, meta, recs, scores, truth = (p["model"], p["meta"], p["records"], p["scores"],
                                        p.get("truth"))
    rows, jobs, placement = model["rows"], model["jobs"], meta["placement"]
    now_s, slots = p["now_s"], p["slots"]
    last = recs[-1] if recs else {}
    lock = model.get("arch") == "single" or bool(meta.get("lockstep"))
    nxt = rows[-1]["tick"] + 1 if rows and not meta.get("finished") else None
    done = [j for j in jobs if j.get("finish_s") is not None]

    hyps = []
    for i, h in enumerate((last.get("hypotheses") or [])[:3]):
        hyps.append({"rank": i + 1, **case_info(h.get("case_ref"), h.get("cause", "")),
                     "conf": h.get("confidence_shown", h.get("confidence")),
                     "mark": rows[-1]["acc"]["pub"] if i == 0 and rows else "",
                     "evidence": _evidence(last, h) if i == 0 else []})
    brk = last.get("belief_ranking") or []
    belief = ({**case_info(brk[0].get("case_ref")), "mark": rows[-1]["acc"]["bel"]}
              if brk and rows else None)

    units = []
    worst = max((r["p0_ms"] for r in rows if r["p0_ms"] is not None), default=None)
    units.append({"id": "code", "name": "CODE", "where": meta.get("host", "laptop"),
                  "last_ms": rows[-1]["p0_ms"] if rows else None, "worst_ms": worst,
                  "limit_ms": 200})
    for lane in meta.get("lanes", ("npu", "cpu")):
        text, working = lane_now(lane, jobs, placement, slots.get(lane), now_s,
                                 nxt if lock else None)
        u = {"id": lane, "name": lane.upper(), "model": meta["models"].get(lane, "?"),
             "roles": [LABEL.get(a, a) for a in COLS.get(model.get("arch"), ())
                       if placement.get(a) == lane],
             "busy": slots.get(lane), "working": working, "now": text}
        if lane == "bev":
            u.update(busy=None, working=False, health=(meta.get("health") or {}).get("bev"),
                     decision=_last_decider(recs, rows))
        mine = [j for j in done if lane_of(j, placement) == lane]
        if mine:
            j = max(mine, key=lambda j: (j["tick"], j["finish_s"]))
            u["last"] = {"tick": j["tick"], "agent": LABEL.get(j["agent"], j["agent"]),
                         "run_s": round(j["finish_s"] - j["start_s"], 2),
                         "in_tok": j.get("in_tok"), "out_tok": j.get("out_tok"),
                         "verdict": j.get("verdict")}
            u["calls"] = len(mine)
        units.append(u)

    res = meta.get("res") or {}
    samples = res.get("samples") or []
    chip = {"state": res.get("state")}
    if samples:
        s = samples[-1]
        chip.update(cpu_c=s.get("cpu_c"), npu_c=s.get("npu_c"), mem_used_mb=s.get("mem_used_mb"),
                    mem_total_mb=s.get("mem_total_mb"),
                    age_s=round(res.get("now_t", time.time()) - s["t"], 1) if s.get("t") else None)

    score = None
    if scores is not None and truth is not None:
        t2, t5 = scores["t2"], scores["t5"]
        if t5.get("applicable"):
            score = {"kind": "no_fault", "fp_ticks": t5["fp_ticks"], "fp_per_hour": t5["fp_per_hour"],
                     "target_per_hour": 2}
        elif t2.get("applicable"):
            score = {"kind": "fault", "true": case_info(t2["target"]), "n_scored": t2["n_scored"],
                     "group_top1": t2.get("group_top1"), "belief_group": t2.get("belief_group"),
                     "top1": None if t2.get("heldout") else t2.get("top1"),
                     "held_out": bool(t2.get("heldout")), "onset_s": truth.get("onset")}
    onset_tick = None
    if truth is not None and truth.get("scored"):
        onset_tick = int((truth.get("onset") or 0) // TICK_S_AGENT)
    strip = [{"tick": r["tick"], "state": r["state"], "pub": r["acc"]["pub"], "triage": r["triage"]}
             for r in rows[-STRIP_MAX:]]
    return {
        "episode": meta.get("episode"), "arch": model.get("arch"), "finished": bool(meta.get("finished")),
        "lockstep": lock, "elapsed_s": round(now_s, 1),
        "tick": rows[-1]["tick"] if rows else None, "last_tick": meta.get("last_tick"),
        "plant_time": rows[-1]["plant"] if rows else "",
        "state": last.get("state", ""), "triage": last.get("triage", ""),
        "headline": last.get("headline", ""), "escalate": bool(last.get("escalate")),
        "hypotheses": hyps, "belief": belief,
        "actions": [{"id": a.get("id"), "text": a.get("text"), "urgency": a.get("urgency")}
                    for a in (last.get("actions") or [])[:3]],
        "units": units, "chip": chip, "score": score, "strip": strip, "onset_tick": onset_tick,
        "calls": len(done), "tokens_in": sum(j.get("in_tok") or 0 for j in done),
        "tokens_out": sum(j.get("out_tok") or 0 for j in done),
    }


# ===========================================================================
#  The server
# ===========================================================================
class Display:
    """Serves the page and /state. `source()` returns a dict:
         screen   the Screen to draw (None: nothing to show yet)
         finished whether its episode is finished
         top      lines above the monitor (runner status), may be empty
         mode     live | mock | replay
         label    one line saying what is shown (always on the page)
         waiting  text shown while there is no screen
         host     (optional) where the code path ran, if not this laptop
    """

    def __init__(self, source, port: int = DEFAULT_PORT, host: str = "127.0.0.1"):
        self.source, self.port, self.host = source, port, host
        self.lock = threading.Lock()
        self._parts: tuple[float, dict | None] = (0.0, None)
        self.server: ThreadingHTTPServer | None = None
        self.requests = 0

    def _read(self) -> dict:
        """The source's state with fresh parts, at most once per PARTS_TTL_S."""
        with self.lock:
            t, cached = self._parts
            if cached is not None and time.monotonic() - t < PARTS_TTL_S:
                return cached
            src = dict(self.source())
            scr = src.get("screen")
            src["parts"] = scr.parts(bool(src.get("finished"))) if scr is not None else None
            if src["parts"] is not None:
                src["parts"]["truth"] = scr.truth
                if src.get("host"):             # replay: the code times are the recording laptop's
                    src["parts"]["meta"]["host"] = src["host"]
            self._parts = (time.monotonic(), src)
            return src

    def state(self, cols: int = 160, rows: int = 45) -> dict:
        src = self._read()
        p, top = src.get("parts"), list(src.get("top") or [])
        out = {"t": time.time(), "mode": src.get("mode", "live"), "label": src.get("label", ""),
               "top": [strip_ansi(x) for x in top], "waiting": src.get("waiting"),
               "monitor": None, "stage": None}
        if p is not None:
            lines = render(p["model"], p["meta"], p["slots"], p["now_s"], (cols, rows),
                           colour=True, scores=p["scores"], truth=p.get("truth"), top=top)
            out["monitor"] = [ansi_to_html(x) for x in lines]
            out["stage"] = stage(p)
        return out

    def start(self) -> "Display":
        disp = self

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *a):          # quiet: the terminal belongs to the monitor
                pass

            def _send(self, code: int, body: bytes, ctype: str):
                self.send_response(code)
                self.send_header("Content-Type", ctype)
                self.send_header("Cache-Control", "no-store")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)

            def do_GET(self):
                disp.requests += 1
                u = urllib.parse.urlparse(self.path)
                q = urllib.parse.parse_qs(u.query)

                def num(k, d, lo, hi):
                    try:
                        return max(lo, min(hi, int(q.get(k, [d])[0])))
                    except ValueError:
                        return d
                try:
                    if u.path in ("/", "/index.html"):
                        self._send(200, (PAGE_DIR / "index.html").read_bytes(), "text/html; charset=utf-8")
                    elif u.path == "/preview":
                        self._send(200, (PAGE_DIR / "preview.html").read_bytes(), "text/html; charset=utf-8")
                    elif u.path == "/state":
                        st = disp.state(num("cols", 160, 60, 320), num("rows", 45, 12, 200))
                        self._send(200, json.dumps(st).encode(), "application/json")
                    elif u.path == "/health":
                        self._send(200, b'{"status":"ok"}', "application/json")
                    else:
                        self._send(404, b"not found", "text/plain")
                except (BrokenPipeError, ConnectionResetError):
                    pass
                except Exception as e:          # the page shows it; the run goes on
                    self._send(500, f"{type(e).__name__}: {e}".encode(), "text/plain")

        self.server = ThreadingHTTPServer((self.host, self.port), Handler)
        self.port = self.server.server_address[1]           # port 0 (tests): the one given
        self.server.daemon_threads = True
        threading.Thread(target=self.server.serve_forever, daemon=True, name="live-display").start()
        return self

    def stop(self) -> None:
        if self.server is not None:
            self.server.shutdown()
            self.server.server_close()

    @property
    def url(self) -> str:
        return f"http://localhost:{self.port}/"


# ===========================================================================
#  The board's screen
# ===========================================================================
def phone_open(port: int, serial: str = "", browser: str | None = None) -> dict:
    """Make the board's localhost:<port> the laptop's (adb reverse), keep its
    screen on while on USB, wake it and open the page in its browser.
    Returns what to undo (phone_close) and whether the browser opened."""
    serial = serial or board.board_serial() or ""
    if not serial:
        return {"ok": False, "why": "no board on adb (adb devices)"}
    adb = lambda *a: board._adb(*a, serial=serial, timeout=20)
    saved = adb("shell", "settings get global stay_on_while_plugged_in").stdout.strip()
    r = adb("reverse", f"tcp:{port}", f"tcp:{port}")
    if r.returncode != 0:
        return {"ok": False, "serial": serial, "why": f"adb reverse failed: {(r.stderr or r.stdout).strip()}"}
    adb("shell", "svc power stayon usb")
    adb("shell", "input keyevent KEYCODE_WAKEUP")
    adb("shell", "wm dismiss-keyguard")
    url = f"http://localhost:{port}/"
    cmd = f"am start -a android.intent.action.VIEW -d {url}" + (f" -p {browser}" if browser else "")
    r = adb("shell", cmd)
    said = (r.stdout + r.stderr).strip()
    opened = r.returncode == 0 and "Error" not in said and "Exception" not in said
    return {"ok": opened, "serial": serial, "url": url, "saved_stay_on": saved, "am": said,
            "why": None if opened else f"the board could not open the page: {said or 'no output'}"
                                       " (no browser? pass --phone-browser <package>)"}


def phone_close(port: int, info: dict) -> None:
    """Undo phone_open: remove the reverse port, put the stay-on setting back.
    The browser is left as it is."""
    serial = info.get("serial")
    if not serial:
        return
    board._adb("reverse", "--remove", f"tcp:{port}", serial=serial, timeout=20)
    saved = str(info.get("saved_stay_on") or "")
    if saved.isdigit():
        board._adb("shell", f"settings put global stay_on_while_plugged_in {saved}",
                   serial=serial, timeout=20)


class ReverseKeeper(threading.Thread):
    """adb reverse is lost when the board drops off USB; put it back (every period_s)."""

    def __init__(self, port: int, serial: str, period_s: float = 10.0):
        super().__init__(daemon=True, name="reverse-keeper")
        self.port, self.serial, self.period_s = port, serial, period_s
        self.halt = threading.Event()
        self.restored = 0

    def run(self) -> None:
        while not self.halt.wait(self.period_s):
            try:
                r = board._adb("reverse", "--list", serial=self.serial, timeout=10)
                if r.returncode == 0 and f"tcp:{self.port}" not in r.stdout:
                    if board._adb("reverse", f"tcp:{self.port}", f"tcp:{self.port}",
                                  serial=self.serial, timeout=10).returncode == 0:
                        self.restored += 1
            except Exception:
                pass                            # board away: try again next period


# ===========================================================================
#  Replay of a saved run (laptop preview)
# ===========================================================================
def load_records(path: Path) -> tuple[str, list[dict]]:
    """(episode id, tick records) from a run file (*.run.json[.gz]) or a tick file."""
    if path.name.endswith(".ticks.jsonl") or path.suffix == ".jsonl":
        recs = [json.loads(x) for x in path.read_text().splitlines() if x.strip()]
        ep = recs[0].get("episode") if recs else None
        return ep or path.name.split("_multi")[0].split("_bev")[0].split("_single")[0], recs
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rt") as f:
        run = json.load(f)
    return run["episode_id"], run["assessments"]


def replay_config(path: Path, arch: str, overlay: str | None) -> dict:
    """The config the saved run used: --overlay, else its test.json's overlay,
    else the default for its architecture."""
    from run_demo import load_config
    if overlay is None:
        for tj in (path.parent / "test.json", path.parent.parent / "test.json"):
            if tj.exists():
                overlay = json.loads(tj.read_text())["params"].get("overlay")
                break
    if overlay is None:
        overlay = {"bev": "configs/bev3.yaml", "single": None}.get(arch, "configs/fast.yaml")
    return load_config(str(ROOT / "configs/base.yaml"), None,
                       ",".join(str(ROOT / o.strip()) for o in overlay.split(",")) if overlay else None)


class Replay(threading.Thread):
    """Writes a saved run's ticks into a fresh tick file, one every tick_s
    seconds (0: all at once), and a Screen follows that file the way it
    follows a live run. stop_at: freeze after that tick."""

    def __init__(self, path: Path, tick_s: float = 1.0, from_tick: int = 0,
                 stop_at: int | None = None, overlay: str | None = None,
                 scratch: Path | None = None, loop: bool = False):
        super().__init__(daemon=True, name="replay")
        self.src = Path(path)
        self.episode, self.records = load_records(self.src)
        if not self.records:
            raise SystemExit(f"{path}: no ticks")
        self.arch = arch_of(self.records)
        if self.arch == "multi" and "_bev" in self.src.name:
            self.arch = "bev"              # a quiet bev run never called the decider (as the monitor)
        self.cfg = replay_config(self.src, self.arch, overlay)
        self.tick_s, self.from_tick, self.stop_at, self.loop = tick_s, from_tick, stop_at, loop
        scratch = scratch or DEMO_DIR / "replay"
        scratch.mkdir(parents=True, exist_ok=True)
        self.ticks = scratch / f"{self.episode}_{self.arch}.ticks.jsonl"
        self.ticks.unlink(missing_ok=True)
        self.ticks.touch()
        self.screen = Screen(self.cfg, self.arch, 30.0, None, lockstep=None)
        self.screen.follow(self.ticks, self.episode,
                           samples=scratch / f"{self.episode}_{self.arch}.samples.none")
        self.written = 0
        self.finished = False
        self.halt = threading.Event()

    def _write(self, d: dict) -> None:
        with self.ticks.open("a") as f:
            f.write(json.dumps({"episode": self.episode, **d}) + "\n")
        self.written += 1

    def run(self) -> None:
        while True:
            for d in self.records:
                if self.halt.is_set():
                    return
                if self.stop_at is not None and d["tick"] > self.stop_at:
                    break
                self._write(d)
                if d["tick"] >= self.from_tick and self.tick_s > 0:
                    self.halt.wait(self.tick_s)
            if not self.loop or self.stop_at is not None:
                break
            self.halt.wait(5)                            # show the end, then start over
            self.ticks.write_text("")
            self.screen.tail = None
            self.screen.follow(self.ticks, self.episode, samples=self.screen.stail.path)
            self.written = 0
        self.finished = self.stop_at is None

    def source(self) -> dict:
        rel = self.src.relative_to(ROOT) if self.src.is_relative_to(ROOT) else self.src
        return {"screen": self.screen, "finished": self.finished, "top": [], "mode": "replay",
                "host": "the laptop that recorded the run",
                "label": f"REPLAY of a saved board run ({rel}), {self.tick_s:g} s per tick: "
                         f"not live, lanes not asked"}


# ===========================================================================
#  Command line
# ===========================================================================
def main() -> int:
    board.drop_pythonpath()
    ap = argparse.ArgumentParser(description="The stage monitor as a web page (board screen, "
                                             "laptop preview).")
    sub = ap.add_subparsers(dest="cmd", required=True)
    pv = sub.add_parser("preview", help="replay a saved run and open the laptop preview")
    pv.add_argument("run", help="a saved run (*.run.json.gz) or tick file (*.ticks.jsonl)")
    pv.add_argument("--tick-s", type=float, default=1.0, help="seconds per tick (0: all at once)")
    pv.add_argument("--from-tick", type=int, default=0, help="show ticks before this at once")
    pv.add_argument("--stop-at-tick", type=int, default=None, help="freeze after this tick")
    pv.add_argument("--loop", action="store_true", help="start again after the last tick")
    pv.add_argument("--overlay", default=None, help="config overlay (default: the run's own)")
    pv.add_argument("--port", type=int, default=DEFAULT_PORT)
    pv.add_argument("--no-browser", action="store_true", help="do not open the laptop browser")
    pv.add_argument("--phone", action="store_true", help="also open the page on the board's screen")
    pv.add_argument("--phone-browser", default=None, help="board browser package (default: the board's default)")
    ph = sub.add_parser("phone", help="open an already served page on the board's screen")
    ph.add_argument("--port", type=int, default=DEFAULT_PORT)
    ph.add_argument("--phone-browser", default=None)
    args = ap.parse_args()

    if args.cmd == "phone":
        info = phone_open(args.port, browser=args.phone_browser)
        print(json.dumps(info, indent=1))
        return 0 if info["ok"] else 1

    rp = Replay(Path(args.run), args.tick_s, args.from_tick, args.stop_at_tick, args.overlay,
                loop=args.loop)
    try:
        disp = Display(rp.source, args.port).start()
    except OSError as e:
        raise SystemExit(f"port {args.port} is in use ({e}); pass --port")
    rp.start()
    print(f"replaying {rp.episode} ({rp.arch}, {len(rp.records)} ticks) from {args.run}")
    print(f"  page:    {disp.url}            (what the board shows)")
    print(f"  preview: {disp.url}preview     (the page at phone sizes)")
    info = None
    if args.phone:
        info = phone_open(args.port, browser=args.phone_browser)
        print(f"  board:   {'opened ' + info['url'] if info['ok'] else info['why']}")
    if not args.no_browser:
        webbrowser.open(disp.url + "preview")
    print("Ctrl-C to stop")
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        rp.halt.set()
        if info and info.get("serial"):
            phone_close(args.port, info)
        disp.stop()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
