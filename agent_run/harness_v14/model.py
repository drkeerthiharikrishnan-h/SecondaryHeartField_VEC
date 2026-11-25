"""Virtual Embryo Challenge -- Task 1 -- v6/v8 generator (LS-WOT with four separately tunable knobs).

    python model.py --target E10.5 --k1 lswot --lam 0.25 --alpha 0.0 --kappa 0.63 --out out/
    python model.py --target E12.5 --k1 lswot+prior --beta 0.4 --lam 0.25 --alpha 0.0 --kappa 0.8 \
                    --endpoint_w 0.3 --out out/

K1 composition (--k1, --beta, --endpoint_w), K2 within-state quantile displacement (--lam),
K3 pseudobulk target (--alpha; sex genes neutral; exact count-space correction), K4 depth (--kappa).
Emitted cells are always transformed/resampled REAL released E9.5 cells. External data (E14.5+ heart,
Feng et al. 2022) enters only as a family-level composition endpoint for E12.5 (--endpoint_w > 0).
A preflight eligibility gate runs first and aborts on any unregistered/denylisted input.
"""
from __future__ import annotations
import os, sys, json, time, hashlib, argparse, subprocess
HERE = os.path.dirname(os.path.abspath(__file__))
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
sys.path.insert(0, HERE)
import numpy as np, pandas as pd, scipy.sparse as sp, anndata as ad
import data6, t1v6, vemodel

DAYS = {"E10.5": 1.0, "E12.5": 3.0}
# E14.5 whole-heart cell types (Feng et al. 2022, CELLxGENE labels) -> LINEAGE super-family of the E9.5
# donors (primary lineage-tracing evidence): EPDC-derived fibroblasts / pericytes / coronary SMC descend
# from the (pro)epicardium (Zhou 2008 10.1038/nature07060; Cai 2008 10.1038/nature06969); valve
# interstitial cells from endocardial EMT (de Lange 2004 10.1161/01.res.0000141429.13560.cb).
# Neural-crest derivatives are hidden inside OFT SMC/fibroblast labels at E14.5, so NEURAL_CREST is
# excluded from the blend (kept at its forecast share) rather than driven to ~0 by a labelling artefact.
ENDPOINT_MAP = {
    "regular ventricular cardiac myocyte": "CM", "regular atrial cardiac myocyte": "CM",
    "myocyte of sinoatrial node": "CM",
    "endocardial cell": "ENDOTHELIAL", "blood vessel endothelial cell": "ENDOTHELIAL",
    "endothelial cell of artery": "ENDOTHELIAL", "endothelial cell of lymphatic vessel": "ENDOTHELIAL",
    "valve endothelial cell": "ENDOTHELIAL", "valve interstitial cell": "ENDOTHELIAL",
    "mesothelial cell of epicardium": "EPICARDIAL", "fibroblast of cardiac tissue": "EPICARDIAL",
    "pericyte": "EPICARDIAL", "vascular associated smooth muscle cell": "EPICARDIAL",
    "chondrocyte": "MESENCHYME",
    "macrophage": "BLOOD", "B cell": "BLOOD", "T cell": "BLOOD", "mast cell": "BLOOD",
}
ENDPOINT_FAMS = {"CM", "ENDOTHELIAL", "EPICARDIAL", "MESENCHYME", "BLOOD"}
SUPER = {"CM_VENT": "CM", "CM_OFT_RV": "CM", "CM_AVC": "CM", "CM_INFLOW": "CM", "ENDOTHELIAL": "ENDOTHELIAL",
         "EPICARDIAL": "EPICARDIAL", "MESENCHYME": "MESENCHYME", "NEURAL_CREST": "NEURAL_CREST", "BLOOD": "BLOOD"}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 24), b""):
            h.update(c)
    return h.hexdigest()


def preflight(inputs):
    g = os.path.join(HERE, "governance")
    cmd = [sys.executable, os.path.join(g, "preflight.py"), "--manifest", os.path.join(g, "acquisition_manifest.json"),
           "--allowlist", os.path.join(g, "external_data_allowlist.csv"),
           "--denylist", os.path.join(g, "external_data_denylist.csv"), "--inputs", *inputs]
    r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit("PREFLIGHT FAIL\n" + r.stdout + r.stderr)
    return json.loads(r.stdout)


def endpoint_shares(path):
    """E14.5 family shares (cardiac super-families) from the eligible E14.5 samples only."""
    A = ad.read_h5ad(path, backed="r")
    ob = A.obs
    m = ob["donor_id"].astype(str).str.contains("_E14.5_").values
    assert (ob["stage_day"].astype(str).values[m] == "E14").all()
    ct = ob["cell_type"].astype(str).values[m]
    fam = pd.Series([ENDPOINT_MAP.get(c) for c in ct]).dropna()
    return (fam.value_counts() / len(fam)).to_dict(), int(m.sum())


def apply_endpoint(share, st_fam, e_share, w, days, t_end=5.0):
    """Log-share interpolation of blended cardiac super-family totals toward the E14.5 endpoint:
    log s_t = log s_fc + w * (days / t_end) * (log s_end - log s_fc), with the non-cardiac total and the
    within-super-family state proportions of the forecast kept. w already includes the platform/tissue
    penalty (Drop-seq whole heart vs 10x heart-centred dissection)."""
    sup = np.array([SUPER.get(f, "NONCARDIAC") for f in st_fam])
    sup = np.where(np.isin(sup, list(ENDPOINT_FAMS)), sup, "NOT_BLENDED")
    card = sup != "NOT_BLENDED"
    tot_card = share[card].sum()
    names = sorted(set(sup[card]))
    s_fc = np.array([share[sup == n].sum() for n in names]) / tot_card
    s_end = np.array([max(e_share.get(n, 0.0), 1e-3) for n in names]); s_end /= s_end.sum()
    lam = w * days / t_end
    s_new = np.exp(np.log(s_fc) + lam * (np.log(s_end) - np.log(s_fc))); s_new /= s_new.sum()
    out = share.copy()
    for n, sn, sf in zip(names, s_new, s_fc):
        out[sup == n] *= sn / sf
    out /= out.sum()
    return out, dict(zip(names, s_fc.round(4))), dict(zip(names, s_new.round(4))), dict(zip(names, s_end.round(4)))


def f2(pb, pb_ref):
    """F2 gate on delta = pb(pred) - pb(E9.5): |Spearman(delta, pb_ref)| < 0.3 (expressed genes) and
    >= 30 genes with |delta| >= 0.25."""
    from scipy.stats import spearmanr
    d = pb - pb_ref; e = (pb_ref > 0) | (pb > 0)
    rho = float(spearmanr(d[e], pb_ref[e]).correlation); n = int((np.abs(d) >= 0.25).sum())
    return dict(spearman_delta_pbref=round(rho, 4), n_absdelta_ge_0p25=n, passed=bool(abs(rho) < 0.3 and n >= 30))


def build(args):
    t0 = time.time()
    P = data6.PATHS
    inputs = [P["E85"], P["E95"], P["genes"]]
    ep_path = None
    if args.endpoint_w > 0:
        ep_path = args.endpoint_path or P.get("feng2022")
        inputs.append(ep_path)
    pf = preflight(inputs)
    panel = [l.strip() for l in open(P["genes"]) if l.strip()]
    CH = data6.load_challenge()
    assert list(CH["E9.5"]["genes"]) == panel and list(CH["E8.5"]["genes"]) == panel
    h = DAYS[args.target] / 1.0
    fit = t1v6.Fit(CH["E8.5"]["C"], CH["E9.5"]["C"], CH["E8.5"]["lab"], CH["E9.5"]["lab"], np.array(panel),
                   family_map=vemodel.FAMILY, rate=t1v6.RATE_CHALLENGE if args.rate else None, seed=0)
    pri = None
    if args.prior_json:
        pj = json.load(open(args.prior_json))
        pri = np.array([pj.get(f, 0.0) for f in fit.st_fam])
    mode = args.k1
    share = fit.compose("lswot" if mode == "lswot+prior" else mode, h=h, prior_state=pri,
                        beta=args.beta if mode in ("lswot+prior", "prior", "mix") else 0.0, mix_w=args.mix_w)
    ep_info = None
    if ep_path:
        e_share, n_ep = endpoint_shares(ep_path)
        share, s_fc, s_new, s_end = apply_endpoint(share, fit.st_fam, e_share, args.endpoint_w, DAYS[args.target])
        ep_info = dict(n_cells_E14_5=n_ep, forecast=s_fc, blended=s_new, endpoint=s_end, w=args.endpoint_w)
    Ce, me = fit.emit(share, lam=args.lam, h=h, n=args.n_cells, seed=args.seed)
    emb = t1v6.embed_counts(fit, Ce)
    Cd = t1v6.depth_transform(Ce, args.kappa, np.random.default_rng(args.seed + 1000), me["state"], me["donor"], emb)
    Dk = t1v6.pbm(data6.to_log(Cd)) - t1v6.pbm(data6.to_log(Ce))
    # --k3_depth 1: gene-mean target includes the depth-induced change Dk (v6 default)
    # --k3_depth 0: depth-neutral target -- thinning sets sparsity only; nonzero values are rescaled so the
    #              pseudobulk carries no depth term (Dk is rank-collinear with -pb(ref) and fills the
    #              de_score extremes; see D15)
    d01 = fit.delta01.copy(); d01[fit.sex] = 0.0
    if args.k3_mode == "target":
        # v6: pseudobulk forced to the composition-implied target (+ alpha residual, + depth term)
        target = fit.pb_target(share, alpha=args.alpha, h=h) + (Dk if args.k3_depth else 0.0) + args.c * d01
        X, info = t1v6.k3_correct(Cd, target, tol=1e-4, newton=1, omega=1.8, max_iter=400)
    else:
        # v8 'native': keep the emission's own pseudobulk (LS-WOT forward means + depth term);
        # c != 0 adds the forward gene-mean shift c*(pb E9.5 - pb E8.5) on top (sex genes 0), exactly
        # as derive_from_5646.py --k3 forward. c == 0 -> no correction at all.
        base = t1v6.pbm(data6.to_log(Cd))
        target = base + args.c * d01
        if args.c != 0:
            X, info = t1v6.k3_correct(Cd, target, tol=1e-4, newton=1, omega=1.8, max_iter=400)
        else:
            X, info = data6.to_log(Cd), None
    pb = t1v6.pbm(X)
    fam = fit.st_fam[me["state"]]
    obs = pd.DataFrame(dict(celltype=pd.Categorical(CH["E9.5"]["lab"][me["donor"]]), state=me["state"],
                            donor_state=me["donor_state"], family=fam,
                            donor_cell=CH["E9.5"]["obs_names"][me["donor"]]))
    obs.index = [f"{args.target}_v6_{i:06d}" for i in range(len(obs))]
    out = ad.AnnData(X=sp.csr_matrix(X, dtype=np.float32), obs=obs, var=pd.DataFrame(index=pd.Index(panel)))
    out.uns["method"] = "LS-WOT v6 (four-knob)"
    out.uns["knobs"] = json.dumps(vars(args))
    os.makedirs(args.out, exist_ok=True)
    fp = os.path.join(args.out, f"submission_{args.target}.h5ad")
    out.write_h5ad(fp)
    d95 = pb - fit.pb1
    rep = dict(target=args.target, knobs=vars(args), preflight=pf["verdict"], k3=info,
               pb_target_max_abs_err=float(np.abs(pb - target).max()),
               pb_target_err_frac_of_delta_sd=float(np.abs(pb - target).mean() / max(np.std(target - fit.pb1), 1e-12)),
               n_cells=int(X.shape[0]), genes_per_cell=float(np.diff(X.indptr).mean()),
               genes_per_cell_E95=float(np.diff(fit.C1.indptr).mean()),
               family_share=pd.Series(fam).value_counts(normalize=True).round(4).to_dict(),
               E95_family_share=pd.Series(fit.st_fam[fit.s1]).value_counts(normalize=True).round(4).to_dict(),
               delta_slope_on_E95_minus_E85=float(d95 @ fit.delta01 / (fit.delta01 @ fit.delta01)),
               F2=f2(pb, fit.pb1),
               endpoint=ep_info, runtime_s=round(time.time() - t0, 1), file=fp, sha256=sha256(fp))
    json.dump(rep, open(os.path.join(args.out, f"generation_report_{args.target}.json"), "w"), indent=1, default=str)
    print(json.dumps({k: rep[k] for k in ("target", "n_cells", "genes_per_cell", "pb_target_max_abs_err", "runtime_s", "sha256")}))
    return rep


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--target", choices=list(DAYS), required=True)
    ap.add_argument("--k1", default="lswot", choices=["hold", "lswot", "prior", "lswot+prior", "mix", "uot"])
    ap.add_argument("--beta", type=float, default=0.2)
    ap.add_argument("--mix_w", type=float, default=0.5)
    ap.add_argument("--prior_json", default=None)
    ap.add_argument("--lam", type=float, default=0.25)
    ap.add_argument("--alpha", type=float, default=0.0)
    ap.add_argument("--kappa", type=float, default=1.0)
    ap.add_argument("--endpoint_w", type=float, default=0.0)
    ap.add_argument("--endpoint_path", default=None)
    ap.add_argument("--rate", type=int, default=1, help="use the 56.46 per-family rate multipliers")
    ap.add_argument("--k3_depth", type=int, default=1)
    ap.add_argument("--k3_mode", choices=["target", "native"], default="target",
                    help="target: v6 composition pb target; native: keep emission means (+ c forward shift)")
    ap.add_argument("--c", type=float, default=0.0, help="forward gene-mean shift c*(pb E9.5 - pb E8.5)")
    ap.add_argument("--n_cells", type=int, default=5000)
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--out", default="out")
    build(ap.parse_args())
