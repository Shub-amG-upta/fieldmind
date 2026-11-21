import sys, math, collections, json, os
import numpy as np
from scipy.optimize import minimize
from scipy.stats import norm, spearmanr
from sklearn.linear_model import LogisticRegression
from sklearn.ensemble import HistGradientBoostingClassifier
from sklearn.isotonic import IsotonicRegression
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import *

# ---- token-level table: one row per (pair, position at risk) ----
R = []   # set, chip, thr, src, n, pos, gap_ref, event, pair_id
pid_counter = 0
for name, (folder, files, chip, thr) in SETS.items():
    for f in files:
        for src, ln, pn, ev in pairs_events(load(folder, f)):
            for (i, g, gb, d) in ev:
                R.append((name, chip, thr, str(src).split('_')[-1] if '_' in str(src) else str(src), ln, i, g if g is not None else np.nan, int(d), pid_counter))
            pid_counter += 1
A = np.array([(r[4], r[5], r[6], r[7], r[2], 1 if r[1]=='v79' else 0, r[8]) for r in R], dtype=float)
sets = np.array([r[0] for r in R]); srcs = np.array([r[3] for r in R])
n, pos, g, y, thr, v79, pair = A.T
g = np.where(np.isnan(g), np.nanmedian(g), g)
print(f"rows {len(y)}  events {int(y.sum())}  pairs {int(pair.max())+1}  sources {sorted(set(srcs))}")

def ll(p, yy):
    p = np.clip(p, 1e-9, 1-1e-9); return float(-np.mean(yy*np.log(p) + (1-yy)*np.log(1-p)))

# leave-one-source-out folds
folds = [(srcs != s, srcs == s) for s in sorted(set(srcs))]
X_feat = lambda m: np.column_stack([np.log(n[m]), np.log(g[m]+1e-3), g[m], pos[m], thr[m], v79[m], np.log(n[m])*v79[m], thr[m]*v79[m]])

def cv(model_fn):
    pred = np.zeros_like(y)
    for tr, te in folds:
        pred[te] = model_fn(tr, te)
    return pred

# M0: constant per set
def m0(tr, te):
    out = np.zeros(te.sum())
    for s in set(sets):
        k = sets[tr]==s; p = y[tr][k].mean() if k.any() else y[tr].mean()
        out[sets[te]==s] = p
    return out
# M1: per-set logistic in log n (power-law-like hazard)
def m1(tr, te):
    out = np.zeros(te.sum())
    for s in set(sets):
        k = sets[tr]==s; kk = sets[te]==s
        if not kk.any(): continue
        yy = y[tr][k]
        if yy.sum()==0: out[kk] = 1e-5; continue
        lr = LogisticRegression(C=10).fit(np.log(n[tr][k]).reshape(-1,1), yy)
        out[kk] = lr.predict_proba(np.log(n[te][kk]).reshape(-1,1))[:,1]
    return out
# M1b: per-set isotonic (monotone non-parametric) in log n
def m1b(tr, te):
    out = np.zeros(te.sum())
    for s in set(sets):
        k = sets[tr]==s; kk = sets[te]==s
        if not kk.any(): continue
        iso = IsotonicRegression(y_min=1e-5, y_max=1, out_of_bounds='clip').fit(np.log(n[tr][k]), y[tr][k])
        out[kk] = iso.predict(np.log(n[te][kk]))
    return out
# M2: mechanistic probit: q = 2r(1-r), r = Phi(-gap/sigma), log sigma = a_s + b_s log n (per set)
def m2_fit(mask):
    params = {}
    for s in set(sets):
        k = mask & (sets==s)
        if y[k].sum()==0: params[s] = None; continue
        def nll(th):
            sig = np.exp(th[0] + th[1]*np.log(n[k]))
            r = norm.cdf(-g[k]/sig); q = np.clip(2*r*(1-r), 1e-9, 1-1e-9)
            return -np.sum(y[k]*np.log(q) + (1-y[k])*np.log(1-q))
        res = minimize(nll, [-4.0, 0.3], method='Nelder-Mead', options={'maxiter':2000})
        params[s] = res.x
    return params
def m2_pred(params, mask):
    out = np.full(mask.sum(), 1e-6)
    for s, th in params.items():
        kk = sets[mask]==s
        if th is None or not kk.any(): continue
        sig = np.exp(th[0] + th[1]*np.log(n[mask][kk]))
        r = norm.cdf(-g[mask][kk]/sig); out[kk] = 2*r*(1-r)
    return out
def m2(tr, te): return m2_pred(m2_fit(tr), te)
# M3: pooled logistic regression on features
def m3(tr, te):
    lr = LogisticRegression(C=1.0, max_iter=3000).fit(X_feat(tr), y[tr]); return lr.predict_proba(X_feat(te))[:,1]
# M4: gradient boosting
def m4(tr, te):
    gb = HistGradientBoostingClassifier(max_iter=200, learning_rate=0.05, max_depth=4, min_samples_leaf=50, l2_regularization=1.0, early_stopping=False, random_state=0)
    gb.fit(X_feat(tr), y[tr]); return gb.predict_proba(X_feat(te))[:,1]

results = {}
preds = {}
for name, fn in [('M0 constant', m0), ('M1 logit(log n)', m1), ('M1b isotonic', m1b), ('M2 mechanistic', m2), ('M3 logistic feats', m3), ('M4 boosted trees', m4)]:
    p = cv(fn); preds[name] = p
    # pair-level: P(diverge in pair) = 1 - prod(1-h_i) over the pair's risk positions; observed = any event
    pp = collections.defaultdict(lambda: [1.0, 0])
    for pi, hi, yi in zip(pair, p, y):
        c = pp[pi]; c[0] *= (1-hi); c[1] = max(c[1], yi)
    P = np.array([1-v[0] for v in pp.values()]); O = np.array([v[1] for v in pp.values()])
    # cell-level calibration (set, length)
    cells = collections.defaultdict(lambda: [0.0, 0.0, 0])
    pair_set = {}; pair_n = {}
    for pi, s, nn in zip(pair, sets, n): pair_set[pi] = s; pair_n[pi] = nn
    for (pi, v) in pp.items():
        c = cells[(pair_set[pi], pair_n[pi])]; c[0] += 1-v[0]; c[1] += v[1]; c[2] += 1
    cp = np.array([c[0]/c[2] for c in cells.values()]); co = np.array([c[1]/c[2] for c in cells.values()])
    results[name] = {'token_logloss': round(ll(p, y), 5), 'pair_brier': round(float(np.mean((P-O)**2)), 5),
                     'cell_MAE': round(float(np.mean(np.abs(cp-co))), 4), 'cell_spearman': round(float(spearmanr(cp, co).correlation), 3)}
print(json.dumps(results, indent=1))
full_m2 = m2_fit(np.ones_like(y, dtype=bool))
print('M2 fitted per set: sigma(n) = exp(a + b log n):', {s: (None if th is None else [round(float(t),3) for t in th]) for s, th in full_m2.items()})
for s, th in full_m2.items():
    if th is not None: print(f"  {s}: sigma at n=100 {math.exp(th[0]+th[1]*math.log(100)):.4f}, n=1000 {math.exp(th[0]+th[1]*math.log(1000)):.4f}, n=2500 {math.exp(th[0]+th[1]*math.log(2500)):.4f} nats")
lr_full = LogisticRegression(C=1.0, max_iter=3000).fit(X_feat(np.ones_like(y, dtype=bool)), y)
print('M3 coefficients [log n, log gap, gap, pos, threads, v79, log n*v79, thr*v79]:', [round(float(c),3) for c in lr_full.coef_[0]], 'intercept', round(float(lr_full.intercept_[0]),3))
np.save(os.environ.get('ND_OUT', '/tmp')+'/m2params.npy', np.array([json.dumps({s: (None if th is None else [float(t) for t in th]) for s, th in full_m2.items()})]))
