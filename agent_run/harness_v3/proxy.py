"""Proxy test boards built ONLY from released data, scored with the official veckit metric code.

Each board mirrors the organisers' construction: the scorer's 10% working copy of each stage, the truth split
in half, ceiling = one truth half scored against the other, floor = copy_last / wt_identity. Skill uses the
published transform 1/(1 + d/d_floor) on these self-derived anchors, so numbers are comparable across our
own candidates only, never to the leaderboard.

  T3  WT E9.5 -> Mab21l2 KO E9.5 (the released training knockout): does an operator recover a KNOWN response?
  T2  heart interp E8.75 from E8.25 + E9.5 (w 0.4); heart extrap E9.5 from E8.25 + E8.75; embryo interp
      E7.25 from E6.75 + E8.0 (w 0.4). No T1 E8.5 data is read (E8.5 is a held-out T2 heart stage).

    uv run python harness_v3/proxy.py t3 | t2
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE)); sys.path.insert(0, str(ROOT / ".venv/lib/python3.12/site-packages"))

import anndata as ad
import numpy as np
from scipy import sparse

import t2_v2 as t2
from common.core_metrics import de_score, de_direction, severity_slope, mmd_unbiased, variogram_score
from common.shape_metrics import d2_distance, occupancy_dice, scale_log_ratio
import importlib.util
_spec = importlib.util.spec_from_file_location("t2m", ROOT / ".venv/lib/python3.12/site-packages/T2/metrics.py")
OUTD = ROOT / "proxy_results"


def _knn_mmd(pX, pC, tX, tC):
    from sklearn.neighbors import NearestNeighbors
    def nb(X, C):
        _, idx = NearestNeighbors(n_neighbors=15).fit(C).kneighbors(C)
        return X[idx].mean(1)
    return mmd_unbiased(nb(pX, pC), nb(tX, tC))


def dense(C):
    return np.asarray(t2.lognorm(C).todense())


def sub10(d, rng):
    i = rng.choice(d["n"], max(int(round(0.1 * d["n"])), 600), replace=False)
    return {"C": d["C"][i], "ct": d["ct"][i], "xyz": d["xyz"][i], "n": len(i)}


def halves(d, rng):
    p = rng.permutation(d["n"]); h = d["n"] // 2
    take = lambda ix: {"C": d["C"][ix], "ct": d["ct"][ix], "xyz": d["xyz"][ix], "n": len(ix)}
    return take(p[:h]), take(p[h:])


def skill(raw, floor, ceil, lower_better):
    out = {}
    for k in raw:
        d = abs(abs(raw[k]) - abs(ceil[k])) if k == "scale" else abs(raw[k] - ceil[k])
        df = abs(abs(floor[k]) - abs(ceil[k])) if k == "scale" else abs(floor[k] - ceil[k])
        out[k] = round(100 * min(df / (df + d), 1.0), 1) if df > 0 else 50.0
    return out


# ------------------------------------------------------------------ T3 proxy
def t3_metrics(P, T, W):
    return {"de": de_score(P, T, W)["score"], "dir": de_direction(P, T, W), "sev": abs(severity_slope(P, T, W)[0]),
            "mmd": mmd_unbiased(P, T), "vario": variogram_score(P, T)}


def run_t3():
    import t3
    rng = np.random.default_rng(0)
    genes = t2.panel("T3__gata4")
    ko = ad.read_h5ad(ROOT / "data_t3/E9.5_mab21l2_ko.h5ad")[:, genes]
    wt = t2.load("E9.5", genes)
    kod = {"C": sparse.csr_matrix(ko.layers["counts"]).astype(np.float64), "ct": ko.obs["celltype"].astype(str).to_numpy(),
           "xyz": np.asarray(ko.obsm["spatial_3D"])[:, :3], "n": ko.n_obs}
    K = sub10(kod, rng); W = sub10(wt, rng)
    Ka, Kb = halves(K, rng)
    TX, WX = dense(Ka["C"]), dense(W["C"])
    ceil = t3_metrics(dense(Kb["C"]), TX, WX)
    floor = t3_metrics(WX, TX, WX); floor["de"] = 0.0; floor["dir"] = 0.0; floor["sev"] = 6.9078
    # Mab21l2 co-variation inside WT states (same construction as the Gata4 operator), no KO data used
    gi = genes.index("Mab21l2")
    X = dense(wt["C"]); ct = wt["ct"]; Z = np.zeros_like(X); keep = np.zeros(len(ct), bool)
    for t in np.unique(ct):
        m = ct == t
        if m.sum() > 50 and X[m, gi].mean() > 0.2: Z[m] = X[m] - X[m].mean(0); keep |= m
    Z = Z[keep]; sd = Z.std(0); sd[sd == 0] = 1
    r = (Z * Z[:, [gi]]).mean(0) / (sd * sd[gi]); r[gi] = 0
    expr_states = [t for t in np.unique(ct) if X[ct == t, gi].mean() > 0.2]
    tmpl_q90 = 1.27
    res = []
    for name, sign, k, comp in [("knockdown_only", 0, 0, 0.0), ("covar_follow", +1, 50, 0.0), ("covar_opposite", -1, 50, 0.0),
                                ("covar_follow_100", +1, 100, 0.0), ("composition_30", 0, 0, 0.3),
                                ("composition_60", 0, 0, 0.6), ("covar_opp+comp30", -1, 50, 0.3)]:
        w = np.ones(W["n"]); hi = np.isin(W["ct"], expr_states); w[hi] *= 1 - comp; w /= w.sum()
        idx = rng.choice(W["n"], W["n"], replace=True, p=w)
        C = W["C"][idx]; cti = W["ct"][idx]
        top = np.argsort(-np.abs(r))[:k] if k else np.array([], int)
        d = np.zeros(len(genes)); d[gi] = np.log(0.1)
        if k: d[top] += -sign * r[top] * tmpl_q90 / np.abs(r[top]).max()
        C = t2.apply_shift(C, np.where(np.isin(cti, expr_states), "E", "N"), {"E": d}, rng)
        m = t3_metrics(dense(C), TX, WX)
        sk = skill(m, floor, ceil, None)
        head = 0.30 * sk["de"] + 0.25 * sk["dir"] + 0.25 * sk["sev"] + 0.20 * (sk["mmd"] + sk["vario"]) / 2
        res.append({"candidate": name, "headline": round(head, 1), **sk}); print(res[-1], flush=True)
    return {"board": "T3 proxy: WT E9.5 -> Mab21l2 KO E9.5", "results": res}


# ------------------------------------------------------------------ T2 proxies
def t2_metrics(P, PC, T, TC, R):
    return {"de": de_score(P, T, R)["score"], "dir": de_direction(P, T, R), "mmd": mmd_unbiased(P, T),
            "vario": variogram_score(P, T), "d2": d2_distance(PC, TC), "dice": occupancy_dice(PC, TC)[0],
            "scale": scale_log_ratio(PC, TC), "nbr": _knn_mmd(P, PC, T, TC)}


def t2_head(sk):
    return round(25 * (sk["de"] + sk["dir"]) / 200 * 2 / 2 + 25 * (sk["mmd"] + sk["vario"]) / 200
                 + 25 * (sk["d2"] + sk["dice"] + sk["scale"]) / 300 + 25 * sk["nbr"] / 100, 1)


def interp_pred(E, L, w, scaffold, swap, rng):
    scaf, other, frac = (L, E, 1 - w) if scaffold == "late" else (E, L, w)
    from sklearn.decomposition import TruncatedSVD
    from sklearn.neighbors import NearestNeighbors
    n = scaf["n"]; C = scaf["C"]
    sw = np.where(rng.random(n) < min(1.0, frac * swap))[0]
    if len(sw):
        Xs, Xo = t2.lognorm(C), t2.lognorm(other["C"])
        svd = TruncatedSVD(30, random_state=0).fit(sparse.vstack([Xs, Xo]))
        _, nb = NearestNeighbors(n_neighbors=10).fit(svd.transform(Xo)).kneighbors(svd.transform(Xs[sw]))
        pick = nb[np.arange(len(sw)), rng.integers(0, 10, len(sw))]
        sel = np.arange(n); sel[sw] = n + np.arange(len(sw))
        C = sparse.vstack([C, other["C"][pick]]).tocsr()[sel]
    target = np.exp((1 - w) * np.log(t2.rms(E["xyz"])) + w * np.log(t2.rms(L["xyz"])))
    return C, scaf["xyz"] * target / t2.rms(scaf["xyz"])


def run_t2():
    rng = np.random.default_rng(0)
    out = []
    for board, setting, stages, w in [("heart interp: E8.75 from E8.25+E9.5", "T2__heart__val_interp", ("E8.25_late", "E8.75", "E9.5"), 0.4),
                                      ("embryo interp: E7.25 from E6.75+E8.0", "T2__embryo__val_interp", ("E6.75", "E7.25", "E8.0"), 0.4)]:
        genes = t2.panel(setting)
        E, T, L = (sub10(t2.load(s, genes), rng) for s in stages)
        Ta, Tb = halves(T, rng)
        TX = dense(Ta["C"]); RX = dense(E["C"])
        ceil = t2_metrics(dense(Tb["C"]), Tb["xyz"], TX, Ta["xyz"], RX)
        floor = t2_metrics(RX, E["xyz"], TX, Ta["xyz"], RX); floor["de"] = 0.0; floor["dir"] = 0.0
        res = []
        for scaffold, swap in [("early", 1.0), ("early", 1.75), ("early", 2.125), ("late", 1.0), ("late", 0.0)]:
            C, xyz = interp_pred(E, L, w, scaffold, swap, rng)
            sk = skill(t2_metrics(dense(C), xyz, TX, Ta["xyz"], RX), floor, ceil, None)
            res.append({"candidate": f"{scaffold} scaffold, swapped {min(1.0, (w if scaffold == 'early' else 1 - w) * swap):.0%}",
                        "headline": t2_head(sk), **sk}); print(board, res[-1], flush=True)
        out.append({"board": board, "results": res})
    # heart extrapolation proxy: E9.5 from E8.25 + E8.75 (donors E8.75, 0.75 day ahead of a 0.5 day interval)
    genes = t2.panel("T2__heart__val_extrap")
    e825, e875, e95 = (sub10(t2.load(s, genes), rng) for s in ("E8.25_late", "E8.75", "E9.5"))
    Ta, Tb = halves(e95, rng); TX = dense(Ta["C"]); RX = dense(e875["C"])
    ceil = t2_metrics(dense(Tb["C"]), Tb["xyz"], TX, Ta["xyz"], RX)
    floor = t2_metrics(RX, e875["xyz"], TX, Ta["xyz"], RX); floor["de"] = 0.0; floor["dir"] = 0.0
    res = []
    for c, s in [(0.0, 1.0), (0.0, 1.3), (1.5, 1.3), (3.0, 1.3), (1.5, 1.6)]:
        C = e875["C"]
        if c: C = t2.apply_shift(C, e875["ct"], t2.type_shift(e825, e875, c), rng)
        sk = skill(t2_metrics(dense(C), e875["xyz"] * s, TX, Ta["xyz"], RX), floor, ceil, None)
        res.append({"candidate": f"c {c}, grown x{s}", "headline": t2_head(sk), **sk}); print("heart extrap", res[-1], flush=True)
    out.append({"board": "heart extrap: E9.5 from E8.25+E8.75", "results": res})
    return out


if __name__ == "__main__":
    OUTD.mkdir(exist_ok=True)
    which = sys.argv[1]
    r = run_t3() if which == "t3" else run_t2()
    (OUTD / f"{which}.json").write_text(json.dumps(r, indent=1, default=str))
