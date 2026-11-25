"""T1 anchor lane (task A1, 29 Oct 2026): governed external late anchors for the E12.5 board.

Sources (Rules s10: external data allowed only <= E9.5 or > E13.5, stage stated; team margin >= E14.0):
  * Feng W. et al. 2022 heart maturation, Drop-seq (CELLxGENE 731e0ae7): AR/external/feng2022_heart_E14.5-E18.5.h5ad.
    Only donor_id HeartMat_E14.5_r1-r6 (eday 14.5) is read; E16.5/E18.5 rows are dropped by SAMPLE before any expression is read.
  * Qiu C. et al. 2024 OMG atlas, sci-RNA-seq3 (CELLxGENE 57b15e23, 'Cardiomyocytes' major cluster):
    AR/external/omg2024/omg_cardiomyocytes_allowed.h5ad. Early window E9.25-E9.5 ('splanchnic mesodermal cell'), late window
    E14.0-E16.75 ('cardiac muscle cell'); everything else is dropped by eday before expression is read; (E9.5, E14.0) is asserted empty.
External cells never enter a prediction. The only thing kept is, per lineage, a gene vector lfc (log relative-abundance change in
challenge 10x units) which displaces the quantile descriptor of the matching donor states at emission (emit_x, additive term alpha*dQ_late).

Harmonisation (vendored from harness_v14/late.py, v9): within-dataset RANK space, quantile-normalised onto the challenge group profile,
eligible genes detected >= 5 % in both datasets and not sex/mito/ribo/Hb/Malat1/dissociation/pseudogene, shrunk by detection reliability.
Platform-axis removal (new, A1): every comparison starts from the SAME challenge group, so
  a0   = lfc(challenge CM -> OMG E9.25-9.5)            matched-stage sci-RNA-seq3 vs 10x axis
  cmO  = lfc(challenge CM -> OMG late CM) - a0           platform-corrected cardiomyocyte anchor (= OMG within-platform ladder)
  aF   = lfc(challenge CM -> Feng E14.5 vCM) - cmO       Drop-seq vs 10x axis, estimated on cardiomyocytes
  lineage anchor = lfc(challenge lineage -> Feng counterpart) - aF   (genes without an aF estimate: 0.5 x raw, cross-platform fraction)
"""
from __future__ import annotations
import os, sys, re, json
import numpy as np, scipy.sparse as sp, pandas as pd, anndata as ad
HERE = os.path.dirname(os.path.abspath(__file__)); AR = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(HERE, ".."))
import workdir as W  # VEC_WORK_DIR write redirection; identity when unset
import data6, t1v6, vemodel
from data6 import SEX_GENES

FENG = os.path.join(AR, "external", "feng2022_heart_E14.5-E18.5.h5ad")
OMG = os.path.join(AR, "external", "omg2024", "omg_cardiomyocytes_allowed.h5ad")
CACHE = os.path.join(AR, "cache_v15", "anchors_ext")
PROTECTED = (9.5, 13.5)            # official window (exclusive, inclusive]; team margin: nothing in (9.5, 14.0)
SINGLE_SOURCE_SCALE = 0.5          # cross-platform reproducible fraction (harness_v14/xplat_check: slopes 0.39-0.63)

# ---------------------------------------------------------------------------------------------------- lineage maps
# challenge label -> Feng 2022 E14.5 cell_type counterpart(s) (lineage-true continuations only)
LINEAGE_E95 = {
    "V-CM": ["regular ventricular cardiac myocyte"], "OFT/RV-CM": ["regular ventricular cardiac myocyte"],
    "AVC-CM": ["regular ventricular cardiac myocyte", "regular atrial cardiac myocyte"],
    "SV-CM": ["regular atrial cardiac myocyte", "myocyte of sinoatrial node"], "IFT-CM": ["regular atrial cardiac myocyte", "myocyte of sinoatrial node"],
    "Endocardium": ["endocardial cell", "valve endothelial cell"], "BEC": ["blood vessel endothelial cell", "endothelial cell of artery"],
    "Proepicardium": ["mesothelial cell of epicardium"],
}
LINEAGE_E105 = {
    "LV-CM": ["regular ventricular cardiac myocyte"], "RV-CM": ["regular ventricular cardiac myocyte"], "OFT-CM": ["regular ventricular cardiac myocyte"],
    "AVC-CM": ["regular ventricular cardiac myocyte", "regular atrial cardiac myocyte"],
    "SV-CM": ["regular atrial cardiac myocyte", "myocyte of sinoatrial node"], "IFT-CM": ["regular atrial cardiac myocyte", "myocyte of sinoatrial node"],
    "Endocardium-1": ["endocardial cell", "valve endothelial cell"], "Endocardium-2": ["endocardial cell", "valve endothelial cell"],
    "EndoMT Endocardium": ["valve interstitial cell"], "Early VIC": ["valve interstitial cell"],
    "Epicardium": ["mesothelial cell of epicardium"], "BEC": ["blood vessel endothelial cell", "endothelial cell of artery"],
    "Macrophage": ["macrophage"],
}
# challenge cardiomyocyte group used to estimate the platform axes (ventricular/OFT myocardium = OMG 'cardiac muscle cell' late counterpart)
CM_GROUP = {"E9.5": ["V-CM", "OFT/RV-CM", "AVC-CM"], "E10.5": ["LV-CM", "RV-CM", "OFT-CM", "AVC-CM"]}
FENG_VCM = ["regular ventricular cardiac myocyte"]

# ---------------------------------------------------------------------------------------------------- gene masks
TECH_RE = re.compile(r"^(mt-|Rp[ls]\d|Rplp|Hb[ab]-|Malat1$|Gm\d+$)")
DISSOC = set("""Fos Fosb Jun Junb Jund Egr1 Egr2 Egr3 Atf3 Ier2 Ier3 Ier5 Nr4a1 Nr4a2 Nr4a3 Zfp36 Zfp36l1 Dusp1 Hspa1a
Hspa1b Hsph1 Hspa8 Hspb1 Dnajb1 Klf2 Klf4 Klf6 Btg2 Ccn1 Ccn2 Cyr61 Ctgf Socs3 Nfkbia Mt1 Mt2 Gadd45b Gadd45g
Ppp1r15a Rhob Sgk1 Cebpd Cebpb Maff Csrnp1 Kdm6b Sik1 Fosl2 Klf10 Sertad1 Hspe1 Hspd1 Hspa5 Cxcl1 Ier3""".split())
PSEUDO_RE = re.compile(r".*-ps\d*$")

def technical_mask(genes):
    g = np.asarray(genes).astype(str)
    return (np.array([bool(TECH_RE.match(x)) for x in g]) | np.isin(g, SEX_GENES) | np.isin(g, list(DISSOC))
            | np.array([bool(PSEUDO_RE.match(x)) for x in g]))

# ---------------------------------------------------------------------------------------------------- governed loaders
def load_feng_e145(panel, log=None):
    """Feng 2022: E14.5 samples only (donor_id HeartMat_E14.5_r*, eday 14.5). Rows of other stages are removed by sample id in backed
    mode before any expression row is read. Returns counts (cells x Feng genes), labels, Feng->panel index, report."""
    A = ad.read_h5ad(FENG, backed="r"); ob = A.obs
    eday = ob["eday"].astype(float).values; did = ob["donor_id"].astype(str).values
    m = np.array([d.find("_E14.5_") >= 0 for d in did]) & (eday == 14.5)
    assert not ((eday > PROTECTED[0]) & (eday <= PROTECTED[1])).any(), "protected-window rows present in the governed Feng file"
    idx = np.where(m)[0]
    kept = pd.Series(eday[m]).value_counts().sort_index(); rem = pd.Series(eday[~m]).value_counts().sort_index()
    rep = dict(source="FENG2022_HEARTMAT_DROPSEQ", path=FENG, n_total=int(A.n_obs), n_kept=int(len(idx)), n_removed=int(A.n_obs - len(idx)),
               kept_by_eday={f"E{k}": int(v) for k, v in kept.items()}, removed_by_eday={f"E{k}": int(v) for k, v in rem.items()},
               donors_kept=sorted(set(did[m])), removal_before_expression_read=True)
    C = sp.csr_matrix(A.X[idx]); C.data = np.asarray(C.data, dtype=np.float32)
    assert np.allclose(C.data, np.round(C.data)), "Feng X is not integer counts"
    rep["median_umi"] = float(np.median(np.asarray(C.sum(1)).ravel()))
    lab = ob["cell_type"].astype(str).values[idx]
    f2p = pd.Index(panel).get_indexer(A.var_names.astype(str))
    rep["genes"] = int(len(f2p)); rep["genes_mapped_to_panel"] = int((f2p >= 0).sum())
    rep["cell_types_kept"] = {k: int(v) for k, v in pd.Series(lab).value_counts().items()}
    if log: json.dump(rep, open(W.mkparent(log), "w"), indent=1)
    return C, lab, f2p, rep

def load_omg(panel, early=(9.25, 9.5), late=(14.0, 16.75), log=None):
    """OMG 2024 cardiomyocyte cluster: early window [9.25, 9.5] and late window [14.0, 16.75] by eday; all other rows removed by eday
    before expression is read; asserts the governed file holds nothing in (9.5, 14.0). Returns (C_early, C_late, omg->panel index, report)."""
    A = ad.read_h5ad(OMG, backed="r"); ob = A.obs
    eday = ob["eday"].astype(float).values; ct = ob["cell_type"].astype(str).values
    assert not ((eday > PROTECTED[0]) & (eday < 14.0)).any(), "rows inside (E9.5, E14.0) present in the governed OMG file"
    me = (eday >= early[0]) & (eday <= early[1]); ml = (eday >= late[0]) & (eday <= late[1]) & (ct == "cardiac muscle cell")
    ie, il = np.where(me)[0], np.where(ml)[0]
    def by(mask): return {f"E{k}": int(v) for k, v in pd.Series(eday[mask]).value_counts().sort_index().items()}
    rep = dict(source="OMG2024_CARDIOMYOCYTES_SCIRNA3", path=OMG, n_total=int(A.n_obs), early_window=list(early), late_window=list(late),
               n_early=int(len(ie)), n_late=int(len(il)), n_removed=int(A.n_obs - len(ie) - len(il)),
               kept_early_by_eday=by(me), kept_late_by_eday=by(ml), removed_by_eday=by(~(me | ml)),
               early_cell_types={k: int(v) for k, v in pd.Series(ct[me]).value_counts().items()},
               late_cell_types={k: int(v) for k, v in pd.Series(ct[ml]).value_counts().items()}, removal_before_expression_read=True)
    Ce = sp.csr_matrix(A.X[ie]); Cl = sp.csr_matrix(A.X[il])
    for C in (Ce, Cl):
        C.data = np.asarray(C.data, dtype=np.float32); assert np.allclose(C.data, np.round(C.data)), "OMG X is not integer counts"
    rep["median_umi_early"] = float(np.median(np.asarray(Ce.sum(1)).ravel())); rep["median_umi_late"] = float(np.median(np.asarray(Cl.sum(1)).ravel()))
    o2p = pd.Index(panel).get_indexer(A.var_names.astype(str))
    rep["genes"] = int(len(o2p)); rep["genes_mapped_to_panel"] = int((o2p >= 0).sum())
    if log: json.dump(rep, open(W.mkparent(log), "w"), indent=1)
    return Ce, Cl, o2p, rep

# ---------------------------------------------------------------------------------------------------- harmonised lfc
def group_stats(C):
    C = sp.csr_matrix(C); L = np.asarray(C.sum(1)).ravel()
    N = sp.diags(1e4 / np.maximum(L, 1e-12)) @ C
    return np.asarray(N.mean(0)).ravel(), np.asarray((C > 0).mean(0)).ravel(), C.shape[0]

def harmonised_lfc(C1, CL, late_to_panel, G, tech=None, min_det=0.05, n0=20.0, clip=3.0):
    """Rank-space late-minus-start log relative-abundance change in start (challenge) units. Returns lfc (G,), eligible mask (G,), info."""
    mu1, p1, n1 = group_stats(C1); muLr, pLr, nL = group_stats(CL)
    ok = late_to_panel >= 0
    muL = np.zeros(G); pL = np.zeros(G); muL[late_to_panel[ok]] = muLr[ok]; pL[late_to_panel[ok]] = pLr[ok]
    mapped = np.zeros(G, bool); mapped[late_to_panel[ok]] = True
    elig = mapped & (p1 >= min_det) & (pL >= min_det) & (mu1 > 0) & (muL > 0)
    if tech is not None: elig &= ~tech
    lfc = np.zeros(G); E = np.where(elig)[0]
    if len(E) < 50: return lfc, elig, dict(n_elig=int(len(E)), n1=int(n1), nL=int(nL))
    l1 = np.log(mu1[E]); lL = np.log(muL[E])
    uL = (np.argsort(np.argsort(lL)) + 0.5) / len(E); tgt = np.quantile(l1, uL); raw = tgt - l1
    neff = np.minimum(n1 * p1[E], nL * pL[E]); w = neff / (neff + n0)
    lfc[E] = np.clip(raw * w, -clip, clip)
    from scipy.stats import spearmanr
    info = dict(n_elig=int(len(E)), n1=int(n1), nL=int(nL), sd_lfc=float(lfc[E].std()), n_abs_gt_1=int((np.abs(lfc) > 1).sum()),
                n_abs_gt_05=int((np.abs(lfc) > 0.5).sum()), rank_rho_mu=float(spearmanr(l1, lL).correlation))
    return lfc, elig, info

def dq_from_lfc(Qc, lfc, nq):
    r = np.exp(lfc).astype(np.float32)[None, :]; Q = Qc[:nq]
    Qn = np.where(Q > 0, np.log1p(np.expm1(Q) * r), 0.0)
    z = np.clip(Qc[nq], 0.0, 1.0); zn = np.power(np.clip(z, 1e-12, 1.0), r[0]); zn = np.where(z <= 0, 0.0, np.where(z >= 1, 1.0, zn))
    out = np.empty_like(Qc); out[:nq] = Qn - Q; out[nq] = zn - z
    return out.astype(np.float32)

# ---------------------------------------------------------------------------------------------------- anchor vectors
def build_anchor_vectors(C_start, lab_start, start_stage, panel, feng, omg, min_cells=30, n0=20.0):
    """Per-lineage anchor vectors in challenge units. C_start/lab_start = the challenge stage the anchor is applied to (E9.5 for B2,
    E10.5 for the test board). feng = (CF, labF, f2p); omg = (Ce, Cl, o2p). Returns dict with variants per lineage and diagnostics."""
    panel = np.asarray(panel).astype(str); G = len(panel); tech = technical_mask(panel)
    CF, labF, f2p = feng; Ce, Cl, o2p = omg
    lineage = LINEAGE_E95 if start_stage == "E9.5" else LINEAGE_E105
    cm = np.where(np.isin(lab_start, CM_GROUP[start_stage]))[0]
    # platform axes on cardiomyocytes
    a0, e_a0, i_a0 = harmonised_lfc(C_start[cm], Ce, o2p, G, tech, n0=n0)                      # challenge CM -> OMG E9.25-9.5
    lO, e_lO, i_lO = harmonised_lfc(C_start[cm], Cl, o2p, G, tech, n0=n0)                      # challenge CM -> OMG late CM
    lF, e_lF, i_lF = harmonised_lfc(C_start[cm], CF[np.isin(labF, FENG_VCM)], f2p, G, tech, n0=n0)  # challenge CM -> Feng E14.5 vCM
    e_cmO = e_a0 & e_lO; cmO = np.where(e_cmO, lO - a0, 0.0)
    e_aF = e_cmO & e_lF; aF = np.where(e_aF, lF - cmO, 0.0)
    from scipy.stats import spearmanr, pearsonr
    both = e_aF
    diag = dict(cm_group=CM_GROUP[start_stage], n_cm=int(len(cm)), a0=i_a0, lO=i_lO, lF=i_lF, n_cmO=int(e_cmO.sum()), n_aF=int(e_aF.sum()),
                sd_a0=float(a0[e_a0].std()), sd_cmO=float(cmO[e_cmO].std()), sd_aF=float(aF[e_aF].std()),
                rho_lF_vs_cmO=float(spearmanr(lF[both], cmO[both]).correlation), r_lF_vs_cmO=float(pearsonr(lF[both], cmO[both])[0]),
                rho_lF_vs_lO=float(spearmanr(lF[both], lO[both]).correlation), rho_a0_vs_aF=float(spearmanr(a0[both], aF[both]).correlation),
                slope_cmO_on_lF=float(np.polyfit(lF[both], cmO[both], 1)[0]))
    out = dict(start_stage=start_stage, G=G, diag=diag, axes=dict(a0=a0, cmO=cmO, aF=aF, e_a0=e_a0, e_cmO=e_cmO, e_aF=e_aF), lineages={})
    for lab, lates in lineage.items():
        i1 = np.where(lab_start == lab)[0]; iL = np.where(np.isin(labF, lates))[0]
        if len(i1) < min_cells or len(iL) < min_cells:
            out["lineages"][lab] = dict(skipped=True, n1=int(len(i1)), nL=int(len(iL))); continue
        raw, e_raw, info = harmonised_lfc(C_start[i1], CF[iL], f2p, G, tech, n0=n0)
        corr = np.where(e_raw & e_aF, raw - aF, SINGLE_SOURCE_SCALE * raw)
        rec = dict(feng_types=lates, info=info, n_axis_corrected=int((e_raw & e_aF).sum()), n_scaled=int((e_raw & ~e_aF).sum()),
                   feng_raw=raw.astype(np.float32), feng_axiscorr=corr.astype(np.float32),
                   sd_raw=float(raw[e_raw].std()), sd_corr=float(corr[e_raw].std()),
                   n_corr_abs_gt_05=int((np.abs(corr) > 0.5).sum()), n_corr_abs_gt_1=int((np.abs(corr) > 1).sum()))
        if lab in CM_GROUP[start_stage] or lab in ("SV-CM", "IFT-CM"):
            rec["omg_within"] = cmO.astype(np.float32)   # platform-free cardiomyocyte ladder (OMG), same for every CM label
        out["lineages"][lab] = rec
    return out

def save_anchor_vectors(av, path):
    path = W.out(path); os.makedirs(os.path.dirname(path), exist_ok=True)
    arrays = {f"axes/{k}": v for k, v in av["axes"].items()}
    meta = dict(start_stage=av["start_stage"], G=av["G"], diag=av["diag"], lineages={})
    for lab, rec in av["lineages"].items():
        m = {k: v for k, v in rec.items() if not isinstance(v, np.ndarray)}
        for k, v in rec.items():
            if isinstance(v, np.ndarray): arrays[f"lin/{lab}/{k}"] = v
        meta["lineages"][lab] = m
    np.savez_compressed(path + ".npz", **arrays); json.dump(meta, open(path + ".json", "w"), indent=1, default=float)

def load_anchor_vectors(path):
    path = W.cached(path + ".npz")[:-4]; z = np.load(path + ".npz"); meta = json.load(open(path + ".json"))
    av = dict(meta); av["axes"] = {k.split("/", 1)[1]: z[k] for k in z.files if k.startswith("axes/")}
    for k in z.files:
        if k.startswith("lin/"):
            _, lab, name = k.split("/", 2); av["lineages"][lab][name] = z[k]
    return av

# ---------------------------------------------------------------------------------------------------- anchored emission
def state_labels(fit, lab1):
    out = []
    for c in range(fit.K):
        v = lab1[fit.s1 == c]
        if len(v) == 0: out.append(""); continue
        vals, cnt = np.unique(v, return_counts=True); out.append(str(vals[np.argmax(cnt)]))
    return np.array(out)

def dq_late_from_vectors(fit, lab1, av, variant="feng_axiscorr", min_state_frac=0.5):
    """Per-state dQ_late (K, nq+1, G): a state receives its majority label's lineage vector if that label covers >= min_state_frac of its cells."""
    K, nq, G = fit.K, fit.nq, fit.G; st = state_labels(fit, lab1)
    dQL = np.zeros((K, nq + 1, G), np.float32); applied = {}
    for c in range(K):
        rec = av["lineages"].get(st[c])
        if not rec or rec.get("skipped") or variant not in rec: continue
        frac = float((lab1[fit.s1 == c] == st[c]).mean())
        if frac < min_state_frac: continue
        dQL[c] = dq_from_lfc(fit.Q1[c], rec[variant], nq); applied[int(c)] = dict(label=st[c], frac=round(frac, 3), n=int((fit.s1 == c).sum()))
    return dQL, applied

def emit_x(fit, share, lam=1.0, h=1.0, n=5000, seed=7, damp=0.7, extra=None, donor_knn=4):
    """t1v6.Fit.emit with an additive quantile-descriptor term: Mt = Q1 + lam*a*dQ + extra[c]. extra=None is bit-identical to Fit.emit."""
    a_state = t1v6.a_glob(h, damp) * fit.rate
    plan = vemodel.build_plan(share, fit.avail, fit.ss.centroids_, knn=donor_knn)
    rng = np.random.default_rng(seed)
    fr = np.array([p[2] for p in plan]); fr /= fr.sum(); cnt = np.floor(fr * n).astype(int)
    while cnt.sum() < n: cnt[np.argmax(fr * n - cnt)] += 1
    nq = fit.nq; blocks, st_c, st_d, donors = [], [], [], []
    for (c, d, _), k in zip(plan, cnt):
        if k == 0: continue
        pool = np.where(fit.s1 == d)[0]
        if len(pool) == 0: continue
        pick = rng.choice(pool, k, replace=True)
        Mt = fit.Q1[c] + lam * a_state[c] * fit.dQ[c]
        if extra is not None: Mt = Mt + extra[c]
        Qt = np.maximum.accumulate(np.maximum(Mt[:nq], 0), axis=0); Zt = np.clip(Mt[nq], 0.0, 1.0)
        Xd = np.asarray(fit.X1[pick].todense(), dtype=np.float32)
        Xo = vemodel.ot_transport_block(Xd, fit.Q1[d, :nq], Qt, t1v6.QG, lam=1.0, rng=rng, zt=Zt)
        Xo = vemodel.renorm_log1p(Xo)
        Cf = np.expm1(Xo.astype(np.float64)) / 1e4 * fit.L1[pick][:, None]
        fl = np.floor(Cf); Cr = fl + (rng.random(Cf.shape) < (Cf - fl)); Cr = np.where(Cf > 0, np.maximum(Cr, 1.0), 0.0)
        blocks.append(sp.csr_matrix(Cr)); st_c.append(np.full(k, c)); st_d.append(np.full(k, d)); donors.append(pick)
    M = sp.vstack(blocks).tocsr()
    meta = dict(state=np.concatenate(st_c), donor_state=np.concatenate(st_d), donor=np.concatenate(donors), plan=plan)
    L = np.asarray(M.sum(1)).ravel()
    if (L <= 0).any():
        M = M.tolil()
        for i in np.where(L <= 0)[0]: M[i] = fit.C1[meta["donor"][i]]
        M = M.tocsr()
    M.eliminate_zeros()
    return M, meta

def fit_states(C_prev, C_donor, lab_prev, lab_donor, panel, depth_neutral=False, seed=7):
    """Same preprocessing + Fit as lanes/t1_transport.build_T1 (depth_quantile 1.0). Returns (fit, C_prev_used, depth_ratio)."""
    from t1_transport import FAMILY
    lab_prev = np.asarray(lab_prev).astype(str); lab_donor = np.asarray(lab_donor).astype(str); depth_ratio = None
    if depth_neutral:
        mp, md = float(np.median(np.asarray(C_prev.sum(1)).ravel())), float(np.median(np.asarray(C_donor.sum(1)).ravel()))
        depth_ratio = md / mp
        if depth_ratio < 1.0: C_prev = t1v6.depth_transform(sp.csr_matrix(C_prev), depth_ratio, np.random.default_rng(seed + 2000))
    fit = t1v6.Fit(C_prev, C_donor, lab_prev, lab_donor, np.array(panel), family_map=FAMILY, rate=t1v6.RATE_CHALLENGE, seed=0)
    return fit, depth_ratio

def build_T1_anchored(fit, lab_donor, panel, av=None, alpha=0.0, variant="feng_axiscorr", lam=1.0, h=1.0, kappa=1.0, n_cells=5000, seed=7,
                      depth_ratio=None, min_state_frac=0.5):
    """Emit n_cells real donor cells moved by lam x within-type change (+ alpha x late anchor). alpha=0 reproduces build_T1 bit-identically."""
    lab_donor = np.asarray(lab_donor).astype(str)
    share = fit.compose("lswot", h=h)
    extra, applied = None, {}
    if av is not None and alpha > 0:
        dQL, applied = dq_late_from_vectors(fit, lab_donor, av, variant, min_state_frac); extra = alpha * dQL
    Ce, me = emit_x(fit, share, lam=lam, h=h, n=n_cells, seed=seed, extra=extra); donors = me["donor"]
    if kappa < 1.0: Ce = t1v6.depth_transform(Ce, kappa, np.random.default_rng(seed + 1000))
    X = data6.to_log(Ce)
    o = ad.AnnData(X=sp.csr_matrix(X, dtype=np.float32), var=pd.DataFrame(index=pd.Index(panel)))
    o.obs["celltype"] = pd.Categorical(lab_donor[donors]); o.obs["donor_index"] = donors
    o.obs.index = [f"pred_{i:05d}" for i in range(o.n_obs)]
    o.uns["t1_build"] = dict(lam=float(lam), h=float(h), kappa=float(kappa), n_cells=int(n_cells), seed=int(seed), transport=True,
                             depth_neutral=bool(depth_ratio is not None), depth_ratio=(float(depth_ratio) if depth_ratio is not None else None),
                             anchor_alpha=float(alpha), anchor_variant=(variant if alpha > 0 else None),
                             anchor_states=int(len(applied)), anchor_cells=int(sum(a["n"] for a in applied.values())))
    return o
