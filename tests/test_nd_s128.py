"""M9-S128 reading (bench/nd_s128.py)."""
from bench import nd_s128 as S


def summ(top1, ticks=3560):
    return {"ticks_aligned": ticks, "reply_differ": 90, "published_only": {"actions": 2, "state": 0},
            "rules": {"published": {"top1_differ": top1}}}


def test_reading():
    assert S.reading(summ(40), summ(4))["reading"] == "stress raises the decision changes"
    assert S.reading(summ(5), summ(4))["reading"] == "no measurable rise"
    assert S.reading(summ(0), summ(4))["p_one_sided"] == 1.0
