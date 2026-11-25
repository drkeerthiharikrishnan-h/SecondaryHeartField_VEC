"""m7_proxy -- replication gate (round B 'repgate') on the ladder: the t0->t1 displacement is kept only where an
INDEPENDENT pair of embryo samples at the same two stages (other anatomy series of the Imaz-Rosshandler subset) shows
the same within-label sign. Variants: base, repgate, repgate+lategate, repgate+lategate+M1cal.
    python m7_proxy.py <board>
"""
import os, sys, json, time, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, pandas as pd
import data6, scorer6, t1v6, late, m2_proxy, model
from m6_proxy import gate_dq

REPL = {  # board -> independent (t0, t1) pair at the same stages
    "P1_ant8.5-med8.75>med9.0|med9.5": (("E8.5", "EP"), ("E8.75", "EP")),
    "P2_ant8.5-med8.75>med9.25|med9.5": (("E8.5", "EP"), ("E8.75", "EP")),
    "P3_med8.75-med9.0>med9.25|med9.5": (("E8.75", "EP"), ("E9.0", "EP")),
    "P4_EP8.5-EP8.75>EP9.0|med9.5": (("E8.5", "Anterior"), ("E8.75", "Medial section")),
}


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("board"); ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--out", default=os.path.join(HERE, "out/v9/m7_proxy")); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); t0 = time.time()
    assert model.preflight([data6.PATHS["ext"]])["verdict"] == "PASS"
    spec = m2_proxy.BOARDS[a.board]; f0, f1, f2, fL = spec; D = m2_proxy.DAY
    h = (D(f2[0]) - D(f1[0])) / (D(f1[0]) - D(f0[0])); frac = (D(f2[0]) - D(f1[0])) / (D(fL[0]) - D(f1[0]))
    C, obs, genes = data6.load_ext(); lab = obs["celltype_extended_atlas"].astype(str).values
    I = [data6.board_indices(obs, f) for f in spec]
    C0, C1, C2, CL = (C[i] for i in I); l0, l1, l2, lL = (lab[i] for i in I)
    r0, r1 = (data6.board_indices(obs, f) for f in REPL[a.board])
    G = len(genes); ident = np.arange(G); tech = late.technical_mask(genes)
    fit = t1v6.Fit(C0, C1, l0, l1, genes, family_map=None, seed=0)
    share = fit.compose("lswot", h=h)
    ref = {}
    for l in sorted(set(lab[r0]) & set(lab[r1])):
        ia, ib = r0[lab[r0] == l], r1[lab[r1] == l]
        if min(len(ia), len(ib)) >= 30:
            ref[l], _ = late.harmonised_lfc(C[ia], C[ib], ident, G, tech=tech)
    glob = np.median(np.vstack(list(ref.values())), 0)
    rr = np.concatenate([r0, r1]); absent = np.asarray((C[rr] > 0).mean(0)).ravel() < 1e-3
    force = absent | np.isin(genes.astype(str), data6.SEX_GENES)
    st_lab = late.state_labels(fit, l1)
    dQ0 = fit.dQ.copy(); nq = fit.nq
    dQr = dQ0.copy(); nzr = 0
    for c in range(fit.K):
        r = ref.get(st_lab[c], glob); s = np.sign(dQ0[c, :nq].mean(0))
        z = ((r != 0) & (np.sign(r) != s) & (s != 0)) | force
        dQr[c][:, z] = 0.0; nzr += int(z.sum())
    cp = {l: [l] for l in sorted(set(l1) & set(lL))}
    dQL, lfcs, infos, applied = late.build_dq_late(fit, l1, C1, CL, lL, ident, cp, tech=tech)
    fit.dQ = dQr; dQrl, _ = gate_dq(fit, lfcs, applied, "agree"); fit.dQ = dQ0
    phi = 1.15 * frac
    seeds = [int(s) for s in a.seeds.split(",")]
    boards, anchors = {}, {}
    for s in seeds:
        rf, tru, ceil = data6.sample_board(C1.shape[0], C2.shape[0], s)
        B = scorer6.Board(data6.to_log(C2[tru]), fit.X1[rf], seed=0)
        fl, ce = B.score(fit.X1[rf]), B.score(data6.to_log(C2[ceil]))
        boards[s] = B; anchors[s] = {k: (fl[k], ce[k]) for k in scorer6.W}
    rows = []
    for name, dQ, extra in (("base", dQ0, None), ("repgate", dQr, None), ("repgate+lategate", dQrl, None), ("repgate+lategate+M1cal", dQrl, phi * dQL)):
        fit.dQ = dQ
        Ce, me = late.emit_x(fit, share, lam=1.0, h=h, n=5000, seed=7, extra=extra); fit.dQ = dQ0
        X = data6.to_log(Ce)
        for s in seeds:
            r = boards[s].score(X); sk = scorer6.skills(r, anchors[s])
            rows.append(dict(board=a.board, seed=s, variant=name, **{k: r[k] for k in scorer6.W},
                             **{k: v for k, v in sk.items() if k.startswith("sk_hyp") or k == "headline_hyp"}))
        print(name, round(np.mean([x["headline_hyp"] for x in rows[-len(seeds):]]), 2), "DES", round(np.mean([x["de_score"] for x in rows[-len(seeds):]]), 4),
              "DCS", round(np.mean([x["de_direction"] for x in rows[-len(seeds):]]), 4), flush=True)
    pd.DataFrame(rows).to_csv(os.path.join(a.out, a.board.split("_")[0] + ".csv"), index=False)
    json.dump(dict(board=a.board, repl=REPL[a.board], n_ref_labels=len(ref), zeroed=nzr), open(os.path.join(a.out, a.board.split("_")[0] + "_info.json"), "w"))


if __name__ == "__main__":
    main()
