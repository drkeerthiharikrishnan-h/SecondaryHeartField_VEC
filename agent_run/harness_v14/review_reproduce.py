"""Independent reviewer check: re-derive 3 randomly drawn proxy-board scores from scratch and compare
them with the raw logs (results/boards/*.csv). Draw is seeded (numpy default_rng(2026)) over knob-grid
rows of completed seeds; every step (fit, board sampling, truth variant, emission, K4, K3, scoring) is
recomputed with the same code path and RNG seeds as run_boards.py.

    python review_reproduce.py results/boards review_reproduction.json
"""
import os, sys, json, glob
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".numba"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import data6, scorer6, t1v6
import run_boards as RB


def reproduce(board, seed, cand, truth):
    D = RB.load_board(board); h = D["h"]
    fit = t1v6.Fit(D["C0"], D["C1"], D["lab0"], D["lab1"], D["genes"], family_map=D["fmap"])
    _, P2 = fit.ss.assign(data6.to_log(D["C2"]), "t2")
    rng = np.random.default_rng(seed)
    ref, tru, ceil = data6.sample_board(D["C1"].shape[0], D["C2"].shape[0], seed)
    ref_log = fit.X1[ref]
    Ct, Cc = D["C2"][tru], D["C2"][ceil]
    V = {"k1": (Ct, Cc)}
    V["thin0.5"] = (RB.thin(Ct, 0.5, rng), RB.thin(Cc, 0.5, rng))
    V["pool2"] = (RB.pool_truth(Ct, P2[tru], rng), RB.pool_truth(Cc, P2[ceil], rng))
    Tt, Tc = V[truth]
    B = scorer6.Board(data6.to_log(Tt), ref_log, seed=0)
    fl, ce = B.score(ref_log), B.score(data6.to_log(Tc))
    anch = {k: (fl[k], ce[k]) for k in scorer6.W}
    mode, lam, kap, al = cand.split("|")
    lam, kap, al = float(lam), float(kap), float(al)
    share = fit.compose(mode, h=h)
    Ce, me = fit.emit(share, lam=lam, h=h, seed=100 + seed)
    emb = t1v6.embed_counts(fit, Ce)
    Cd = t1v6.depth_transform(Ce, kap, np.random.default_rng(200 + seed), me["state"], me["donor"], emb)
    Dk = t1v6.pbm(data6.to_log(Cd)) - t1v6.pbm(data6.to_log(Ce))
    Xa, _ = t1v6.k3_correct(Cd, fit.pb_target(share, alpha=0.0, h=h) + Dk, **RB.K3KW)
    pbt = t1v6.pbm(Xa) + (fit.pb_target(share, alpha=al, h=h) - fit.pb_target(share, alpha=0.0, h=h))
    r = B.de_from_pb(pbt); r["mmd_u"] = B.mmd(Xa); r["variogram"] = B.variogram(Xa)
    r.update(scorer6.skills(r, anch))
    return r


if __name__ == "__main__":
    src, out = sys.argv[1], sys.argv[2]
    R = pd.concat([pd.read_csv(f) for f in glob.glob(os.path.join(src, "*.csv"))], ignore_index=True)
    pool = R[R.cand.str.count(r"\|") == 3]
    pool = pool[~pool.cand.str.contains("noK3|VERIFY|depthneutral") & ~pool.cand.str.startswith(("lswot+prior", "prior"))]
    pool = pool[pool.board.str.startswith("med_") | pool.board.str.startswith("ant")]
    pick = pool.iloc[np.random.default_rng(2026).choice(len(pool), 3, replace=False)]
    res = []
    for _, row in pick.iterrows():
        r = reproduce(row.board, int(row.seed), row.cand, row.truth)
        cmp = {k: dict(logged=float(row[k]), recomputed=float(r[k]), abs_diff=float(abs(row[k] - r[k])))
               for k in ["de_score", "de_direction", "mmd_u", "variogram", "headline_hyp"]}
        res.append(dict(board=row.board, seed=int(row.seed), cand=row.cand, truth=row.truth, metrics=cmp,
                        match=bool(all(v["abs_diff"] < 1e-6 for v in cmp.values()))))
        print(res[-1]["board"], res[-1]["cand"], res[-1]["truth"], res[-1]["match"], flush=True)
    json.dump(dict(rows=res, all_match=all(x["match"] for x in res)), open(out, "w"), indent=1)
