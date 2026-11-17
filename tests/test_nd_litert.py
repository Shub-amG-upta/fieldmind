"""bench.nd_litert (#60 / M9-S66): call order and the scoring of LiteRT-LM rows."""
from __future__ import annotations

from bench import nd_litert as L


def row(pid, text, score, ok=True, ms=1000.0):
    return {"id": pid, "status": "ok" if ok else "error", "latency_ms": ms,
            "tokens": [{"text": text, "score": score}] if ok else None}


def test_calls_are_rep_major_round_robin_with_board_paths():
    doc = {"requests": [{"id": 0, "prompt": "a"}, {"id": 1, "prompt": "b"}]}
    lines, files = L.calls(doc, 3, "/d")
    assert len(lines) == 6 and lines[0] == "0\t0\t/d/prompts/p0.txt" and lines[1] == "1\t0\t/d/prompts/p1.txt"
    assert lines[2].startswith("0\t1\t") and files == {"p0.txt": "a", "p1.txt": "b"}


def test_a_score_change_alone_is_an_odd_call_but_not_a_text_change():
    warm = [row("w", "x", "0x1p+0")] * 2
    rows = warm + [row("0", "A", "-0x1.5p+2"), row("0", "A", "-0x1.5p+2"), row("0", "A", "-0x1.6p+2"),
                   row("1", "B", "-0x1p+1"), row("1", "C", "-0x1p+1"), row("1", "B", "-0x1p+1")]
    s = L.score(rows)
    assert s["odd"] == 2 and s["prompts_varying"] == 2 and s["prompts_text_varying"] == 1


def test_failed_and_unscored_calls_are_counted_apart():
    warm = [row("w", "x", "0x1p+0")] * 2
    rows = warm + [row("0", "A", None), row("0", "A", None, ok=False), row("0", "A", None)]
    s = L.score(rows)
    assert s["failed"] == 1 and s["calls_without_score"] == 2 and s["odd"] == 0 and s["calls"] == 2
