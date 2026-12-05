"""M9-S164 scorer: outcomes of read() on built runs."""
from bench import nd_s164 as s


def run(ppl=11.8344, start=40.0, threads=4, nonfinite=0, chunks=None):
    return {"ppl": ppl, "start_c": start, "threads": threads, "nonfinite": nonfinite, "chunks": chunks or ["1.0"] * 100}


def base(**kw):
    d = {"C_a": run(), "H_a": run(start=70), "HF_a": run(start=70, threads=1), "H_b": run(start=70), "C_b": run()}
    d.update(kw)
    return d


def test_no_change_when_hot():
    assert s.read(base())["reading"] == "no perplexity change when hot"


def test_one_percent_edge():
    assert s.read(base(H_a=run(ppl=11.8344 * 1.0101, start=70)))["reading"] == "heat moves perplexity"
    assert s.read(base(H_a=run(ppl=11.8344 * 1.0099, start=70)))["reading"] == "no perplexity change when hot"


def test_nonfinite_hot_run_moves_it():
    assert s.read(base(H_b=run(ppl=None, start=70, nonfinite=3)))["reading"] == "heat moves perplexity"


def test_hot_threshold_is_65_5():
    r = s.read(base(H_a=run(start=65.4), H_b=run(start=65.4)))
    assert r["reading"] == "no reading: no H run started hot"
    r = s.read(base(H_a=run(start=65.5), H_b=run(start=60)))
    assert r["runs"]["H_a"]["valid"] and not r["runs"]["H_b"]["valid"] and r["reading"] == "no perplexity change when hot"


def test_cold_moved_run_is_not_counted_and_thread_gate():
    r = s.read(base(H_a=run(ppl=13.0, start=50), H_b=run(start=70)))
    assert r["reading"] == "no perplexity change when hot"
    assert s.read(base(C_b=run(threads=1)))["reading"].startswith("no reading: a cool run")
    assert not s.read(base(H_a=run(start=70, threads=1)))["runs"]["H_a"]["valid"]


def test_chunk_difference_reported():
    r = s.read(base(H_a=run(start=70, chunks=["1.0"] * 97 + ["1.1"] * 3)))
    assert r["runs"]["H_a"]["chunks_differing_from_C_a"] == 3


def test_parse_reads_llama_perplexity_output():
    log = "hwinfo: threads 4\n[1]10.5,[2]11.0,[3]nan\nFinal estimate: PPL = 11.8344 +/- 0.1\n"
    p = s.parse(log)
    assert p["ppl"] == 11.8344 and p["chunks"] == ["10.5", "11.0", "nan"] and p["nonfinite"] == 1 and p["threads"] == 4


def test_nonfinite_chunk_counts_even_with_a_normal_ppl():
    assert s.read(base(H_a=run(start=70, nonfinite=1)))["reading"] == "heat moves perplexity"


def test_flush_run_hf_is_valid_only_at_one_thread():
    # HF is the one-thread control (WANT_THREADS["HF"] = 1): valid at 1 thread, invalid at the default 4
    assert s.read(base())["runs"]["HF_a"]["valid"]
    assert not s.read(base(HF_a=run(start=70, threads=4)))["runs"]["HF_a"]["valid"]
