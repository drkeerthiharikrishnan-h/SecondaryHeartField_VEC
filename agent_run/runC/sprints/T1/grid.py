"""Steps B/C grid: T1-DN analogue vs composition variants on the depth replica (B1, ref E8.5, donors E9.5 thinned x6723/11080 rng 607,
target E10.5; local anchors) and on the exact validation board B2 (boards_exact_val['T1:val'], ref E9.5 -> E10.5; published anchors).
Fit(E8.5 -> donors), depth_neutral=True, lam 1, h 1, kappa 1, 5,000 cells. Build seeds 7, 8, 9; scorer seeds 0-4.
usage: python grid.py OUT_TAG VARIANT[,VARIANT...]   (variants: BASE ORACLE V0null V1g05 V1g10 V2g05 V2g10 V3)"""
import os, sys, json, time, numpy as np, pandas as pd, scipy.sparse as sp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import t1comp as T
WS = T.WS; B = os.path.join(WS, "sprint", "builds"); os.makedirs(B, exist_ok=True)
tag = sys.argv[1]; VARS = sys.argv[2].split(","); SEEDS = (7, 8, 9); SC = (0, 1, 2, 3, 4)
C85, l85 = T.load("E85"); C95, l95 = T.load("E95"); l105 = T.load_labels("E105") if hasattr(T, "load_labels") else None
import anndata as ad
A = ad.read_h5ad(T.PATHS["E105"], backed="r"); l105 = A.obs["celltype"].astype(str).values; A.file.close()
C95t = sp.load_npz(os.path.join(B, "E95_thinned_607.npz")).tocsr()
p_val = T.panel(os.path.join(WS, "docs", "T1__val.genes.txt"))
p_prev, p_donor, p_true = T.shares(l85), T.shares(l95), T.shares(l105)
fam_true = T.family_shares(p_true)
METR = ["de_score", "de_direction", "mmd_u", "variogram"]
rows, comp = [], []
def comp_row(board, seed, name, d):
    fd = T.family_shares(d)
    comp.append(dict(board=board, build_seed=seed, composition=name, TV_family_vs_true=T.tv(fd, fam_true),
                     top5_family_errors=T.top_err(fd, fam_true), family_shares=json.dumps({k: round(v, 5) for k, v in sorted(fd.items())}),
                     type_shares=json.dumps({k: round(v, 5) for k, v in sorted(d.items())})))
for board, Cd, spec, pub in [("B1depth", C95t, T.BOARD_B1, False), ("B2", C95, T.BOARD_B2, True)]:
    Fb = None
    for s in SEEDS:
        t0 = time.time()
        if board == "B2" and Fb is not None:     # no depth-neutral thinning on B2 (donor deeper than prev): Fit is seed-independent
            F = dict(Fb); F["seed"] = s
        else:
            F = T.build_fit(C85, Cd, l85, l95, p_val, seed=s)
            if board == "B2": Fb = F
        lsw = T.lswot_type_share(F)
        targets = {"V0null": lsw, "ORACLE": T.oracle(p_true, lsw), "V1g05": T.V1(p_prev, p_donor, 0.5), "V1g10": T.V1(p_prev, p_donor, 1.0),
                   "V2g05": T.V2(p_prev, p_donor, 0.5), "V2g10": T.V2(p_prev, p_donor, 1.0)}
        targets["V3"] = T.V3(lsw, targets["V1g10"])
        comp_row(board, s, "donor_E9.5", p_donor); comp_row(board, s, "prev_E8.5", p_prev); comp_row(board, s, "lswot_expected", lsw)
        for v in VARS:
            f = os.path.join(B, f"{board}_{v}_s{s}.h5ad")
            o = T.emit_baseline(F) if v == "BASE" else T.emit_targeted(F, targets[v], label=v)
            o.write_h5ad(f)
            if v != "BASE": comp_row(board, s, f"{v}_target", targets[v])
            comp_row(board, s, f"{v}_realised", T.shares(o.obs["celltype"].astype(str).values))
            res = T.score_fresh(f, spec, seeds=SC)
            sk = res["skill_published_per_seed"] if pub else res["skill_local_per_seed"]
            for k in SC:
                r = sk[k] if k in sk else sk[str(k)]
                rows.append(dict(variant=v, board=board, build_seed=s, scorer_seed=k, headline=float(r["headline"]),
                                 **{m: float(r[m]) for m in METR}, file=os.path.basename(f), sha256=T.sha256(f)))
            print(board, s, v, round(np.mean([x["headline"] for x in rows if x["variant"] == v and x["board"] == board and x["build_seed"] == s]), 3),
                  f"{time.time()-t0:.0f}s", flush=True)
        del F
pd.DataFrame(rows).to_csv(os.path.join(WS, "sprint", f"grid_{tag}.csv"), index=False)
pd.DataFrame(comp).to_csv(os.path.join(WS, "sprint", f"comp_{tag}.csv"), index=False)
print("done", tag)
