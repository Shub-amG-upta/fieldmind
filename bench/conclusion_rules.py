"""
Description vs conclusion (HANDOFF_CONCLUSION_TEST.md, reports/conclusion_test_prereg.md).

The boiler's RATE facts DESCRIBE a trend ("drum_pressure -0.33 kg/cm2/min sustained 5 min (noise MAD 0.11)"). This
module writes, for each RATE fact, a CONCLUSION: one sentence saying what the trend means physically and listing every
plausible cause the source gives. `conclusion_form(prompt)` swaps every RATE fact line for its sentence and keeps
every other byte. Host-side only (bench/); the agent in fieldmind/ is not touched.

Which RATE facts exist (configs/base.yaml checks.rates / checks.rates_long, read by fieldmind/agent/l1_checks.py):
  short  drum_level (abs: UP or DOWN), bed_temp_avg (up), drum_pressure (down)
  long   bed_temp_avg (up, load-normalised), ms_temperature (up), drum_pressure (down)
steam_flow and feed_water_flow carry no RATE check, so they have no rule. A RATE line with no rule is left unchanged
(it reads the same in both forms).

Sources (the only ones allowed): docs/Boiler_Failure_Case_Studies_RCA.pdf, cited as "Case N s5 Hk" (section 5,
"Initial hypotheses", hypothesis k), "Case N s5.1" (failure modes) or "Case N s6" (text), and
data/kb/asset_model.json for equipment names. Each cause is a (text, citation) pair; no cause without a citation.

Fairness rules, tested in tests/test_conclusion_rules.py:
  * never a case id (RCA-nn), never a single cause where the source gives several;
  * no word that appears in exactly ONE case's title (the PDF's case heading and summary row, and the case library's
    title): such a word would point at that case;
  * every direction agrees with the CLAUDE.md sign list (tube leak -> bed cools, so no bed-RISE sentence names a leak;
    fuel capped -> pressure sags, so the pressure-FALL sentences name a fuel shortfall).
"""
from __future__ import annotations

import json
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

# ---- case titles (for the banned-word rule) -------------------------------------------------------------------
# CITED: docs/Boiler_Failure_Case_Studies_RCA.pdf, "4. Summary of cases" (No., classification, function lost,
# determined mechanism) and each case's heading. The library titles are added at run time from data/kb/case_library.json.
PDF_TITLES = {
    1: "Drum level low - water side. Feed water inventory control. Control valve actuator seizure. "
       "Drum Level Low leading to water-wall starvation",
    2: "Drum level high - water side. Carry-over into SH and turbine. Instrument dynamic response failure. "
       "Drum Level High with carry-over into the superheater and turbine",
    3: "Steam temperature - high. Steam temperature control. Heat-input / attemperation imbalance. "
       "Main Steam Temperature High",
    4: "Steam temperature - low. Wet steam and water hammer. Spray valve seat leakage. "
       "Main Steam Temperature Low with water hammer risk",
    5: "Steam pressure - high. Pressure relief on load rejection. Relief path fail-to-open (hidden failure). "
       "Main Steam Pressure High on sudden load rejection",
    6: "Steam pressure - low. Fuel delivery deficit. Coal hang-up and DCF shear pin failure. "
       "Boiler outlet steam pressure too low (combustion-side deficit)",
    7: "Bed temperature - high. Bed temperature control (AFBC). Bed sintering / clinker formation. "
       "Bed Temperature High leading to clinker formation",
    8: "Bed temperature - low. Combustion window (AFBC). Bed over-cooling by excess primary air. "
       "Bed Temperature Low with risk of bed slumping and unburnt",
    9: "Furnace draught / explosion. Furnace safety. Deflagration after defeated purge. "
       "Furnace Draught High and furnace explosion hazard",
    10: "Flame failure. Light-up system reliability. Degraded atomisation and detector fouling. "
        "Flame Failure on the light-up oil burner",
    11: "Pressure part - evaporator. Water wall / screen tube integrity. Fireside erosion to rupture. "
        "Water wall / screen / evaporator tube failure",
    12: "Pressure part - superheater. Superheater tube integrity. Creep rupture from internal deposits. "
        "Superheater tube failure",
    13: "Pressure part - APH. Air pre-heater integrity. Cold-end acid dew point corrosion. "
        "APH-PA and APH-SA tube failure",
    14: "Fuel feed - electrical. Coal feeder availability. Common-cause MCC single-phasing. "
        "Loss of coal feeder (DCF) from a common electrical cause",
    15: "PA line back-fire. Primary air distribution. Branch air velocity loss and back-flow. "
        "Hot bed material leakage from PA lines and back fire in PA lines",
    16: "Boiler feed pump. Feed water supply. Cavitation from NPSH loss. Boiler Feed Pump failure",
    17: "ID fan loss. Draught system. Bearing failure from loss of cooling water. "
        "Loss of ID fan and furnace pressurisation",
    18: "PA fan loss. Fluidising air system. Motor cooling fouling plus hidden standby failure. "
        "Loss of PA fan with bed defluidisation and back-fire risk",
}
# DESIGN: words too short or too common to name a case (articles, prepositions). Range: this list only.
STOP = {"with", "from", "into", "after", "the", "and", "plus", "leading", "risk", "high", "low", "part", "failure",
        "loss", "side", "control"}


def _words(text: str) -> set[str]:
    """Lower-case alphabetic words of at least 4 letters, a final plural 's' removed (crude, DESIGN)."""
    out = set()
    for w in re.findall(r"[a-z]+", text.lower()):
        if len(w) >= 4 and w not in STOP:
            out.add(w[:-1] if w.endswith("s") and len(w) > 4 else w)
    return out


def case_titles() -> dict[str, str]:
    """{RCA-nn: every title text the sources give for that case}."""
    titles = {f"RCA-{n:02d}": t for n, t in PDF_TITLES.items()}
    lib = json.loads((ROOT / "data/kb/case_library.json").read_text())["cases"]
    for c in lib:
        titles[c["case_id"]] = titles.get(c["case_id"], "") + ". " + c["title"]
    return titles


def banned_words() -> dict[str, str]:
    """{word: the one case whose titles hold it}: words found in exactly one case's titles."""
    seen: dict[str, set] = {}
    for cid, t in case_titles().items():
        for w in _words(t):
            seen.setdefault(w, set()).add(cid)
    return {w: next(iter(c)) for w, c in seen.items() if len(c) == 1}


# ---- the rules ------------------------------------------------------------------------------------------------
# Key: (tag, "short" | "long", "UP" | "DOWN"). Each rule: the trend in words, what it means, and its causes, each
# with its citation. Directions are checked against the CLAUDE.md sign list in the tests.
RULES: dict[tuple[str, str, str], dict] = {
    ("drum_level", "short", "DOWN"): {
        "trend": "drum level falling steadily",
        "meaning": "less water is entering the drum than leaves it as steam, or the reading is false",
        "causes": [
            ("feed water falling short (weak feed flow or a suction problem)", "Case 1 s5 H1; Case 16 s5.1"),
            ("a restricted feed route or a stuck feed control valve", "Case 1 s5 H2"),
            ("water leaving through a blowdown or drain valve that is not shut", "Case 1 s5 H3"),
            ("a water wall or economiser tube leak", "Case 1 s5 H4"),
            ("a falsely low level indication (transmitter or condensate pot)", "Case 1 s5 H5"),
        ],
        # NOT included: Case 1 s5 H6, "sudden load swing (load throw-on) causing shrink and a transient level dip".
        # It FAILS the CLAUDE.md sign check (load increase -> swell -> level RISES). Recorded in the build report.
    },
    ("drum_level", "short", "UP"): {
        "trend": "drum level rising steadily",
        "meaning": "more water is entering the drum than leaves it as steam, or the reading is false",
        "causes": [
            ("the level control over-feeding (a controller fault or poor tuning)", "Case 2 s5 H1"),
            ("a wrong steam flow signal to the level controller", "Case 2 s5 H2"),
            ("a feed control valve stuck in a high position or letting water by", "Case 2 s5 H3"),
            ("too much feeding by hand", "Case 2 s5 H4"),
            ("a falsely high level indication (a plugged or leaking reference leg)", "Case 2 s5 H5"),
        ],
        # NOT included: Case 5 s5.1 "drum level high-high trip from the pressure-induced swell" on load rejection.
        # It FAILS the CLAUDE.md sign check (load decrease -> shrink -> level FALLS). Recorded in the build report.
    },
    ("bed_temp_avg", "short", "UP"): {
        "trend": "bed temperature rising steadily",
        "meaning": "more energy is being released in the bed than is carried away",
        "causes": [
            ("richer coal (higher calorific value, lower ash)", "Case 7 s5 H1"),
            ("reduced primary or secondary air flow", "Case 7 s5 H2; Case 13 s5.1 (reduced effective primary air)"),
            ("a fuel and air mismatch after a change in output", "Case 7 s5 H3"),
            ("a faulty thermocouple reading high", "Case 7 s5 H4"),
            ("less cool solids returned to the bed", "Case 7 s5 H5"),
            ("bed quantity or bed height drifting low", "Case 7 s5 H6, H7"),
        ],
    },
    ("bed_temp_avg", "long", "UP"): {
        "trend": "bed temperature creeping up slowly at steady steam flow (output effect removed), no limit crossed",
        "meaning": "the bed's energy balance is shifting slowly",
        "causes": [
            ("richer coal (higher calorific value, lower ash)", "Case 7 s5 H1; Case 7 s6 (CV and PA flow explain a "
                                                               "general upward drift)"),
            ("a slow fall in primary or secondary air flow", "Case 7 s5 H2; Case 13 s5.1"),
            ("a drifting thermocouple", "Case 7 s5 H4"),
            ("less cool solids returned to the bed", "Case 7 s5 H5"),
            ("bed quantity or bed height drifting low", "Case 7 s5 H6, H7"),
        ],
        # Case 7 s5 H3 (a change in output) is left out: the fact says steady output and is output-normalised.
    },
    ("drum_pressure", "short", "DOWN"): {
        "trend": "drum pressure falling steadily",
        "meaning": "steam is leaving faster than the furnace makes it",
        "causes": [
            ("coal flow interrupted or reduced (hopper jamming, moist fines, a stopped coal drive)",
             "Case 6 s5 H1; Case 14 s5.1; Case 18 s5.1"),
            ("too little combustion or primary air", "Case 6 s5 H2"),
            ("an over-deep bed with poor fluidisation", "Case 6 s5 H3"),
            ("steam escaping through a release or dump valve that is not shut or is leaking", "Case 6 s5 H4"),
            ("a water wall or superheater tube leak", "Case 6 s5 H5"),
            ("a rise in steam demand or a fall in feed water temperature", "Case 6 s5 H6"),
            ("a faulty pressure reading", "Case 6 s5 H7"),
        ],
    },
    ("drum_pressure", "long", "DOWN"): {
        "trend": "drum pressure sagging slowly at steady steam flow, no limit crossed",
        "meaning": "the furnace is slowly falling behind the steam demand",
        "causes": [
            ("coal flow reduced (hopper jamming, moist fines, a slowing coal drive)", "Case 6 s5 H1"),
            ("too little combustion or primary air", "Case 6 s5 H2"),
            ("an over-deep bed with poor fluidisation", "Case 6 s5 H3"),
            ("steam escaping through a release or dump valve that is not shut or is leaking", "Case 6 s5 H4"),
            ("a water wall or superheater tube leak", "Case 6 s5 H5"),
            ("a fall in feed water temperature", "Case 6 s5 H6"),
            ("a faulty pressure reading", "Case 6 s5 H7"),
        ],
        # Case 6 s5 H6's "genuine load increase" is left out: the fact says steady output.
    },
    ("ms_temperature", "long", "UP"): {
        "trend": "main steam temperature creeping up slowly at steady steam flow, no limit crossed",
        "meaning": "more energy is reaching the superheater than the desuperheater removes",
        "causes": [
            ("more firing than the steam flow needs (for example after a fall in feed water temperature)",
             "Case 3 s5 H1"),
            ("too little desuperheating (limited capacity or a faulty desuperheater valve)", "Case 3 s5 H2"),
            ("too much combustion air shifting energy toward the superheater", "Case 3 s5 H3"),
            ("soot or slag on the water walls raising the gas temperature at the superheater",
             "Case 3 s5 H4; Case 12 s5 H6"),
            ("combustion moving upward in the furnace", "Case 3 s5 H5"),
            ("a faulty temperature reading", "Case 3 s5 H6"),
        ],
    },
}
TAG_WORDS = {"drum_level": "drum level", "bed_temp_avg": "bed temperature", "drum_pressure": "drum pressure",
             "ms_temperature": "main steam temperature"}

# A RATE fact line as l1_checks writes it (short: "<tag> <+x.xx> <unit> sustained N min (noise MAD m)";
# long: "<tag> DRIFTING[ (load-normalised)] <+x.xxx> <unit> over N min at steady load - no limit crossed").
_RATE = re.compile(r"^(\s*\d+\.\s+\[RATE/[A-Z]+\]\s+)(\w+)\s+(DRIFTING(?: \(load-normalised\))?\s+)?([+-])\d")


def sentence(key: tuple[str, str, str]) -> str:
    r = RULES[key]
    causes = [c for c, _ in r["causes"]]
    listed = ", ".join(causes[:-1]) + ", or " + causes[-1] if len(causes) > 1 else causes[0]
    return f"{r['trend']}: {r['meaning']}; consistent with {listed}"


def rate_key(line: str) -> tuple[str, str, str] | None:
    """(tag, short|long, UP|DOWN) of a RATE fact line, or None for any other line."""
    m = _RATE.match(line)
    if not m:
        return None
    return m.group(2), ("long" if m.group(3) else "short"), ("UP" if m.group(4) == "+" else "DOWN")


def rewrite_line(line: str) -> str:
    """The line with its description replaced by the rule sentence; the number and [RATE/SEV] tag are kept.
    A line that is not a RATE fact, or whose (tag, kind, direction) has no rule, is returned unchanged."""
    key = rate_key(line)
    if key is None or key not in RULES:
        return line
    return _RATE.match(line).group(1) + sentence(key)


def conclusion_form(prompt: str) -> str:
    """The prompt with every RATE fact line in its FACTS block rewritten; every other byte identical."""
    head, rest = prompt.split("FACTS:\n", 1)
    facts, tail = rest.split("\n\n", 1)
    return head + "FACTS:\n" + "\n".join(rewrite_line(ln) for ln in facts.split("\n")) + "\n\n" + tail


def has_rate(prompt: str) -> bool:
    facts = prompt.split("FACTS:\n", 1)[1].split("\n\n", 1)[0]
    return any(rate_key(ln) for ln in facts.split("\n"))


if __name__ == "__main__":
    bw = banned_words()
    print(f"{len(RULES)} rules; {len(bw)} banned title words")
    for k in RULES:
        s = sentence(k)
        hits = sorted(w for w in _words(s) if w in bw)
        print(f"\n{k}\n  {s}\n  banned words used: {hits or 'none'}; causes {len(RULES[k]['causes'])}, "
              f"all cited: {all(c for _, c in RULES[k]['causes'])}")
