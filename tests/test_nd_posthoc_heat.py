"""bench.nd_posthoc_heat: each call is binned by the LATEST temperature row at or before it (not the next one)."""
import json
from bench import nd_posthoc_heat as H


def test_calls_take_the_latest_temperature_before_them(tmp_path):
    p = tmp_path / "X"
    rows = []
    for call in range(40):
        rep, pid = divmod(call, 2)
        hot_odd = call >= 20 and pid == 0 and rep % 2 == 1            # odd replies only after the chip turns hot
        rows.append({"id": f"p{pid}", "session": "X", "call": call, "status": "ok", "runtime": "genie",
                     "reply": "B" if hot_odd else "A"})
    (tmp_path / "X.jsonl").write_text("\n".join(map(json.dumps, rows)))
    temps = [{"call": 0, "cpu_max_c": 40.0}, {"call": 20, "cpu_max_c": 90.0}]
    (tmp_path / "X.temps.jsonl").write_text("\n".join(map(json.dumps, temps)))
    d = H.stress_by_temp(str(p))
    assert d["0-55"] == [0, 18]          # calls 2-19 (first 2 set aside), all cool, none odd
    assert d["85-200"] == [5, 20]        # calls 20-39 hot; 5 odd
    assert d["max_cpu_c"] == 90.0
