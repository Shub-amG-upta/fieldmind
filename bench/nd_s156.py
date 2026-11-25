"""Rescore the six registered M9-S156 streams without including interrupted arms."""

import argparse
import json
from collections import defaultdict
from pathlib import Path

from bench.nd_tune import WARMUP, record_hash


STREAMS = {
    "S1_a": ("A",),
    "S2_a": ("A", "B"),
    "S2_b": ("A", "B"),
    "S1_b": ("A",),
}


def read(root: Path) -> dict:
    streams = {}
    for arm, clients in STREAMS.items():
        for client in clients:
            name = f"{arm}.{client}.jsonl"
            path = root / name
            if not path.is_file():
                streams[name] = None
                continue
            with path.open() as file:
                rows = [json.loads(line) for line in file if line.strip()]
            answers = defaultdict(set)
            for row in rows[WARMUP:]:
                if row.get("status") == "ok" and row.get("tokens"):
                    answers[row["id"]].add(record_hash(row["tokens"]))
            answered = sum(row.get("status") == "ok" and bool(row.get("tokens")) for row in rows)
            streams[name] = {
                "rows": len(rows),
                "answered": answered,
                "prompts_scored": len(answers),
                "prompts_varying": sum(len(records) > 1 for records in answers.values()),
            }

    # The registered 90% requirement is against 100 scheduled calls, not
    # against however many rows an interrupted client happened to write.
    complete = all(
        info is not None and info["rows"] == 100 and info["answered"] >= 90
        for info in streams.values()
    )
    if not complete:
        reading = "no reading: missing, incomplete or failed stream"
    elif any(info["prompts_varying"] > 1 for name, info in streams.items() if name.startswith("S1_")):
        reading = "no reading: one-slot control varies"
    elif any(info["prompts_varying"] > 1 for name, info in streams.items() if name.startswith("S2_")):
        reading = "two slots break the fix"
    else:
        reading = "the fix holds with two slots"
    return {"reading": reading, "streams": streams}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", type=Path, help="Directory with the registered M9-S156 streams")
    args = parser.parse_args()
    print(json.dumps(read(args.root), indent=2))
