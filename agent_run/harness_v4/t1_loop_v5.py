#!/usr/bin/env python3
"""T1 Agent-Track Improvement Loop v5 — DE-focused, self-contained.

Builds two test boards from released + eligible data, then iterates:
  1. DE signal weight search (composition-driven)
  2. Population-level knob optimization (m, c, kappa)
  3. Full headline scoring with >= 8 seeds
  4. Accept/reject per generation

Target: headline >= 70 on local test boards.
"""
from __future__ import annotations
import itertools, json, os, sys, time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import anndata as ad
import numpy as np
import pandas as pd
from scipy import sparse
from scipy.stats import rankdata

from common.core_metrics import (de_genes, _signed_overlap, pseudobulk,
                                  mmd_unbiased, variogram_score)
from vec import de_predict as dp
from vec.io import lognorm, load_stage
from vec.model import Model, FAMILY, SEX_GENES

TAG = os.environ.get("T1LOOP_TAG", "_v5")
LOGS = ROOT / f"logs_t1loop{TAG}"
FINAL = ROOT / f"final_t1loop{TAG}"
LOGS.mkdir(exist_ok=True)
FINAL.mkdir(exist_ok=True)

N_SEEDS = int(os.environ.get("T1LOOP_SEEDS", "8"))
MAX_HOURS = float(os.environ.get("T1LOOP_HOURS", "8"))
TARGET_HEADLINE = float(os.environ.get("T1LOOP_TARGET", "70"))
MAX_GEN = int(os.environ.get("T1LOOP_MAXGEN", "30"))
N_CELLS = 2000


def log(event, **kw):
    rec = {"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "event": event, **kw}
    with open(LOGS / "trajectory.jsonl", "a") as f:
        f.write(json.dumps(rec, default=str) + "\n")
    msg = json.dumps(rec, default=str)
    print(msg[:500], flush=True)


def _ranks(v):
    return rankdata(v)


# ========== DATA LOADING ==========

def load_t2_data(stage, genes):
    data_dir = ROOT / "data_t2"
    path = data_dir / f"{stage}.h5ad"
    if not path.exists():
        path = ROOT.parent / f"{stage}.h5ad"
    A = ad.read_h5ad(path)
    gidx = {g: i for i, g in enumerate(A.var_names)}
    cols = [gidx[g] for g in genes if g in gidx]
    X = A.X[:, cols] if sparse.issparse(A.X) else sparse.csr_matrix(A.X[:, cols])
    C = X.tocsr()
    ct = A.obs["celltype"].values if "celltype" in A.obs else None
    return {"C": C, "X": lognorm(C), "ct": ct}


def load_desoysa():
    p = ROOT / "external/desoysa2019/desoysa_WT.h5ad"
    A = ad.read_h5ad(p)
    out = {}
    for s in ["E7.75", "E8.25", "E9.25"]:
        b = A[A.obs["stage"] == s]
        C = sparse.csr_matrix(b.X).astype(np.float64)
        out[s] = {"X": lognorm(C), "C": C, "ct": None}
    return out, list(A.var_names)


def panel(board_name):
    for d in [ROOT / "data_t2", ROOT / "data_t3", ROOT.parent, ROOT / "docs"]:
        p = d / f"{board_name}.genes.txt"
        if p.exists():
            return [l.strip() for l in open(p) if l.strip()]
    raise FileNotFoundError(board_name)


# ========== TEST BOARD ==========

class Board:
    def __init__(self, name, A, B, T, genes, ladders, rng, n_ref=None, n_true=None):
        self.name, self.A, self.B, self.genes, self.ladders = name, A, B, genes, ladders
        nB, nT = B["X"].shape[0], T["X"].shape[0]
        n_ref = n_ref or max(800, nB // 10)
        n_true = n_true or max(600, nT // 10)
        ref_idx = rng.choice(nB, min(n_ref, nB), replace=False)
        perm = rng.permutation(nT); h = min(n_true, nT // 2)
        tru_idx, ceil_idx = perm[:h], perm[h:2*h]
        self.R = B["X"][ref_idx].toarray().astype(np.float32)
        self.Ta = T["X"][tru_idx].toarray().astype(np.float32)
        self.Tb = T["X"][ceil_idx].toarray().astype(np.float32) if len(ceil_idx) else self.Ta.copy()
        self.up, self.dn, _ = de_genes(self.Ta, self.R)
        self.pb_ref = self.R.mean(0); self.dt = self.Ta.mean(0) - self.pb_ref
        c_up, _ = _signed_overlap(self.pb_ref, self.up, self.dn)
        c_dn, _ = _signed_overlap(-self.pb_ref, self.up, self.dn)
        self.chance = max(c_up, c_dn)
        self.rr, self.rt = _ranks(self.pb_ref), _ranks(self.dt)
        self.ceiling_de = self.score_de(self.Tb.mean(0) - self.pb_ref)
        self.ceiling_full = self.score_full(self.Tb)
        self._floor_full = None
        log("BOARD", board=name, n_ref=len(ref_idx), n_true=h,
            n_up=len(self.up), n_dn=len(self.dn), chance=round(self.chance, 3),
            ceiling_full={k: round(v, 2) for k, v in self.ceiling_full.items()})

    def score_de(self, delta):
        if np.std(delta) < 1e-12: return {"des": 0.0, "dcs": 0.0}
        raw, _ = _signed_overlap(delta, self.up, self.dn)
        des = (raw - self.chance) / (1 - self.chance) if self.chance < 1 else 0.0
        rp = _ranks(delta)
        C = np.corrcoef(np.vstack([rp, self.rt, self.rr]))
        if not np.all(np.isfinite(C)): dcs = 0.0
        else:
            num = C[0, 1] - C[0, 2] * C[1, 2]
            den = np.sqrt(max((1 - C[0, 2]**2) * (1 - C[1, 2]**2), 1e-12))
            dcs = float(np.clip(num / den, -1, 1))
        return {"des": round(float(max(des, 0)), 4), "dcs": round(float(max(dcs, 0)), 4)}

    def score_full(self, pred):
        pred = np.asarray(pred.toarray() if sparse.issparse(pred) else pred, dtype=np.float32)
        de = self.score_de(pred.mean(0) - self.pb_ref)
        mmd = float(mmd_unbiased(pred, self.Ta))
        css = float(variogram_score(pred, self.Ta))
        return {**de, "mmd": mmd, "css": css}

    @property
    def floor_full(self):
        if self._floor_full is None:
            f = self.score_full(self.R)
            f["des"] = 0.0; f["dcs"] = 0.0
            self._floor_full = f
        return self._floor_full

    def skill(self, metrics):
        fl, ce = self.floor_full, self.ceiling_full
        W = {"des": 0.25, "dcs": 0.25, "mmd": 0.30, "css": 0.20}
        sk = {}
        for k in W:
            f, c, v = fl[k], ce[k], metrics[k]
            if abs(f - c) < 1e-12: sk[k] = 50.0
            else: sk[k] = 100 * min(abs(f - c) / (abs(f - c) + abs(v - c)), 1.0)
        sk["headline"] = sum(W[k] * sk[k] for k in W)
        return {k: round(v, 2) for k, v in sk.items()}


# ========== EXTERNAL LADDERS ==========

def external_ladders(ref_stage):
    out = []
    omg_dir = ROOT / "external/omg_pb"
    if omg_dir.exists():
        for f in sorted(omg_dir.glob("*.npz")):
            z = np.load(f, allow_pickle=True)
            pbm, ed = z["pb"], z["eday"].astype(float)
            ct, genes = z["cell_type"].astype(str), list(z["genes"].astype(str))
            for c in np.unique(ct):
                st = sorted(set(ed[(ct == c) & (ed <= 9.5)]))
                for a_, b_ in zip(st[:-1], st[1:]):
                    if b_ > ref_stage: continue
                    ia = np.where((ct == c) & (ed == a_))[0]
                    ib = np.where((ct == c) & (ed == b_))[0]
                    if len(ia) == 0 or len(ib) == 0: continue
                    if z["n"][ia[0]] < 30 or z["n"][ib[0]] < 30: continue
                    out.append((genes, pbm[ib[0]] - pbm[ia[0]]))
    return out


def build_boards(rng):
    boards = []
    mg = panel("T2__heart__val_extrap")
    m825 = load_t2_data("E8.25_late", mg)
    m875 = load_t2_data("E8.75", mg)
    m95 = load_t2_data("E9.5", mg)
    ds, dg = load_desoysa()
    ladder = lambda A, B, g: (g, dp.pb(B["X"]) - dp.pb(A["X"]))
    try:
        eg = panel("T2__embryo__val_interp")
        e675 = load_t2_data("E6.75", eg)
        e725 = load_t2_data("E7.25", eg)
        e80 = load_t2_data("E8.0", eg)
        emb_ladders = [ladder(e675, e725, eg), ladder(e725, e80, eg)]
    except Exception:
        emb_ladders = []
    boards.append(Board("MF", m825, m875, m95, mg,
                        [ladder(ds["E7.75"], ds["E8.25"], dg)] + emb_ladders + external_ladders(8.75), rng))
    boards.append(Board("DS", ds["E7.75"], ds["E8.25"], ds["E9.25"], dg,
                        emb_ladders + external_ladders(8.25), rng))
    return boards


# ========== POPULATION GENERATOR ==========

def make_population(board, feats, cfg, seed, n=N_CELLS):
    rng = np.random.default_rng(seed)
    k = cfg.get("k", 20)
    w = cfg.get("w", {"pb": -1.0, "within": 0.5, "comp": 1.0})
    c = cfg.get("c", 1.0); m = cfg.get("m", 0.0)
    kappa = cfg.get("kappa", 1.0); lam = cfg.get("lam", 0.0)
    la, lb = dp.clusters(board.A["X"], board.B["X"], k)
    nB = board.B["X"].shape[0]
    if m:
        sa = np.bincount(la, minlength=k) / len(la) + 1e-6
        sb = np.bincount(lb, minlength=k) / len(lb) + 1e-6
        wc = np.exp(m * np.log(sb / sa))[lb]; wc /= wc.sum()
        idx = rng.choice(nB, min(n, nB), replace=True, p=wc)
    else:
        idx = rng.choice(nB, min(n, nB), replace=(n > nB))
    C = board.B["C"][idx].tocsr().astype(np.float64)
    cl = lb[idx]
    delta = dp.combine(feats, w)
    delta = delta / (np.abs(delta).max() + 1e-12)
    if c or lam:
        rows = np.repeat(np.arange(C.shape[0]), np.diff(C.indptr))
        fac = np.ones(C.data.shape[0])
        for q in np.unique(cl):
            sel_cl = cl[rows] == q
            if not sel_cl.any(): continue
            ma_ = dp.pb(board.A["X"][la == q]) if (la == q).sum() >= 20 else None
            mb_ = dp.pb(board.B["X"][lb == q])
            within = np.clip(mb_ - ma_, -1, 1) if ma_ is not None else np.zeros_like(mb_)
            shift = c * within + lam * delta
            cols = C.indices[sel_cl]
            fac[sel_cl] = np.exp(np.clip(shift[cols], -2, 2))
        down = fac < 1; up = ~down
        new = C.data.copy()
        if down.any():
            new[down] = rng.binomial(C.data[down].astype(np.int64), fac[down])
        if up.any():
            lam_up = C.data[up] * (fac[up] - 1)
            new[up] = C.data[up] + rng.poisson(lam_up)
        C.data = new
    if kappa < 1.0:
        C.data = rng.binomial(C.data.astype(np.int64), kappa).astype(np.float64)
    C.eliminate_zeros()
    rs = np.asarray(C.sum(1)).ravel()
    if (rs <= 0).any():
        C = C.tolil()
        for i in np.where(rs <= 0)[0]: C[i, 0] = 1
        C = C.tocsr()
    X = lognorm(C)
    return np.asarray(X.todense(), dtype=np.float32) if sparse.issparse(X) else X.astype(np.float32)


# ========== THE LOOP ==========

W_T1 = {"des": 0.25, "dcs": 0.25, "mmd": 0.30, "css": 0.20}


def run_loop():
    t0 = time.time(); rng = np.random.default_rng(42)
    print("=" * 60)
    print(f"T1 Agent-Track Loop | seeds={N_SEEDS} | target={TARGET_HEADLINE} | max_h={MAX_HOURS}")
    print("=" * 60)
    boards = build_boards(rng)
    feats = {}
    for b in boards:
        f, _ = dp.features(b.A, b.B, b.genes, ladders=b.ladders)
        feats[b.name] = f
    # DE weight search
    grid = [-1.0, -0.5, 0.0, 0.5, 1.0]
    keys = ["pb", "within", "comp", "clock", "level", "lit"]
    de_results = []
    for w_vals in itertools.product(grid, repeat=len(keys)):
        if not any(w_vals[:4]): continue
        W = dict(zip(keys, w_vals))
        per = {}
        for b in boards:
            s = b.score_de(dp.combine(feats[b.name], W))
            per[b.name] = (s["des"] + s["dcs"]) / 2
        de_results.append({"w": W, "per_board": per, "min": min(per.values()),
                          "mean": float(np.mean(list(per.values())))})
    de_results.sort(key=lambda r: (-r["min"], -r["mean"]))
    w_best = de_results[0]["w"]
    log("DE_SEARCH", top3=de_results[:3])
    print(f"Best DE weights: {w_best} -> min={de_results[0]['min']:.3f}")
    # Population loop
    grids = {"c": [0.0, 0.25, 0.5, 1.0, 1.5, 2.0, 3.0, 4.0],
             "m": [0.0, 0.05, 0.1, 0.15, 0.2, 0.25, 0.3, 0.4, 0.5, 0.75, 1.0, 1.5],
             "kappa": [0.5, 0.6, 0.7, 0.8, 0.9, 1.0]}
    seeds = list(range(N_SEEDS))
    cur = {"w": w_best, "c": 1.0, "lam": 0.0, "m": 0.0, "kappa": 1.0, "k": 20}
    seen = {}

    def key(cfg): return json.dumps({k: cfg[k] for k in sorted(cfg)})

    def evaluate(cfg):
        k_ = key(cfg)
        if k_ in seen: return seen[k_]
        per = {}
        for b in boards:
            hs = [b.skill(b.score_full(make_population(b, feats[b.name], cfg, s))) for s in seeds]
            per[b.name] = {"headline": round(float(np.mean([h["headline"] for h in hs])), 2),
                           "sd": round(float(np.std([h["headline"] for h in hs], ddof=1)), 2),
                           **{mk: round(float(np.mean([h[mk] for h in hs])), 1) for mk in W_T1}}
        r = {"cfg": cfg, "per_board": per, "mean": round(float(np.mean([v["headline"] for v in per.values()])), 2)}
        seen[k_] = r; return r

    def pooled_sd(r, ref):
        v = [x["sd"]**2 for q in (r, ref) for x in q["per_board"].values()]
        return float(np.sqrt(np.mean(v)))

    best = evaluate(cur)
    log("POP_BASE", **best)
    print(f"Baseline: headline={best['mean']}")
    for bn, bv in best["per_board"].items():
        print(f"  {bn}: {bv['headline']}±{bv['sd']} DE={bv['des']} Dir={bv['dcs']} MMD={bv['mmd']} CSS={bv['css']}")
    flat = 0
    for gen in range(1, MAX_GEN + 1):
        elapsed = (time.time() - t0) / 3600
        if elapsed > MAX_HOURS: log("STOP", reason="time"); break
        if best["mean"] >= TARGET_HEADLINE: log("STOP", reason="target"); break
        radius = 1 + flat; cands = []
        for knob, g in grids.items():
            cur_val = cur.get(knob, 0.0)
            i = min(range(len(g)), key=lambda j: abs(g[j] - cur_val))
            for d in range(1, radius + 1):
                for j in (i - d, i + d):
                    if 0 <= j < len(g):
                        c_ = {**cur, knob: g[j]}
                        if key(c_) not in seen: cands.append(c_)
        if flat >= 2:
            for k1, g1 in grids.items():
                for k2, g2 in grids.items():
                    if k1 >= k2: continue
                    i1 = min(range(len(g1)), key=lambda j: abs(g1[j] - cur.get(k1, 0.0)))
                    i2 = min(range(len(g2)), key=lambda j: abs(g2[j] - cur.get(k2, 0.0)))
                    for d1 in [-1, 1]:
                        for d2 in [-1, 1]:
                            j1, j2 = i1+d1, i2+d2
                            if 0<=j1<len(g1) and 0<=j2<len(g2):
                                c_ = {**cur, k1: g1[j1], k2: g2[j2]}
                                if key(c_) not in seen: cands.append(c_)
        if not cands: log("STOP", reason="exhausted"); break
        print(f"\nGen {gen}: {len(cands)} candidates (flat={flat}, elapsed={elapsed:.1f}h)")
        results = []
        for ci, c_ in enumerate(cands):
            if (time.time()-t0)/3600 > MAX_HOURS: break
            r = evaluate(c_); results.append(r)
            diff = {k: c_[k] for k in c_ if c_[k] != cur.get(k, 0.0) and k != "w"}
            print(f"  [{ci+1}/{len(cands)}] {diff} -> {r['mean']:.2f}", flush=True)
        if not results: break
        th_of = {key(r["cfg"]): max(0.5, 2*pooled_sd(r, best)) for r in results}
        ok = [r for r in results if r["mean"] > best["mean"] + th_of[key(r["cfg"])] and
              all(r["per_board"][bn]["headline"] >= best["per_board"][bn]["headline"]-1.0 for bn in r["per_board"])]
        if ok:
            winner = max(ok, key=lambda r: r["mean"])
            gain = winner["mean"] - best["mean"]
            best, cur, flat = winner, winner["cfg"], 0
            log("ACCEPT", gen=gen, gain=round(gain,2), **best)
            print(f"  ACCEPTED +{gain:.2f} -> {best['mean']}")
        else:
            flat += 1
            log("REJECT", gen=gen, flat=flat)
            print(f"  Rejected (flat={flat})")
        if flat >= 5: log("STOP", reason="plateau"); break
    # Report
    rep = ["# T1 Loop v5 Report", f"\nBest: `{json.dumps(best['cfg'])}`\n",
           "| Board | Headline | DE | Dir | MMD | CSS |", "|---|---|---|---|---|---|"]
    for bn, bv in best["per_board"].items():
        rep.append(f"| {bn} | {bv['headline']}±{bv['sd']} | {bv['des']} | {bv['dcs']} | {bv['mmd']} | {bv['css']} |")
    rep.append(f"\nGap to {TARGET_HEADLINE}: {TARGET_HEADLINE - best['mean']:.1f}")
    (FINAL / "REPORT.md").write_text("\n".join(rep) + "\n")
    (FINAL / "best_config.json").write_text(json.dumps(best, indent=2))
    log("DONE", headline=best["mean"])
    return best


if __name__ == "__main__":
    run_loop()
