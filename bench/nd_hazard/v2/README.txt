Analysis scripts behind reports/nd/prediction_formulas_v2_2026-11-22.md (S, post hoc, 22 Nov). Run each from the ROOT of a
full nd-paper checkout (they read results/nd/... and reports/data/... relative to it) with env -u PYTHONPATH .venv/bin/python.
decomp.py     M9-S116: observed change rate split into pairs with a garbage run and clean pairs, against the frozen law
ownnoise.py   M9-S116: noise fitted on its own clean rows; reference-route prediction, frozen vs own noise
pairgap.py    M9-S116: the same with each pair's own gaps (zit.evaluate)
byrep.py      M9-S116: odd calls and garbage runs by pass within each session
burst.py      garbage persistence P(garbage | previous garbage) vs P(garbage | previous clean)
burst_acc.py  M9-41 GSM8K: burst model fitted on one session predicts the other's pass-to-pass accuracy SD (simulation)
litert_time.py M9-S117 VERY HARD: LiteRT odd calls by third of the session and the temperature trace (both chips)
The flip-fitted law itself is bench/nd_hazard/flipfit.py (ND_ROOT = full checkout; tests tests/test_nd_flipfit.py).
