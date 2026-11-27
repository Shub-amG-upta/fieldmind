"""M9-S195: PR bisection reading (like the PR / like the pin / between), fixed before any build."""
from bench import nd_rewrite_screen as R


def sc(pa, qa, qb, pb, valid=True):
    one = lambda v: {"varying": v, "valid": valid}
    return {"P_a": one(pa), "Q_a": one(qa), "Q_b": one(qb), "P_b": one(pb)}


def test_reading_bands():
    assert R.reading_s195(sc(12, 1, 3, 12)) == "like the PR"
    assert R.reading_s195(sc(12, 12, 9, 12)) == "like the pin"
    assert R.reading_s195(sc(12, 4, 3, 12)) == "between"
    assert R.reading_s195(sc(12, 3, 9, 12)) == "between"
    assert R.reading_s195(sc(1, 0, 0, 12)) == "inconclusive"          # a pin arm did not vary
    assert R.reading_s195(sc(12, 1, 1, 12, valid=False)) == "inconclusive"


def test_bisection_packages_are_the_registered_commits():
    assert R.BISECT_RUNS["M9-S195a"][0] == "pr-abca69200"
    assert R.BISECT_RUNS["M9-S195b"][0] == "pr-e17f76366"
    assert R.BISECT_RUNS["M9-S195c"][0] == "pr-d8b42399c"
    assert R.BISECT_RUNS["M9-S195d"][0] == "pr-99f2676e6" and R.BISECT_RUNS["M9-S195e"][0] == "pr-bf459be30"
    assert (R.LIKE_PR_MAX, R.LIKE_PIN_MIN) == (3, 9)
