"""Test groups ("tiers"). This table is the whole test process; see CLAUDE.md, "Testing".

    pytest                  quick: rule and unit tests, no whole episodes (the default)
    pytest --tier slow      the rule tests that run whole mock episodes (need data/episodes_dev)
    pytest --tier full      quick + slow: before every commit to main
    pytest --tier board     the board runner, sampler, monitor and lanes: before a board session
    pytest --tier bev       bev-decider and the bev ideas: when touching bev code or configs
    pytest --tier all       everything

Naming a file or test (`pytest tests/test_x.py`) runs it whatever its group, unless --tier is
also given. A test file not listed below is quick, so a new test runs by default. Every name
listed must exist, or collection fails, so this table cannot drift silently.
"""
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

# whole files, by group
FILES = {
    "board": {
        "test_benchmark.py", "test_board_env.py", "test_board_preflight.py",
        "test_board_resources.py", "test_board_sampler.py", "test_gguf_types.py",
        "test_live_display.py", "test_live_ticks.py", "test_llamaserver_backend.py",
        "test_stage_monitor_multi.py",
    },
    "bev": {
        "test_bev_backend.py", "test_bev_board.py", "test_bev_conformance.py",
        "test_bev_convert.py", "test_bev_core.py", "test_bev_ideas.py", "test_bev_manifest.py",
        "test_bev_report.py", "test_decider.py",
    },
    "slow": {
        "test_group_letters.py", "test_multi_failure_paths.py", "test_replay_multi.py",
        "test_rule_prompt_identity.py", "test_verifier_never_reorders.py",
    },
}
# single slow tests inside otherwise quick files (each runs whole episodes or reads a data set).
# Tests named test_episode_* are slow without being listed.
SLOW_TESTS = {
    "test_cranfield_data.py": {"test_shapes_and_set_points_match_the_paper"},
    "test_grammar.py": {"test_every_model_call_of_a_run_is_sent_the_grammar_of_its_own_prompt",
                        "test_no_grammar_reaches_a_backend_when_off_or_when_it_cannot_take_one"},
    "test_merge_rule_hybrid.py": {"test_hybrid_leaves_belief_identical_to_belief_only"},
    "test_merge_rules.py": {"test_every_non_quiet_tick_logs_the_rule_and_whether_it_differs_from_belief",
                            "test_nudge_offsets_live_in_their_own_section_and_belief_is_untouched"},
    "test_raw_notes.py": {"test_the_diagnostician_reads_the_notes_own_text_and_no_reader_runs",
                          "test_reader_mode_prompts_are_unchanged_by_the_new_switch",
                          "test_each_side_sees_only_its_own_notes"},
    "test_realtime.py": {"test_on_assessment_hook_sees_every_tick_live_and_changes_nothing",
                         "test_realtime_summary_reports_lanes_and_flags_calls_slower_than_a_tick"},
    "test_verifier_wrong_answer.py": {
        "test_mock_verifier_detects_nothing_and_a_failing_verifier_is_counted"},
}
TIERS = {"quick": {"quick"}, "slow": {"slow"}, "full": {"quick", "slow"},
         "board": {"board"}, "bev": {"bev"}, "all": {"quick", "slow", "board", "bev"}}


def pytest_addoption(parser):
    parser.addoption("--tier", choices=sorted(TIERS), default=None,
                     help="test group to run (default quick; see tests/conftest.py)")


def pytest_configure(config):
    for name in ("quick", "slow", "board", "bev"):
        config.addinivalue_line("markers", f"{name}: test group (tests/conftest.py)")


def group_of(item) -> str:
    file = Path(str(item.fspath)).name
    for group, files in FILES.items():
        if file in files:
            return group
    name = item.originalname or item.name
    if name.startswith("test_episode_") or name in SLOW_TESTS.get(file, ()):
        return "slow"
    return "quick"


def _check_table(items):
    """Every file and test named above exists (a renamed test must not drop out silently)."""
    here = Path(__file__).resolve().parent
    missing = [f for files in FILES.values() for f in files if not (here / f).exists()]
    defined = {}                     # the test functions each collected file defines
    for it in items:                 # (not the collected items: one named test collects only itself)
        file = Path(str(it.fspath)).name
        if file not in defined and getattr(it, "module", None) is not None:
            defined[file] = {n for n in dir(it.module) if n.startswith("test_")}
    for file, names in SLOW_TESTS.items():
        if not (here / file).exists():
            missing.append(file)
        elif file in defined:                        # only checkable when the file was collected
            missing += [f"{file}::{n}" for n in names - defined[file]]
    if missing:
        raise pytest.UsageError("tests/conftest.py names tests that do not exist: "
                                + ", ".join(sorted(missing)))


def pytest_collection_modifyitems(config, items):
    _check_table(items)
    for it in items:
        it.add_marker(group_of(it))
    tier = config.getoption("tier")
    if tier is None:
        if config.args_source == pytest.Config.ArgsSource.ARGS:
            return                                   # files or tests named: run them as asked
        tier = "quick"
    keep = TIERS[tier]
    selected = [it for it in items if group_of(it) in keep]
    dropped = [it for it in items if group_of(it) not in keep]
    if dropped:
        config.hook.pytest_deselected(items=dropped)
        items[:] = selected


def pytest_report_header(config):
    tier = config.getoption("tier")
    if tier is None and config.args_source == pytest.Config.ArgsSource.ARGS:
        return "test group: none (files or tests named on the command line)"
    return (f"test group: {tier or 'quick (default)'}; others: --tier slow | full | board | bev | all"
            " (tests/conftest.py)")
