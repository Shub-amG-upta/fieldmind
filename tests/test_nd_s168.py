"""M9-S168 / S169 size-law forward test (bench/nd_s168.py)."""
import json

from bench import nd_s168 as S
from tests.test_nd_s135 import rows


def test_band_is_the_neighbours_interval_widened_and_clipped():
    b = S.band(2.53e9, "sm8750")                    # between SmolLM2-1.7B (0.449) and gemma-2-2b (0.633)
    assert b == {"between": ["SmolLM2-1.7B", "gemma-2-2b"], "low": 0.349, "high": 0.733}
    b = S.band(1.48e9, "sm8650")                    # both neighbours 1.000: clipped at 1
    assert b["low"] == 0.9 and b["high"] == 1.0
    assert S.band(0.5e9, "sm8650") is None and S.band(9e9, "sm8750") is None    # outside the fitted range
    assert S.band(3.5e9, "sm8650") is None          # the 8 Gen 3 fit ends at Llama-3.2-3B (3.21 B)
    assert S.band(1.24e9, "sm8750")["between"] == ["Llama-3.2-1B", "Llama-3.2-1B"]   # an exact size: that model alone


def test_cells_and_overall():
    b = {"low": 0.35, "high": 0.73}
    assert S.cell(0.5, b) == "holds" and S.cell(0.35, b) == "holds" and S.cell(0.73, b) == "holds"
    assert S.cell(0.9, b) == "fails (above)" and S.cell(0.2, b) == "fails (below)"
    assert S.cell(0.5, None).startswith("not tested") and S.cell(None, b) == "no measurement"
    assert S.overall(["holds", "holds"]) == "holds forward"
    assert S.overall(["holds", "fails (above)"]) == "fails forward"          # half fail
    assert S.overall(["holds", "holds", "holds", "fails (below)"]) == "mixed"
    assert S.overall(["not tested (outside the fitted size range)"]) == "no reading"


def test_clean_share_is_the_sweep_measure():
    from bench import nd_clean
    r = rows(20, 4)                                 # 4 prompts change on their last rep
    assert S.clean_share(r) == nd_clean.signature(r)["clean_share"] == round(96 / 100, 4)


def test_read_end_to_end(tmp_path):
    preds = {"M": {"params": 2.53e9, "bands": S.predict(2.53e9)}}
    (tmp_path / "D_M.jsonl").write_text("\n".join(json.dumps(x) for x in rows(20, 10)))   # clean share 0.9
    r = S.read(tmp_path, "sm8750", preds)
    assert r["cells"]["M"]["measured"] == 0.9 and r["cells"]["M"]["cell"] == "fails (above)" and r["reading"] == "fails forward"
    assert S.read(tmp_path, "sm8650", preds)["reading"] == "holds forward"


def test_fitted_points_equal_the_report_table():
    import re
    from pathlib import Path
    txt = Path(__file__).resolve().parents[1].joinpath("reports/nd/handoff_sizelaw_2026-11-23.md").read_text()
    chip, got = None, {"sm8650": [], "sm8750": []}
    for line in txt.splitlines():
        if line.startswith("| 8 Gen 3"):
            chip = "sm8650"
        elif line.startswith("| 8 Elite"):
            chip = "sm8750"
        m = re.match(r"\|[^|]*\| ([\w.\-]+) \| ([\d.]+) B[^|]*\|[^|]*\|[^|]*\| (?:≥ )?([\d.]+)", line)
        if chip and m:
            got[chip].append((m.group(1), float(m.group(2)), float(m.group(3))))
    for c in got:
        want = [(n, round(p / 1e9, 2), v) for n, p, v in S.FITTED[c]]
        assert [(g[1], g[2]) for g in got[c]] == [(w[1], w[2]) for w in want], c
