"""Virtual Embryo Challenge -- Task 1 -- complete reproducible entry point.

LS-WOT: Lineage-Stratified Wasserstein-geodesic extrapolation with copula-preserving Optimal
Transport of real challenge cells.

    python work/model.py <E8.5_RNA.h5ad> <E9.5_RNA.h5ad> <T1__val.genes.txt> <outdir>

Method
------
1. A joint latent partition of the released E8.5 + E9.5 heart-centred dissections into K fine
   states (HVGs selected with stage as batch, per-stage centring of that gene block, PCA, K-means).
   Centring is applied ONLY to the coordinates used for partitioning, so the same biological state
   from either embryo lands in the same cluster; every expression quantity the model uses is
   computed in the uncentred log space, so the maturation signal is never corrected away.
2. For every state and every one of the 32,285 genes, the empirical quantile function at E8.5 and
   at E9.5. The pair defines a displacement (McCann) interpolation between the two stages in
   Wasserstein space; the model predicts a later stage by continuing along that geodesic:
       Q_t(c) = Q_9.5(c) + a(c, dt) . [Q_9.5(c) - Q_8.5(c)]
   re-sorted to stay a valid (monotone, non-negative) quantile function. States seen at only one
   stage get their displacement from the latent-space neighbourhood, count-shrunk toward zero, and
   the whole displacement field is low-rank denoised across states -- development between two
   consecutive stages moves along far fewer independent programs than there are states.
3. A two-level composition forecast (lineage family, then fine state) by damped log-ratio
   extrapolation on the simplex, with bounded sign priors taken from the literature-derived
   developmental event matrix.
4. Emission. Predicted cells are always REAL released E9.5 cells, resampled by state and then
   mapped onto the state's extrapolated marginals by per-gene rank-preserving 1-D optimal transport
   (vemodel.ot_transport_block). Each emitted cell therefore keeps a real cell's rank across all
   32,285 genes -- the joint gene-gene dependence structure is inherited from challenge data rather
   than modelled -- while its marginals are the predicted ones. Library size is renormalised back
   to the released log1p-CP10K convention. States that must EMERGE (a lineage the source stage does
   not contain) draw their cells from their nearest latent neighbours among states that do.

No external expression data enters any step. The only outside information used anywhere is the
sign (never the magnitude) of a family's expected abundance change, from the event matrix.
"""
import os, sys, json, time, hashlib
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.abspath("work/.numba"))
os.makedirs(os.environ["NUMBA_CACHE_DIR"], exist_ok=True)
import numpy as np, pandas as pd, scipy.sparse as sp, anndata as ad, scanpy as sc
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vemodel

# ----------------------------- frozen configuration -----------------------------
CFG = dict(
    n_states=60, n_hvg=3000, n_pc=50, seed=0, emit_seed=7, n_cells=5000,   # required range 1000-5000
    qgrid=[0.0, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, 1.0],
    velocity_rank=20, shrink_n0=40.0, impute_knn=6, donor_knn=4, n_min=15,
    lam=1.0,                        # full-strength transport onto predicted marginals
    mechanism="atom_preserving_quantile_OT",
    comp_lr_clip=1.0, comp_ratio_bound=0.63,               # max |log| composition change per 1-day interval
    damp=0.7,                       # per-interval damping of the extrapolation step
    prior_beta={"E10.5": 0.20, "E12.5": 0.40},   # bounded literature sign prior on composition
    targets={"E10.5": 1.0, "E12.5": 3.0},        # days after E9.5
)
# Per-family expression rate multipliers. The prompt requires that lineages not all evolve at one
# rate. Families whose event-matrix rows are dominated by appearance/expansion/differentiation in
# the E9.5-E12.5 window advance faster than the embryo-wide mean; depleted progenitor pools and
# non-cardiac tissue leaving the dissection advance slower. Bounded to +-15%.
RATE = {"EPICARDIAL": 1.15, "ENDOTHELIAL": 1.10, "MESENCHYME": 1.10, "NEURAL_CREST": 1.10,
        "ENDODERM": 1.15, "BLOOD": 1.10, "CM_VENT": 1.05, "CM_AVC": 1.00, "CM_OFT_RV": 1.00,
        "CM_INFLOW": 1.00, "PERICARDIUM": 1.00, "SHF_ANT": 0.90, "SHF_POST": 0.90,
        "PARAXIAL": 0.85, "NEURAL_TUBE": 0.85, "ECTODERM": 0.85}
# Event-matrix lineage_family -> released-data family. Used only to carry the SIGN of an abundance
# trend onto the composition forecast.
EV2FAM = {"epicardium": ["EPICARDIAL"], "fibroblast_ECM": ["EPICARDIAL", "MESENCHYME"],
          "cushion_valve_mesenchyme": ["MESENCHYME"], "endocardium_endothelium": ["ENDOTHELIAL"],
          "cardiomyocyte": ["CM_VENT"], "neural_crest_OFT": ["NEURAL_CREST"],
          "mural_SMC_pericyte": ["MESENCHYME"], "hematopoietic_immune": ["BLOOD"],
          "conduction": ["CM_AVC"], "progenitor_heart_field": ["SHF_ANT", "SHF_POST"],
          "endoderm_hepatic": ["ENDODERM"]}
DIR_SIGN = {"population_appears": 1.0, "population_expands": 1.0, "population_declines": -1.0}


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 22), b""):
            h.update(c)
    return h.hexdigest()


def family_priors(events_json):
    """Family-level sign in [-1, 1] from the literature-derived event matrix (sign only)."""
    pri = {f: 0.0 for f in RATE}
    if not (events_json and os.path.exists(events_json)):
        return pri, {}
    ev = json.load(open(events_json))
    acc = {}
    for e in ev:
        s = DIR_SIGN.get(e.get("direction"))
        if s is None:
            continue
        w = {"high": 1.0, "medium": 0.6, "low": 0.3}.get(e.get("confidence"), 0.3)
        for f in EV2FAM.get(e.get("lineage_family"), []):
            acc.setdefault(f, []).append(s * w)
    for f, v in acc.items():
        pri[f] = float(np.clip(np.mean(v), -1, 1))
    # Non-cardiac tissue that the E9.5 heart-centred dissection has already largely stopped
    # capturing keeps declining; this is a property of the released data, not of the literature.
    for f in ["PARAXIAL", "NEURAL_TUBE", "ECTODERM"]:
        pri[f] = -1.0
    return pri, acc


def main(pa, pb, ppanel, outdir):
    os.makedirs(outdir, exist_ok=True)
    t0 = time.time()
    rep = dict(config=CFG, rate_multipliers=RATE,
               inputs={os.path.basename(p): dict(path=p, sha256=sha256(p)) for p in [pa, pb, ppanel]})

    panel = [l.strip() for l in open(ppanel) if l.strip()]
    A = ad.read_h5ad(pa); B = ad.read_h5ad(pb)
    assert list(A.var_names) == panel and list(B.var_names) == panel, "panel/var_names mismatch"
    assert len(panel) == len(set(panel)) == 32285, "panel must be 32,285 unique symbols"
    G = len(panel)
    XA = sp.csr_matrix(A.X); XB = sp.csr_matrix(B.X)
    for nm, X in [("E8.5", XA), ("E9.5", XB)]:
        assert np.isfinite(X.data).all() and X.data.min() >= 0, f"{nm} not finite/non-negative"
    rep["input_shapes"] = {"E8.5": list(A.shape), "E9.5": list(B.shape)}

    # ---- 1. joint latent partition ----
    J = ad.concat([A, B], label="stage", keys=["E8.5", "E9.5"], index_unique="-")
    J.X = sp.csr_matrix(J.X)
    sc.pp.highly_variable_genes(J, n_top_genes=CFG["n_hvg"], flavor="seurat", batch_key="stage")
    hv = np.where(J.var.highly_variable.values)[0]
    ss = vemodel.StateSpace(n_hvg=CFG["n_hvg"], n_pc=CFG["n_pc"],
                            n_states=CFG["n_states"], seed=CFG["seed"])
    lab, _, st = ss.fit([XA, XB], ["E8.5", "E9.5"], hv)
    s_a, s_b = lab[st == "E8.5"], lab[st == "E9.5"]
    K = CFG["n_states"]
    rep["n_hvg_selected"] = int(len(hv))

    # state -> family, from whichever stage observes the state (E9.5 preferred)
    famA = A.obs.celltype.astype(str).map(vemodel.FAMILY).values
    famB = B.obs.celltype.astype(str).map(vemodel.FAMILY).values
    st_fam = []
    for c in range(K):
        v = list(famB[s_b == c]) or list(famA[s_a == c])
        st_fam.append(pd.Series(v).mode()[0] if len(v) else "CM_VENT")
    st_fam = np.array(st_fam)

    # ---- 2. per-state quantile functions and the Wasserstein displacement field ----
    QG = np.array(CFG["qgrid"])
    Q8, n8 = vemodel.state_quantiles(XA, s_a, K, QG)
    Q9, n9 = vemodel.state_quantiles(XB, s_b, K, QG)
    Z8, _ = vemodel.state_zero_frac(XA, s_a, K)
    Z9, _ = vemodel.state_zero_frac(XB, s_b, K)
    nq = len(QG)
    # The zero fraction rides along as one extra row of the state's distributional descriptor, so
    # the same denoising, neighbourhood imputation and count shrinkage apply to it as to the
    # quantiles. A coarse quantile grid cannot resolve the atom at zero, and log1p-CP10K single-cell
    # data is ~88% zeros, so the atom has to be modelled explicitly or the prediction de-sparsifies.
    Q8 = np.concatenate([Q8, Z8[:, None, :]], axis=1)
    Q9 = np.concatenate([Q9, Z9[:, None, :]], axis=1)
    dQ = (Q9 - Q8).reshape(K, -1)
    obs_both = (n8 >= CFG["n_min"]) & (n9 >= CFG["n_min"])
    # low-rank denoise across states (few shared programs), then kNN-impute one-sided states
    if obs_both.sum() > CFG["velocity_rank"]:
        Y = dQ[obs_both]
        Gm = Y @ Y.T
        w, V = np.linalg.eigh(Gm)
        idx = np.argsort(-w)[:CFG["velocity_rank"]]
        Vr = V[:, idx]
        dQ[obs_both] = Vr @ (Vr.T @ Y)
    Cen = ss.centroids_
    for c in np.where(~obs_both)[0]:
        d = np.linalg.norm(Cen - Cen[c], axis=1)
        cand = [j for j in np.argsort(d) if obs_both[j] and j != c][:CFG["impute_knn"]]
        if not cand:
            dQ[c] = 0.0
            continue
        wt = 1.0 / (d[cand] + 1e-6); wt /= wt.sum()
        dQ[c] = (wt[:, None] * dQ[cand]).sum(0)
    shr = (np.minimum(n8, n9) / (np.minimum(n8, n9) + CFG["shrink_n0"]))[:, None]
    dQ = dQ * np.where(obs_both[:, None], 1.0, shr)
    dQ = dQ.reshape(K, nq + 1, G)
    rep["states_observed_both_stages"] = int(obs_both.sum())
    rep["states_total"] = K

    # ---- 3. composition: damped log-ratio extrapolation with bounded sign priors ----
    pri, pri_raw = family_priors(os.path.join(os.path.dirname(os.path.abspath(__file__)),
                                              "..", "handoff", "events.json"))
    rep["family_sign_priors"] = pri
    sh8 = np.bincount(s_a, minlength=K).astype(float); sh8 /= sh8.sum()
    sh9 = np.bincount(s_b, minlength=K).astype(float); sh9 /= sh9.sum()
    eps = 1.0 / len(s_b)
    lr = np.clip(np.log((sh9 + eps) / (sh8 + eps)), -CFG["comp_lr_clip"], CFG["comp_lr_clip"])

    # donors are real E9.5 cells
    avail = np.bincount(s_b, minlength=K)
    XB_d = np.asarray(XB.todense(), dtype=np.float32)

    for tgt, dt in CFG["targets"].items():
        a_glob = float(sum(CFG["damp"] ** k for k in range(int(dt))))    # damped interval sum
        a_state = a_glob * np.array([RATE[f] for f in st_fam])
        beta = CFG["prior_beta"][tgt]
        share = sh9 * np.exp(a_glob * lr) * np.exp(beta * np.array([pri[f] for f in st_fam]))
        share = np.where(sh9 > 0, share, 0.0)
        share /= share.sum()
        # Horizon-aware bound on how far any single state's share may move. The composition
        # forecast is the one component the two-stage proxy cannot validate at all (the proxy
        # supplies the true target composition by construction), and an unbounded 3-day
        # extrapolation of a 1-day log-ratio drives small populations to extinction -- a hard error
        # that no amount of correct expression modelling recovers. A population present at E9.5 is
        # therefore never predicted to fall below, or rise above, a fixed factor of its E9.5 share.
        bnd = float(np.exp(CFG["comp_ratio_bound"] * a_glob))
        with np.errstate(divide="ignore", invalid="ignore"):
            ratio = np.where(sh9 > 0, share / np.maximum(sh9, 1e-12), 1.0)
        share = np.where(sh9 > 0, sh9 * np.clip(ratio, 1.0 / bnd, bnd), 0.0)
        share /= share.sum()
        rep.setdefault("composition_bound", {})[tgt] = dict(
            factor=round(bnd, 3), n_states_clipped=int(((ratio < 1 / bnd) | (ratio > bnd)).sum()))

        Mt = Q9 + a_state[:, None, None] * dQ
        Qt = np.maximum(Mt[:, :nq], 0)
        Qt = np.maximum.accumulate(Qt, axis=1)          # keep valid quantile functions
        Zt = np.clip(Mt[:, nq], 0.0, 1.0)               # extrapolated zero fraction per state/gene
        del Mt

        plan = vemodel.build_plan(share, avail, Cen, knn=CFG["donor_knn"])
        rng = np.random.default_rng(CFG["emit_seed"])
        fr = np.array([p[2] for p in plan]); fr /= fr.sum()
        cnt = np.floor(fr * CFG["n_cells"]).astype(int)
        while cnt.sum() < CFG["n_cells"]:
            cnt[np.argmax(fr * CFG["n_cells"] - cnt)] += 1
        blocks, meta_rows = [], []
        for (c, d, _), k in zip(plan, cnt):
            if k == 0:
                continue
            pool = np.where(s_b == d)[0]
            if len(pool) == 0:
                continue
            pick = rng.choice(pool, k, replace=True)
            Xo = vemodel.ot_transport_block(XB_d[pick], Q9[d, :nq], Qt[c], QG,
                                            lam=CFG["lam"], rng=rng, zt=Zt[c])
            blocks.append(vemodel.renorm_log1p(Xo))
            meta_rows.append(pd.DataFrame(dict(
                state=c, donor_state=d, emerged=int(c != d),
                donor_cell=B.obs_names.values[pick],
                donor_celltype=B.obs.celltype.astype(str).values[pick],
                family=st_fam[c], rate=a_state[c])))
        X = np.vstack(blocks).astype(np.float32)
        obs = pd.concat(meta_rows, ignore_index=True)
        obs.index = [f"{tgt}_pred_{i:06d}" for i in range(len(obs))]
        assert 1000 <= CFG["n_cells"] <= 5000, "CELL COUNT BOUND: 1000-5000 cells required"
        assert X.shape == (CFG["n_cells"], G) and np.isfinite(X).all() and X.min() >= 0
        out = ad.AnnData(X=X, obs=obs, var=pd.DataFrame(index=pd.Index(panel, name=None)))
        out.uns["method"] = "LS-WOT"
        out.uns["target_stage"] = tgt
        out.uns["a_global"] = a_glob
        fp = os.path.join(outdir, f"submission_{tgt}.h5ad")
        out.write_h5ad(fp, compression="gzip")
        rep[f"{tgt}"] = dict(
            n_cells=int(X.shape[0]), a_global=a_glob,
            emerged_cell_frac=float(obs.emerged.mean()),
            n_states_emitted=int(obs.state.nunique()),
            n_donor_states=int(obs.donor_state.nunique()),
            n_distinct_donor_cells=int(pd.Series(obs.donor_cell).nunique()),
            mean_library=float(np.expm1(X).sum(1).mean()),
            frac_zero=float((X == 0).mean()),
            family_share=obs.family.value_counts(normalize=True).round(4).to_dict(),
            file=fp, sha256=sha256(fp))
        print(f"[{tgt}] a_global={a_glob:.3f} cells={X.shape[0]} emerged={obs.emerged.mean():.3f} "
              f"zero={(X==0).mean():.4f} -> {fp}", flush=True)
        del X, out, blocks
    rep["runtime_s"] = round(time.time() - t0, 1)
    json.dump(rep, open(os.path.join(outdir, "generation_report.json"), "w"), indent=1, default=str)
    print("total", rep["runtime_s"], "s")
    return rep


if __name__ == "__main__":
    main(*sys.argv[1:5])
