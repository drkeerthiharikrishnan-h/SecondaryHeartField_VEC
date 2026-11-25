"""m2_proxy -- bracket-interpolation proxy for M1/M2 on the eligible <= E9.5 ladder (Imaz-Rosshandler 2024 subset).

    python m2_proxy.py <board> [--seeds 0,1]

Construction (identical to the E10.5 generator): LS-WOT is fitted on (t0, t1); the late endpoint is a LATER stage
t_late > t_target; M1 adds phi * dQ_late (harmonised rank-space change t1 -> t_late per label, translated into
each state's quantile descriptor) on top of LS-WOT lambda 1. The target stage t_target (t1 < t_target < t_late)
never enters the generator. Interval fraction f = (t_target - t1) / (t_late - t1).
Variants: phi grid with the full lfc; 'spec' (component shared across labels removed); 'thinL' (late cells
binomially thinned to kappa 0.2 before the lfc is learned -> depth-robustness of the rank harmonisation).
Scoring: scorer6 (veckit-exact) against truth = 1,249 t_target cells, ref = 1,706 t1 cells; floor = copy_last,
ceiling = disjoint t_target sample (board-style anchors, hyperbolic skill).
"""
import os, sys, json, time, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, pandas as pd, scipy.sparse as sp
import data6, scorer6, t1v6, late

DAY = lambda s: float(s[1:])
BOARDS = {   # t0, t1, target, late
    "P1_ant8.5-med8.75>med9.0|med9.5":  (("E8.5", "Anterior"), ("E8.75", "Medial section"), ("E9.0", "Medial section"), ("E9.5", "Medial section")),
    "P2_ant8.5-med8.75>med9.25|med9.5": (("E8.5", "Anterior"), ("E8.75", "Medial section"), ("E9.25", "Medial section"), ("E9.5", "Medial section")),
    "P3_med8.75-med9.0>med9.25|med9.5": (("E8.75", "Medial section"), ("E9.0", "Medial section"), ("E9.25", "Medial section"), ("E9.5", "Medial section")),
    "P4_EP8.5-EP8.75>EP9.0|med9.5":     (("E8.5", "EP"), ("E8.75", "EP"), ("E9.0", "EP"), ("E9.5", "Medial section")),
    "P5_pool7.5-pool8.0>pool8.5|EP9.0": (("E7.5", "Pooled"), ("E8.0", "Pooled"), ("E8.5", "Pooled"), ("E9.0", "EP")),
}
PHIS = [0.0, 0.1, 0.2, 0.33, 0.5, 0.75, 1.0]


def thin(C, k, rng):
    M = sp.csr_matrix(C, copy=True); M.data = rng.binomial(M.data.astype(np.int64), k).astype(float); M.eliminate_zeros()
    return M


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("board"); ap.add_argument("--seeds", default="0,1"); ap.add_argument("--phis", default=None); ap.add_argument("--extra", type=int, default=1)
    ap.add_argument("--out", default=os.path.join(HERE, "out/v9/m2_proxy")); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); t0 = time.time()
    spec = BOARDS[a.board]
    f0, f1, f2, fL = spec
    h = (DAY(f2[0]) - DAY(f1[0])) / (DAY(f1[0]) - DAY(f0[0]))
    frac = (DAY(f2[0]) - DAY(f1[0])) / (DAY(fL[0]) - DAY(f1[0]))
    import model
    pf = model.preflight([data6.PATHS["ext"]])
    assert pf["verdict"] == "PASS"
    C, obs, genes = data6.load_ext()
    lab = obs["celltype_extended_atlas"].astype(str).values
    I = [data6.board_indices(obs, f) for f in spec]
    C0, C1, C2, CL = (C[i] for i in I); l0, l1, l2, lL = (lab[i] for i in I)
    G = len(genes)
    fit = t1v6.Fit(C0, C1, l0, l1, genes, family_map=None, seed=0)
    share = fit.compose("lswot", h=h)
    tech = late.technical_mask(genes)
    ident = np.arange(G)
    labs = sorted(set(l1) & set(lL))
    cp = {l: [l] for l in labs}
    dQL, lfcs, infos, applied = late.build_dq_late(fit, l1, C1, CL, lL, ident, cp, tech=tech)
    # shared-component-removed variant
    names = list(lfcs); Mx = np.vstack([lfcs[n] for n in names]) if names else np.zeros((0, G))
    shared = np.median(Mx, 0) if len(names) >= 3 else np.zeros(G)
    st_lab = late.state_labels(fit, l1)
    dQLs = np.zeros_like(dQL)
    for c, inf in applied.items():
        dQLs[c] = late.dq_from_lfc(fit.Q1[c], lfcs[inf["label"]] - shared, fit.nq)
    # depth-robustness variant: late thinned to kappa 0.2 before learning
    CLt = thin(CL, 0.2, np.random.default_rng(5))
    dQLt, lfct, _, _ = late.build_dq_late(fit, l1, C1, CLt, lL, ident, cp, tech=tech)
    agree = {n: float(np.corrcoef(lfcs[n][lfcs[n] != 0], lfct[n][lfcs[n] != 0])[0, 1]) for n in names if n in lfct}
    print(a.board, "fit", round(time.time() - t0), "s; h", h, "frac", round(frac, 3), "groups", len(names),
          "states with M1", len(applied), flush=True)
    phis = [float(x) for x in a.phis.split(",")] if a.phis else PHIS
    variants = [("full", p, dQL) for p in phis]
    if a.extra:
        variants += [("spec", p, dQLs) for p in (0.2, 0.5)] + [("thinL", p, dQLt) for p in (0.2, 0.5)]
    seeds = [int(s) for s in a.seeds.split(",")]
    boards, anchors = {}, {}
    for s in seeds:
        ref, tru, ceil = data6.sample_board(C1.shape[0], C2.shape[0], s)
        ref_log = fit.X1[ref]
        B = scorer6.Board(data6.to_log(C2[tru]), ref_log, seed=0)
        fl, ce = B.score(ref_log), B.score(data6.to_log(C2[ceil]))
        boards[s] = B; anchors[s] = {k: (fl[k], ce[k]) for k in scorer6.W}
    rows = []
    for s in seeds:
        rows.append(dict(board=a.board, seed=s, variant="ceiling", phi=np.nan, **{k: anchors[s][k][1] for k in scorer6.W}))
    for name, phi, D in variants:
        Ce, me = late.emit_x(fit, share, lam=1.0, h=h, n=5000, seed=7, extra=(phi * D if phi > 0 else None))
        X = data6.to_log(Ce)
        for s in seeds:
            r = boards[s].score(X)
            sk = scorer6.skills(r, anchors[s])
            rows.append(dict(board=a.board, seed=s, variant=name, phi=phi, h=h, frac=frac, **{k: r[k] for k in scorer6.W},
                             **{k: v for k, v in sk.items() if k.startswith("sk_hyp") or k == "headline_hyp"}))
        print(name, phi, round(np.mean([x["headline_hyp"] for x in rows[-len(seeds):]]), 3), round(time.time() - t0), "s", flush=True)
    df = pd.DataFrame(rows)
    tag = a.board.split("_")[0]
    df.to_csv(os.path.join(a.out, f"{tag}.csv"), index=False)
    json.dump(dict(board=a.board, spec=spec, h=h, frac=frac, groups=infos, n_states_M1=len(applied),
                   thin_agreement_r=agree, runtime_s=round(time.time() - t0)),
              open(os.path.join(a.out, f"{tag}_info.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
