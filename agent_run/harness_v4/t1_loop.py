"""T1 local improvement loop on test boards built from released / eligible data.

Stage "de": learn the weights of the DE predictor (vec/de_predict.py) on T1-shaped test boards
  DS  de Soysa 2019 cardiac 10x: E7.75 + E8.25 -> E9.25 (whole transcriptome)
  MF  MERFISH heart (same lab):  E8.25 + E8.75 -> E9.5   (500 genes)
A cross-dataset "clock" ladder may only come from intervals that END at or before the board's reference stage,
so no board sees information from its own future. Weights must improve BOTH boards (generalisation rule).

    uv run python harness_v3/t1_loop.py de
"""
from __future__ import annotations

import itertools
import json
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / ".venv/lib/python3.12/site-packages"))

import anndata as ad
import numpy as np
from scipy import sparse

import t2_v2 as t2
from common.core_metrics import de_genes, _signed_overlap, _ranks
from vec import de_predict as dp

import os
TAG = os.environ.get("T1LOOP_TAG", "")
LOGS = ROOT / f"logs_t1loop{TAG}"
FINAL = ROOT / f"final_t1loop{TAG}"


def log(event, **kw):
    LOGS.mkdir(exist_ok=True)
    rec = {"t": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), "event": event, **kw}
    with open(LOGS / "trajectory.jsonl", "a") as f: f.write(json.dumps(rec, default=str) + "\n")
    print(json.dumps(rec, default=str)[:400], flush=True)


def sub(X, ct, frac, rng, min_n=800):
    n = X.shape[0]; i = rng.choice(n, max(min(n, int(round(frac * n))), min(n, min_n)), replace=False)
    return X[i], (ct[i] if ct is not None else None)


class Board:
    """Cached official DE scoring: the truth's DE sets and the expression-level null are fixed per board."""

    def __init__(self, name, A, B, T, genes, ladders, rng):
        self.name, self.A, self.B, self.genes, self.ladders = name, A, B, genes, ladders
        XR, _ = sub(B["X"], None, 0.1, rng); XT, _ = sub(T["X"], None, 0.1, rng)
        perm = rng.permutation(XT.shape[0]); h = len(perm) // 2
        Ta, Tb = XT[perm[:h]], XT[perm[h:]]
        R = XR.toarray().astype(np.float32); Ta_d = Ta.toarray().astype(np.float32)
        self.Ta, self.Tb, self.R = Ta_d, Tb.toarray().astype(np.float32), R
        self.up, self.dn, _ = de_genes(Ta_d, R)
        self.pb_ref = R.mean(0); self.dt = Ta_d.mean(0) - self.pb_ref
        c_up, _ = _signed_overlap(self.pb_ref, self.up, self.dn); c_dn, _ = _signed_overlap(-self.pb_ref, self.up, self.dn)
        self.chance = max(c_up, c_dn)
        self.rr, self.rt = _ranks(self.pb_ref), _ranks(self.dt)
        self.ceiling = self.score(np.asarray(Tb.mean(0)).ravel() - self.pb_ref)
        log("BOARD", board=name, n_up=len(self.up), n_dn=len(self.dn), chance=round(self.chance, 3), ceiling=self.ceiling)

    def score(self, delta):
        raw, _ = _signed_overlap(delta, self.up, self.dn)
        des = (raw - self.chance) / (1 - self.chance)
        C = np.corrcoef(np.vstack([_ranks(delta), self.rt, self.rr]))
        dcs = (C[0, 1] - C[0, 2] * C[1, 2]) / np.sqrt(max((1 - C[0, 2] ** 2) * (1 - C[1, 2] ** 2), 1e-12))
        if not np.isfinite(dcs): dcs = 0.0          # a signal with no information, e.g. an empty ladder
        if not np.isfinite(des): des = 0.0
        return {"des": round(float(des), 4), "dcs": round(float(dcs), 4)}

    def skill(self, s):
        sk = lambda v, c: 100 * min(c / (c + abs(v - c)), 1.0) if c > 0 else 50.0
        return {"des": round(sk(s["des"], self.ceiling["des"]), 1), "dcs": round(sk(s["dcs"], self.ceiling["dcs"]), 1)}


# ------------------------------------------------------------------ data
def merfish(stage, genes):
    d = t2.load(stage, genes); return {"X": t2.lognorm(d["C"]), "C": d["C"], "ct": d["ct"]}


def desoysa():
    p = ROOT / "external/desoysa2019/desoysa_WT.h5ad"
    a = ad.read_h5ad(p)
    out = {}
    for s in ["E7.75", "E8.25", "E9.25"]:
        b = a[a.obs["stage"] == s]
        C = sparse.csr_matrix(b.X).astype(np.float64)
        out[s] = {"X": t2.lognorm(C), "C": C, "ct": None}
    return out, list(a.var_names)


def ladder(A, B, genes):
    return (genes, dp.pb(B["X"]) - dp.pb(A["X"]))


def external_ladders(ref_stage):
    """Lineage ladders from governed external summaries (external/omg_pb/*.npz and the OMG cardiomyocyte subset):
    consecutive allowed stages within each lineage, keeping only intervals that END at or before ref_stage."""
    out = []
    files = sorted((ROOT / "external/omg_pb").glob("*.npz")) if (ROOT / "external/omg_pb").exists() else []
    for f in files:
        z = np.load(f, allow_pickle=True)
        pbm, ed, ct, genes = z["pb"], z["eday"].astype(float), z["cell_type"].astype(str), list(z["genes"].astype(str))
        for c in np.unique(ct):
            st = sorted(set(ed[(ct == c) & (ed <= 9.5)]))
            for a_, b_ in zip(st[:-1], st[1:]):
                if b_ > ref_stage: continue
                ia = np.where((ct == c) & (ed == a_))[0][0]; ib = np.where((ct == c) & (ed == b_))[0][0]
                if z["n"][ia] < 30 or z["n"][ib] < 30: continue
                out.append((genes, pbm[ib] - pbm[ia]))
    cm = ROOT / "external/omg2024/omg_cardiomyocytes_allowed.h5ad"
    if cm.exists():
        a = ad.read_h5ad(cm); X = t2.lognorm(sparse.csr_matrix(a.X)); ed = a.obs["eday"].to_numpy(float)
        st = sorted(set(ed[ed <= 9.5]))
        for a_, b_ in zip(st[:-1], st[1:]):
            if b_ <= ref_stage:
                out.append((list(a.var_names), dp.pb(X[ed == b_]) - dp.pb(X[ed == a_])))
    log("EXTERNAL_LADDERS", ref_stage=ref_stage, n=len(out), files=[f.name for f in files])
    return out


def build_boards(rng):
    boards = []
    mg = t2.panel("T2__heart__val_extrap")
    m825, m875, m95 = merfish("E8.25_late", mg), merfish("E8.75", mg), merfish("E9.5", mg)
    eg = t2.panel("T2__embryo__val_interp")
    e675, e725, e80 = merfish("E6.75", eg), merfish("E7.25", eg), merfish("E8.0", eg)
    emb_ladders = [ladder(e675, e725, eg), ladder(e725, e80, eg)]          # end at E7.25 and E8.0
    ds, dg = desoysa()
    # MF board: reference E8.75 -> ladders ending <= E8.75: de Soysa E7.75->E8.25, embryo ladders
    boards.append(Board("MF heart E8.25+E8.75->E9.5", m825, m875, m95, mg,
                        [ladder(ds["E7.75"], ds["E8.25"], dg)] + emb_ladders + external_ladders(8.75), rng))
    # DS board: reference E8.25 -> ladders ending <= E8.25: embryo ladders only
    boards.append(Board("DS cardiac E7.75+E8.25->E9.25", ds["E7.75"], ds["E8.25"], ds["E9.25"], dg,
                        emb_ladders + external_ladders(8.25), rng))
    return boards


def run_de():
    rng = np.random.default_rng(0)
    boards = build_boards(rng)
    feats = {}
    for b in boards:
        f, _ = dp.features(b.A, b.B, b.genes, ladders=b.ladders)
        feats[b.name] = f
        single = {k: b.skill(b.score(v)) for k, v in f.items()}
        log("SINGLE_SIGNALS", board=b.name, skills=single)
    grid = [-1.0, -0.5, 0.0, 0.5, 1.0]          # 5^6 weight settings, each scored on both boards
    keys = ["pb", "within", "comp", "clock", "level", "lit"]
    res = []
    for w in itertools.product(grid, repeat=len(keys)):
        if not any(w[:4]): continue
        W = dict(zip(keys, w)); per = {}
        for b in boards:
            s = b.skill(b.score(dp.combine(feats[b.name], W)))
            per[b.name] = (s["des"] + s["dcs"]) / 2
        res.append({"w": W, "per_board": per, "min": min(per.values()), "mean": float(np.mean(list(per.values())))})
    res.sort(key=lambda r: (-r["min"], -r["mean"]))
    base = [r for r in res if r["w"] == {"pb": 0.0, "within": 1.0, "comp": 0.0, "clock": 0.0, "level": 0.0, "lit": 0.0}][0]
    log("DE_SEARCH", n=len(res), baseline_within_only=base, top5=res[:5])
    (LOGS / "de_search.json").write_text(json.dumps({"baseline": base, "top": res[:50]}, indent=1))


# ------------------------------------------------------------------ stage 2: populations
W_T1 = {"des": 0.25, "dcs": 0.25, "mmd": 0.30, "css": 0.20}


def pop_metrics(P, b):
    from common.core_metrics import mmd_unbiased, variogram_score
    d = b.score(P.mean(0) - b.pb_ref)
    return {**d, "mmd": mmd_unbiased(P, b.Ta), "css": variogram_score(P, b.Ta)}


def pop_anchor(b):
    if not hasattr(b, "anchors"):
        ceil = pop_metrics(b.Tb, b); floor = pop_metrics(b.R, b); floor["des"] = 0.0; floor["dcs"] = 0.0
        b.anchors = (floor, ceil)
    return b.anchors


def pop_skill(m, b):
    floor, ceil = pop_anchor(b)
    sk = {k: 100 * min(abs(floor[k] - ceil[k]) / (abs(floor[k] - ceil[k]) + abs(m[k] - ceil[k])), 1.0) for k in W_T1}
    sk["headline"] = sum(W_T1[k] * sk[k] for k in W_T1)
    return {k: round(v, 2) for k, v in sk.items()}


def make_population(b, feats, w, c, lam, seed, n=1500, k=20, m=0.0):
    """Real reference-stage donors; composition continuation (m: cluster shares follow their observed A->B trend),
    within-cluster continuation (c) and a global DE nudge (lam) in count space."""
    rng = np.random.default_rng(seed)
    la, lb = dp.clusters(b.A["X"], b.B["X"], k)
    nB = b.B["X"].shape[0]
    if m:
        sa = np.bincount(la, minlength=k) / len(la) + 1e-3; sb = np.bincount(lb, minlength=k) / len(lb) + 1e-3
        wc = np.exp(m * np.log(sb / sa))[lb]; wc /= wc.sum()
        idx = rng.choice(nB, min(n, nB), replace=True, p=wc)
    else:
        idx = rng.choice(nB, min(n, nB), replace=False)
    C = b.B["C"][idx].tocsr(); cl = lb[idx]
    delta = dp.combine(feats, w); delta = delta / (np.abs(delta).max() + 1e-12)
    shifts = {}
    for q in np.unique(cl):
        ma = dp.pb(b.A["X"][la == q]) if (la == q).sum() >= 20 else None
        mb = dp.pb(b.B["X"][lb == q])
        within = np.clip(mb - ma, -1, 1) if ma is not None else 0.0
        shifts[str(q)] = c * within + lam * delta
    C = t2.apply_shift(C, cl.astype(str), shifts, rng)
    return np.asarray(t2.lognorm(C).todense(), dtype=np.float32)


def run_pop(hours=12.0, max_gen=12):
    t0 = time.time(); rng = np.random.default_rng(0)
    boards = build_boards(rng)
    feats = {b.name: dp.features(b.A, b.B, b.genes, ladders=b.ladders)[0] for b in boards}
    de = json.loads((LOGS / "de_search.json").read_text())
    w_best = de["top"][0]["w"]; w_base = de["baseline"]["w"]
    cur = {"w": w_best, "c": 1.0, "lam": 0.0, "m": 0.0}
    grids = {"c": [0.0, 0.5, 1.0, 2.0, 3.0], "lam": [0.0, 0.1, 0.25, 0.5, 1.0],
             "m": [0.0, 0.1, 0.25, 0.4, 0.5, 1.0, 1.5]}
    seeds = tuple(range(int(os.environ.get("T1LOOP_SEEDS", "8"))))
    assert len(seeds) >= 8, "pass 4 rule: >= 8 seeds per board"
    log("POP_SETUP", seeds=list(seeds), grids=grids, rule="gain > max(0.5, 2 x pooled s.d.), no board loses > 1")
    seen = {}  # cfg key -> result; an identical candidate is never re-scored

    def key(cfg): return json.dumps(cfg, sort_keys=True)

    def evaluate(cfg):
        if key(cfg) in seen: return seen[key(cfg)]
        per = {}
        for b in boards:
            hs = [pop_skill(pop_metrics(make_population(b, feats[b.name], cfg["w"], cfg["c"], cfg["lam"], s, m=cfg.get("m", 0.0)), b), b)
                  for s in seeds]
            per[b.name] = {"headline": round(float(np.mean([h["headline"] for h in hs])), 2),
                           "sd": round(float(np.std([h["headline"] for h in hs], ddof=1)), 2),
                           **{k: round(float(np.mean([h[k] for h in hs])), 1) for k in W_T1}}
        r = {"cfg": cfg, "per_board": per, "mean": round(float(np.mean([v["headline"] for v in per.values()])), 2)}
        seen[key(cfg)] = r
        return r

    def pooled_sd(r, ref):
        # pooled seed s.d. over boards of the candidate and the incumbent (not the single noisiest board)
        v = [x["sd"] ** 2 for q in (r, ref) for x in q["per_board"].values()]
        return float(np.sqrt(np.mean(v)))

    best = evaluate(cur); log("POP_BASE", **best)
    alt = evaluate({**cur, "w": w_base}); log("POP_WITHIN_ONLY_WEIGHTS", **alt)
    if alt["mean"] > best["mean"]: best, cur = alt, alt["cfg"]
    flat = 0
    for gen in range(1, max_gen + 1):
        if time.time() - t0 > hours * 3600: log("STOP", reason="12 h budget"); break
        # the neighbourhood widens by one grid step per flat generation, so every generation tests new candidates
        radius = 1 + flat
        cands = []
        for knob, g in grids.items():
            i = g.index(min(g, key=lambda x: abs(x - cur[knob])))
            for d in range(1, radius + 1):
                for j in (i - d, i + d):
                    if 0 <= j < len(g):
                        c = {**cur, knob: g[j]}
                        if key(c) not in seen and c not in cands: cands.append(c)
        if not cands: log("STOP", reason="grid exhausted around current best"); break
        results = [evaluate(c) for c in cands]
        for r in results: log("POP_CANDIDATE", generation=gen, radius=radius, pooled_sd=round(pooled_sd(r, best), 2), **r)
        th_of = {key(r["cfg"]): max(0.5, 2 * pooled_sd(r, best)) for r in results}
        th = max(th_of.values())
        ok = [r for r in results if r["mean"] > best["mean"] + th_of[key(r["cfg"])] and
              all(r["per_board"][k]["headline"] >= best["per_board"][k]["headline"] - 1.0 for k in r["per_board"])]
        if ok:
            best = max(ok, key=lambda r: r["mean"]); cur = best["cfg"]; flat = 0
        else:
            flat += 1
        log("POP_GENERATION", generation=gen, best=best, threshold=round(th, 2), flat=flat)
        if flat >= 5: log("STOP", reason="5 generations without gain"); break
    (LOGS / "pop_best.json").write_text(json.dumps(best, indent=1))
    rep = ["# T1 local loop report (test boards built from released / eligible data)", "",
           "Scores are skills on SELF-DERIVED test-board anchors (floor = copy reference stage, ceiling = truth half vs half);",
           "they are not leaderboard numbers. The top-5 leaderboard comparison starts on 27 Oct with the released E10.5 answers.",
           f"Seeds per board: {len(seeds)}; accept if mean gain > max(0.5, 2 x pooled s.d.) and no board loses > 1; {len(seen)} distinct configs scored.", "",
           f"DE predictor: best signal weights {json.dumps(w_best)}; within-only baseline {json.dumps(de['baseline']['per_board'])}",
           f"best DE weights per board (mean of DE and direction skill): {json.dumps(de['top'][0]['per_board'])}", "",
           f"Population loop best: `{json.dumps(best['cfg'])}`", "", "| board | headline | DE | direction | cell states | co-variation |", "|---|---|---|---|---|---|"]
    for k, v in best["per_board"].items():
        rep.append(f"| {k} | {v['headline']} ± {v['sd']} | {v['des']} | {v['dcs']} | {v['mmd']} | {v['css']} |")
    FINAL.mkdir(exist_ok=True)
    (FINAL / "REPORT.md").write_text("\n".join(rep) + "\n")
    log("REPORT_WRITTEN", path=str(FINAL / "REPORT.md"))


if __name__ == "__main__":
    {"de": run_de, "pop": run_pop}[sys.argv[1]]()
