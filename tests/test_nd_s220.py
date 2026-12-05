"""M9-S220 scorer: outcomes on synthetic records."""
from bench import nd_s220 as s


def _row(pid, kind, ids, top_alt=None, reply=None):
    toks = []
    for i, t in enumerate(ids):
        top = {str(t): -0.1}
        if top_alt and i in top_alt:
            top[str(top_alt[i][0])] = top_alt[i][1]
        toks.append({"id": t, "logprob": -0.1, "top": top})
    return {"id": f"{pid}{kind}", "status": "ok", "tokens": toks, "reply": reply or "-".join(map(str, ids))}


def test_near_tie_flip_reads_near_tie():
    u = [_row(1, "c", [5, 6, 7], {1: (9, -0.15)}) for _ in range(5)]
    w = [_row(1, "w", [5, 9, 7]) for _ in range(5)]
    m = s.margins(u, w)
    assert m["1"]["pos"] == 1 and abs(m["1"]["gap"] - 0.05) < 1e-9
    assert s.reading_a(m) == "near-tie flips"


def test_big_gap_reads_not_near_ties():
    u = [_row(1, "c", [5, 6], {1: (9, -2.0)})]
    w = [_row(1, "w", [5, 9])]
    assert s.reading_a(s.margins(u, w)) == "not near ties"


def test_warm_token_outside_top20_is_not_near_tie():
    u = [_row(1, "c", [5, 6])]
    w = [_row(1, "w", [5, 9])]
    assert s.reading_a(s.margins(u, w)) == "not near ties"


def test_mid_gap_is_mixed():
    u = [_row(1, "c", [5, 6], {1: (9, -0.6)})]
    w = [_row(1, "w", [5, 9])]
    assert s.reading_a(s.margins(u, w)) == "mixed"


def test_equal_replies_are_not_counted():
    u = [_row(1, "c", [5, 6])]
    w = [_row(1, "w", [5, 6]), _row(1, "c", [5, 7])]       # cold copy of the cached arm is ignored
    assert s.margins(u, w) == {}


def test_cpu_reading():
    n = [_row(p, k, [1, 2]) for p in range(3) for k in "cw"]
    c = [_row(p, k, [1, 2] if not (p == 2 and k == "w") else [1, 3]) for p in range(3) for k in "cw"]
    assert s.reading_b(n, c)["reading"] == "the cache changes CPU replies too"
    assert s.reading_b(n, n)["reading"] == "no cache effect on the CPU"
