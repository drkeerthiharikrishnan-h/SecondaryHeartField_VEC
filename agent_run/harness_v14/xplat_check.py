"""xplat_check -- cross-platform reproducibility of the M1 late direction (prompt v9 Section 3 harmonisation check).

For each E9.5 label with a ventricular counterpart, the harmonised E9.5 -> E14.5 lfc is learned twice: from Feng 2022
(Drop-seq, whole heart) and from Wang 2026 GSE294340 controls (10x 3' v3.1, ventricles; same platform family as the
challenge). Reports per-group Pearson r, regression slope of Wang on Feng (attenuation = reproducible fraction),
sign agreement for |lfc| > 0.5, and the same for the cross-group SHARED component. Writes out/v9/xplat/*.
Also writes the agreement mask used by the 'xplat' gene filter: a gene is dropped from M1 when both sources
measure it in a matched group and their lfc disagree in sign with |lfc_feng| > 0.5 and |lfc_wang| > 0.5, or when
the gene is detected in Feng but not in Wang for every matched group (platform-specific detection).
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, pandas as pd, scipy.sparse as sp, anndata as ad
import data6, late, late_data, model

PAIRS = {  # E9.5 label(s) -> (Feng types, Wang types)
    "V-CM": (["V-CM"], ["regular ventricular cardiac myocyte"], ["regular ventricular cardiac myocyte"]),
    "OFT/RV-CM": (["OFT/RV-CM"], ["regular ventricular cardiac myocyte"], ["regular ventricular cardiac myocyte"]),
    "AVC-CM": (["AVC-CM"], ["regular ventricular cardiac myocyte"], ["regular ventricular cardiac myocyte"]),
    "Endocardium": (["Endocardium"], ["endocardial cell", "valve endothelial cell"], ["endocardial cell"]),
    "Proepicardium": (["Proepicardium"], ["mesothelial cell of epicardium"], ["mesothelial cell of epicardium"]),
    "cushion_mesenchyme": (["Endocardium"], ["valve interstitial cell"], ["valve interstitial cell"]),
    "EPDC_fibroblast": (["Proepicardium", "JCF"], ["fibroblast of cardiac tissue"], ["fibroblast of cardiac tissue"]),
}


def main():
    out = os.path.join(HERE, "out/v9/xplat"); os.makedirs(out, exist_ok=True)
    P = data6.PATHS
    pf = model.preflight([P["E95"], P["genes"], P["feng2022"], P["wang2026"]])
    CH = data6.load_challenge(); panel = list(CH["E9.5"]["genes"]); G = len(panel)
    lab1 = CH["E9.5"]["lab"]; C1 = CH["E9.5"]["C"]
    FC, flab, f2p, _ = late_data.load_feng_e145(panel)
    W = ad.read_h5ad(P["wang2026"]); WC = sp.csr_matrix(W.X); wlab = W.obs["cell_type"].astype(str).values
    w2p = pd.Index(panel).get_indexer(W.var_names.astype(str))
    tech = late.technical_mask(panel, cross_platform=True)
    tech0 = late.technical_mask(panel, cross_platform=False)
    rows, LF, LW = [], {}, {}
    for name, (l1s, ft, wt) in PAIRS.items():
        i1 = np.where(np.isin(lab1, l1s))[0]; iF = np.where(np.isin(flab, ft))[0]; iW = np.where(np.isin(wlab, wt))[0]
        for tag, tm in (("base_mask", tech0), ("xplat_mask", tech)):
            lf, inf_f = late.harmonised_lfc(C1[i1], FC[iF], f2p, G, tech=tm)
            lw, inf_w = late.harmonised_lfc(C1[i1], WC[iW], w2p, G, tech=tm)
            both = (lf != 0) & (lw != 0)
            r = float(np.corrcoef(lf[both], lw[both])[0, 1]); slope = float((lf[both] @ lw[both]) / (lf[both] @ lf[both]))
            big = both & (np.abs(lf) > 0.5) & (np.abs(lw) > 0.5)
            rows.append(dict(group=name, mask=tag, n_E95=len(i1), n_feng=len(iF), n_wang=len(iW), n_both=int(both.sum()),
                             r=round(r, 3), slope_wang_on_feng=round(slope, 3), sign_agree_big=round(float((np.sign(lf[big]) == np.sign(lw[big])).mean()), 3),
                             n_big=int(big.sum())))
            if tag == "xplat_mask":
                LF[name], LW[name] = lf, lw
    df = pd.DataFrame(rows); df.to_csv(os.path.join(out, "xplat_groups.csv"), index=False)
    # shared component across the ventricular groups (CM + endocardium + epicardium)
    core = ["V-CM", "OFT/RV-CM", "AVC-CM", "Endocardium", "Proepicardium"]
    MF = np.vstack([LF[n] for n in core]); MW = np.vstack([LW[n] for n in core])
    ok = (MF != 0).all(0) & (MW != 0).all(0)
    sF, sW = np.median(MF[:, ok], 0), np.median(MW[:, ok], 0)
    shared = dict(n=int(ok.sum()), r=float(np.corrcoef(sF, sW)[0, 1]), slope=float(sF @ sW / (sF @ sF)))
    specF = MF[:, ok] - sF; specW = MW[:, ok] - sW
    spec = dict(r=float(np.corrcoef(specF.ravel(), specW.ravel())[0, 1]), slope=float((specF.ravel() @ specW.ravel()) / (specF.ravel() @ specF.ravel())))
    # gene mask: drop genes contradicted across platforms in any matched group, or detected only in Feng
    drop = np.zeros(G, bool); seen_w = np.zeros(G, bool); seen_f = np.zeros(G, bool)
    for n in PAIRS:
        lf, lw = LF[n], LW[n]
        drop |= (lf != 0) & (lw != 0) & (np.sign(lf) != np.sign(lw)) & (np.abs(lf) > 0.5) & (np.abs(lw) > 0.5)
        seen_w |= lw != 0; seen_f |= lf != 0
    drop |= seen_f & ~seen_w
    keep = ~drop
    np.save(os.path.join(out, "xplat_keep_mask.npy"), keep)
    np.savez_compressed(os.path.join(out, "xplat_lfc.npz"), names=np.array(list(PAIRS)), feng=np.vstack([LF[n] for n in PAIRS]).astype(np.float32),
                        wang=np.vstack([LW[n] for n in PAIRS]).astype(np.float32), genes=np.array(panel))
    gi = np.array(panel)
    top_shared = dict(feng_up=[(gi[ok][i], round(float(sF[i]), 2), round(float(sW[i]), 2)) for i in np.argsort(-sF)[:25]],
                      feng_down=[(gi[ok][i], round(float(sF[i]), 2), round(float(sW[i]), 2)) for i in np.argsort(sF)[:25]])
    rep = dict(preflight=pf["verdict"], groups=rows, shared=shared, specific=spec, n_dropped=int(drop.sum()),
               n_contradicted=int((drop & seen_w).sum()), n_feng_only=int((seen_f & ~seen_w).sum()), top_shared=top_shared)
    json.dump(rep, open(os.path.join(out, "xplat_report.json"), "w"), indent=1, default=str)
    print(df.to_string()); print(json.dumps(dict(shared=shared, specific=spec, n_dropped=rep["n_dropped"], n_contradicted=rep["n_contradicted"], n_feng_only=rep["n_feng_only"])))
    print(top_shared["feng_up"][:15]); print(top_shared["feng_down"][:15])


if __name__ == "__main__":
    main()
