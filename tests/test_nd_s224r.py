import datetime

import pytest

from bench import nd_s224r as m


class Io:
    """Fake board: each launch takes 10 s of fake time and writes `rows` lines; events are injected per launch."""
    def __init__(self, out, rows=(5,), pause_at=(), usb_at=()):
        self.out, self.rows, self.t, self.k = out, list(rows), 1000.0, 0
        self.pause_at, self.usb_at = set(pause_at), set(usb_at)
        self._p, self._u = [], []
        self.launches = []

    def gate(self):
        self.t += 1

    def now(self):
        return self.t

    def pauses(self):
        return self._p

    def usb(self):
        return self._u

    def launch(self, n, attempt):
        self.k += 1
        self.launches.append((n, attempt))
        if self.k in self.pause_at:
            self._p.append(self.t + 5)
        if self.k in self.usb_at:
            self._u.append(self.t + 5)
        self.t += 10
        r = self.rows[min(self.k, len(self.rows)) - 1]
        p = self.out / f"part{self.k}"
        p.write_text("".join(f"row{self.k}\n" for _ in range(r)))
        return p


def run(tmp, n=1, **kw):
    io, msgs = Io(tmp, **kw), []
    ok = m.run_block(n, tmp, "A_1", io, msgs.append)
    return io, msgs, ok


def test_clean_block_is_kept_once(tmp_path):
    io, _, ok = run(tmp_path)
    assert ok and io.launches == [(1, 1)] and (tmp_path / "A_1_b1.jsonl").read_text().count("row1") == 5


@pytest.mark.parametrize("kw", [{"pause_at": (1,)}, {"usb_at": (1,)}])
def test_cut_block_is_redone_and_its_rows_set_aside(tmp_path, kw):
    io, msgs, ok = run(tmp_path, **kw)
    assert ok and io.launches == [(1, 1), (1, 2)]
    assert (tmp_path / "A_1_b1.jsonl").read_text() == "row2\n" * 5
    assert (tmp_path / "dropped" / "A_1_b1_try1.jsonl").read_text() == "row1\n" * 5


def test_usb_failure_outside_the_block_does_not_cut_it(tmp_path):
    io = Io(tmp_path)
    io._u.append(900.0)                                   # long before
    assert m.run_block(1, tmp_path, "A_1", io, print) and len(io.launches) == 1
    assert m.cut(100, 110, [], [98.0]) is None
    assert m.cut(100, 110, [], [111.5]) is None
    assert m.cut(100, 110, [], [110.0]) == "usb"
    assert m.cut(100.9, 110, [], [100.0]) == "usb"        # the log's time is floored to the second


def test_runner_failure_is_kept_as_data_not_redone(tmp_path):
    io, msgs, ok = run(tmp_path, rows=(3,))
    assert ok and len(io.launches) == 1 and "3 of 5" in msgs[0]


def test_gives_up_after_max_tries(tmp_path):
    io, msgs, ok = run(tmp_path, pause_at=tuple(range(1, 100)))
    assert not ok and len(io.launches) == m.MAX_TRIES and not (tmp_path / "A_1_b1.ok").exists()


def test_finished_block_is_skipped_on_restart(tmp_path):
    run(tmp_path)
    io, _, ok = run(tmp_path)
    assert ok and io.launches == []


def test_join_needs_every_block_and_keeps_order(tmp_path):
    for n in (1, 2):
        (tmp_path / f"A_1_b{n}.jsonl").write_text(f"b{n}\n")
        (tmp_path / f"A_1_b{n}.ok").write_text("x")
    assert m.join(tmp_path, "A_1", 2) == 2 and (tmp_path / "A_1.jsonl").read_text() == "b1\nb2\n"
    with pytest.raises(SystemExit):
        m.join(tmp_path, "A_1", 3)


def test_usb_failures_read_from_the_log():
    line = "12-01 14:51:26.793 67799 68962604 E adb     : usb_osx.cpp:631 usb_read failed with status: e00002ed"
    other = "12-01 14:51:26.794 67799 1 I adb : transport.cpp:1222 1d9c8f40: connection terminated: read failed"
    assert m.usb_failures(line + "\n" + other, 2026) == [datetime.datetime(2026, 12, 1, 14, 51, 26).timestamp()]


def test_registered_limits():
    assert (m.GATE_C, m.STOP_C, m.BLOCK) == (45.0, 105.0, 5)
