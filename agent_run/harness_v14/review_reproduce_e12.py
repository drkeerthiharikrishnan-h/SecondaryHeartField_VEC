"""Reviewer: re-derive 3 randomly drawn E12.5 proxy rows (numpy default_rng(2026) over candidate rows of
results/e12_proxy/*.csv) from scratch -- fresh fit, board sampling, truth variant, emission, K4, scoring -- and
compare raw metrics and hyperbolic skills with the logged values (tolerance 1e-6).

    python review_reproduce_e12.py results/e12_proxy review_reproduction_e12.json
"""
import os, sys, json, glob
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".numba"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import data6, scorer6, t1v6
import run_boards as RB

src, out = sys.argv[1], sys.argv[2]
R = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(src, "*.csv")))], ignore_index=True)
pool = R[R.cand.str.endswith("native")].reset_index(drop=True)
pick = pool.iloc[np.random.default_rng(2026).choice(len(pool), 3, replace=False)]
res = []
for board, grp in pick.groupby("board"):
    D = RB.load_board(board); h = D["h"]
    fit = t1v6.Fit(D["C0"], D["C1"], D["lab0"], D["lab1"], D["genes"], family_map=D["fmap"])
    _, P2 = fit.ss.assign(data6.to_log(D["C2"]), "t2")
    share = fit.compose("lswot", h=h)
    for _, row in grp.iterrows():
        seed = int(row.seed); rng = np.random.default_rng(seed)
        ref, tru, ceil = data6.sample_board(D["C1"].shape[0], D["C2"].shape[0], seed)
        ref_log = fit.X1[ref]; Ct, Cc = D["C2"][tru], D["C2"][ceil]
        V = {"k1": (Ct, Cc)}
        V["thin0.5"] = (RB.thin(Ct, 0.5, rng), RB.thin(Cc, 0.5, rng))
        V["pool2"] = (RB.pool_truth(Ct, P2[tru], rng), RB.pool_truth(Cc, P2[ceil], rng))
        T, C = V[row.truth]
        B = scorer6.Board(data6.to_log(T), ref_log, seed=0)
        fl, ce = B.score(ref_log), B.score(data6.to_log(C)); anch = {k: (fl[k], ce[k]) for k in scorer6.W}
        lam, kap = float(row.lam), float(row.kappa)
        Ce, me = fit.emit(share, lam=lam, h=h, seed=100 + seed)
        emb = t1v6.embed_counts(fit, Ce)
        Cd = t1v6.depth_transform(Ce, kap, np.random.default_rng(200 + seed), me["state"], me["donor"], emb)
        r = B.score(data6.to_log(Cd)); r.update(scorer6.skills(r, anch))
        keys = ["de_score", "de_direction", "mmd_u", "variogram", "headline_hyp"]
        cmp = {k: dict(logged=float(row[k]), recomputed=float(r[k]), abs_diff=float(abs(row[k] - r[k]))) for k in keys}
        res.append(dict(board=board, seed=seed, cand=row.cand, truth=row.truth, metrics=cmp,
                        match=bool(all(v["abs_diff"] < 1e-6 for v in cmp.values()))))
        print(board, seed, row.cand, row.truth, res[-1]["match"], flush=True)
json.dump(dict(rows=res, all_match=all(x["match"] for x in res)), open(out, "w"), indent=1)
