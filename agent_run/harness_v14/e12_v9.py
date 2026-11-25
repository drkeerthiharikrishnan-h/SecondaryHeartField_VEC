"""e12_v9 -- E12.5 submission (never board-submitted) with the v9 mechanisms (prompt v9 Section 7).

    python e12_v9.py --phi <phi_E12> --rho 0.02 --comp_frac <f> --kappa 0.8 --out out/v9/E12_final
    python e12_v9.py --sensitivity 1 --out out/v9/E12_sens        # grid over phi_E12 x rho (stats only)

Recipe: LS-WOT lambda 1 at a = 2.19 (h = 3, damp 0.7) with the 56.46 per-family rates; composition = LS-WOT
log-ratio extrapolation x literature priors (beta 0.4, lit/prior_E12.5.json) x log-share interpolation toward the
Feng 2022 E14.5 lineage-mapped endpoint at the calibrated fraction (model.apply_endpoint, lam = comp_frac);
M1 = phi_E12 * dQ_late (all families with a late counterpart, cross-platform gene mask); M3 = emergent cushion
mesenchyme, EPDC-fibroblast and mural (SMC/pericyte) states at rho each (phi_e 0.5); K4 kappa; no K3.
"""
import os, sys, json, time, argparse, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, pandas as pd, scipy.sparse as sp, anndata as ad
from scipy.stats import spearmanr
import data6, t1v6, vemodel, late, late_data, model
from roundA import thin_paired, sha

M3_E12 = ["cushion_mesenchyme", "EPDC_fibroblast", "mural_SMC"]


def setup(gene_filter="consensus"):
    P = data6.PATHS
    pf = model.preflight([P["E85"], P["E95"], P["genes"], P["feng2022"], P["wang2026"]])
    CH = data6.load_challenge(); panel = list(CH["E9.5"]["genes"])
    lab1 = CH["E9.5"]["lab"]; C1 = CH["E9.5"]["C"]
    fit = t1v6.Fit(CH["E8.5"]["C"], C1, CH["E8.5"]["lab"], lab1, np.array(panel), family_map=vemodel.FAMILY,
                   rate=t1v6.RATE_CHALLENGE, seed=0)
    FC, flab, f2p, frep = late_data.load_feng_e145(panel)
    tech = late.technical_mask(panel, cross_platform=True)
    cons = None
    if gene_filter == "consensus":
        W = ad.read_h5ad(P["wang2026"]); w2p = pd.Index(panel).get_indexer(W.var_names.astype(str))
        keep = np.load(os.path.join(HERE, "out/v9/xplat/xplat_keep_mask.npy"))
        cons = late.Consensus(len(panel), (FC, flab, f2p), (sp.csr_matrix(W.X), W.obs["cell_type"].astype(str).values, w2p), keep=keep, tech=tech)
        dQ, lfcs, applied = late.build_dq_late_consensus(fit, lab1, C1, cons)
    else:
        dQ, lfcs, infos, applied = late.build_dq_late(fit, lab1, C1, FC, flab, f2p, late.M1_COUNTERPART, tech=tech)
    pb95 = np.asarray(data6.to_log(C1).mean(0)).ravel(); pb85 = np.asarray(data6.to_log(CH["E8.5"]["C"]).mean(0)).ravel()
    return dict(pf=pf, CH=CH, panel=panel, lab1=lab1, C1=C1, fit=fit, FC=FC, flab=flab, f2p=f2p, frep=frep, tech=tech, cons=cons,
                dQ=dQ, applied=applied, pb95=pb95, pb85=pb85)


def composition(S, comp_frac, beta=0.4):
    fit = S["fit"]
    pj = json.load(open(os.path.join(HERE, "lit/prior_E12.5.json")))
    pri = np.array([pj.get(f, 0.0) for f in fit.st_fam])
    share = fit.compose("lswot", h=3.0, prior_state=pri, beta=beta)
    e_share, n_ep = model.endpoint_shares(data6.PATHS["feng2022"])
    w = comp_frac * 5.0 / 3.0                      # apply_endpoint uses lam = w * days / 5
    share2, s_fc, s_new, s_end = model.apply_endpoint(share, fit.st_fam, e_share, w, 3.0)
    return share2, dict(forecast=s_fc, blended=s_new, endpoint=s_end, comp_frac=comp_frac, n_E14_5=n_ep)


def build(S, share, phi, rho, kappa, seed=7, phi_e=0.5):
    fit = S["fit"]
    Ce, me = late.emit_x(fit, share, lam=1.0, h=3.0, n=5000, seed=seed, extra=(phi * S["dQ"] if phi > 0 else None))
    rep = {}
    Cn, mn = Ce, dict(me, emergent=np.array([""] * Ce.shape[0], dtype=object))
    if rho > 0:
        Cn, mn, rep, used = late.seed_emergent(fit, S["lab1"], S["C1"], Ce, me, S["FC"], S["flab"], S["f2p"], M3_E12, rho=rho,
                                               phi_e=phi_e, seed=seed, tech=S["tech"], cons=S["cons"])
    Cd, ch = thin_paired(Ce, Cn if rho > 0 else None, kappa, seed) if kappa < 1 else (Cn, None)
    return data6.to_log(Cd), mn, rep


def stats(S, X, mn):
    pb = np.asarray(X.mean(0), dtype=np.float64).ravel(); d = pb - S["pb95"]; e = S["pb95"] > 0; d01 = S["pb95"] - S["pb85"]
    fam = S["fit"].st_fam[mn["state"]]
    return dict(F2_spearman=float(spearmanr(d[e], S["pb95"][e]).correlation), F2_n25=int((np.abs(d) >= .25).sum()),
                fwd_slope=float(d @ d01 / (d01 @ d01)), genes_per_cell=float(np.diff(sp.csr_matrix(X).indptr).mean()),
                family_share=pd.Series(fam).value_counts(normalize=True).round(4).to_dict(),
                emergent=pd.Series(mn["emergent"]).value_counts().to_dict())


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--phi", type=float, default=0.0); ap.add_argument("--rho", type=float, default=0.02)
    ap.add_argument("--comp_frac", type=float, default=0.3); ap.add_argument("--kappa", type=float, default=0.8)
    ap.add_argument("--gene_filter", default="consensus"); ap.add_argument("--sensitivity", type=int, default=0)
    ap.add_argument("--phis", default="0,0.2,0.4,0.6,0.8"); ap.add_argument("--rhos", default="0,0.02,0.05")
    ap.add_argument("--out", required=True); a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); t0 = time.time()
    S = setup(a.gene_filter)
    share, comp = composition(S, a.comp_frac)
    if a.sensitivity:
        rows = []
        Xref, mref, _ = build(S, share, a.phi, a.rho, a.kappa)
        pbref = np.asarray(Xref.mean(0)).ravel()
        for phi in [float(x) for x in a.phis.split(",")]:
            for rho in [float(x) for x in a.rhos.split(",")]:
                X, mn, _ = build(S, share, phi, rho, a.kappa)
                st = stats(S, X, mn); pb = np.asarray(X.mean(0)).ravel()
                rows.append(dict(phi_E12=phi, rho=rho, kappa=a.kappa, comp_frac=a.comp_frac, **{k: v for k, v in st.items() if k != "family_share"},
                                 pb_shift_vs_final_sd=float(np.std(pb - pbref)),
                                 share_EPICARDIAL=st["family_share"].get("EPICARDIAL", 0), share_ENDOTHELIAL=st["family_share"].get("ENDOTHELIAL", 0)))
                print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rows[-1].items() if k != "emergent"}), flush=True)
        pd.DataFrame(rows).to_csv(os.path.join(a.out, "e12_sensitivity_v9.csv"), index=False)
        return
    X, mn, rep = build(S, share, a.phi, a.rho, a.kappa)
    CH = S["CH"]
    obs = pd.DataFrame(dict(celltype=pd.Categorical(CH["E9.5"]["lab"][mn["donor"]]), state=mn["state"], donor_state=mn["donor_state"],
                            family=S["fit"].st_fam[mn["state"]], donor_cell=CH["E9.5"]["obs_names"][mn["donor"]],
                            emergent=np.asarray(mn["emergent"]).astype(str)))
    obs.index = [f"E12.5_v9_{i:06d}" for i in range(len(obs))]
    o = ad.AnnData(X=sp.csr_matrix(X, dtype=np.float32), obs=obs, var=pd.DataFrame(index=pd.Index(S["panel"])))
    knobs = dict(lam=1.0, a=t1v6.a_glob(3.0), rate="56.46", K1="lswot+prior beta 0.4 + Feng E14.5 endpoint", comp_frac=a.comp_frac,
                 M1_phi=a.phi, M1_scope="all", M3_states=M3_E12, rho=a.rho, phi_e=0.5, kappa=a.kappa, K3="none", seed=7, gene_filter=a.gene_filter)
    o.uns["method"] = "LS-WOT v9 (M1 late-endpoint direction + M3 emergent states), E12.5"; o.uns["knobs"] = json.dumps(knobs)
    fp = os.path.join(a.out, "submission_E12.5.h5ad"); o.write_h5ad(fp)
    st = stats(S, X, mn)
    out = dict(file=fp, sha256=sha(fp), knobs=knobs, composition=comp, M3=rep, preflight=S["pf"]["verdict"], feng=S["frep"],
               n_states_M1=len(S["applied"]), runtime_s=round(time.time() - t0), **st)
    json.dump(out, open(os.path.join(a.out, "generation_report_E12.5.json"), "w"), indent=1, default=str)
    print(json.dumps({k: out[k] for k in ("sha256", "F2_spearman", "F2_n25", "fwd_slope", "genes_per_cell", "family_share", "emergent")}, default=str))


if __name__ == "__main__":
    main()
