"""M9-S125 / M9-S129 (bench/nd_s125_129.py): plan, odd flags, burst lengths, restart caller, readings."""
from bench import nd_s125_129 as S


def row(pid, tok, reply="x"):
    return {"id": pid, "status": "ok", "reply": reply, "tokens": [{"id": tok, "logprob": -0.1, "top": {str(tok): -0.1}}]}


def test_plan_is_fixed_and_balanced():
    p = S.plan()
    assert len(p) == 30 and p.count("C") == 15 and p == S.plan()
    assert " ".join(p) == "H H C H C H C H H C C C C H H H C C H H C H C C C C C H H H"   # the registered order (seed 125)


def test_score125_reads_heat_from_blocks():
    kinds = ["H", "C"] * 6                              # 12 blocks; block 0 starts at row 0 (its first 2 calls set aside)
    rows, blocks, h_seen = [], [], 0
    for b, kind in enumerate(kinds):
        h_seen += kind == "H"
        odd_block = kind == "H" and h_seen in (2, 4, 6)  # half the H blocks differ on 6 prompts; the modal stays 1
        rows += [row(f"p{k}", 2 if (odd_block and k < 6) else 1) for k in range(12)]
        blocks.append((b, kind, 80.0 if kind == "H" else 40.0))
    r = S.score125(rows, blocks)
    assert r["H"]["odd"] == 18 and r["C"]["odd"] == 0 and r["reading"] == "heat causes it"
    r0 = S.score125([row(f"p{k}", 1) for _ in kinds for k in range(12)], blocks)
    assert r0["reading"] == "no heat effect"


def test_bursts_and_score129():
    assert S.bursts([1, 1, 0, 1, 0, 0, 1, 1, 1]) == [2, 1, 3]
    g = lambda n: [row("p", 1, "@@@@") for _ in range(n)]              # noqa: E731
    c = lambda n: [row("p", 1) for _ in range(n)]                      # noqa: E731
    N = c(2) + g(40) + c(60) + g(40) + c(60)
    Rr = c(2) + (g(1) + c(19)) * 10
    r = S.score129({"N": N, "R": Rr})
    assert r["N"]["mean_burst"] == 40 and r["R"]["mean_burst"] == 1 and r["reading"] == "a restart breaks the bursts"


def test_restart_caller_restarts_only_after_garbage(tmp_path):
    seq = iter([{"status": "ok", "reply": "fine", "tokens": []}, {"status": "ok", "reply": "@@@@", "tokens": []},
                {"status": "ok", "reply": "fine", "tokens": []}])
    n = []
    c = S.restart_caller("m.gguf", "http://x", str(tmp_path / "r.txt"), call=lambda u, i: next(seq), restart=lambda: n.append(1) or True)
    for _ in range(3):
        c("u", [1])
    assert n == [1] and len(open(tmp_path / "r.txt").read().splitlines()) == 1
