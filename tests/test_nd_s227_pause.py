"""M9-S227r thermal pause: waits while hot, resumes when cool, off by default."""
import importlib


def _arm(tmp_path, monkeypatch, hi, lo, temps):
    monkeypatch.setenv("ND_S227_PAUSE_HI", str(hi))
    monkeypatch.setenv("ND_S227_PAUSE_LO", str(lo))
    import bench.nd_s227_run as m
    m = importlib.reload(m)
    seq = iter(temps)
    monkeypatch.setattr(m, "temp", lambda: next(seq))
    monkeypatch.setattr(m.time, "sleep", lambda s: None)
    return m, m.Arm(str(tmp_path), "G3_b")


def test_pause_waits_until_cool(tmp_path, monkeypatch):
    m, a = _arm(tmp_path, monkeypatch, 88, 75, [90.0, 85.0, 80.0, 74.5])
    a.pause("process 1")
    rows = (tmp_path / "G3_b.pauses.tsv").read_text().split("\t")
    assert rows[0] == "process 1" and float(rows[3]) == 74.5


def test_no_pause_below_threshold(tmp_path, monkeypatch):
    m, a = _arm(tmp_path, monkeypatch, 88, 75, [87.9])
    a.pause("process 1")
    assert not (tmp_path / "G3_b.pauses.tsv").exists()


def test_off_by_default(tmp_path, monkeypatch):
    m, a = _arm(tmp_path, monkeypatch, 0, 0, [99.0])
    a.pause("process 2")
    assert not (tmp_path / "G3_b.pauses.tsv").exists()


def test_process2_pause_ends_on_switch(tmp_path, monkeypatch):
    m, a = _arm(tmp_path, monkeypatch, 88, 75, [92.0, 91.0, 91.0])
    a.stop2.set()
    a.pause("process 2")
    assert (tmp_path / "G3_b.pauses.tsv").exists()
