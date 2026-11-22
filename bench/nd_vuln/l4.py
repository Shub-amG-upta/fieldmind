"""L4 (post hoc, code-based): partial-thread softmax tasks in HMX flash attention per call, by prompt length and thread count.
Assumptions (flagged): micro-batches of 512 rows; KV view padded to a multiple of 256; one softmax task per (KV head, Q block,
KV block) up to the causal diagonal; n_use = min(threads, ceil(rows * G / 64)) if >= 2 (flash-attn-ops.c:1576), G = 3."""
import math, subprocess, sys
P = sys.argv[1]
def solve(q, kv, nt):
    out = subprocess.run([P], input=f"{q} {kv} {nt}\n", capture_output=True, text=True).stdout.split()
    return int(out[0]), int(out[1])
def per_call(L, nt, G=3, kv_heads=8):
    tot = part = 0; done = 0; detail = []
    for rows in [512] * (L // 512) + ([L % 512] if L % 512 else []):
        if rows <= 4: done += rows; continue
        kv = math.ceil((done + rows) / 256) * 256
        Br, Bc = solve(rows, kv, nt)
        for qb in range(math.ceil(rows / Br)):
            r = min(Br, rows - qb * Br)
            q_end = done + qb * Br + r                       # causal: KV blocks needed up to this query row
            n_kv_blocks = math.ceil(min(q_end, kv) / Bc)
            cnt = math.ceil(r * G / 64)
            n_use = min(nt, cnt) if (nt > 1 and cnt >= 2) else 1
            tasks = kv_heads * n_kv_blocks
            tot += tasks
            if 1 < n_use < nt: part += tasks; detail.append((rows, Br, r, n_use))
        done += rows
    return tot, part, detail
agent = [630, 665, 671, 675, 677, 680, 706, 713, 719, 722, 725, 726, 732, 733, 737, 738, 741, 773, 815]
tep = [250, 500, 1000, 2000]
for nt in (3, 4, 6):
    print(f"--- {nt} threads")
    for name, Ls in (("agent", agent), ("TEP", tep)):
        rows = [(L, *per_call(L, nt)) for L in Ls]
        print(f"  {name}: " + "  ".join(f"{L}:{p}/{t}" for L, t, p, _ in rows))
    for L in (630, 722, 815, 1000, 2000):
        print("     detail", L, per_call(L, nt)[2][:3])
