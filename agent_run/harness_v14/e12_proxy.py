"""E12.5 knob check on the two horizon-2 proxy boards (Section 5): lambda in {0.5,0.75,1} x kappa in {0.8,1.0},
LS-WOT composition, NATIVE means (c = 0, no pseudobulk correction), exactly as the E12.5 build.
Truth depth variants k1 / thin0.5 / pool2; anchors copy_last / disjoint ceiling per (board, seed, variant).

    python e12_proxy.py <board> <out_dir> [--seeds 0,1,2]
Rows -> <out_dir>/<board>.csv . The proxy target stage never enters the generator.
"""
import os, sys, time, argparse
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".numba"))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np, pandas as pd
import data6, scorer6, t1v6
import run_boards as RB

LAMS = [0.5, 0.75, 1.0]; KAPS = [0.8, 1.0]

def f2(pb, pb_ref):
    from scipy.stats import spearmanr
    d = pb - pb_ref; e = (pb_ref > 0) | (pb > 0)
    return float(spearmanr(d[e], pb_ref[e]).correlation), int((np.abs(d) >= 0.25).sum())

def run(name, out, seeds):
    t0 = time.time(); os.makedirs(out, exist_ok=True)
    D = RB.load_board(name); h = D["h"]; assert h == 2.0, h
    fit = t1v6.Fit(D["C0"], D["C1"], D["lab0"], D["lab1"], D["genes"], family_map=D["fmap"])
    print(name, "fit", round(time.time() - t0), "s", flush=True)
    _, P2 = fit.ss.assign(data6.to_log(D["C2"]), "t2")
    share = fit.compose("lswot", h=h)
    rows = []
    for seed in seeds:
        rng = np.random.default_rng(seed)
        ref, tru, ceil = data6.sample_board(D["C1"].shape[0], D["C2"].shape[0], seed)
        ref_log = fit.X1[ref]
        Ct, Cc = D["C2"][tru], D["C2"][ceil]
        V = {"k1": (Ct, Cc), "thin0.5": (RB.thin(Ct, 0.5, rng), RB.thin(Cc, 0.5, rng)),
             "pool2": (RB.pool_truth(Ct, P2[tru], rng), RB.pool_truth(Cc, P2[ceil], rng))}
        boards, anch = {}, {}
        for v, (T, C) in V.items():
            B = scorer6.Board(data6.to_log(T), ref_log, seed=0)
            fl, ce = B.score(ref_log), B.score(data6.to_log(C))
            boards[v] = B; anch[v] = {k: (fl[k], ce[k]) for k in scorer6.W}
            for cand, r in (("copy_last", fl), ("ceiling", ce)):
                rows.append(dict(board=name, seed=seed, truth=v, cand=cand, **r, **scorer6.skills(r, anch[v])))
        for lam in LAMS:
            Ce, me = fit.emit(share, lam=lam, h=h, seed=100 + seed)
            emb = t1v6.embed_counts(fit, Ce) if max(KAPS) > 1 else None
            for kap in KAPS:
                Cd = t1v6.depth_transform(Ce, kap, np.random.default_rng(200 + seed), me["state"], me["donor"], emb)
                X = data6.to_log(Cd)
                rho, n25 = f2(t1v6.pbm(X), t1v6.pbm(ref_log))
                for v, B in boards.items():
                    r = B.score(X)
                    rows.append(dict(board=name, seed=seed, truth=v, cand=f"lswot|{lam}|{kap}|native", lam=lam, kappa=kap,
                                     f2_rho=rho, f2_n25=n25, **r, **scorer6.skills(r, anch[v])))
        pd.DataFrame(rows).to_csv(os.path.join(out, f"{name}.csv"), index=False)
        print(name, "seed", seed, round(time.time() - t0), "s", flush=True)

if __name__ == "__main__":
    ap = argparse.ArgumentParser(); ap.add_argument("board"); ap.add_argument("out"); ap.add_argument("--seeds", default="0,1,2")
    a = ap.parse_args(); run(a.board, a.out, [int(s) for s in a.seeds.split(",")])
