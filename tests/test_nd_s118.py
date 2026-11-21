"""M9-S118 (bench/nd_s118.py): llama.cpp rows scored by the LiteRT tier code, matched readings, probability count.

The client is run against a local fake /completion server whose replies are known, so the rows' outcome is checked end to
end (rows written -> bench.nd_litert_s117.read -> reading), not the expressions that build them.
"""
import http.server
import json
import threading

from bench import nd_litert_s117 as S117
from bench import nd_s118 as S


class Fake(http.server.BaseHTTPRequestHandler):
    calls = []
    vary_on = None        # (prompt, call index into all calls) -> a different reply there

    def do_POST(self):  # noqa: N802
        d = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        Fake.calls.append(d)
        n = len(Fake.calls) - 1
        text = "answer to " + d["prompt"]
        lp = [[1, -0.5], [2, -0.25]]
        if Fake.vary_on and d["prompt"] == Fake.vary_on[0] and n == Fake.vary_on[1]:
            text, lp = "changed", [[1, -0.5], [3, -0.7]]
        out = json.dumps({"content": text, "completion_probabilities": [{"id": i, "logprob": v} for i, v in lp],
                          "timings": {"predicted_n": 2, "prompt_n": 5}}).encode()
        self.send_response(200); self.send_header("Content-Length", str(len(out))); self.end_headers()
        self.wfile.write(out)

    def log_message(self, *a):
        pass


def serve():
    s = http.server.HTTPServer(("127.0.0.1", 0), Fake)
    threading.Thread(target=s.serve_forever, daemon=True).start()
    return s, f"http://127.0.0.1:{s.server_address[1]}"


DOC = {"requests": [{"id": k, "prompt": f"q{k}"} for k in range(4)]}


def test_rows_score_as_litert_rows_and_a_text_change_reads_varies(tmp_path):
    s, url = serve()
    try:
        Fake.calls, Fake.vary_on = [], None
        a = tmp_path / "hold.jsonl"
        assert S.run(DOC, url, "x", 5, 60, str(a)) == {"ok": 20}
        assert Fake.calls[0] == {"prompt": "q0", "n_predict": 60, "temperature": 0.0, "top_k": 1, "seed": 0,
                                 "cache_prompt": False, "n_probs": 1, "stream": False}   # raw text, greedy, no cache
        assert Fake.calls[0]["prompt"] == "q0" and [c["prompt"] for c in Fake.calls[:5]] == ["q0", "q1", "q2", "q3", "q0"]
        Fake.calls, Fake.vary_on = [], ("q2", 14)                                 # a change after the 2 set-aside calls
        b = tmp_path / "vary.jsonl"
        S.run(DOC, url, "y", 5, 60, str(b))
    finally:
        s.shutdown()
    r = S117.read([f"LITE={a}", f"MEDIUM={b}"], {"LITE": 20, "MEDIUM": 20})
    assert r["tiers"]["LITE"]["reading"] == "holds" and r["tiers"]["MEDIUM"]["reading"] == "varies"
    assert r["tiers"]["MEDIUM"]["files"][0]["prompts_text_varying"] == 1
    assert S.probs([json.loads(x) for x in open(b)]) == {"prompts": 4, "prompts_probs_varying": 1}
    assert S.probs([json.loads(x) for x in open(a)])["prompts_probs_varying"] == 0


def test_failed_calls_are_rows_with_status_error(tmp_path):
    out = tmp_path / "f.jsonl"
    S.run({"requests": [{"id": 0, "prompt": "q"}]}, "http://127.0.0.1:9", "z", 3, 10, str(out))   # nothing listens
    rows = [json.loads(x) for x in open(out)]
    assert [r["status"] for r in rows] == ["error"] * 3 and rows[0]["tokens"] == []
    t = S117.read([f"LITE={out}"])["tiers"]["LITE"]          # failures count over every call (shared scorer)
    assert t["files"][0]["failed"] == 3 and t["reading"] == "fails"


def test_contrast_readings():
    def res(**t):
        return {"tiers": {k: {"reading": v} for k, v in t.items()}}
    c = S.contrast(res(LITE="holds", MEDIUM="varies", VERY_HARD="fails"),
                   res(LITE="holds", MEDIUM="holds", VERY_HARD="varies"))
    assert c == {"LITE": "no contrast: both hold", "MEDIUM": "contrast: llama.cpp varies, LiteRT holds",
                 "VERY_HARD": "reverse: LiteRT varies, llama.cpp holds (failed calls: llama.cpp)"}
    assert S.contrast(res(LITE="varies"), res(LITE="varies", MEDIUM="holds")) == {
        "LITE": "both vary", "MEDIUM": "not both run", "VERY_HARD": "not both run"}
