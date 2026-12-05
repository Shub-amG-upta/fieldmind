"""M9-S196: S187's design with 10 repeats; S186/S187 keep 5 and their 100-row validity."""
from bench import nd_queue_followups as Q


def arms(rows, answered, varying=(0, 0)):
    one = lambda v: {"rows": rows, "answered": answered, "prompts_varying": v}
    return {"A_a": {"A": one(0)}, "B_a": {"A": one(0)}, "C_a": {"A": one(varying[0]), "B": one(varying[1]), "overlap": 1.0},
            "C_b": {"A": one(varying[0]), "B": one(varying[1]), "overlap": 1.0}, "B_b": {"A": one(0)}, "A_b": {"A": one(0)}}


def test_only_s196_gets_ten_repeats():
    assert Q.REPS_RUNS == {"M9-S196": 10, "M9-S196r": 10} and Q.RUNS["M9-S196"] == ("matched-context", "1d9c8f40")
    assert Q.plan("matched-context")[1] == 5


def test_validity_follows_the_row_count():
    assert Q.matched_result(arms(100, 100))["valid"] is True                  # S186 / S187 unchanged
    assert Q.matched_result(arms(200, 200), 200)["valid"] is True
    assert Q.matched_result(arms(100, 100), 200)["valid"] is False            # a 5-repeat file is not a valid S196 arm
    assert Q.matched_result(arms(200, 179), 200)["valid"] is False            # answered below 90 %
    assert Q.matched_result(arms(200, 180), 200)["valid"] is True
