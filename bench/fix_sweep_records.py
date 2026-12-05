"""Repair #27 build records written by the first build_sweep_models.sh (its one-line grep missed the multi-line
type_counts, leaving a trailing comma). Idempotent: for each results/nd/m9_sweep_models/<name>.json, parse it (dropping
a trailing ',}' if present), re-check the GGUF's sha256 and size against the record, and fill type_counts, token_embd,
output and verdict from logs/gguf_types_<name>.log. Exits non-zero if any record cannot be confirmed.
    .venv/bin/python bench/fix_sweep_records.py [--build ~/fieldmind-build]
"""
import hashlib, json, os, sys
from pathlib import Path

build = Path(sys.argv[sys.argv.index("--build") + 1] if "--build" in sys.argv else os.path.expanduser("~/fieldmind-build"))
bad = 0
for p in sorted(Path("results/nd/m9_sweep_models").glob("*.json")):
    raw = p.read_text().strip()
    if raw.endswith(",}"):
        raw = raw[:-2] + "}"
    rec = json.loads(raw)
    log = Path(f"logs/gguf_types_{rec['name']}.log").read_text()
    t = json.loads(log[log.index("{"):])
    f = build / "gguf" / rec["file"]
    h = hashlib.sha256(f.read_bytes()).hexdigest()
    ok = h == rec["sha256"] and f.stat().st_size == rec["bytes"] and t["verdict"].startswith("OK")
    rec.update(type_counts=t["type_counts"], token_embd=t.get("token_embd.weight"), output=t.get("output.weight"),
               verdict=t["verdict"], sha256_rechecked=ok)
    p.write_text(json.dumps(rec, indent=1) + "\n")
    print(f"{rec['name']}: {'OK' if ok else 'MISMATCH'} {rec['bytes']} B {h[:12]} types {t['type_counts']}")
    bad += not ok
sys.exit(1 if bad else 0)
