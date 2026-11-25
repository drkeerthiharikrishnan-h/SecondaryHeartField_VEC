"""roundB -- DE-focused round (operator request 2026-10-03, after the HUMAN-RELAYED 57.31 screenshot).

Diagnosis (decision_log V07): the LS-WOT within-state displacement extrapolates the E8.5->E9.5 change, and that change is
dominated by sample/batch genes that do not replicate in an independent 10x dataset of the same window (de Soysa 2019
E8.25->E9.25: Rpl29 +0.72 vs -0.09, Tpm3-rs7, Cwc22, BC004004, Mir99ahg, Gm4258/Gm49708, Rps18, Hspa5/8, Uty) and by
sex genes (D1_seed2 Xist+ cells 10.5% vs 36.3% at E9.5). They occupy the top/bottom DE slots of our prediction.

Two gates on the LS-WOT displacement dQ (per state, per gene; still the K2 quantile-transport mechanism, no K3):
  repgate   keep dQ[c,:,g] only if the independent de Soysa within-label change (E8.25->E9.25, harmonised rank space)
            has the same sign; genes de Soysa cannot measure (detected in < 0.1% of its cells) and sex genes get dQ := 0. States whose
            label is not observed at both de Soysa stages use the median over observed labels.
  lategate  keep dQ[c,:,g] only where its sign agrees with the E9.5->E14.5 consensus direction (Feng 2022 + Wang 2026)
            of the state's label (states with a late counterpart only; genes without a late estimate unchanged).
Proxy evidence for the late gate (m6_proxy, 5 boards x 3 seeds): headline +0.6..+4.3 on 5/5, DCS up on 5/5.

    python roundB.py --out out/v9/roundB
B1 = R1 + lategate; B2 = R1 + repsoft; B3 = R1 + repsoft + lategate; B4 = B3 + M1 phi 0.2; B5 = B3 + M1 phi 0.4.
repsoft (final form): dQ *= clip(lfc_deSoysa / lfc_challenge, 0, 1) per state and gene (see repsoft()).
"""
import os, sys, json, time, argparse
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, pandas as pd, scipy.sparse as sp, anndata as ad
import data6, t1v6, vemodel, late, late_data, model
from roundA import thin_paired, write, KAPPA, SEED


def desoysa_lfc(panel, tech, min_cells=30):
    A = ad.read_h5ad(data6.PATHS["deSoysa2019_WT_panel.h5ad"])
    assert list(A.var_names) == list(panel)
    C, _ = data6.recover_counts(A.X); st = A.obs["stage"].astype(str).values; lab = A.obs["predicted_celltype"].astype(str).values
    G = len(panel); ident = np.arange(G); out = {}
    for l in sorted(set(lab)):
        ia = np.where((lab == l) & (st == "E8.25"))[0]; ib = np.where((lab == l) & (st == "E9.25"))[0]
        if min(len(ia), len(ib)) >= min_cells:
            out[l], _ = late.harmonised_lfc(C[ia], C[ib], ident, G, tech=tech)
    M = np.vstack(list(out.values()))
    glob = np.median(M, 0)
    absent = np.asarray((C > 0).mean(0)).ravel() < 1e-3          # genes the independent dataset cannot measure
    return out, glob, absent


def challenge_lfc(CH, panel, tech, min_cells=30):
    """Within-label harmonised E8.5 -> E9.5 change of the challenge itself (labels present at both stages)."""
    G = len(panel); ident = np.arange(G); out = {}
    C0, C1, l0, l1 = CH["E8.5"]["C"], CH["E9.5"]["C"], CH["E8.5"]["lab"], CH["E9.5"]["lab"]
    for l in sorted(set(l0) & set(l1)):
        i0, i1 = np.where(l0 == l)[0], np.where(l1 == l)[0]
        if min(len(i0), len(i1)) >= min_cells:
            out[l], _ = late.harmonised_lfc(C0[i0], C1[i1], ident, G, tech=tech)
    return out, np.median(np.vstack(list(out.values())), 0)


def repsoft(fit, st_lab, ds, ds_glob, ch, ch_glob, force, eps=0.05):
    """dQ[c,:,g] *= w, w = clip(lfc_deSoysa / lfc_challenge, 0, 1): the fraction of the challenge's E8.5->E9.5 within-label
    change that an independent 10x dataset of the same window reproduces (same sign, up to the same size). Genes whose
    challenge change is negligible (|lfc| < eps) keep w = 1; `force` genes get w = 0."""
    dQ = fit.dQ.copy(); W = np.ones((fit.K, fit.G), np.float32)
    for c in range(fit.K):
        l = st_lab[c]
        r = ds.get(l, ds_glob); q = ch.get(l, ch_glob)
        w = np.where(np.abs(q) >= eps, np.clip(r / np.where(np.abs(q) >= eps, q, 1.0), 0.0, 1.0), 1.0)
        w[force] = 0.0
        W[c] = w; dQ[c] *= w[None, :]
    return dQ, W


def gate(fit, st_lab, ref, glob=None, strict=False, states=None, force=None):
    """Zero dQ where the reference direction disagrees in sign (if strict, also where it is 0); `force` = genes always
    zeroed (unmeasurable in the reference dataset, or sex genes)."""
    dQ = fit.dQ.copy(); nq = fit.nq; n0 = 0; rep = {}
    for c in range(fit.K):
        if states is not None and c not in states:
            continue
        l = st_lab[c]
        r = ref.get(l, glob) if glob is not None else ref.get(l)
        if r is None:
            continue
        s = np.sign(dQ[c, :nq].mean(0))
        z = (r != 0) & (np.sign(r) != s) & (s != 0)
        if strict:
            z |= (r == 0)
        if force is not None:
            z |= force
        dQ[c][:, z] = 0.0; n0 += int(z.sum()); rep[int(c)] = dict(label=l, src="own" if l in ref else "global", zeroed=int(z.sum()))
    return dQ, n0, rep


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=os.path.join(HERE, "out/v9/roundB")); a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True); t0 = time.time()
    P = data6.PATHS
    pf = model.preflight([P["E85"], P["E95"], P["genes"], P["feng2022"], P["wang2026"], P["deSoysa2019_WT_panel.h5ad"]])
    CH = data6.load_challenge(); panel = list(CH["E9.5"]["genes"]); G = len(panel)
    lab1 = CH["E9.5"]["lab"]; C1 = CH["E9.5"]["C"]
    fit = t1v6.Fit(CH["E8.5"]["C"], C1, CH["E8.5"]["lab"], lab1, np.array(panel), family_map=vemodel.FAMILY, rate=t1v6.RATE_CHALLENGE, seed=0)
    share = fit.compose("lswot", h=1.0)
    pb95 = np.asarray(data6.to_log(C1).mean(0)).ravel(); pb85 = np.asarray(data6.to_log(CH["E8.5"]["C"]).mean(0)).ravel()
    FC, flab, f2p, frep = late_data.load_feng_e145(panel)
    tech = late.technical_mask(panel, cross_platform=True)
    W = ad.read_h5ad(P["wang2026"]); w2p = pd.Index(panel).get_indexer(W.var_names.astype(str))
    keep = np.load(os.path.join(HERE, "out/v9/xplat/xplat_keep_mask.npy"))
    cons = late.Consensus(G, (FC, flab, f2p), (sp.csr_matrix(W.X), W.obs["cell_type"].astype(str).values, w2p), keep=keep, tech=tech)
    dQL, lfc_late, app = late.build_dq_late_consensus(fit, lab1, C1, cons)
    st_lab = late.state_labels(fit, lab1)
    sexm = np.isin(np.array(panel), data6.SEX_GENES)
    ds, ds_glob, ds_absent = desoysa_lfc(panel, sexm)
    chl, ch_glob = challenge_lfc(CH, panel, sexm)
    force = ds_absent | sexm
    dQ0 = fit.dQ.copy()
    dQ_late, nz_late, rep_late = gate(fit, st_lab, lfc_late, glob=None, strict=False, states=set(app))
    dQ_rep, Wrep = repsoft(fit, st_lab, ds, ds_glob, chl, ch_glob, force); nz_rep = float(1 - Wrep.mean())
    np.save(os.path.join(a.out, "repsoft_weights.npy"), Wrep)
    fit.dQ = dQ_rep; dQ_both, nz_both, _ = gate(fit, st_lab, lfc_late, glob=None, strict=False, states=set(app)); fit.dQ = dQ0
    dQ_ls = dQ_late.copy(); dQ_ls[:, :, sexm] = 0.0          # sexfix: no extrapolation of sex-linked genes (embryo sex mix is random)
    # batchfix: the challenge's top whole-sample E8.5->E9.5 movers (|d01| >= 0.25) that an independent 10x dataset of the same
    # window (de Soysa E8.25->E9.25) does not reproduce (opposite sign or < 25% of the size), plus movers (|d01| >= 0.1) that
    # de Soysa cannot measure, are treated as sample/batch effects and not extrapolated.
    DS = ad.read_h5ad(P["deSoysa2019_WT_panel.h5ad"]); Cds, _ = data6.recover_counts(DS.X); dst = DS.obs["stage"].astype(str).values
    dds = np.asarray(data6.to_log(Cds[dst == "E9.25"]).mean(0)).ravel() - np.asarray(data6.to_log(Cds[dst == "E8.25"]).mean(0)).ravel()
    d01 = pb95 - pb85
    batch = ((np.abs(d01) >= 0.25) & ((np.sign(dds) != np.sign(d01)) | (np.abs(dds) < 0.25 * np.abs(d01)))) | ((np.abs(d01) >= 0.1) & ds_absent)
    batch &= ~sexm
    json.dump(sorted([panel[i] for i in np.where(batch)[0]]), open(os.path.join(a.out, "batchfix_genes.json"), "w"))
    print("batchfix genes", int(batch.sum()), flush=True)
    dQ_lsb = dQ_ls.copy(); dQ_lsb[:, :, batch] = 0.0
    print("fit+gates", round(time.time() - t0), "s; zeroed late", nz_late, "rep", nz_rep, flush=True)
    base_kn = dict(lam=1.0, rate="56.46", K1="lswot", kappa=KAPPA, seed=SEED, K3="none")
    Ce, me = late.emit_x(fit, share, lam=1.0, h=1.0, n=5000, seed=SEED)
    Xb = data6.to_log(thin_paired(Ce, None, KAPPA, SEED)[0]); pbB = np.asarray(Xb.mean(0)).ravel()
    reps = []
    for name, dQ, phi, desc in (("B1", dQ_late, 0.0, "lategate"), ("B2", dQ_rep, 0.0, "repsoft"), ("B3", dQ_both, 0.0, "repsoft+lategate"),
                                ("B4", dQ_both, 0.2, "repsoft+lategate+M1 phi 0.2"), ("B5", dQ_both, 0.4, "repsoft+lategate+M1 phi 0.4"),
                                ("C1", dQ_ls, 0.0, "sexfix+lategate"), ("C2", dQ_ls, 0.2, "sexfix+lategate+M1 phi 0.2"),
                                ("C3", dQ_ls, 0.4, "sexfix+lategate+M1 phi 0.4"), ("C4", dQ_ls, 0.6, "sexfix+lategate+M1 phi 0.6"),
                                ("D1", dQ_lsb, 0.0, "sexfix+batchfix+lategate"), ("D2", dQ_lsb, 0.2, "sexfix+batchfix+lategate+M1 phi 0.2"),
                                ("D3", dQ_lsb, 0.4, "sexfix+batchfix+lategate+M1 phi 0.4"), ("D4", dQ_lsb, 0.6, "sexfix+batchfix+lategate+M1 phi 0.6")):
        fit.dQ = dQ
        Cm, mm = late.emit_x(fit, share, lam=1.0, h=1.0, n=5000, seed=SEED, extra=(phi * dQL if phi > 0 else None))
        fit.dQ = dQ0
        assert (mm["donor"] == me["donor"]).all()
        Cd, ch = thin_paired(Ce, Cm, KAPPA, SEED); X = data6.to_log(Cd)
        rr, pb = write(name, X, mm, fit, CH, panel, a.out, f"v9 {name} = R1 recipe + {desc}", dict(base_kn, gates=desc, M1_phi=phi), pb95, pb85,
                       dict(n_cells_changed=int(ch.sum())))
        d = pb - pb95; o = np.argsort(d)
        rr["top_up"] = [(panel[i], round(float(d[i]), 3)) for i in o[::-1][:20]]; rr["top_dn"] = [(panel[i], round(float(d[i]), 3)) for i in o[:20]]
        rr["pb_shift_vs_R1_sd"] = float(np.std(pb - pbB))
        reps.append(rr)
    dB = pbB - pb95; o = np.argsort(dB)
    json.dump(dict(candidates=reps, preflight=pf["verdict"], zeroed=dict(late=nz_late, rep=nz_rep, both=nz_both),
                   R1_top_up=[(panel[i], round(float(dB[i]), 3)) for i in o[::-1][:20]], R1_top_dn=[(panel[i], round(float(dB[i]), 3)) for i in o[:20]],
                   desoysa_labels=sorted(ds), runtime_s=round(time.time() - t0)), open(os.path.join(a.out, "roundB_report.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
