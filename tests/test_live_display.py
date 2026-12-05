"""The live display (bench/live_display.py): the stage monitor as a web page for
the board's screen, the --demo run mode, and the board-screen commands.

Fixture: a tracked board run with the bev decider (bench3_armB, ep_A01, 130 ticks),
replayed into a scratch tick file. Needs data/episodes (the episode's ground truth).
"""
import gzip
import html
import json
import re
import subprocess
import sys
import urllib.error
import urllib.request
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))

from bench import board, live_display as ld                    # noqa: E402
from bench.stage_monitor_multi import ANSI, Screen, _c, _paint, render  # noqa: E402

RUN = ROOT / "results/benchmarks/bev3_armB/ep_A01_fcv_seize_multi.run.json.gz"
needs_episode = pytest.mark.skipif(
    not (ROOT / "data/episodes/ep_A01_fcv_seize/ground_truth.json").exists(),
    reason="data/episodes not generated (python -m data.generator.episode_build)")


def _records():
    return json.load(gzip.open(RUN))["assessments"]


def _replay(tmp_path, stop_at=None):
    rp = ld.Replay(RUN, tick_s=0, stop_at=stop_at, scratch=tmp_path)
    rp.start()
    rp.join(60)
    return rp


def _get(url):
    with urllib.request.urlopen(url, timeout=10) as r:
        return r.status, r.read()


def _text(html_line):
    return html.unescape(re.sub(r"<[^>]+>", "", html_line))


# ---------------------------------------------------------------------------
@needs_episode
def test_the_monitor_view_is_the_terminal_frame_line_for_line(tmp_path):
    """What the page's monitor view shows is the terminal's frame for the same
    tick file and size, served over HTTP."""
    rp = _replay(tmp_path)
    assert rp.finished
    disp = ld.Display(rp.source, port=0).start()
    try:
        code, body = _get(f"http://127.0.0.1:{disp.port}/state?cols=190&rows=50")
        assert code == 200
        page = [_text(x) for x in json.loads(body)["monitor"]]
        term = Screen(rp.cfg, rp.arch, 30.0, None)
        term.follow(rp.ticks, rp.episode, samples=tmp_path / "none")
        p = term.parts(True)
        # the one intended difference: a replay names the recording laptop, not this one
        p["meta"]["host"] = "the laptop that recorded the run"
        lines = render(p["model"], p["meta"], p["slots"], p["now_s"], (190, 50), colour=False,
                       scores=p["scores"], truth=term.truth)
        assert page == lines
        assert len(page) == 50 and any("decide·bev" in x for x in page)
        with pytest.raises(urllib.error.HTTPError) as e:
            _get(f"http://127.0.0.1:{disp.port}/nothing")
        assert e.value.code == 404
        assert b"FieldMind" in _get(f"http://127.0.0.1:{disp.port}/")[1]
        assert b"preview" in _get(f"http://127.0.0.1:{disp.port}/preview")[1]
    finally:
        disp.stop()


def test_colours_become_classes_and_text_is_escaped():
    line = (_c("head ", "bold") + "plain <b>&" + _c(" teal", "teal") + _c(" dim-yellow", "dim", "yellow")
            + _paint("abcdef", ("green",), [(2, 4, ("magenta", "bold"))], True) + _c("<script>", "cyan"))
    out = ld.ansi_to_html(line)
    assert "<script>" not in out and "&lt;script&gt;" in out and "&lt;b&gt;&amp;" in out
    spans = re.findall(r'<span class="([^"]+)">([^<]*)</span>', out)
    assert ("b", "head ") in spans
    assert ("c37", " teal") in spans
    assert ("dim yellow", " dim-yellow") in spans
    assert ("green", "ab") in spans and ("magenta b", "cd") in spans and ("green", "ef") in spans
    assert ("cyan", "&lt;script&gt;") in spans
    assert _text(out) == ld.strip_ansi(line)           # no character lost or added
    assert "\x1b" not in out and set(ANSI) >= {"bold", "dim", "teal"}


@needs_episode
def test_the_stage_view_shows_the_ticks_own_published_answer(tmp_path):
    """Frozen at tick 84: state, headline, rank-1 case, its shown confidence,
    the facts it cites and the strip all come from that tick's record."""
    rp = _replay(tmp_path, stop_at=84)
    assert not rp.finished
    st = ld.Display(rp.source, port=0).state(160, 45)["stage"]
    recs = [d for d in _records() if d["tick"] <= 84]
    d = recs[-1]
    assert st["tick"] == d["tick"] == 84
    assert (st["state"], st["headline"], st["triage"]) == (d["state"], d["headline"], d["triage"])
    h = d["hypotheses"][0]
    top = st["hypotheses"][0]
    assert top["id"] == h["case_ref"]
    assert top["conf"] == h["confidence_shown"] != h["confidence"]
    facts = {f["id"]: f["detail"] for f in d["facts"]}
    assert [e["id"] for e in top["evidence"]] == h["supports"]
    assert [e["detail"] for e in top["evidence"]] == [facts[i] for i in h["supports"]]
    assert [a["id"] for a in st["actions"]] == [a["id"] for a in d["actions"][:3]]
    assert [r["tick"] for r in st["strip"]] == [r["tick"] for r in recs]
    assert [r["state"] for r in st["strip"]] == [r["state"] for r in recs]
    # the score is the share of scored strip ticks marked right or look-alike
    marks = [r["pub"] for r in st["strip"] if r["pub"] in ("✓", "≈", "✗")]
    assert st["score"]["n_scored"] == len(marks)
    assert st["score"]["group_top1"] == pytest.approx(sum(m in "✓≈" for m in marks) / len(marks))
    bev = next(u for u in st["units"] if u["id"] == "bev")
    assert bev["decision"]["tick"] <= 84 and bev["decision"]["pick"]["id"]
    assert st["units"][0]["where"] == "the laptop that recorded the run"


def test_a_demo_run_is_not_saved_with_the_benchmarks(tmp_path):
    bench, demo = tmp_path / "bench", tmp_path / "demo"
    code = (f"import sys; from pathlib import Path; sys.path.insert(0, {str(ROOT)!r}); "
            "import bench.benchmark as b; "
            f"b.ROOT_RESULTS = Path({str(bench)!r}); b.DEMO_ROOT = Path({str(demo)!r}); "
            "sys.argv = ['benchmark.py', 'show', 'dev_A01_fcv_seize', '--arch', 'bev', '--backend', "
            "'mock', '--plain', '--demo', '--display-port', '0']; raise SystemExit(b.main())")
    if not (ROOT / "data/episodes_dev/dev_A01_fcv_seize").exists():
        pytest.skip("data/episodes_dev not generated")
    p = subprocess.run([sys.executable, "-c", code], cwd=ROOT, capture_output=True, text=True,
                       timeout=600)
    assert p.returncode == 0, p.stderr[-2000:]
    assert not bench.exists()                                  # nothing beside the benchmarks
    runs = list(demo.glob("*/show/dev_A01_fcv_seize_bev.summary.json"))
    assert len(runs) == 1
    assert (runs[0].parent.parent / "RUN_LOG.jsonl").exists()  # its log stays with it
    assert re.search(r"demo page: http://localhost:\d+/", p.stdout)
    assert "board screen" not in p.stdout                      # mock: the board is not touched


class FakeAdb:
    def __init__(self, am="Starting: Intent { act=android.intent.action.VIEW }", listing=""):
        self.calls, self.am, self.listing = [], am, listing

    def __call__(self, *args, serial="", timeout=60):
        self.calls.append(" ".join(args))
        out = {"settings get global stay_on_while_plugged_in": "0"}.get(" ".join(args[1:]), "")
        if len(args) == 2 and args[0] == "shell" and args[1].startswith("am start"):
            out = self.am
        if args == ("reverse", "--list"):
            out = self.listing
        return subprocess.CompletedProcess(args, 0, stdout=out, stderr="")


def test_the_board_screen_gets_the_page_and_everything_is_undone(monkeypatch):
    fake = FakeAdb()
    monkeypatch.setattr(board, "_adb", fake)
    monkeypatch.setattr(board, "board_serial", lambda: "SERIAL1")
    info = ld.phone_open(8090)
    assert info["ok"] and info["url"] == "http://localhost:8090/"
    assert "reverse tcp:8090 tcp:8090" in fake.calls
    assert "shell svc power stayon usb" in fake.calls
    assert "shell am start -a android.intent.action.VIEW -d http://localhost:8090/" in fake.calls
    assert fake.calls.index("reverse tcp:8090 tcp:8090") < len(fake.calls) - 1   # before the browser
    fake.calls.clear()
    ld.phone_close(8090, info)
    assert fake.calls == ["reverse --remove tcp:8090",
                          "shell settings put global stay_on_while_plugged_in 0"]


def test_a_board_without_a_browser_or_board_is_reported_not_hidden(monkeypatch):
    monkeypatch.setattr(board, "_adb", FakeAdb(am="Error: Activity not started, unable to resolve Intent"))
    monkeypatch.setattr(board, "board_serial", lambda: "SERIAL1")
    info = ld.phone_open(8090)
    assert not info["ok"] and "no browser" in info["why"]
    fake = FakeAdb()
    monkeypatch.setattr(board, "_adb", fake)
    monkeypatch.setattr(board, "board_serial", lambda: None)
    info = ld.phone_open(8090)
    assert not info["ok"] and fake.calls == []


def test_a_lost_reverse_port_is_put_back(monkeypatch):
    fake = FakeAdb(listing="")                     # after a replug: no reverse ports
    monkeypatch.setattr(board, "_adb", fake)
    k = ld.ReverseKeeper(8090, "SERIAL1", period_s=0.01)
    k.start()
    import time
    t0 = time.time()
    while k.restored < 1 and time.time() - t0 < 5:
        time.sleep(0.01)
    k.halt.set()
    assert k.restored >= 1 and "reverse tcp:8090 tcp:8090" in fake.calls
    fake2 = FakeAdb(listing="SERIAL1 tcp:8090 tcp:8090")
    monkeypatch.setattr(board, "_adb", fake2)
    k2 = ld.ReverseKeeper(8090, "SERIAL1", period_s=0.01)
    k2.start()
    time.sleep(0.2)
    k2.halt.set()
    assert k2.restored == 0 and "reverse tcp:8090 tcp:8090" not in fake2.calls
