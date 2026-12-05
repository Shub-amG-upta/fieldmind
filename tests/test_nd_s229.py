"""M9-S229 scorer: readings and validity on synthetic arms."""
import json
from bench import nd_s229 as s


def _rows(vary_ids, n=20, reps=5, fail=0):
    rows = [{"id": "w", "status": "ok", "tokens": [{"id": 0}], "reply": "w"}] * 2
    k = 0
    for rep in range(reps):
        for p in range(n):
            for st in "LHU":
                i = f"{p}{st}"
                t = [{"id": 1 + (rep if i in vary_ids else 0)}]
                ok = k >= fail
                rows.append({"id": i, "status": "ok" if ok else "error", "tokens": t if ok else [], "reply": str(t)})
                k += 1
    return rows


def _write(tmp, arms):
    for a, rows in arms.items():
        (tmp / f"{a}.jsonl").write_text("".join(json.dumps(r) + "\n" for r in rows))
        lane = "hwinfo: threads 4\n" + ("nd hmxcap: HMX matmuls use 1 HVX threads\n" if a[0] == "C" else "")
        (tmp / f"{a}.lane.log").write_text(lane)


def test_race_persists(tmp_path):
    many = {f"{p}L" for p in range(5)} | {f"{p}H" for p in range(5)} | {f"{p}U" for p in range(5)}
    _write(tmp_path, {"D_a": _rows(many), "D_b": _rows(many), "C_a": _rows(set()), "C_b": _rows(set())})
    r = s.read(tmp_path)
    assert r["readings"] == {k: "the race persists at this setting" for k in "LHU"}


def test_hidden_and_fix_fails(tmp_path):
    _write(tmp_path, {"D_a": _rows({"0L"}), "D_b": _rows(set()), "C_a": _rows({"1H", "2H"}), "C_b": _rows(set())})
    r = s.read(tmp_path)["readings"]
    assert r["L"] == "this setting hides it" and r["H"] == "the fix does not hold" and r["U"] == "this setting hides it"


def test_one_d_arm_below_threshold_is_other(tmp_path):
    three = {f"{p}U" for p in range(3)}
    _write(tmp_path, {"D_a": _rows(three), "D_b": _rows({"0U", "1U"}), "C_a": _rows(set()), "C_b": _rows(set())})
    assert s.read(tmp_path)["readings"]["U"] == "other"


def test_invalid_when_calls_fail_or_fix_line_missing(tmp_path):
    _write(tmp_path, {"D_a": _rows(set(), fail=20), "D_b": _rows(set()), "C_a": _rows(set()), "C_b": _rows(set())})
    (tmp_path / "C_b.lane.log").write_text("hwinfo: threads 4\n")
    r = s.read(tmp_path)
    assert all(v.startswith("no reading: invalid") for v in r["readings"].values())
    assert any("answered" in b for b in r["invalid"]) and any("hmxcap" in b for b in r["invalid"])


def test_first_two_rows_set_aside(tmp_path):
    rows = _rows(set())
    rows[0] = {"id": "0L", "status": "ok", "tokens": [{"id": 99}], "reply": "x"}
    assert s.varying(rows)["L"] == 0
