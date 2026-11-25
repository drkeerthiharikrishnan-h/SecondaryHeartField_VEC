"""m3_proxy -- does M3 (seeding emergent states from the nearest real t1 cells) move MMD in the right direction?

    python m3_proxy.py [--board P5...] [--seeds 0,1,2]

Pre-specified rule (no access to the target stage): an emergent state is a late-stage label with >= 1% share
at t_late and <= 5 cells at t1; its parent is the t1 label (>= 50 cells) whose log mean-abundance profile has the
highest Spearman correlation with the emergent label's late profile (genes detected in >= 5% of both). Each
emergent state replaces round(rho * 5000) BASE cells of its parent with parent cells displaced phi_e of the way
along the harmonised parent -> late-state axis. BASE = LS-WOT lambda 1 (phi 0). rho in {0.02, 0.05}.
"""
import os, sys, json, time, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, pandas as pd, scipy.sparse as sp
from scipy.stats import spearmanr
import data6, scorer6, t1v6, late, m2_proxy, model


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--board", default="P5_pool7.5-pool8.0>pool8.5|EP9.0")
    ap.add_argument("--seeds", default="0,1,2"); ap.add_argument("--out", default=os.path.join(HERE, "out/v9/m3_proxy"))
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); t0 = time.time()
    assert model.preflight([data6.PATHS["ext"]])["verdict"] == "PASS"
    spec = m2_proxy.BOARDS[a.board]; f0, f1, f2, fL = spec; D = m2_proxy.DAY
    h = (D(f2[0]) - D(f1[0])) / (D(f1[0]) - D(f0[0]))
    C, obs, genes = data6.load_ext(); lab = obs["celltype_extended_atlas"].astype(str).values
    I = [data6.board_indices(obs, f) for f in spec]
    C0, C1, C2, CL = (C[i] for i in I); l0, l1, l2, lL = (lab[i] for i in I)
    G = len(genes); ident = np.arange(G); tech = late.technical_mask(genes)
    fit = t1v6.Fit(C0, C1, l0, l1, genes, family_map=None, seed=0)
    share = fit.compose("lswot", h=h)
    sL = pd.Series(lL).value_counts(normalize=True); c1 = pd.Series(l1).value_counts()
    emerg = [l for l in sL.index if sL[l] >= 0.01 and c1.get(l, 0) <= 5]
    mu1 = {l: late.group_stats(C1[l1 == l]) for l in c1.index if c1[l] >= 50}
    table, par_info = {}, {}
    for e in emerg:
        muE, pE, _ = late.group_stats(CL[lL == e])
        best, br = None, -2
        for l, (m, p, n) in mu1.items():
            ok = (p >= 0.05) & (pE >= 0.05) & ~tech
            r = spearmanr(np.log(m[ok]), np.log(muE[ok])).correlation
            if r > br:
                best, br = l, r
        table[e] = ([best], [e]); par_info[e] = dict(parent=best, rho_profile=round(float(br), 3), late_share=round(float(sL[e]), 4))
    print("emergent", par_info, flush=True)
    boards, anchors = {}, {}
    seeds = [int(s) for s in a.seeds.split(",")]
    for s in seeds:
        ref, tru, ceil = data6.sample_board(C1.shape[0], C2.shape[0], s)
        B = scorer6.Board(data6.to_log(C2[tru]), fit.X1[ref], seed=0)
        fl, ce = B.score(fit.X1[ref]), B.score(data6.to_log(C2[ceil]))
        boards[s] = B; anchors[s] = {k: (fl[k], ce[k]) for k in scorer6.W}
    Ce, me = late.emit_x(fit, share, lam=1.0, h=h, n=5000, seed=7)
    # truth composition of the emergent labels (reported, never used)
    tshare = pd.Series(l2).value_counts(normalize=True)
    rows = []
    def score(name, X, extra):
        for s in seeds:
            r = boards[s].score(X); sk = scorer6.skills(r, anchors[s])
            rows.append(dict(variant=name, seed=s, **{k: r[k] for k in scorer6.W},
                             **{k: v for k, v in sk.items() if k.startswith("sk_hyp") or k == "headline_hyp"}, **extra))
        print(name, round(np.mean([x["headline_hyp"] for x in rows[-len(seeds):]]), 3), flush=True)
    score("BASE", data6.to_log(Ce), {})
    for rho in (0.02, 0.05):
        # states whose parent cannot supply rho*5000 cells are skipped (rule fixed before scoring)
        avail = pd.Series(l1[me["donor"]]).value_counts()
        need = {}
        for e, (p, _) in table.items():
            need.setdefault(p[0], []).append(e)
        states = [e for p, es in need.items() for e in es if avail.get(p, 0) >= int(round(rho * 5000)) * len(es) + 1]
        Cn, mn, rep, used = late.seed_emergent(fit, l1, C1, Ce, me, CL, lL, ident, states, rho=rho, phi_e=0.5, seed=7,
                                                tech=tech, table=table)
        score(f"M3_rho{rho}", data6.to_log(Cn), dict(rho=rho, n_states=len(states), n_replaced=int(used.sum())))
    df = pd.DataFrame(rows); df.to_csv(os.path.join(a.out, "m3_proxy.csv"), index=False)
    json.dump(dict(board=a.board, emergent=par_info, truth_share_emergent={e: round(float(tshare.get(e, 0)), 4) for e in emerg},
                   runtime_s=round(time.time() - t0)), open(os.path.join(a.out, "m3_proxy_info.json"), "w"), indent=1)
    print(df.groupby("variant")[["sk_hyp_de_score", "sk_hyp_de_direction", "sk_hyp_mmd_u", "sk_hyp_variogram", "headline_hyp"]].mean().round(2))


if __name__ == "__main__":
    main()
