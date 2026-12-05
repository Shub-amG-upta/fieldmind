"""M9-S191 reading (bench/nd_rewrite_screen.reading_s191): outcomes against the registered rule."""
from bench import nd_rewrite_screen as S


def arms(p_a=12, q_a=0, q_b=0, p_b=12, valid=True):
    return {a: {"varying": v, "valid": valid} for a, v in (("P_a", p_a), ("Q_a", q_a), ("Q_b", q_b), ("P_b", p_b))}


def test_removes_when_both_q_arms_at_most_one():
    assert S.reading_s191(arms(q_a=1, q_b=0)) == "queue ordering removes the variation"
    assert S.reading_s191(arms(q_a=1, q_b=1)) == "queue ordering removes the variation"


def test_does_not_remove_when_either_q_arm_two_or_more():
    assert S.reading_s191(arms(q_a=2, q_b=0)) == "queue ordering does not remove it"
    assert S.reading_s191(arms(q_a=0, q_b=6)) == "queue ordering does not remove it"


def test_inconclusive_when_controls_do_not_vary_or_invalid():
    assert S.reading_s191(arms(p_a=1)) == "inconclusive"
    assert S.reading_s191(arms(p_b=1, q_a=6)) == "inconclusive"
    assert S.reading_s191(arms(valid=False)) == "inconclusive"


def test_s191_ids_and_package():
    assert S.S191_IDS == ("M9-S191", "M9-S191b") and S.S191_ARMS == ("P_a", "Q_a", "Q_b", "P_b")
    assert S.S191_PACKAGE == "pin-qorder"


def test_s192_uses_its_own_package_note_and_wording():
    assert S.PATCH_RUNS["M9-S192"][:2] == ("pin-qunlock", "M9-S192 build commit")
    assert S.PATCH_RUNS["M9-S192e"][:2] == ("pin-qunlock", "M9-S192 build commit")
    assert S.PATCH_RUNS["M9-S191b"][:2] == ("pin-qorder", "M9-S191 build commit")
    arm = {"valid": True}
    scores = {"P_a": {**arm, "varying": 12}, "P_b": {**arm, "varying": 12}, "Q_a": {**arm, "varying": 0}, "Q_b": {**arm, "varying": 1}}
    assert S.reading_s191(scores, S.PATCH_RUNS["M9-S192"][2]) == "queue ordering plus the HVX unlock removes the variation"
    assert S.reading_s191(scores) == "queue ordering removes the variation"
