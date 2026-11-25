"""Sprint T1 -- lineage-composition extrapolation on top of the frozen T1-DN recipe (harness_v16 lanes, unedited).

build_fit()      : exact mirror of lanes.t1_transport.build_T1 up to and including Fit (depth-neutral thinning of prev with
                   rng(seed+2000), depth_quantile 1 -> full donor pool). Verified bit-identical X/obs against build_T1.
to_adata()       : exact mirror of build_T1's output assembly (log transform, panel var, obs celltype/donor_index, uns).
emit_baseline()  : fit.compose('lswot', h) + fit.emit(...) = T1-DN analogue.
emit_targeted()  : SAME transport/emit; only the per-type target share changes:
                   1) per-state type mix F[c,t] (donor-pool labels, via vemodel.build_plan as emit uses it);
                   2) state share reweighted share'_c = share_c * sum_t F[c,t] r_t, r_t = target_t / q_t, q = share @ F;
                   3) fit.emit(share', n = over*n) (unchanged emit), then per type t select exactly n_t cells without replacement,
                      weighted by share_c/share'_c so that the within-type state distribution equals share_c*F[c,t]*r_t.
Composition rules (two-stage, prev -> donor): V1 type-level log-ratio, V2 family-level, V3 geometric blend, ORACLE.
Labels differ between stages (E8.5 / E9.5 / E10.5 vocabularies), so type-level matching across stages is by label name and
the only common vocabulary is lanes.t1_transport.FAMILY.
"""
from __future__ import annotations
import os, sys, json, hashlib, numpy as np, pandas as pd, scipy.sparse as sp, anndata as ad
HERE = os.path.dirname(os.path.abspath(__file__)); WS = os.path.abspath(os.path.join(HERE, ".."))
HV = os.path.join(WS, "harness_v16"); sys.path.insert(0, HV)
from lanes import t1_transport as L
import t1v6, data6, vemodel

FAMILY = L.FAMILY
PSEUDO = 0.005          # V1/V2 pseudo-count (share units) added to prev and donor shares; fixed a priori, not tuned
AR = os.path.join(WS)   # ar_ws mirrors agent_run (symlinks)
PATHS = json.load(open(os.path.join(HV, "paths.json")))
NPZ = {"E85": f"{AR}/cache/E8.5_counts.npz", "E95": f"{AR}/cache/E9.5_counts.npz", "E105": f"{AR}/cache_v15/counts/E10.5_counts.npz"}

def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): h.update(b)
    return h.hexdigest()

def load(stage):
    return L.load_counts(PATHS[stage], NPZ[stage])

def panel(path):
    return [l.strip() for l in open(path) if l.strip()]

def fam(labels):
    return np.array([FAMILY.get(str(l), str(l)) for l in labels])

# ------------------------------------------------------------------ mirror of build_T1
def build_fit(C_prev, C_donor, lab_prev, lab_donor, genes, seed=7, depth_neutral=True):
    lab_prev = np.asarray(lab_prev).astype(str); lab_donor = np.asarray(lab_donor).astype(str)
    depth_ratio = None
    if depth_neutral:
        mp, md = float(np.median(np.asarray(C_prev.sum(1)).ravel())), float(np.median(np.asarray(C_donor.sum(1)).ravel()))
        depth_ratio = md / mp
        if depth_ratio < 1.0: C_prev = t1v6.depth_transform(sp.csr_matrix(C_prev), depth_ratio, np.random.default_rng(seed + 2000))
    pool = L.depth_pool(C_donor, lab_donor, 1.0); Cd, ld = C_donor[pool], lab_donor[pool]
    fit = t1v6.Fit(C_prev, Cd, lab_prev, ld, np.array(genes), family_map=FAMILY, rate=t1v6.RATE_CHALLENGE, seed=0)
    return dict(fit=fit, pool=pool, lab_donor=lab_donor, ld=ld, genes=list(genes), seed=seed, depth_ratio=depth_ratio,
                depth_neutral=depth_neutral)

def to_adata(F, Ce, donors, n_cells, lam=1.0, h=1.0, extra_uns=None):
    X = data6.to_log(Ce)
    o = ad.AnnData(X=sp.csr_matrix(X, dtype=np.float32), var=pd.DataFrame(index=pd.Index(F["genes"])))
    o.obs["celltype"] = pd.Categorical(F["lab_donor"][donors]); o.obs["donor_index"] = donors
    o.obs.index = [f"pred_{i:05d}" for i in range(o.n_obs)]
    dr = F["depth_ratio"]
    o.uns["t1_build"] = dict(lam=float(lam), h=float(h), kappa=1.0, n_cells=int(n_cells), seed=int(F["seed"]), depth_quantile=1.0,
                             transport=True, depth_neutral=bool(F["depth_neutral"]), depth_ratio=(float(dr) if dr is not None else None))
    if extra_uns: o.uns["t1_comp"] = extra_uns
    return o

def lswot_share(F, h=1.0):
    return F["fit"].compose("lswot", h=h)

def emit_baseline(F, n=5000, lam=1.0, h=1.0, seed=None):
    seed = F["seed"] if seed is None else seed
    share = lswot_share(F, h)
    Ce, me = F["fit"].emit(share, lam=lam, h=h, n=n, seed=seed); donors = F["pool"][me["donor"]]
    return to_adata(F, Ce, donors, n, lam, h)

# ------------------------------------------------------------------ type bookkeeping
def type_mix(F):
    """F[c, t]: label mix of the donor cells that emit() draws for target state c (plan of build_plan, share-independent)."""
    fit = F["fit"]; types = np.unique(F["ld"]); ti = {t: i for i, t in enumerate(types)}
    K = fit.K; T = len(types)
    D = np.zeros((K, T))                                  # label mix of donor pool of each state
    for c in range(K):
        ix = np.where(fit.s1 == c)[0]
        if len(ix): D[c] = np.bincount([ti[t] for t in F["ld"][ix]], minlength=T) / len(ix)
    plan = vemodel.build_plan(np.ones(K), fit.avail, fit.ss.centroids_, knn=4)
    M = np.zeros((K, T)); w = np.zeros(K)
    for c, d, f in plan: M[c] += f * D[d]; w[c] += f
    M = M / np.maximum(w, 1e-300)[:, None]
    return types, M

def expected_types(share, M):
    q = share @ M; return q / q.sum()

def largest_remainder(p, n):
    p = np.asarray(p, float) / np.sum(p); c = np.floor(p * n).astype(int)
    while c.sum() < n: c[np.argmax(p * n - c)] += 1
    return c

def emit_targeted(F, target_types, n=5000, lam=1.0, h=1.0, over=3.0, seed=None, label=""):
    """target_types: dict type -> share over the donor-stage vocabulary (renormalised)."""
    seed = F["seed"] if seed is None else seed
    fit = F["fit"]; types, M = type_mix(F)
    share = lswot_share(F, h)
    tgt = np.array([float(target_types.get(t, 0.0)) for t in types]); tgt = tgt / tgt.sum()
    q = expected_types(share, M)
    r = np.where(q > 0, tgt / np.maximum(q, 1e-300), 0.0)
    share2 = share * (M @ r)
    share2 = share2 / share2.sum()
    need = largest_remainder(tgt, n)
    for attempt in range(4):
        N = int(np.ceil(over * n))
        Ce, me = fit.emit(share2, lam=lam, h=h, n=N, seed=seed)
        lab = F["ld"][me["donor"]]; st = me["state"]
        wt = share[st] / np.maximum(share2[st], 1e-300)
        have = {t: int((lab == t).sum()) for t in types}
        short = {t: (int(k), have[t]) for t, k in zip(types, need) if k > have[t]}
        if not short: break
        over *= 2
    if short: raise RuntimeError(f"{label}: insufficient emitted cells {short}")
    rng = np.random.default_rng(seed + 5000)
    sel = []
    for t, k in zip(types, need):
        if k == 0: continue
        ix = np.where(lab == t)[0]; p = wt[ix] / wt[ix].sum()
        sel.append(rng.choice(ix, k, replace=False, p=p))
    sel = np.sort(np.concatenate(sel))
    donors = F["pool"][me["donor"][sel]]
    info = dict(variant=label, over=float(over), n_emitted=int(N), seed_select=int(seed + 5000))
    return to_adata(F, Ce[sel], donors, n, lam, h, extra_uns=info)

# ------------------------------------------------------------------ composition rules
def shares(labels):
    s = pd.Series(np.asarray(labels).astype(str)).value_counts(normalize=True); return s.to_dict()

def renorm(d):
    z = sum(v for v in d.values()); return {k: v / z for k, v in d.items() if v > 0}

def V1(p_prev, p_donor, g, c=PSEUDO):
    """share_next(t) ~ p_d(t) * ((p_d(t)+c) / (p_p(t)+c))^g, types matched by label name."""
    return renorm({t: pd_ * ((pd_ + c) / (p_prev.get(t, 0.0) + c)) ** g for t, pd_ in p_donor.items()})

def family_shares(p):
    out = {}
    for t, v in p.items(): out[FAMILY.get(t, t)] = out.get(FAMILY.get(t, t), 0.0) + v
    return out

def split_family(fam_target, within):
    """Distribute family-level shares to types by the within-family proportions in `within` (type -> share)."""
    wf = family_shares(within); out = {}
    for t, v in within.items():
        f = FAMILY.get(t, t)
        if wf.get(f, 0) > 0 and fam_target.get(f, 0) > 0: out[t] = fam_target[f] * v / wf[f]
    return renorm(out)

def V2(p_prev, p_donor, g, c=PSEUDO):
    Pp, Pd = family_shares(p_prev), family_shares(p_donor)
    Ft = renorm({f: v * ((v + c) / (Pp.get(f, 0.0) + c)) ** g for f, v in Pd.items()})
    return split_family(Ft, p_donor)

def V3(lsw, v1):
    keys = set(lsw) & set(v1)
    return renorm({t: float(np.sqrt(lsw[t] * v1[t])) for t in keys})

def oracle(p_true_target, lsw):
    """True target composition at family level; within-family split as in the T1-DN analogue's own (lswot) emission."""
    return split_family(family_shares(p_true_target), lsw)

def lswot_type_share(F, h=1.0):
    types, M = type_mix(F); q = expected_types(lswot_share(F, h), M)
    return {t: float(v) for t, v in zip(types, q) if v > 0}

def tv(a, b):
    k = set(a) | set(b); return 0.5 * sum(abs(a.get(x, 0.0) - b.get(x, 0.0)) for x in k)

def top_err(a, truth, k=5):
    keys = set(a) | set(truth)
    e = sorted(((x, a.get(x, 0.0) - truth.get(x, 0.0)) for x in keys), key=lambda z: -abs(z[1]))[:k]
    return "; ".join(f"{x} {d:+.3f}" for x, d in e)

# ------------------------------------------------------------------ scoring helpers
import scorer
BOARD_B1 = "B1"
BOARD_B2 = json.load(open(os.path.join(HV, "boards_exact_val.json")))["T1:val"]
METRICS = None

def score_fresh(path, spec, seeds=(0, 1, 2, 3, 4)):
    """Delete this workspace's cached raw scores for the file's sha on this board, then score (forces recomputation)."""
    s = sha256(path); bid = scorer.board_id(scorer.resolve_board(spec))
    for k in seeds:
        p = os.path.join(WS, "cache_v15", "scores", f"{s}_{bid}_{k}.json")
        if os.path.exists(p): os.remove(p)
    return scorer.score_file(path, spec, seeds=seeds, verbose=False)

def per_seed(res, published):
    key = "skill_published_per_seed" if published else "skill_local_per_seed"
    d = res[key]; out = {}
    for s, v in d.items(): out[int(s)] = {k: float(x) for k, x in v.items()}
    return out
