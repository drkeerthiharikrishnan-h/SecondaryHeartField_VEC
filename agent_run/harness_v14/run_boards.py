"""run_boards -- extrapolation-only proxy boards (Section 4) for the v6 knob grid.

    python run_boards.py <board_name> <out_dir> [--seeds 0,1,2,3,4] [--stage A,B,C,D]

For each board: fit the generator on t0 and ALL t1 cells; per seed draw ref (1,706 of t1), truth (1,249 of
t2) and a disjoint ceiling sample (1,249 of t2); truth variants: as-is, binomially thinned (kappa 0.5) and
neighbour-pooled (kappa 2). Floor = copy_last (the ref itself), ceiling = disjoint t2 sample, both scored
on each variant, exactly like the live board's anchors. Every row is written to <out_dir>/<board>.csv.
The target stage never enters the generator.
"""
from __future__ import annotations
import os, sys, time, json, argparse
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(os.path.dirname(os.path.abspath(__file__)), ".numba"))
import numpy as np, pandas as pd, scipy.sparse as sp
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import data6, scorer6, t1v6, vemodel

ALPHAS = [-0.15, -0.05, 0.0, 0.25]
KAPPAS = [0.5, 0.63, 0.8, 1.0, 1.25, 1.6, 2.0]


def settings(stage_set):
    S = []
    if "A" in stage_set:
        S += [("lswot", 0.25, k) for k in KAPPAS]
    if "B" in stage_set:
        S += [("lswot", l, k) for l in (0.0, 0.5, 1.0) for k in (0.63, 1.0)]
    if "C" in stage_set:
        S += [("hold", l, k) for l in (0.0, 0.25) for k in (0.63, 1.0)]
        S += [(m, 0.25, k) for m in ("uot", "mix") for k in (0.63, 1.0)]
    if "D" in stage_set:
        S += [("lswot+prior", 0.25, k) for k in (0.63, 1.0)] + [("prior", 0.25, k) for k in (0.63, 1.0)]
    return S


K3KW = dict(newton=1, omega=1.8, tol=1e-4, max_iter=150)


def load_board(name):
    src, f0, f1, f2, h = data6.BOARDS[name]
    cache = os.path.join(os.path.dirname(os.path.abspath(__file__)), "boards_cache", name + ".npz")
    if os.path.exists(cache):
        z = np.load(cache, allow_pickle=True)
        mk = lambda p: sp.csr_matrix((z[p + "_d"], z[p + "_i"], z[p + "_p"]), shape=tuple(z[p + "_s"]))
        return dict(C0=mk("C0"), C1=mk("C1"), C2=mk("C2"), lab0=z["lab0"], lab1=z["lab1"], lab2=z["lab2"],
                    genes=z["genes"], h=h, fmap=vemodel.FAMILY if src == "des" else None)
    if src == "ext":
        C, obs, genes = data6.load_ext()
        lab = obs["celltype_extended_atlas"].astype(str).values
        fmap = None
    else:
        C, obs, genes, _ = data6.load_desoysa()
        lab = obs["predicted_celltype"].astype(str).values
        fmap = vemodel.FAMILY
    i0, i1, i2 = (data6.board_indices(obs, f) for f in (f0, f1, f2))
    return dict(C0=C[i0], C1=C[i1], C2=C[i2], lab0=lab[i0], lab1=lab[i1], lab2=lab[i2], genes=genes, h=h,
                fmap=fmap)


def pool_truth(C, emb, rng, kappa=2.0):
    from sklearn.neighbors import NearestNeighbors
    _, J = NearestNeighbors(n_neighbors=2).fit(emb).kneighbors(emb)
    Nb = sp.csr_matrix(C[J[:, 1]], copy=True)
    if kappa < 2:
        Nb.data = rng.binomial(Nb.data.astype(np.int64), kappa - 1).astype(float); Nb.eliminate_zeros()
    return (C + Nb).tocsr()


def thin(C, k, rng):
    M = sp.csr_matrix(C, copy=True)
    M.data = rng.binomial(M.data.astype(np.int64), k).astype(float); M.eliminate_zeros()
    return M


def run(name, out_dir, seeds=(0, 1, 2, 3, 4), stage_set="ABC", prior_state=None, beta=0.2, verbose=True):
    t0 = time.time()
    os.makedirs(out_dir, exist_ok=True)
    D = load_board(name)
    h = D["h"]
    fit = t1v6.Fit(D["C0"], D["C1"], D["lab0"], D["lab1"], D["genes"], family_map=D["fmap"])
    if verbose:
        print(name, "fit", round(time.time() - t0), "s; cells", D["C0"].shape[0], D["C1"].shape[0], D["C2"].shape[0], flush=True)
    X2log = data6.to_log(D["C2"])
    _, P2 = fit.ss.assign(X2log, "t2")          # own-centred embedding, used only to pool truth cells
    pstate = None
    if prior_state is not None:
        pstate = np.array([prior_state.get(f, 0.0) for f in fit.st_fam])
    rows = []
    S = settings(stage_set)
    comp_cache = {}
    for seed in seeds:
        rng = np.random.default_rng(seed)
        ref, tru, ceil = data6.sample_board(D["C1"].shape[0], D["C2"].shape[0], seed)
        ref_log = fit.X1[ref]
        Ctru, Cceil = D["C2"][tru], D["C2"][ceil]
        variants = {"k1": (Ctru, Cceil),
                    "thin0.5": (thin(Ctru, 0.5, rng), thin(Cceil, 0.5, rng)),
                    "pool2": (pool_truth(Ctru, P2[tru], rng), pool_truth(Cceil, P2[ceil], rng))}
        boards, anchors = {}, {}
        for v, (Ct, Cc) in variants.items():
            B = scorer6.Board(data6.to_log(Ct), ref_log, seed=0)
            fl, ce = B.score(ref_log), B.score(data6.to_log(Cc))
            boards[v] = B
            anchors[v] = {k: (fl[k], ce[k]) for k in scorer6.W}
            rows.append(dict(board=name, seed=seed, truth=v, cand="copy_last", **fl, **scorer6.skills(fl, anchors[v])))
            rows.append(dict(board=name, seed=seed, truth=v, cand="ceiling", **ce, **scorer6.skills(ce, anchors[v])))

        def score_all(cand, X, pb=None, extra=None):
            for v, B in boards.items():
                r = B.score(X, pb_pred=pb)
                rows.append(dict(board=name, seed=seed, truth=v, cand=cand, **r, **scorer6.skills(r, anchors[v]),
                                 **(extra or {})))

        def score_de_only(cand, pb, dist_from, extra=None):
            """DE metrics from an exactly-achieved pseudobulk target; distributional terms from the
            alpha=0 matrix of the same emission (verified insensitive to alpha, see stage V rows)."""
            for v, B in boards.items():
                r = B.de_from_pb(pb)
                r["mmd_u"], r["variogram"] = dist_from[v]
                rows.append(dict(board=name, seed=seed, truth=v, cand=cand, **r, **scorer6.skills(r, anchors[v]),
                                 **(extra or {})))

        # ---------------- baselines
        share_hold = fit.compose("hold")
        Ch, mh = fit.emit(share_hold, lam=0.0, h=h, seed=100 + seed)
        tgt = fit.pb1 + h * fit.delta01
        Xp, info = t1v6.k3_correct(Ch, tgt, **K3KW)
        score_all("pseudobulk_shift", Xp, extra=dict(k3_err=info["max_abs_err_reachable"]))
        share_ls = fit.compose("lswot", h=h)
        _, m56 = fit.emit(share_ls, lam=1.0, h=h, seed=100 + seed, raw_lswot=True)
        score_all("g5646", m56["X_log"])
        # ---------------- knob grid
        emis = {}
        for (mode, lam, kap) in S:
            key = (mode, lam)
            if key not in emis:
                if mode in ("lswot+prior", "prior"):
                    share = fit.compose("lswot" if mode == "lswot+prior" else "prior", h=h, prior_state=pstate, beta=beta)
                else:
                    share = fit.compose(mode, h=h)
                Ce, me = fit.emit(share, lam=lam, h=h, seed=100 + seed)
                emb = t1v6.embed_counts(fit, Ce)
                emis[key] = (share, Ce, me, emb)
            share, Ce, me, emb = emis[key]
            Cd = t1v6.depth_transform(Ce, kap, np.random.default_rng(200 + seed), me["state"], me["donor"], emb)
            Dk = t1v6.pbm(data6.to_log(Cd)) - t1v6.pbm(data6.to_log(Ce))     # depth-induced pb change
            base = dict(K1=mode, lam=lam, kappa=kap)
            # no-K3 variant (raw emission pb) for lam/kappa reference
            if (mode, lam) == ("lswot", 0.25):
                score_all(f"{mode}|{lam}|{kap}|noK3", data6.to_log(Cd), extra=dict(**base, alpha=np.nan))
            Xa, info = t1v6.k3_correct(Cd, fit.pb_target(share, alpha=0.0, h=h) + Dk, **K3KW)
            dist = {}
            for v, B in boards.items():
                dist[v] = (B.mmd(Xa), B.variogram(Xa))
            pb_ach0 = t1v6.pbm(Xa)
            tg0 = fit.pb_target(share, alpha=0.0, h=h)
            for al in ALPHAS:
                # achieved alpha=0 pseudobulk + the exact alpha shift of the target (verified in VERIFY rows)
                pbt = pb_ach0 + (fit.pb_target(share, alpha=al, h=h) - tg0)
                score_de_only(f"{mode}|{lam}|{kap}|{al}", pbt, dist,
                              extra=dict(**base, alpha=al, k3_err=info["max_abs_err_reachable"],
                                         k3_iters=info["iters"], n_unreach=info["n_unreachable"]))
            # verification rows: alpha actually applied, and depth-neutral K3 target
            if (mode, lam, kap) in (("lswot", 0.25, 1.0), ("lswot", 0.25, 0.63)) and seed < 2:
                for al in (-0.15, 0.25):
                    Xv, iv = t1v6.k3_correct(Cd, fit.pb_target(share, alpha=al, h=h) + Dk, **K3KW)
                    score_all(f"{mode}|{lam}|{kap}|{al}|VERIFY", Xv, extra=dict(**base, alpha=al, k3_err=iv["max_abs_err_reachable"]))
                Xn, iv = t1v6.k3_correct(Cd, fit.pb_target(share, alpha=0.0, h=h), **K3KW)
                score_all(f"{mode}|{lam}|{kap}|0.0|depthneutral", Xn, extra=dict(**base, alpha=0.0, k3_err=iv["max_abs_err_reachable"]))
        if verbose:
            print(name, "seed", seed, "done", round(time.time() - t0), "s", flush=True)
        pd.DataFrame(rows).to_csv(os.path.join(out_dir, f"{name}.csv"), index=False)
    return pd.DataFrame(rows)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("board"); ap.add_argument("out")
    ap.add_argument("--seeds", default="0,1,2,3,4"); ap.add_argument("--stage", default="ABC")
    ap.add_argument("--prior_json", default=None); ap.add_argument("--beta", type=float, default=0.2)
    a = ap.parse_args()
    pri = json.load(open(a.prior_json)) if a.prior_json else None
    run(a.board, a.out, tuple(int(s) for s in a.seeds.split(",")), a.stage, prior_state=pri, beta=a.beta)
