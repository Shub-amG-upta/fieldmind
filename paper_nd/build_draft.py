"""Build the paper draft (HTML -> PDF) from the section files in paper_nd/ (stdlib only).

    python paper_nd/build_draft.py <out.html>
then render: Edge --headless=new --print-to-pdf=<out.pdf> file://<out.html>

Markdown subset: # / ## headings, | tables |, - bullets (2-space nesting), 1. lists, **bold**, `code`, paragraphs.
The abstract is the v4.1 body of 00_abstract.md, word for word. Section headings drop their "(DRAFT ...)" notes.
"""
from __future__ import annotations

import html
import re
import sys
from pathlib import Path

D = Path(__file__).resolve().parent
SECTIONS = ["01_intro.md", "02_background.md", "03_setup.md", "04_how_often.md", "05_why.md", "06_how_far.md",
            "07_advice.md", "08_limits.md"]


def inline(t: str) -> str:
    t = re.sub(r"\s*\((?:task )?1[01]\.\d+[a-z]?\)", "", t)        # internal task numbers stay in the repo, not in the paper
    t = html.escape(t, quote=False)
    t = re.sub(r"`([^`]+)`", r"<code>\1</code>", t)
    t = re.sub(r"\*\*(.+?)\*\*", r"<b>\1</b>", t)
    t = re.sub(r"\[PENDING([^\]]*)\]", r'<span class="pend">[PENDING\1]</span>', t)
    return t


def md(text: str) -> str:
    out, para, lists = [], [], []          # lists: stack of (indent, tag)
    lines = text.splitlines()

    def flush_para():
        if para:
            out.append("<p>" + inline(" ".join(x.strip() for x in para)) + "</p>"); para.clear()

    def close_lists(to=-1):
        while lists and lists[-1][0] > to:
            out.append(f"</li></{lists.pop()[1]}>")

    i = 0
    while i < len(lines):
        ln = lines[i]
        s = ln.strip()
        if not s:
            flush_para(); i += 1; continue
        m = re.match(r"^(#{1,3}) (.*)$", s)
        if m and not ln.startswith(" "):
            flush_para(); close_lists()
            title = re.sub(r"\s*\((DRAFT|draft)[^)]*\)\s*$", "", m.group(2))
            out.append(f"<h{len(m.group(1)) + 1}>{inline(title)}</h{len(m.group(1)) + 1}>"); i += 1; continue
        if s.startswith("|"):
            flush_para(); close_lists()
            rows = []
            while i < len(lines) and lines[i].strip().startswith("|"):
                rows.append([c.strip() for c in lines[i].strip().strip("|").split("|")]); i += 1
            head, body = rows[0], [r for r in rows[1:] if not all(re.fullmatch(r":?-{2,}:?", c or "--") for c in r)]
            cls = ' class="wide"' if len(head) >= 5 or max(len(c) for r in body for c in r) > 160 else ""
            out.append(f"<table{cls}><tr>" + "".join(f"<th>{inline(c)}</th>" for c in head) + "</tr>"
                       + "".join("<tr>" + "".join(f"<td>{inline(c)}</td>" for c in r) + "</tr>" for r in body) + "</table>")
            continue
        m = re.match(r"^(\s*)(- |\d+\. )(.*)$", ln)
        if m:
            flush_para()
            ind = len(m.group(1)); tag = "ul" if m.group(2) == "- " else "ol"
            if lists and ind < lists[-1][0]:
                close_lists(ind)
            if not lists or ind > lists[-1][0]:
                out.append(f"<{tag}><li>"); lists.append((ind, tag))
            else:
                out.append("</li><li>")
            item = [m.group(3)]; i += 1
            while i < len(lines) and lines[i].strip() and not re.match(r"^\s*(- |\d+\. |\|)", lines[i]) \
                    and len(lines[i]) - len(lines[i].lstrip()) > ind:
                item.append(lines[i].strip()); i += 1
            out.append(inline(" ".join(item))); continue
        if lists and len(ln) - len(ln.lstrip()) > 0:
            out.append(" " + inline(s)); i += 1; continue
        close_lists(); para.append(ln); i += 1
    flush_para(); close_lists()
    return "\n".join(out)


def abstract() -> str:
    s = (D / "00_abstract.md").read_text()
    body = s.split("Agents built on small", 1)[1].split("**What changed", 1)[0]
    return "<p>" + inline(" ".join(("Agents built on small" + body).split())) + "</p>"


FIG = """<div class="fig"><svg viewBox="0 0 330 150" width="100%" role="img" aria-label="Share of calls whose reply text changes under the same stress, by runtime and chip">
<style>.l{font:7px Helvetica,Arial,sans-serif;fill:#222}.v{font:bold 7px Helvetica,Arial,sans-serif;fill:#222}.ax{stroke:#999;stroke-width:0.5}</style>
<line class="ax" x1="128" y1="4" x2="128" y2="146"/>
<text class="l" x="124" y="12" text-anchor="end">llama.cpp, 8 Elite (v79)</text><rect x="128" y="5" width="152.5" height="9" fill="#1f5fae" rx="2"/><text class="v" x="284" y="12">30.5 %</text>
<text class="l" x="124" y="26" text-anchor="end">llama.cpp, 8 Gen 3 (v75)</text><rect x="128" y="19" width="70.5" height="9" fill="#1f5fae" rx="2"/><text class="v" x="202" y="26">14.1 %</text>
<text class="l" x="124" y="40" text-anchor="end">llama.cpp, 8 Gen 2 (v73)</text><rect x="128" y="33" width="1.5" height="9" fill="#1f5fae"/><text class="v" x="133" y="40">0.3 %</text>
<text class="l" x="124" y="54" text-anchor="end">Genie, 8 Elite (hot)</text><rect x="128" y="47" width="21" height="9" fill="#1f5fae" rx="2"/><text class="v" x="153" y="54">≈ 4 %</text>
<text class="l" x="124" y="68" text-anchor="end">LiteRT, 8 Gen 3 (2 processes)</text><rect x="128" y="61" width="17.5" height="9" fill="#1f5fae" rx="2"/><text class="v" x="149" y="68">3.5 %</text>
<text class="l" x="124" y="82" text-anchor="end">LiteRT, 8 Elite (2 processes)</text><rect x="128" y="75" width="15" height="9" fill="#1f5fae" rx="2"/><text class="v" x="147" y="82">3.0 %</text>
<text class="l" x="124" y="96" text-anchor="end">board CPU and GPU, Mac Metal</text><text class="v" x="131" y="96">0</text>
<text class="l" x="124" y="110" text-anchor="end">Apple Neural Engine</text><text class="v" x="131" y="110">0 of 8,072</text>
<text class="l" x="124" y="124" text-anchor="end">Intel NPU (incl. 101 °C)</text><text class="v" x="131" y="124">0 of 3,900</text>
<text class="l" x="124" y="138" text-anchor="end">llama.cpp with the fix</text><text class="v" x="131" y="138">0</text>
</svg><div class="cap"><b>Figure 1.</b> Share of calls whose reply text differs from the prompt's usual reply under each runtime's hardest
stress (ST-1: 12 long prompts, 300 calls back to back; LiteRT: its very-hard tier). Qualcomm NPU runtimes in blue; every other path
repeats exactly.</div></div>"""

CONCLUSION = """# 9 Conclusion
Greedy decoding on today's phone NPUs is not a function of the prompt. On three Snapdragon generations, three runtimes change
answers under conditions a phone meets in normal use, silently, while CPUs, GPUs and two other vendors' NPUs repeat exactly. In
llama.cpp the cause is a data race around the HMX matrix unit, located mainly at the hand-off of dequantized weights, and a
one-line change removes it at 6–10 % cost while returning the model's own answer bit for bit. Until runtimes guarantee repeatable
answers, benchmarks on phone NPUs should report spread over repeated passes, and agents should let checked, deterministic layers
own their decisions. We release the stress protocol and the phone checker so that any device can be tested in a day.
"""

REFS = """# References (draft)
- Atil, B. et al. 2024. LLM stability: a detailed analysis with some surprises. arXiv 2408.04667. [to verify the title before submission]
- Cai, et al. 2026. Is your NPU ready for LLMs? arXiv 2607.05475.
- Thinking Machines Lab. 2025. Defeating nondeterminism in LLM inference. Blog post.
- Yuan, et al. 2025. NeurIPS 2025. arXiv 2506.09501.
- llama.cpp (ggml-org). Issue #26759 and PR #27042 (HMX fused attention); PR #29977 and PR #30067 (v81 logits, DMA copies). github.com/ggml-org/llama.cpp.
"""

CSS = """@page { size: A4; margin: 9mm 10mm; }
* { box-sizing: border-box; }
body { font-family: Helvetica, Arial, sans-serif; font-size: 7.4pt; line-height: 1.3; color: #111; margin: 0; background: #fff; }
h1 { font-size: 14pt; margin: 0 0 1mm 0; }
.sub { color: #555; font-size: 7.3pt; margin-bottom: 2mm; }
.idea { background: #eaf2fb; border-left: 2.2pt solid #1f5fae; padding: 1.6mm 2.4mm; margin: 0 0 2.4mm 0; }
.cols { column-count: 2; column-gap: 5mm; column-fill: balance; }
h2 { break-after: avoid; break-inside: avoid; font-size: 9.6pt; margin: 2.6mm 0 1.1mm 0; padding-bottom: 0.4mm; border-bottom: 1pt solid #1f5fae; }
h3 { break-after: avoid; font-size: 8pt; margin: 1.8mm 0 0.6mm 0; color: #1f5fae; }
h4 { break-after: avoid; font-size: 7.6pt; margin: 1.4mm 0 0.4mm 0; }
p { margin: 0 0 1.1mm 0; text-align: left; }
ul, ol { margin: 0 0 1.1mm 0; padding-left: 3.6mm; }
li { margin: 0 0 0.4mm 0; break-inside: avoid; }
table { border-collapse: collapse; width: 100%; margin: 0.6mm 0 1.6mm 0; font-size: 6.9pt; break-inside: avoid; }
table.wide { column-span: all; }
th, td { border: 0.4pt solid #bbb; padding: 0.6mm 1mm; vertical-align: top; text-align: left; }
th { background: #f0f0f0; }
code { font-family: Menlo, monospace; font-size: 6.6pt; }
.pend { color: #b3261e; font-weight: bold; }
.fig { margin: 0.8mm 0 1.6mm 0; break-inside: avoid; }
.cap { font-size: 6.8pt; color: #444; margin-top: 0.4mm; }"""


def build() -> str:
    parts = []
    for f in SECTIONS:
        h = md((D / f).read_text())
        if f == "04_how_often.md":
            h = h.replace("<h3>4.4 Other runtimes on the same NPU</h3>", FIG + "\n<h3>4.4 Other runtimes on the same NPU</h3>", 1)
        parts.append(h)
    parts += [md(CONCLUSION), md(REFS)]
    return f"""<!doctype html><html lang="en"><head><meta charset="utf-8"><title>Paper draft v2</title><style>{CSS}</style></head><body>
<h1>Same Prompt, Different Answer, Hotter Chip: Silent Run-to-Run Variation of LLMs on Phone NPUs</h1>
<div class="sub">Gagan Adithya Reddy and Shubham Gupta (affiliation to be added) · <b>Draft v2, 22 Nov 2026</b>, built from <code>paper_nd/</code> ·
results through M9-S137 · <span class="pend">[PENDING]</span> marks runs still running · source tags (M9-…, ST-…) name registered runs in the
repository · all plant data synthetic</div>
<div class="idea"><b>Abstract.</b> {abstract()[3:-4]}</div>
<div class="cols">{"".join(parts)}</div></body></html>"""


if __name__ == "__main__":
    Path(sys.argv[1]).write_text(build())
    print("wrote", sys.argv[1])
