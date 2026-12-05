"""FieldMind NPU demo: same prompt, fix off vs fix on.

    python3 demo_app/server.py            # then open http://127.0.0.1:8765

Recorded mode works anywhere (data/recorded.json, built by build_data.py from real board runs).
Live mode talks to a llama-server on the QIDK through `adb forward` (default http://127.0.0.1:8080), using the
experiments' own client (fieldmind.runtime.llm_backend.LlamaServerBackend: temperature 0, seed 0, no prompt cache,
date pinned to 26 Jul 2024), so a live request is byte for byte what the recorded runs sent.
The optional "switch the fix" action restarts the NPU server through bench.board (it stops any server already running
on the board, so it asks for confirmation in the page).
Standard library only.
"""
import json, os, re, subprocess, sys, threading, time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from urllib.request import urlopen

HERE = os.path.dirname(os.path.abspath(__file__))
ND_REPO = os.environ.get("FIELDMIND_ND_REPO", os.path.join(os.path.dirname(HERE), ".worktrees", "nd-run18"))
PYTHON = os.environ.get("FIELDMIND_PYTHON", os.path.join(os.path.dirname(HERE), ".venv", "bin", "python"))
MODEL = os.environ.get("FIELDMIND_MODEL", "Llama-3.2-3B-Instruct-Q4_0-pure-embq8.gguf")
FIX_PKG = os.environ.get("FIELDMIND_FIX_PKG", "/data/local/tmp/llm/nd_m3/pin-hmxcap")  # build with the HMX cap
PORT = int(os.environ.get("DEMO_PORT", "8765"))
# Aarav Muni's live agent display (branch live-display, commit fb56d464), checked out as its own worktree.
AARAV_REPO = os.environ.get("FIELDMIND_AARAV_REPO", os.path.join(os.path.dirname(HERE), ".worktrees", "live-display"))
AARAV_PORT = int(os.environ.get("AARAV_PORT", "8090"))
AARAV_RUNS = "results/benchmarks/bev3_armB"   # the final agent (System One) on the board, 12 episodes
DATE_PIN = "26 Jul 2024"
# --replay (or DEMO_REPLAY=1): replay recorded runs only; the live board features are switched off.
REPLAY_ONLY = "--replay" in sys.argv[1:] or os.environ.get("DEMO_REPLAY") == "1"

sys.path.insert(0, ND_REPO)
os.environ.setdefault("ND_DATE_STRING", DATE_PIN)
_lock = threading.Lock()          # one model call at a time (the server runs -np 1)
_state = {"fix": None, "switching": False, "last_switch": None}
_aarav = {"proc": None, "run": None}


def aarav_runs():
    d = os.path.join(AARAV_REPO, AARAV_RUNS)
    return sorted(f for f in os.listdir(d) if f.endswith(".run.json.gz")) if os.path.isdir(d) else []


def aarav_stop():
    p = _aarav["proc"]
    if p and p.poll() is None:
        p.terminate()
        try:
            p.wait(5)
        except subprocess.TimeoutExpired:
            p.kill()
    _aarav["proc"], _aarav["run"] = None, None


def aarav_start(run, tick_s, loop):
    if run not in aarav_runs():
        return {"ok": False, "error": "unknown run"}
    aarav_stop()
    args = [PYTHON, "-m", "bench.live_display", "preview", f"{AARAV_RUNS}/{run}", "--no-browser",
            "--port", str(AARAV_PORT), "--tick-s", str(float(tick_s))] + (["--loop"] if loop else [])
    log = open(os.path.join(HERE, "data", "aarav_display.log"), "w")
    _aarav["proc"] = subprocess.Popen(args, cwd=AARAV_REPO, env=_clean_env(), stdout=log, stderr=subprocess.STDOUT)
    _aarav["run"] = run
    for _ in range(40):
        if health(f"http://127.0.0.1:{AARAV_PORT}"):
            return {"ok": True, "url": "/aarav/", "run": run}
        if _aarav["proc"].poll() is not None:
            break
        time.sleep(0.25)
    return {"ok": False, "error": "display did not start; see demo_app/data/aarav_display.log"}


def _clean_env(extra=None):
    env = {k: v for k, v in os.environ.items() if k != "PYTHONPATH"}
    env.update(extra or {})
    return env


def live_call(url, prompt, max_tokens, grammar):
    from fieldmind.runtime.llm_backend import LlamaServerBackend
    be = LlamaServerBackend(url=url, lane="npu", model_file=MODEL, temperature=0.0, seed=0,
                            timeout_s=300.0, cache_prompt=False)
    with _lock:
        r = be.generate(prompt, max_tokens=max_tokens, grammar=grammar)
    return {"status": r.status, "reply": r.text, "error": r.error, "latency_ms": round(r.latency_ms or 0),
            "decode_tokens": r.decode_tokens, "prefill_tokens": r.prefill_tokens}


def health(url):
    try:
        with urlopen(url.rstrip("/") + "/health", timeout=3) as r:
            return r.status == 200
    except Exception:
        return False


def board_cmd(args, extra_env=None, timeout=600):
    p = subprocess.run([PYTHON, "-m", "bench.board"] + args, cwd=ND_REPO, env=_clean_env(extra_env),
                       capture_output=True, text=True, timeout=timeout)
    return {"rc": p.returncode, "out": (p.stdout + p.stderr)[-3000:]}


# ---- Aarav's display, served through this server so every visible "bev" label reads "System One" ----
_KEEP = re.compile(r'"(id|arch)":\s*"bev(ideas)?"')       # internal ids his page logic checks: kept


def system_one(text: str) -> str:
    keep = {}
    def hold(m):
        k = f"\x00{len(keep)}\x00"; keep[k] = m.group(0); return k
    t = _KEEP.sub(hold, text)
    t = t.replace("results/benchmarks/bev3_armB/", "")
    t = t.replace("multi-agent + bev-decider (System One)", "multi-agent + System One")
    t = re.sub(r"bev-decider-0\.4B[\w.-]*", "System One 0.4B", t)
    t = re.sub(r"bev[- ]decider?", "System One", t)
    t = re.sub(r'"name":\s*"BEV"', '"name": "SYSTEM ONE"', t)
    t = re.sub(r"\bBEV\b", "SYSTEM ONE", t)
    t = t.replace("\\u00b7bev", "\\u00b7System One").replace("\u00b7bev", "\u00b7System One")
    t = re.sub(r"\bbev\b", "System One", t)
    for k, v in keep.items():
        t = t.replace(k, v)
    return t


def aarav_page() -> bytes:
    with urlopen(f"http://127.0.0.1:{AARAV_PORT}/", timeout=5) as r:
        page = r.read().decode("utf-8")
    page = page.replace('.replace(/^bev decider/, "bev-decider")', '.replace(/^bev decider.*$/, "System One 0.4B")')
    page = page.replace('bev: "multi-agent + bev-decider"', 'bev: "multi-agent + System One"')
    page = page.replace('"multi-agent + bev ideas"', '"multi-agent + System One ideas"')
    page = page.replace("grid-template-columns: 3.1em 1fr auto", "grid-template-columns: 7.4em 1fr auto")
    return page.encode("utf-8")


def aarav_state(query: str) -> bytes:
    with urlopen(f"http://127.0.0.1:{AARAV_PORT}/state" + (("?" + query) if query else ""), timeout=5) as r:
        return system_one(r.read().decode("utf-8")).encode("utf-8")


def adb_devices():
    try:
        p = subprocess.run(["adb", "devices"], capture_output=True, text=True, timeout=10)
        return [l.split()[0] for l in p.stdout.splitlines()[1:] if l.strip().endswith("device")]
    except Exception:
        return []


class H(BaseHTTPRequestHandler):
    def log_message(self, *a):
        pass

    def _send(self, code, body, ctype="application/json"):
        data = body if isinstance(body, bytes) else json.dumps(body).encode()
        self.send_response(code)
        self.send_header("Content-Type", ctype)
        self.send_header("Content-Length", str(len(data)))
        self.send_header("Cache-Control", "no-store")
        self.end_headers()
        self.wfile.write(data)

    def _file(self, rel, ctype):
        with open(os.path.join(HERE, rel), "rb") as f:
            self._send(200, f.read(), ctype)

    def do_GET(self):
        path = self.path.split("?")[0]
        if path in ("/", "/index.html"):
            return self._file("index.html", "text/html; charset=utf-8")
        if path == "/data/recorded.json":
            return self._file("data/recorded.json", "application/json")
        if path == "/api/status":
            url = self._q("url", "http://127.0.0.1:8080")
            return self._send(200, {"devices": adb_devices(), "server_up": health(url), "fix": _state["fix"],
                                    "switching": _state["switching"], "last_switch": _state["last_switch"],
                                    "model": MODEL, "date_pin": DATE_PIN, "replay_only": REPLAY_ONLY})
        if path == "/api/aarav/status":
            p = _aarav["proc"]
            return self._send(200, {"available": os.path.isdir(AARAV_REPO), "runs": aarav_runs(),
                                    "running": bool(p and p.poll() is None), "run": _aarav["run"],
                                    "url": "/aarav/"})
        if path in ("/aarav", "/aarav/"):
            try:
                return self._send(200, aarav_page(), "text/html; charset=utf-8")
            except Exception as e:
                return self._send(503, f"Aarav's display is not running ({e}). Press Start replay.".encode(), "text/plain")
        if path == "/state":
            try:
                return self._send(200, aarav_state(self.path.partition("?")[2]))
            except Exception as e:
                return self._send(503, {"error": str(e)})
        if path == "/api/temp":
            r = board_cmd(["temp"], timeout=30)
            try:
                return self._send(200, json.loads(r["out"].strip().splitlines()[-1]))
            except Exception:
                return self._send(200, {"error": r["out"][-300:]})
        self._send(404, {"error": "not found"})

    def _q(self, key, default):
        from urllib.parse import parse_qs, urlparse
        return parse_qs(urlparse(self.path).query).get(key, [default])[0]

    def _body(self):
        n = int(self.headers.get("Content-Length", "0") or 0)
        return json.loads(self.rfile.read(n) or b"{}")

    def do_POST(self):
        path = self.path.split("?")[0]
        b = self._body()
        if REPLAY_ONLY and path.startswith("/api/live/"):
            return self._send(403, {"error": "replay-only mode: live board features are off"})
        if path == "/api/live/call":
            if _state["switching"]:
                return self._send(409, {"error": "the server is restarting"})
            return self._send(200, live_call(b.get("url", "http://127.0.0.1:8080"), b["prompt"],
                                             int(b.get("max_tokens", 256)), b.get("grammar")))
        if path == "/api/aarav/start":
            return self._send(200, aarav_start(b.get("run", ""), b.get("tick_s", 1.0), bool(b.get("loop"))))
        if path == "/api/aarav/stop":
            aarav_stop()
            return self._send(200, {"ok": True})
        if path == "/api/live/switch":
            if not b.get("confirm"):
                return self._send(400, {"error": "confirm required: this stops any server running on the board"})
            fix = bool(b.get("fix"))
            _state["switching"] = True
            try:
                with _lock:
                    env = {"ND_LANE_ENV": "ND_HMX_NHVX=1"} if fix else {}
                    r = board_cmd(["start", "npu", MODEL, FIX_PKG], env)
                _state["fix"] = fix if r["rc"] == 0 else None
                _state["last_switch"] = {"fix": fix, "rc": r["rc"], "t": time.strftime("%H:%M:%S")}
                return self._send(200, {"ok": r["rc"] == 0, "fix": fix, "log": r["out"]})
            finally:
                _state["switching"] = False
        self._send(404, {"error": "not found"})


if __name__ == "__main__":
    print(f"FieldMind NPU demo on http://127.0.0.1:{PORT}  (nd repo: {ND_REPO})"
          + ("  [REPLAY ONLY: recorded runs, live board features off]" if REPLAY_ONLY else ""))
    import atexit
    atexit.register(aarav_stop)
    try:
        ThreadingHTTPServer(("127.0.0.1", PORT), H).serve_forever()
    except KeyboardInterrupt:
        pass
