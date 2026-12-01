"""Build two paper variants from paper.tex (S, 1 Dec). Every replacement must match exactly once."""
import sys
SRC = sys.argv[1]
base = open(SRC).read()

def rep(s, a, b):
    n = s.count(a)
    assert n == 1, f"anchor found {n} times: {a[:70]!r}"
    return s.replace(a, b)

# ---------------- common to both drafts (results from 30 Nov - 1 Dec) ----------------
def common(s):
    s = rep(s, "\\emph{stress protocol} ST-1: 12 prompts (6 sources $\\times$ 1,400 and 2,500 tokens, sent as saved token ids) called 300 times back\nto back in one server session;",
        "\\emph{stress protocol} ST-1: 12 prompts (6 sources $\\times$ 1,400 and 2,500 tokens, sent as saved token ids) called 300 times back\nto back in one server session. The six sources share their first 2,196 tokens, so the set holds 7 distinct prompts (the six 1,400-token prompts are one text) and the Genie version 2; counts ``of 12'' below count prompt ids, and the distinct count is given where it matters. On the 8 Gen 3 and the 8 Elite all 7 distinct prompts varied at the default (285 and 265 of 300 calls);")
    s = rep(s, "calls of two Genie processes that overlapped in time changed their reply on 140 of 144, against 1 of 144 for the same calls run one\nafter another (M9-G1b, $p = 2 \\times 10^{-76}$).",
        "calls of two Genie processes that overlapped in time changed their reply on 140 of 144, against 1 of 144 for the same calls run one\nafter another (M9-G1b, $p = 2 \\times 10^{-76}$). That run repeated one prompt; on six distinct prompts the registered repeat reads the same, 140 of 142 against 0 of 144, with every prompt changing in 23--24 of its 23--24 overlapping calls (M9-S213r). Qualcomm has since replaced Genie with GenieX (v0.12.0, QAIRT 2.51): on the same night and board, overlapping calls changed 131 of 144 on the old Genie and 0 of 144 on GenieX (M9-S212r); on the six distinct prompts the same night, 142 of 144 on the old Genie against 0 of 142 on GenieX (M9-S219). GenieX is not fully repeatable either: one of its 143 sequential calls changed. Whether GenieX still varies when hot is not yet known: its back-to-back arm never reached the 85\\,\\textdegree C at which the old Genie varied (M9-S222 registered).")
    s = rep(s, "process held both hot (0 of 598, up to 104\\,\\textdegree C) and cool (0 of 598), while two processes from a cool start varied (65 and 49\nof 598 on the 8 Gen 3; 16 and 14 on the 8 Elite). Table~\\ref{tab:litert} gives the tiers.",
        "process held both hot (0 of 598, up to 104\\,\\textdegree C) and cool (0 of 598), while two processes from a cool start varied (65 and 49\nof 598 on the 8 Gen 3; 16 and 14 on the 8 Elite). Table~\\ref{tab:litert} gives the tiers. The newest LiteRT stack (LiteRT-LM 0.20.0, dispatch 2.4.1, QNN 2.52) still varies with two processes on the 8 Gen 3 (5 of 1,196 calls, with each block started at $\\le$ 50\\,\\textdegree C; M9-S211c), and holds with one (0 of 598). The cause sits in Qualcomm's layer, not in LiteRT: on a MediaTek Dimensity 9500 phone (vivo X300) the same model family, compiled by Google for that NPU, held in every tier, two processes included (0 of 1,196; M9-S123), and with three processes at once (0 of 1,794; M9-S215).")
    s = rep(s, "apply there: several apps sharing it, pause and resume, short and long prompts, Low Power Mode) and Intel's NPU (0 of 3,900, including a median\n101\\,\\textdegree C and two processes) never varied.",
        "apply there: several apps sharing it, pause and resume, short and long prompts, Low Power Mode), Intel's NPU (0 of 3,900, including a median\n101\\,\\textdegree C and two processes), MediaTek's NPU under LiteRT (0 of 4,484 counted calls, above) and AMD's XDNA~2 NPU under FastFlowLM with one process (0 of 1,100 across two fresh sessions and a 660-call session; Llama 3.2 3B; ST-1amd2) never varied. On the AMD NPU two processes do not vary but fail: every call timed out in the NPU's command queue (61 of 61).")
    s = rep(s, "Which prompts are affected, and why, is not tested. We disable both.",
        "Every one of these changes is a near tie: a cached copy re-evaluates only the prompt's last token, alone (300 of 300 warm evaluations), where the uncached copy evaluates it inside a batch of 231--743 tokens, and at the first differing token the cached choice sat 0.0006--0.092 nats below the uncached one, always within its top 20 (20 prompts; M9-S220, registered). The board's CPU does the same: there the cached copy changed the reply on 10 of 20 prompts, each time repeatably (M9-S220). So this is not the NPU race: on both backends the cached copy evaluates the last token in a different batch shape, which deterministically tips near ties, the batch-shape dependence known from GPUs~\\cite{tm2025}. It changes the answer but not run to run. We disable both.")
    s = rep(s, "vivo X300, Pixel & Dimensity 9500; Tensor & \\pending{30 Nov} \\\\",
        "vivo X300 (V2515) & MediaTek Dimensity 9500 (MT6993) & MediaTek NPU (LiteRT) \\\\\nAMD lab mini-PC & Ryzen AI 9 HX 470 & AMD XDNA~2 NPU (FastFlowLM) \\\\")
    s = rep(s, "so far are Apple's and Intel's, which run their own software stacks; MediaTek and Google Tensor phones are \\pending{30 Nov}. Apple",
        "are Apple's, Intel's, MediaTek's and AMD's, one device each; a Google Tensor phone was not run. Apple")
    return s

# ---------------- draft A: the newest llama.cpp release removes it ----------------
def draft_a(s):
    s = rep(s, "\\input{full/abstract_final_26nov.tex}", "\\input{full/abstract_draftA_upstream.tex}")
    s = rep(s, "\\item \\textbf{Fix.} A one-line fix that removes it on all three chips at 1.06--1.10$\\times$, returns the model's own answer bit for bit, and holds under CPU load, sampling, long prompts, heat, models from 1B to 8B and a second NPU process (\\S\\ref{sec:fix}). Genie and LiteRT are closed binaries: we report their triggers but could not fix them.",
        "\\item \\textbf{Fix, and confirmation upstream.} A one-line fix that removes it on all three chips at 1.06--1.10$\\times$, returns the model's own answer bit for bit, and holds under CPU load, sampling, long prompts, heat, models from 1B to 8B and a second NPU process, on every llama.cpp build up to the 17 Nov master. Upstream's rewrite of this backend (pull request \\#32582, merged 25 Nov) removes the variation in our tests of release b12855 on the 8 Gen 3, while the 11 Nov master still varies on the same board and day; the rewrite replaced the multiply our analysis implicates (\\S\\ref{sec:fix}). Genie and LiteRT are closed binaries: we report their triggers but could not fix them; GenieX, Genie's successor, no longer shows the overlap effect on six distinct prompts (one sequential call still changed; heat untested), and the newest LiteRT still varies with two processes.")
    s = rep(s, "the newest llama.cpp master, under CPU load at 108\\,\\textdegree C", "the 17 Nov llama.cpp master, under CPU load at 108\\,\\textdegree C")
    s = rep(s, "\\label{sec:fix}\n",
        "\\label{sec:fix}\n\\textbf{Upstream status.} The current llama.cpp release no longer shows the variation in our tests. On the 8 Gen 3, release b12855 (30 Nov, master 9a278b02b, no patches) repeated every answer: 0 of 20 agent prompts varied in two passes (M9-S209b), 0 of 60 new prompts (M9-S209e), and 0 of 600 calls under the ST-1 stress, at 1.91\\,s per call against 3.68\\,s for our pinned build and 3.56\\,s with our fix (M9-S209g). The same board on the same day still varied with the 11 Nov master on 20 of 20 prompts (bit-identical share 0.0017 and 0.000, M9-S209f), so the change is in the code. On the 8 Elite one prompt varied in one of four passes (M9-S209, M9-S209c); a 60-prompt run there was lost to USB drops. The release includes the backend rewrite of pull request \\#32582, which replaced the HMX matrix multiply whose hand-offs our analysis implicates; which of its commits removed the race is under test (M9-S221). No upstream issue names the race. Our fix therefore matters for the builds already in use: every release we tested up to 17 Nov varies, and apps ship pinned versions.\n\n")
    s = rep(s, "An open upstream rewrite of the backend (llama.cpp pull request \\#32582~\\cite{llamacpp}) replaces the HMX queue, the work queue and\nthe HMX matrix-multiply kernels. We tested a build of it with the same screen on two chips (8 Gen 3 and 8 Elite): it reduces the variation but does not remove it.",
        "An upstream rewrite of the backend (llama.cpp pull request \\#32582~\\cite{llamacpp}, merged 25 Nov) replaces the HMX queue, the work queue and\nthe HMX matrix-multiply kernels. Before its merge we tested a build of it with the same screen on two chips (8 Gen 3 and 8 Elite): it reduced the variation but did not remove it; the merged release b12855 removes it on the 8 Gen 3 (\\S\\ref{sec:fix}, Upstream status).")
    return s

# ---------------- draft B: llama.cpp builds up to 17 Nov only ----------------
def draft_b(s):
    s = rep(s, "\\label{sec:fix}\n",
        "\\label{sec:fix}\n\\textbf{Builds covered.} Every llama.cpp result in this paper uses our pinned release (b11371, 3 Oct) or upstream masters up to 17 Nov (a49db739f), the newest build we tested; all of them vary at the default settings. We make no claim about later builds.\n\n")
    s = rep(s, "the newest llama.cpp master, under CPU load at 108\\,\\textdegree C", "the 17 Nov llama.cpp master, under CPU load at 108\\,\\textdegree C")
    s = rep(s, "An open upstream rewrite of the backend (llama.cpp pull request \\#32582~\\cite{llamacpp}) replaces the HMX queue, the work queue and\nthe HMX matrix-multiply kernels. We tested a build of it with the same screen on two chips (8 Gen 3 and 8 Elite): it reduces the variation but does not remove it.",
        "An upstream rewrite of the backend (llama.cpp pull request \\#32582~\\cite{llamacpp}) replaces the HMX queue, the work queue and\nthe HMX matrix-multiply kernels. We tested a build of it, before its merge on 25 Nov, with the same screen on two chips (8 Gen 3 and 8 Elite): it reduced the variation but did not remove it.")
    return s

c = common(base)
open(sys.argv[2], "w").write(draft_a(c))
open(sys.argv[3], "w").write(draft_b(c))
print("ok")
