"""Replay the S205a streaming marker over saved GSM8K replies."""

import json
import re
from pathlib import Path


MARKER = re.compile(r"@{4,}")
CELLS = {
    "m9_41_stock_screen": ("m9_gsm8k_sm8750", ("D_s1",), 500),
    "m9_41_fixed_control": ("m9_gsm8k_sm8750", ("F_s1", "F_s2"), 1000),
    "s149_stock_replication": ("m9_s149_sm8750", ("D_a", "D_b"), 200),
    "s149_cap_control": ("m9_s149_sm8750", ("F_a", "F_b"), 200),
}


def replay(folder, arms, expected_rows):
    replies = []
    for arm in arms:
        with (folder / f"{arm}.jsonl").open() as source:
            for line in source:
                row = json.loads(line)
                if row.get("status") != "ok" or not isinstance(row.get("reply"), str):
                    raise ValueError(f"{folder}/{arm}: expected a completed reply")
                replies.append(row["reply"])
    if len(replies) != expected_rows:
        raise ValueError(f"{folder}: expected {expected_rows} replies, found {len(replies)}")
    starts = [match.start() for reply in replies if (match := MARKER.search(reply))]
    return {"calls": len(replies), "triggers": len(starts),
            "starts_within_first_32_characters": sum(offset < 32 for offset in starts)}


def main():
    root = Path(__file__).resolve().parents[1] / "results/nd"
    cells = {name: replay(root / folder, arms, count) for name, (folder, arms, count) in CELLS.items()}
    ready = (
        cells["m9_41_stock_screen"]["triggers"] >= 20
        and cells["s149_stock_replication"]["triggers"] >= 10
        and cells["m9_41_fixed_control"]["triggers"] == cells["s149_cap_control"]["triggers"] == 0
    )
    print(json.dumps({"run_id": "M9-S205a", "cells": cells, "marker_gate": ready}, indent=2))


if __name__ == "__main__":
    main()
