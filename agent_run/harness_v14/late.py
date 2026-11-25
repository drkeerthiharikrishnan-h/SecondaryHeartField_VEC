"""late -- v9 external-data mechanisms (M1 maturation direction, M3 emergent states) for the LS-WOT generator.

Injection rule (prompt v9 Section 5.4), per state c of the joint E8.5/E9.5 partition:
    Mt[c] = Q1[c] + lam * a[c] * dQ[c] + phi * dQ_late[c]
followed by the unchanged LS-WOT emission (per-gene 1-D OT of REAL E9.5 donor cells onto Mt, CP10K
renormalisation, unbiased stochastic count rounding) and K4 binomial thinning. No gene-wise rescaling of
emitted values (K3) is ever applied.

Harmonisation (Section 3). dQ_late is learned in within-dataset RANK space so that platform depth/capture
differences (10x vs Drop-seq vs Stereo-seq) cancel:
  1. For a matched group g (E9.5 cells of a released label  <->  late cells of the lineage counterpart), compute
     per gene the mean relative abundance mu (mean CP10K) and the detection rate p in each dataset separately.
  2. Eligible genes: p >= 0.05 in BOTH datasets (and not sex / mitochondrial / ribosomal / haemoglobin /
     Malat1 -- platform- or ambient-dominated genes).
  3. Within each dataset, rank log mu across the eligible genes; u_late = rank percentile in the late dataset.
     The late profile is quantile-normalised onto the E9.5 profile: target log mu = Q_{E9.5}(u_late).
     lfc_g = target - log mu_E9.5,g. Its mean over genes is 0 by construction (no global depth term).
  4. Shrinkage toward 0 by detection reliability: w = n_eff / (n_eff + n0), n_eff = min(n1 p1, nL pL).
  5. Translation into the state's quantile descriptor (12 quantiles + zero fraction) by the multiplicative
     model of a relative-abundance change r = exp(lfc): nonzero quantiles q -> log1p(r * expm1(q)),
     zero fraction z -> z ** r (sampling zeros). dQ_late = transformed - Q1.
External cells and expression vectors never enter a submission: only the per-group gene vector lfc is used.
"""
from __future__ import annotations
import re
import numpy as np
import scipy.sparse as sp
import vemodel
from data6 import to_log, SEX_GENES

TECH_RE = re.compile(r"^(mt-|Rp[ls]\d|Rplp|Hb[ab]-|Malat1$|Gm\d+$)")

# E9.5 released label -> late (E14.5 Feng 2022 CELLxGENE) counterpart cell types (lineage-true continuations).
M1_COUNTERPART = {
    "V-CM": ["regular ventricular cardiac myocyte"], "LV-CM": ["regular ventricular cardiac myocyte"],
    "OFT/RV-CM": ["regular ventricular cardiac myocyte"], "RV-CM": ["regular ventricular cardiac myocyte"],
    "AVC-CM": ["regular ventricular cardiac myocyte", "regular atrial cardiac myocyte"],
    "SV-CM": ["regular atrial cardiac myocyte", "myocyte of sinoatrial node"],
    "IFT-CM": ["regular atrial cardiac myocyte", "myocyte of sinoatrial node"],
    "Endocardium": ["endocardial cell", "valve endothelial cell"],
    "BEC": ["blood vessel endothelial cell", "endothelial cell of artery"],
    "Endothelium": ["blood vessel endothelial cell", "endothelial cell of artery"],
    "Proepicardium": ["mesothelial cell of epicardium"], "JCF": ["mesothelial cell of epicardium"],
}
CM_LABELS = {"V-CM", "LV-CM", "OFT/RV-CM", "RV-CM", "AVC-CM", "SV-CM", "IFT-CM"}
# Emergent late states with no E9.5 counterpart (M3): name -> (E9.5 parent labels, late target cell types)
M3_STATES = {
    "cushion_mesenchyme": (["Endocardium"], ["valve interstitial cell"]),           # endocardial EMT (AVC/OFT)
    "EPDC_fibroblast": (["Proepicardium", "JCF"], ["fibroblast of cardiac tissue"]),  # epicardial EMT
    "mural_SMC": (["Proepicardium", "JCF"], ["vascular associated smooth muscle cell", "pericyte"]),
}


# Dissociation / immediate-early stress genes (van den Brink et al. 2017 Nat Methods 10.1038/nmeth.4437 core set)
# and pseudogenes: protocol- or annotation-dominated when the late endpoint comes from another lab/platform.
DISSOC = set("""Fos Fosb Jun Junb Jund Egr1 Egr2 Egr3 Atf3 Ier2 Ier3 Ier5 Nr4a1 Nr4a2 Nr4a3 Zfp36 Zfp36l1 Dusp1 Hspa1a
Hspa1b Hsph1 Hspa8 Hspb1 Dnajb1 Klf2 Klf4 Klf6 Btg2 Ccn1 Ccn2 Cyr61 Ctgf Socs3 Nfkbia Mt1 Mt2 Gadd45b Gadd45g
Ppp1r15a Rhob Sgk1 Cebpd Cebpb Maff Csrnp1 Kdm6b Sik1 Fosl2 Klf10 Sertad1 Hspe1 Hspd1 Hspa5 Cxcl1 Ier3""".split())
PSEUDO_RE = re.compile(r".*-ps\d*$")


def technical_mask(genes, cross_platform=False):
    """True = excluded from M1/M3 learning. cross_platform=True adds dissociation/IEG genes and pseudogenes
    (used for late endpoints from another lab/platform; the same-platform <= E9.5 proxy uses the base mask)."""
    g = np.asarray(genes).astype(str)
    m = np.array([bool(TECH_RE.match(x)) for x in g]) | np.isin(g, SEX_GENES)
    if cross_platform:
        m |= np.isin(g, list(DISSOC)) | np.array([bool(PSEUDO_RE.match(x)) for x in g])
    return m


def group_stats(C):
    """C: counts (cells x genes). Returns mean CP10K, detection rate, n cells."""
    C = sp.csr_matrix(C)
    L = np.asarray(C.sum(1)).ravel()
    N = sp.diags(1e4 / np.maximum(L, 1e-12)) @ C
    mu = np.asarray(N.mean(0)).ravel()
    p = np.asarray((C > 0).mean(0)).ravel()
    return mu, p, C.shape[0]


def harmonised_lfc(C1, CL, late_to_panel, G, tech=None, min_det=0.05, n0=20.0, clip=3.0):
    """Rank-space late-minus-E9.5 log relative-abundance change, expressed in E9.5 (challenge) units.
    C1: E9.5 group counts (panel genes, G columns). CL: late group counts (late genes). late_to_panel: index
    into the panel for each late column (-1 = unmapped). Returns lfc (G,) and info."""
    mu1, p1, n1 = group_stats(C1)
    muLr, pLr, nL = group_stats(CL)
    ok = late_to_panel >= 0
    muL = np.zeros(G); pL = np.zeros(G)
    muL[late_to_panel[ok]] = muLr[ok]; pL[late_to_panel[ok]] = pLr[ok]
    mapped = np.zeros(G, bool); mapped[late_to_panel[ok]] = True
    elig = mapped & (p1 >= min_det) & (pL >= min_det)
    if tech is not None:
        elig &= ~tech
    lfc = np.zeros(G)
    E = np.where(elig)[0]
    if len(E) < 50:
        return lfc, dict(n_elig=int(len(E)), n1=int(n1), nL=int(nL))
    l1 = np.log(mu1[E]); lL = np.log(muL[E])
    uL = (np.argsort(np.argsort(lL)) + 0.5) / len(E)
    tgt = np.quantile(l1, uL)
    raw = tgt - l1
    neff = np.minimum(n1 * p1[E], nL * pL[E])
    w = neff / (neff + n0)
    lfc[E] = np.clip(raw * w, -clip, clip)
    from scipy.stats import spearmanr
    info = dict(n_elig=int(len(E)), n1=int(n1), nL=int(nL), mean_raw=float(raw.mean()), sd_lfc=float(lfc[E].std()),
                n_abs_gt_1=int((np.abs(lfc) > 1).sum()),
                rank_rho_mu=float(spearmanr(l1, lL).correlation))
    return lfc, info


def dq_from_lfc(Qc, lfc, nq):
    """Qc: (nq+1, G) state descriptor (quantiles + zero fraction). Returns dQ_late (nq+1, G)."""
    r = np.exp(lfc).astype(np.float32)[None, :]
    Q = Qc[:nq]
    Qn = np.where(Q > 0, np.log1p(np.expm1(Q) * r), 0.0)
    z = np.clip(Qc[nq], 0.0, 1.0)
    zn = np.power(np.clip(z, 1e-12, 1.0), r[0])
    zn = np.where(z <= 0, 0.0, np.where(z >= 1, 1.0, zn))
    out = np.empty_like(Qc)
    out[:nq] = Qn - Q
    out[nq] = zn - z
    return out.astype(np.float32)


def state_labels(fit, lab1):
    """Majority released E9.5 label per state (states without E9.5 cells -> '')."""
    out = []
    for c in range(fit.K):
        v = lab1[fit.s1 == c]
        if len(v) == 0:
            out.append(""); continue
        vals, cnt = np.unique(v, return_counts=True)
        out.append(str(vals[np.argmax(cnt)]))
    return np.array(out)


def build_dq_late(fit, lab1, C1, late_C, late_lab, late_to_panel, counterpart, scope_labels=None, tech=None,
                  min_state_frac=0.5, n0=20.0):
    """Per-state dQ_late (K, nq+1, G) float32 (zeros where no counterpart). Groups are released E9.5 labels;
    a state receives its majority label's lfc if that label covers >= min_state_frac of the state's E9.5 cells."""
    K, nq, G = fit.K, fit.nq, fit.G
    st_lab = state_labels(fit, lab1)
    lfcs, infos = {}, {}
    for l1, lates in counterpart.items():
        if scope_labels is not None and l1 not in scope_labels:
            continue
        i1 = np.where(lab1 == l1)[0]
        iL = np.where(np.isin(late_lab, lates))[0]
        if len(i1) < 30 or len(iL) < 30:
            continue
        lfc, info = harmonised_lfc(C1[i1], late_C[iL], late_to_panel, G, tech=tech, n0=n0)
        lfcs[l1] = lfc; infos[l1] = dict(info, late_types=lates)
    dQL = np.zeros((K, nq + 1, G), np.float32)
    applied = {}
    for c in range(K):
        l = st_lab[c]
        if l not in lfcs:
            continue
        frac = float((lab1[fit.s1 == c] == l).mean())
        if frac < min_state_frac:
            continue
        dQL[c] = dq_from_lfc(fit.Q1[c], lfcs[l], nq)
        applied[int(c)] = dict(label=l, frac=round(frac, 3), n=int((fit.s1 == c).sum()))
    return dQL, lfcs, infos, applied


def emit_x(fit, share, lam=1.0, h=1.0, n=5000, seed=7, damp=0.7, extra=None, donor_knn=4):
    """t1v6.Fit.emit with the v9 additive quantile-descriptor term: Mt = Q1 + lam*a*dQ + extra[c].
    With extra=None (or all zeros) this is bit-identical to Fit.emit (same RNG draw order)."""
    import t1v6
    a_state = t1v6.a_glob(h, damp) * fit.rate
    plan = vemodel.build_plan(share, fit.avail, fit.ss.centroids_, knn=donor_knn)
    rng = np.random.default_rng(seed)
    fr = np.array([p[2] for p in plan]); fr /= fr.sum()
    cnt = np.floor(fr * n).astype(int)
    while cnt.sum() < n:
        cnt[np.argmax(fr * n - cnt)] += 1
    nq = fit.nq
    blocks, st_c, st_d, donors = [], [], [], []
    for (c, d, _), k in zip(plan, cnt):
        if k == 0:
            continue
        pool = np.where(fit.s1 == d)[0]
        if len(pool) == 0:
            continue
        pick = rng.choice(pool, k, replace=True)
        Mt = fit.Q1[c] + lam * a_state[c] * fit.dQ[c]
        if extra is not None:
            Mt = Mt + extra[c]
        Qt = np.maximum.accumulate(np.maximum(Mt[:nq], 0), axis=0)
        Zt = np.clip(Mt[nq], 0.0, 1.0)
        Xd = np.asarray(fit.X1[pick].todense(), dtype=np.float32)
        Xo = vemodel.ot_transport_block(Xd, fit.Q1[d, :nq], Qt, t1v6.QG, lam=1.0, rng=rng, zt=Zt)
        Xo = vemodel.renorm_log1p(Xo)
        Cf = np.expm1(Xo.astype(np.float64)) / 1e4 * fit.L1[pick][:, None]
        fl = np.floor(Cf)
        Cr = fl + (rng.random(Cf.shape) < (Cf - fl))
        Cr = np.where(Cf > 0, np.maximum(Cr, 1.0), 0.0)
        blocks.append(sp.csr_matrix(Cr))
        st_c.append(np.full(k, c)); st_d.append(np.full(k, d)); donors.append(pick)
    M = sp.vstack(blocks).tocsr()
    meta = dict(state=np.concatenate(st_c), donor_state=np.concatenate(st_d), donor=np.concatenate(donors), plan=plan)
    L = np.asarray(M.sum(1)).ravel()
    if (L <= 0).any():
        M = M.tolil()
        for i in np.where(L <= 0)[0]:
            M[i] = fit.C1[meta["donor"][i]]
        M = M.tocsr()
    M.eliminate_zeros()
    return M, meta


def seed_emergent(fit, lab1, C1, Cbase, meta, late_C, late_lab, late_to_panel, states, rho, phi_e=0.5,
                  n_total=5000, seed=0, pool_frac=0.15, tech=None, n0=20.0, table=None, cons=None):
    """M3. For each emergent state: (1) lfc_e = harmonised change from the E9.5 parent label(s) to the late
    target type(s); (2) donor pool = parent cells with the highest projection on lfc_e (most advanced along
    the axis; top pool_frac, >= 60 cells); (3) the pool's own quantile descriptor is displaced by phi_e*dQ_e
    and real pool cells are transported onto it (per-gene 1-D OT, same emission as LS-WOT); (4) round(rho*n)
    cells of the BASE emission whose donor carries a parent label are replaced by these cells (all other
    cells bit-identical). Returns new counts, new meta, report."""
    import t1v6
    rng = np.random.default_rng(10_000 + seed)
    nq = fit.nq; QG = t1v6.QG
    C = sp.csr_matrix(Cbase).tolil()
    meta = {k: (v.copy() if isinstance(v, np.ndarray) else v) for k, v in meta.items()}
    meta.setdefault("emergent", np.array([""] * C.shape[0], dtype=object))
    rep = {}
    used = np.zeros(C.shape[0], bool)
    for name in states:
        parents, lates = (table or M3_STATES)[name]
        ip = np.where(np.isin(lab1, parents))[0]
        iL = np.where(np.isin(late_lab, lates))[0]
        if cons is not None:
            lfc = cons(C1[ip], name, lates, WANG_COUNTERPART.get(name)); info = cons.log[name]
        else:
            lfc, info = harmonised_lfc(C1[ip], late_C[iL], late_to_panel, fit.G, tech=tech, n0=n0)
        Xp = fit.X1[ip]
        sel = np.where(np.abs(lfc) > 0.5)[0]
        Xs = np.asarray(Xp[:, sel].todense(), np.float64)
        score = (Xs - Xs.mean(0)) @ lfc[sel]
        k_pool = max(60, int(pool_frac * len(ip)))
        pool = ip[np.argsort(-score)[:k_pool]]
        Xpool = np.asarray(fit.X1[pool].todense(), np.float32)
        Qp = np.quantile(Xpool, QG, axis=0).astype(np.float32)
        Zp = (Xpool <= 0).mean(0).astype(np.float32)
        Qc = np.concatenate([Qp, Zp[None]], 0)
        if cons is not None:
            lfc_pool = cons(C1[pool], name + "_pool", lates, WANG_COUNTERPART.get(name)); info_pool = cons.log[name + "_pool"]
        else:
            lfc_pool, info_pool = harmonised_lfc(C1[pool], late_C[iL], late_to_panel, fit.G, tech=tech, n0=n0)
        Mt = Qc + phi_e * dq_from_lfc(Qc, lfc_pool, nq)
        Qt = np.maximum.accumulate(np.maximum(Mt[:nq], 0), axis=0); Zt = np.clip(Mt[nq], 0, 1)
        n_e = int(round(rho * n_total))
        pick = rng.choice(pool, n_e, replace=True)
        Xd = np.asarray(fit.X1[pick].todense(), np.float32)
        Xo = vemodel.ot_transport_block(Xd, Qp, Qt, QG, lam=1.0, rng=rng, zt=Zt)
        Xo = vemodel.renorm_log1p(Xo)
        Cf = np.expm1(Xo.astype(np.float64)) / 1e4 * fit.L1[pick][:, None]
        fl = np.floor(Cf); Cr = fl + (rng.random(Cf.shape) < (Cf - fl)); Cr = np.where(Cf > 0, np.maximum(Cr, 1.0), 0.0)
        # replace cells of the parent label(s) in the base emission
        cand = np.where(np.isin(lab1[meta["donor"]], parents) & ~used)[0]
        rep_idx = rng.choice(cand, n_e, replace=False)
        used[rep_idx] = True
        for j, i in enumerate(rep_idx):
            C[i] = sp.csr_matrix(Cr[j:j + 1])
        meta["donor"][rep_idx] = pick
        meta["emergent"][rep_idx] = name
        meta["donor_state"][rep_idx] = fit.s1[pick]
        rep[name] = dict(parents=parents, late_types=lates, n_parent=int(len(ip)), n_late=int(len(iL)), pool=int(k_pool),
                         n_emitted=n_e, phi_e=phi_e, lfc_info=info, lfc_pool_info=info_pool,
                         replaced_parent_cells=int(n_e), parent_cells_available=int(len(cand)))
    C = C.tocsr(); C.eliminate_zeros()
    return C, meta, rep, used


# ---------------------------------------------------------------------------------------------- v9 consensus
# Second late source (same 10x platform family as the challenge): Wang et al. 2026 GSE294340 controls (E14.5 ventricles).
WANG_COUNTERPART = {
    "V-CM": ["regular ventricular cardiac myocyte"], "LV-CM": ["regular ventricular cardiac myocyte"],
    "OFT/RV-CM": ["regular ventricular cardiac myocyte"], "RV-CM": ["regular ventricular cardiac myocyte"],
    "AVC-CM": ["regular ventricular cardiac myocyte"],
    "Endocardium": ["endocardial cell"],
    "Proepicardium": ["mesothelial cell of epicardium"], "JCF": ["mesothelial cell of epicardium"],
    "cushion_mesenchyme": ["valve interstitial cell"], "EPDC_fibroblast": ["fibroblast of cardiac tissue"], "mural_SMC": ["pericyte"],
}
SINGLE_SOURCE_SCALE = 0.5   # median cross-platform regression slope (xplat_check: Wang-on-Feng 0.39-0.63 per group)


class Consensus:
    """lfc for an E9.5 cell subset toward a named late state = mean over the available late sources (Feng 2022
    Drop-seq; Wang 2026 10x), restricted to genes not contradicted across platforms (keep mask). A state seen in one
    source only is scaled by SINGLE_SOURCE_SCALE (the cross-platform reproducible fraction)."""

    def __init__(self, G, feng, wang=None, keep=None, tech=None, n0=20.0, single_scale=SINGLE_SOURCE_SCALE):
        self.G, self.feng, self.wang, self.n0, self.single = G, feng, wang, n0, single_scale
        self.tech = (tech if tech is not None else np.zeros(G, bool)) | (~keep if keep is not None else np.zeros(G, bool))
        self.log = {}

    def __call__(self, C1sub, key, feng_types, wang_types=None):
        FC, flab, f2p = self.feng
        lf, inf = harmonised_lfc(C1sub, FC[np.isin(flab, feng_types)], f2p, self.G, tech=self.tech, n0=self.n0)
        srcs = {"feng": inf}
        if self.wang is not None and wang_types:
            WC, wlab, w2p = self.wang
            iw = np.isin(wlab, wang_types)
            if iw.sum() >= 30:
                lw, infw = harmonised_lfc(C1sub, WC[iw], w2p, self.G, tech=self.tech, n0=self.n0)
                srcs["wang"] = infw
                both = (lf != 0) & (lw != 0)
                out = np.where(both, 0.5 * (lf + lw), self.single * (lf + lw))   # one-source genes: scaled
                self.log[key] = dict(sources=srcs, mode="consensus", n_both=int(both.sum()))
                return out
        self.log[key] = dict(sources=srcs, mode="feng_only_scaled", scale=self.single)
        return self.single * lf


def build_dq_late_consensus(fit, lab1, C1, cons, scope_labels=None, min_state_frac=0.5):
    K, nq, G = fit.K, fit.nq, fit.G
    st_lab = state_labels(fit, lab1)
    lfcs = {}
    for l1, lates in M1_COUNTERPART.items():
        if scope_labels is not None and l1 not in scope_labels:
            continue
        i1 = np.where(lab1 == l1)[0]
        if len(i1) < 30:
            continue
        lfcs[l1] = cons(C1[i1], l1, lates, WANG_COUNTERPART.get(l1))
    dQL = np.zeros((K, nq + 1, G), np.float32); applied = {}
    for c in range(K):
        l = st_lab[c]
        if l not in lfcs:
            continue
        frac = float((lab1[fit.s1 == c] == l).mean())
        if frac < min_state_frac:
            continue
        dQL[c] = dq_from_lfc(fit.Q1[c], lfcs[l], nq)
        applied[int(c)] = dict(label=l, frac=round(frac, 3), n=int((fit.s1 == c).sum()))
    return dQL, lfcs, applied
