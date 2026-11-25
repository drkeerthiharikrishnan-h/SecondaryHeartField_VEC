"""m4_proxy -- calibration of the composition endpoint fraction (M4) on the same bracket ladder as m2_proxy.

    python m4_proxy.py <board> [--seeds 0,1,2]

Composition = LS-WOT state shares, then log-share interpolation of label totals toward the late-stage label shares
at fraction w (labels present at both t1 and t_late; other labels keep their forecast total; within-label state
proportions kept) -- the same construction as model.apply_endpoint. Expression: LS-WOT lambda 1, no M1.
"""
import os, sys, json, time, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, pandas as pd
import data6, scorer6, t1v6, late, m2_proxy, model

WS = [0.0, 0.2, 0.4, 0.6, 0.8, 1.0]


def endpoint_blend(share, st_lab, late_share, w):
    names = sorted(set(st_lab) & set(late_share))
    m = np.isin(st_lab, names)
    tot = share[m].sum()
    s_fc = np.array([share[st_lab == n].sum() for n in names]) / tot
    s_end = np.array([max(late_share[n], 1e-3) for n in names]); s_end /= s_end.sum()
    s_new = np.exp(np.log(np.maximum(s_fc, 1e-6)) + w * (np.log(s_end) - np.log(np.maximum(s_fc, 1e-6)))); s_new /= s_new.sum()
    out = share.copy()
    for n, sn, sf in zip(names, s_new, s_fc):
        if sf > 0:
            out[st_lab == n] *= sn / sf
    return out / out.sum()


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("board"); ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--out", default=os.path.join(HERE, "out/v9/m4_proxy")); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); t0 = time.time()
    assert model.preflight([data6.PATHS["ext"]])["verdict"] == "PASS"
    spec = m2_proxy.BOARDS[a.board]; f0, f1, f2, fL = spec; D = m2_proxy.DAY
    h = (D(f2[0]) - D(f1[0])) / (D(f1[0]) - D(f0[0])); frac = (D(f2[0]) - D(f1[0])) / (D(fL[0]) - D(f1[0]))
    C, obs, genes = data6.load_ext(); lab = obs["celltype_extended_atlas"].astype(str).values
    I = [data6.board_indices(obs, f) for f in spec]
    C0, C1, C2, CL = (C[i] for i in I); l0, l1, l2, lL = (lab[i] for i in I)
    fit = t1v6.Fit(C0, C1, l0, l1, genes, family_map=None, seed=0)
    share = fit.compose("lswot", h=h)
    st_lab = fit.st_fam                                   # family_map None -> state family = majority label
    late_share = pd.Series(lL).value_counts(normalize=True).to_dict()
    boards, anchors = {}, {}
    seeds = [int(s) for s in a.seeds.split(",")]
    for s in seeds:
        ref, tru, ceil = data6.sample_board(C1.shape[0], C2.shape[0], s)
        B = scorer6.Board(data6.to_log(C2[tru]), fit.X1[ref], seed=0)
        fl, ce = B.score(fit.X1[ref]), B.score(data6.to_log(C2[ceil]))
        boards[s] = B; anchors[s] = {k: (fl[k], ce[k]) for k in scorer6.W}
    rows = []
    for w in WS:
        sh = endpoint_blend(share, st_lab, late_share, w) if w > 0 else share
        Ce, me = late.emit_x(fit, sh, lam=1.0, h=h, n=5000, seed=7)
        X = data6.to_log(Ce)
        for s in seeds:
            r = boards[s].score(X); sk = scorer6.skills(r, anchors[s])
            rows.append(dict(board=a.board, seed=s, w=w, h=h, frac=frac, **{k: r[k] for k in scorer6.W},
                             **{k: v for k, v in sk.items() if k.startswith("sk_hyp") or k == "headline_hyp"}))
        print(w, round(np.mean([x["headline_hyp"] for x in rows[-len(seeds):]]), 3), round(time.time() - t0), flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(a.out, a.board.split("_")[0] + ".csv"), index=False)


if __name__ == "__main__":
    main()
