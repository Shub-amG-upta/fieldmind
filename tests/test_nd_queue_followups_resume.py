"""M9-S187s resume (bench/nd_queue_followups.resume_plan / prior_scores): runs only the missing arms, summary uses all six."""
import json

from bench import nd_queue_followups as Q


def test_resume_runs_only_the_missing_arms():
    _, _, arms = Q.plan("matched-context")
    now, prior = Q.resume_plan("M9-S187s", arms)
    assert [a[0] for a in now] == ["C_b", "B_b", "A_b"]
    assert str(prior) == "results/nd/m9_s187r_sm8750"
    same, none = Q.resume_plan("M9-S187r", arms)
    assert same == arms and none is None


def test_resumed_summary_is_valid_only_with_all_six_arms(tmp_path):
    ok1 = {"A": {"rows": 100, "answered": 100, "prompts_varying": 0}}
    ok2 = {**ok1, "B": {"rows": 100, "answered": 100, "prompts_varying": 2}, "overlap": 1.0}
    for label, sc in (("A_a", ok1), ("B_a", ok1), ("C_a", ok2)):
        (tmp_path / label).mkdir()
        (tmp_path / label / "score.json").write_text(json.dumps(sc))
    prior = Q.prior_scores(tmp_path, ["A_a", "B_a", "C_a"])
    new = {"C_b": ok2, "B_b": ok1, "A_b": ok1}
    assert Q.matched_result({**prior, **new})["valid"] is True
    assert Q.matched_result(new)["valid"] is False


def test_real_prior_dir_has_the_three_complete_arms():
    prior = Q.prior_scores(Q.ROOT / "results/nd/m9_s187r_sm8750", ["A_a", "B_a", "C_a"])
    assert all(v["A"]["rows"] == 100 for v in prior.values())


def test_s196r_resumes_s196_with_its_repeats():
    arms = [("A_a",), ("B_a",), ("C_a",), ("C_b",), ("B_b",), ("A_b",)]
    now, prior = Q.resume_plan("M9-S196r", arms)
    assert [a[0] for a in now] == ["C_b", "B_b", "A_b"] and str(prior) == "results/nd/m9_s196_sm8750"
    assert Q.REPS_RUNS["M9-S196r"] == 10 and Q.RUNS["M9-S196r"] == ("matched-context", "1d9c8f40")
    scores = Q.prior_scores(Q.ROOT / prior if not prior.is_absolute() else prior, ["A_a", "B_a", "C_a"])
    assert set(scores) == {"A_a", "B_a", "C_a"}
