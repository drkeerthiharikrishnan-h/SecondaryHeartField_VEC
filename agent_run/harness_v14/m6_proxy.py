"""m6_proxy -- DE-focused variants on the eligible <= E9.5 bracket ladder (round B design support).

    python m6_proxy.py <board> [--seeds 0,1,2]

Variants (each one change vs LS-WOT lambda 1, same emission seed and donors):
  base       LS-WOT lambda 1
  techgate   dQ := 0 for technical genes (mito, ribo, Hb, sex, Malat1, Gm*, dissociation IEG/heat-shock, pseudogenes):
             their E8.5->E9.5-type change is not extrapolated
  lategate   dQ kept only where its sign (mean over quantile rows) agrees with the t1 -> late direction of the
             state's label; disagreeing genes get dQ := 0 (states without a late counterpart unchanged)
  M1cal      + phi dQ_late, phi = 1.15 f (calibrated)
  lategate+M1cal
  hold       composition held at t1 shares (LS-WOT expression)
"""
import os, sys, json, time, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, pandas as pd
import data6, scorer6, t1v6, late, m2_proxy, model



def gate_dq(fit, lfcs, applied, mode):
    dQ = fit.dQ.copy(); nq = fit.nq
    n_zeroed = 0
    for c, inf in applied.items():
        l = lfcs[inf["label"]]
        s = np.sign(dQ[c, :nq].mean(0))
        dis = (l != 0) & (np.sign(l) != s) & (s != 0)
        if mode == "strict":
            dis |= (l == 0)
        dQ[c][:, dis] = 0.0; n_zeroed += int(dis.sum())
    return dQ, n_zeroed


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("board"); ap.add_argument("--seeds", default="0,1,2")
    ap.add_argument("--out", default=os.path.join(HERE, "out/v9/m6_proxy")); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); t0 = time.time()
    assert model.preflight([data6.PATHS["ext"]])["verdict"] == "PASS"
    spec = m2_proxy.BOARDS[a.board]; f0, f1, f2, fL = spec; D = m2_proxy.DAY
    h = (D(f2[0]) - D(f1[0])) / (D(f1[0]) - D(f0[0])); frac = (D(f2[0]) - D(f1[0])) / (D(fL[0]) - D(f1[0]))
    C, obs, genes = data6.load_ext(); lab = obs["celltype_extended_atlas"].astype(str).values
    I = [data6.board_indices(obs, f) for f in spec]
    C0, C1, C2, CL = (C[i] for i in I); l0, l1, l2, lL = (lab[i] for i in I)
    G = len(genes); ident = np.arange(G)
    fit = t1v6.Fit(C0, C1, l0, l1, genes, family_map=None, seed=0)
    share = fit.compose("lswot", h=h); hold = fit.compose("hold", h=h)
    tech_base = late.technical_mask(genes)
    tech_x = late.technical_mask(genes, cross_platform=True) | np.array([g.startswith(("Hsp", "Dnaj")) for g in genes.astype(str)])
    cp = {l: [l] for l in sorted(set(l1) & set(lL))}
    dQL, lfcs, infos, applied = late.build_dq_late(fit, l1, C1, CL, lL, ident, cp, tech=tech_base)
    dQ0 = fit.dQ.copy()
    dQ_tech = dQ0.copy(); dQ_tech[:, :, tech_x] = 0.0
    dQ_gate, nz = gate_dq(fit, lfcs, applied, "agree")
    phi = 1.15 * frac
    seeds = [int(s) for s in a.seeds.split(",")]
    boards, anchors = {}, {}
    for s in seeds:
        ref, tru, ceil = data6.sample_board(C1.shape[0], C2.shape[0], s)
        B = scorer6.Board(data6.to_log(C2[tru]), fit.X1[ref], seed=0)
        fl, ce = B.score(fit.X1[ref]), B.score(data6.to_log(C2[ceil]))
        boards[s] = B; anchors[s] = {k: (fl[k], ce[k]) for k in scorer6.W}
    variants = [("base", dQ0, None, share), ("techgate", dQ_tech, None, share), ("lategate", dQ_gate, None, share),
                ("M1cal", dQ0, phi * dQL, share), ("lategate+M1cal", dQ_gate, phi * dQL, share), ("hold", dQ0, None, hold)]
    rows = []
    for name, dQ, extra, sh in variants:
        fit.dQ = dQ
        Ce, me = late.emit_x(fit, sh, lam=1.0, h=h, n=5000, seed=7, extra=extra)
        X = data6.to_log(Ce)
        for s in seeds:
            r = boards[s].score(X); sk = scorer6.skills(r, anchors[s])
            rows.append(dict(board=a.board, seed=s, variant=name, h=h, frac=frac, n_up=r["n_up"], n_dn=r["n_dn"], chance=boards[s].chance,
                             **{k: r[k] for k in scorer6.W}, **{k: v for k, v in sk.items() if k.startswith("sk_hyp") or k == "headline_hyp"}))
        print(name, round(np.mean([x["headline_hyp"] for x in rows[-len(seeds):]]), 2),
              "DES", round(np.mean([x["de_score"] for x in rows[-len(seeds):]]), 4), "DCS", round(np.mean([x["de_direction"] for x in rows[-len(seeds):]]), 4), flush=True)
    fit.dQ = dQ0
    pd.DataFrame(rows).to_csv(os.path.join(a.out, a.board.split("_")[0] + ".csv"), index=False)
    json.dump(dict(board=a.board, phi=phi, lategate_zeroed=nz, n_tech=int(tech_x.sum())), open(os.path.join(a.out, a.board.split("_")[0] + "_info.json"), "w"))


if __name__ == "__main__":
    main()
