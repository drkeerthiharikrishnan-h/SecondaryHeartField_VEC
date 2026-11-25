"""Forward generator for Task 1: real E9.5 donor cells -> predicted later-stage population.

Every emitted cell is a real E9.5 cell (counts recovered exactly from the release), so co-expression
structure is inherited rather than synthesised. Five mechanisms, each one knob in `cfg`:

  composition  family-level damped log-share extrapolation of the E8.5 -> E9.5 change (`m`), times
               optional cardiac-development priors (`prior_beta`), applied by resampling donors.
  programs     emergent-state tilt: within a cell type, donors are re-weighted by exp(beta * z) of a
               marker-program score, so the most advanced cells (EndoMT cushion cells, epicardium
               spreading over the heart, trabecular ventricle, atrial chamber myocardium) become the new
               states' share (`prog_beta`).
  maturation   within-family tilt along the E8.5 -> E9.5 centroid direction in a shared PCA (`mat_beta`).
  shift        within-type multiplicative count-space shift by c x the matched-type E8.5 -> E9.5 log
               change (`c`), zero-preserving, sex/batch genes masked.
  depth        uniform binomial thinning of counts (`kappa`).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from scipy import sparse

from .io import lognorm

# lineage families used to carry composition across the unharmonised label vocabularies
FAMILY = {
    "OFT/RV-CM": "CM", "RV-CM": "CM", "LV-CM": "CM", "V-CM": "CM", "AVC-CM": "CM", "IFT-CM": "CM", "SV-CM": "CM",
    "Endothelium": "ENDO", "Endocardium": "ENDO", "BEC": "ENDO",
    "pSHF": "SHF", "aSHF": "SHF", "pPHM": "SHF", "aPHM": "SHF",
    "JCF": "EPI", "Proepicardium": "EPI", "ST": "EPI",
    "Pericardium": "PERI",
    "Foregut": "ENDODERM", "Hepatocyte": "ENDODERM", "Epithelium": "ENDODERM",
    "Surface Ectoderm": "ECTO", "Neural Tube": "ECTO",
    "NCC": "NCC", "NCC-derived": "NCC",
    "Blood": "BLOOD",
    "Paraxial Mesoderm": "OTHER", "EXEM": "OTHER",
}

# E9.5 type -> E8.5 predecessor types for within-type change estimates
PREDECESSOR = {
    "OFT/RV-CM": ["OFT/RV-CM"], "V-CM": ["RV-CM", "LV-CM"], "AVC-CM": ["AVC-CM"], "IFT-CM": ["IFT-CM"],
    "SV-CM": ["SV-CM"], "Endocardium": ["Endothelium"], "BEC": ["Endothelium"],
    "pSHF": ["pSHF"], "aSHF": ["aSHF"], "pPHM": ["pSHF"], "aPHM": ["aSHF"],
    "Proepicardium": ["JCF"], "ST": ["JCF"], "Pericardium": ["Pericardium"],
    "Foregut": ["Foregut"], "Hepatocyte": ["Foregut"], "Epithelium": ["Foregut"],
    "Surface Ectoderm": ["Surface Ectoderm"], "NCC": ["NCC"], "NCC-derived": ["NCC"], "Blood": ["Blood"],
}

# qualitative cardiac-development priors for E9.5 -> E10.5 (signs from the textbook literature:
# chamber myocardium and endocardium expand with looping/ballooning, the proepicardium spreads into
# epicardium, cardiac neural crest invades the outflow tract, SHF progenitors deploy into the heart
# and their pool shrinks, and the heart outgrows the surrounding non-cardiac tissue in the dissection)
PRIOR_LOG = {"CM": 0.25, "ENDO": 0.2, "EPI": 0.1, "NCC": 0.2, "SHF": -0.25, "PERI": -0.1,
             "ENDODERM": -0.2, "ECTO": -0.4, "BLOOD": 0.1}

# cardiac-development composition target for one day past E9.5 (family shares), and within-family
# re-balancing in log units: ventricles balloon and trabeculate, atria expand from the inflow, the
# sinus venosus is incorporated, the proepicardium becomes epicardium while the septum transversum
# is left behind as the heart outgrows it, hepatoblasts proliferate, migratory neural crest becomes
# outflow-tract mesenchyme, and SHF progenitor pools shrink as they deploy.
BIO_FAMILY_TARGET = {"CM": 0.42, "ENDO": 0.14, "EPI": 0.10, "SHF": 0.13, "PERI": 0.045, "ENDODERM": 0.085,
                     "ECTO": 0.015, "NCC": 0.055, "BLOOD": 0.015}
BIO_TYPE_LOG = {"V-CM": 0.4, "IFT-CM": 0.3, "SV-CM": -0.2, "Proepicardium": 0.3, "ST": -0.2,
                "Hepatocyte": 0.2, "Foregut": -0.2, "pSHF": -0.2, "aSHF": -0.2, "NCC-derived": 0.2, "NCC": -0.5,
                "Endocardium": 0.1}

# marker programs that define emergent states inside existing E9.5 types: (types, up genes, down genes)
PROGRAMS = {
    "cushion_EndoMT": (["Endocardium"], ["Twist1", "Sox9", "Msx1", "Msx2", "Snai1", "Snai2", "Postn", "Has2",
                                         "Tbx20", "Cdh11", "Prrx1", "Hapln1", "Vcan", "Cthrc1"],
                       ["Cdh5", "Pecam1", "Kdr", "Emcn"]),
    "epicardium": (["Proepicardium", "ST"], ["Upk3b", "Msln", "Krt19", "Aldh1a2", "Tbx18", "Wt1", "Tcf21",
                                             "Sema3d", "Upk1b", "Krt7"], []),
    "trabecular_VCM": (["V-CM", "OFT/RV-CM"], ["Nppa", "Nppb", "Myl2", "Myl3", "Irx3", "Gja5", "Bmp10",
                                               "Myh7", "Sln"], ["Isl1", "Myl4"]),
    "atrial_CM": (["IFT-CM", "SV-CM"], ["Nppa", "Myl7", "Myh6", "Nr2f2", "Tbx5", "Sln", "Myl4", "Fgf12"],
                  ["Shox2", "Tbx18", "Isl1"]),
    "OFT_NCC": (["NCC-derived", "NCC"], ["Sema3c", "Plxna2", "Hand2", "Msx1", "Msx2", "Twist1", "Prrx1",
                                         "Dlx5", "Dlx6"], ["Sox10", "Foxd3"]),
}

# genes whose E8.5 -> E9.5 change reflects the sampled pools (sex, batch) rather than development
SEX_GENES = ["Xist", "Tsix", "Ddx3y", "Eif2s3y", "Kdm5d", "Uty", "Jpx"]


# Feng 2022 (E14.5+) late cell types -> the E9.5 types they mature from
LATE_MAP = {
    "regular ventricular cardiac myocyte": ["V-CM", "OFT/RV-CM", "AVC-CM"],
    "regular atrial cardiac myocyte": ["IFT-CM"],
    "myocyte of sinoatrial node": ["SV-CM"],
    "endocardial cell": ["Endocardium"], "valve endothelial cell": ["Endocardium"],
    "blood vessel endothelial cell": ["BEC"], "endothelial cell of artery": ["BEC"],
    "mesothelial cell of epicardium": ["Proepicardium"],
}


def _zscore(v):
    s = v.std()
    return (v - v.mean()) / s if s > 0 else v * 0


class Model:
    def __init__(self, C8, ct8, C9, ct9, genes, seed=0):
        self.C8, self.ct8, self.C9, self.ct9 = C8.tocsr(), ct8, C9.tocsr(), ct9
        self.genes = np.asarray(genes)
        self.gidx = {g: i for i, g in enumerate(self.genes)}
        self.X8, self.X9 = lognorm(self.C8), lognorm(self.C9)
        self._prep(seed)

    # ------------------------------------------------------------------ precomputation
    def _prep(self, seed):
        X8, X9 = self.X8, self.X9
        self.types9 = pd.Series(self.ct9).value_counts()
        self.share8 = pd.Series(self.ct8).value_counts(normalize=True)
        self.share9 = pd.Series(self.ct9).value_counts(normalize=True)
        fam8 = self.share8.groupby(lambda t: FAMILY[t]).sum()
        fam9 = self.share9.groupby(lambda t: FAMILY[t]).sum()
        self.fam_logratio = np.log(fam9 / fam8.reindex(fam9.index)).fillna(0.0)

        # matched-type within-type log-mean change, shrunk by expression, masked for sex/batch genes
        mask = np.ones(len(self.genes), bool)
        for g in SEX_GENES:
            if g in self.gidx: mask[self.gidx[g]] = False
        mask &= ~np.char.startswith(self.genes.astype(str), "Gm")      # unannotated models: mostly noise
        self.batch_mask = mask
        self.type_delta = {}
        for t in self.types9.index:
            pre = PREDECESSOR.get(t)
            if not pre: continue
            a = np.asarray(X9[self.ct9 == t].mean(0)).ravel()
            sel = np.isin(self.ct8, pre)
            if sel.sum() < 30: continue
            b = np.asarray(X8[sel].mean(0)).ravel()
            d = (a - b) * mask
            shrink = np.clip(np.maximum(a, b) / 0.1, 0, 1)                # ignore changes among barely-detected genes
            self.type_delta[t] = np.clip(d * shrink, -1.0, 1.0)

        # program scores (z within type)
        self.prog_z = {}
        for name, (types, up, dn) in PROGRAMS.items():
            sel = np.isin(self.ct9, types)
            if not sel.any(): continue
            ui = [self.gidx[g] for g in up if g in self.gidx]
            di = [self.gidx[g] for g in dn if g in self.gidx]
            s = np.asarray(X9[sel][:, ui].mean(1)).ravel()
            if di: s = s - np.asarray(X9[sel][:, di].mean(1)).ravel()
            z = np.zeros(X9.shape[0])
            for t in types:
                tt = self.ct9[sel] == t
                if tt.sum() > 10: z[np.where(sel)[0][tt]] = _zscore(s[tt])
            self.prog_z[name] = (sel, z)

        # maturation axis: shared PCA on HVG-ish genes, per-family E8.5 -> E9.5 centroid direction
        from sklearn.decomposition import TruncatedSVD
        pb = np.asarray(X9.mean(0)).ravel()
        var = np.asarray(X9.multiply(X9).mean(0)).ravel() - pb ** 2
        hv = np.argsort(-var * mask)[:3000]
        rng = np.random.default_rng(seed)
        A = sparse.vstack([X8[:, hv], X9[:, hv]]).tocsr()
        mu = np.asarray(A.mean(0)).ravel()
        svd = TruncatedSVD(30, random_state=seed).fit(A[rng.choice(A.shape[0], 12000, replace=False)])
        P8 = svd.transform(X8[:, hv]) - svd.transform(mu[None])
        P9 = svd.transform(X9[:, hv]) - svd.transform(mu[None])
        self.mat_z = np.zeros(X9.shape[0])
        f8 = np.array([FAMILY[t] for t in self.ct8]); f9 = np.array([FAMILY[t] for t in self.ct9])
        for f in np.unique(f9):
            s8, s9 = f8 == f, f9 == f
            if s8.sum() < 30 or s9.sum() < 30: continue
            v = P9[s9].mean(0) - P8[s8].mean(0)
            nv = np.linalg.norm(v)
            if nv == 0: continue
            proj = P9[s9] @ (v / nv)
            self.mat_z[s9] = _zscore(proj)

    def set_late(self, CL, ctL, genesL, stage_weight=None):
        """Within-type late maturation direction from eligible E14.5+ data (platform-corrected).

        d_raw[t] = mean log1p-CP10K(late counterpart of t) - mean(E9.5 t), on genes detected in >= 5% of
        cells on both sides. The gene-wise median of d_raw across mapped types (assay chemistry and
        whole-cell vs nuclear capture, which is shared by every lineage) is removed, so what remains is
        lineage-specific maturation. Late cells never enter a prediction; only this direction does.
        """
        from .io import lognorm as _ln
        pos = {g: i for i, g in enumerate(np.asarray(genesL).astype(str))}
        cols = np.array([pos.get(g, -1) for g in self.genes])
        have = cols >= 0
        XL = _ln(CL)
        raw = {}
        for late_t, e9 in LATE_MAP.items():
            sel = np.asarray(ctL) == late_t
            if sel.sum() < 50: continue
            mL = np.zeros(len(self.genes)); dL = np.zeros(len(self.genes))
            mL[have] = np.asarray(XL[sel][:, cols[have]].mean(0)).ravel()
            dL[have] = np.asarray((XL[sel][:, cols[have]] > 0).mean(0)).ravel()
            for t in e9:
                s9 = self.ct9 == t
                if s9.sum() < 30: continue
                m9 = np.asarray(self.X9[s9].mean(0)).ravel()
                d9 = np.asarray((self.X9[s9] > 0).mean(0)).ravel()
                ok = have & (dL >= 0.05) & (d9 >= 0.05) & self.batch_mask
                raw.setdefault(t, []).append(np.where(ok, mL - m9, np.nan))
        with np.errstate(all="ignore"):
            R = {t: np.nanmean(np.vstack(v), 0) for t, v in raw.items()}
            fam = {}
            for t, v in R.items():
                fam.setdefault(FAMILY[t] if FAMILY[t] != "ENDO" else t, []).append(v)
            # one vote per lineage (myocardium, endocardium, vessel endothelium, epicardium)
            M = np.vstack([np.nanmean(np.vstack(v), 0) for v in fam.values()])
            platform = np.nanmedian(M, 0)
        self.late_delta = {t: np.nan_to_num(np.clip(v - platform, -2, 2)) for t, v in R.items()}
        self.late_platform = np.nan_to_num(platform)
        return {t: int(np.isfinite(v).sum()) for t, v in R.items()}

    def set_states(self, P, classes, programs):
        """Transferred MERFISH state probabilities per E9.5 cell -> emergent tilt score (z within T1 type)."""
        self.state_P, self.state_classes = P, list(classes)
        score = np.zeros(len(self.ct9))
        for st, sign in programs.items():
            if st not in self.state_classes: continue
            lp = np.log(P[:, self.state_classes.index(st)] + 0.01)
            z = np.zeros(len(self.ct9))
            for t in np.unique(self.ct9):
                m = self.ct9 == t
                if m.sum() > 10: z[m] = _zscore(lp[m])
            score += sign * z
        self.state_z = score

    def set_ladder(self, fam_early, fam_late, days):
        """Same-lab spatial heart ladder: per-day log change of lineage-family shares."""
        fams = sorted(set(fam_early) & set(fam_late))
        e = pd.Series({f: fam_early[f] for f in fams}); l = pd.Series({f: fam_late[f] for f in fams})
        e, l = e / e.sum(), l / l.sum()
        self.sp_logratio = np.log(l / e) / days

    # ------------------------------------------------------------------ composition
    def target_shares(self, cfg):
        m = cfg.get("m", 0.0); pb = cfg.get("prior_beta", 0.0); steps = cfg.get("steps", 1.0)
        damp = cfg.get("damp", 1.0)
        logs = np.log(self.share9)
        for t in logs.index:
            f = FAMILY[t]
            # damped geometric continuation over `steps` days: sum_{k<steps} damp^k
            horizon = sum(damp ** k for k in range(int(np.ceil(steps)))) if steps >= 1 else steps
            logs[t] += m * horizon * self.fam_logratio.get(f, 0.0) + pb * steps * PRIOR_LOG.get(f, 0.0)
            if cfg.get("m_sp", 0.0) and hasattr(self, "sp_logratio"):
                logs[t] += cfg["m_sp"] * steps * self.sp_logratio.get(f, 0.0)
        for t, v in cfg.get("type_log", {}).items():
            if t in logs.index: logs[t] += v
        a = cfg.get("a", 0.0)
        if a:
            fam9 = self.share9.groupby(lambda t: FAMILY[t]).sum()
            tgt = np.log(self.share9).copy()
            for t in tgt.index:
                f = FAMILY[t]
                tgt[t] += np.log(BIO_FAMILY_TARGET.get(f, fam9[f])) - np.log(fam9[f]) + BIO_TYPE_LOG.get(t, 0.0)
            tgt = tgt - np.log(np.exp(tgt).sum())
            base = logs - np.log(np.exp(logs).sum())
            logs = base + a * steps * (tgt - np.log(self.share9))
        s = np.exp(logs - logs.max())
        return s / s.sum()

    # ------------------------------------------------------------------ generation
    def weights(self, cfg):
        sh = self.target_shares(cfg)
        w = np.zeros(len(self.ct9))
        tilt = np.zeros(len(self.ct9))
        pbeta = cfg.get("prog_beta", 0.0)
        progs = cfg.get("programs", list(self.prog_z))
        for name in progs:
            sel, z = self.prog_z[name]
            tilt[sel] += pbeta * np.clip(z[sel], -3, 3)
        tilt += cfg.get("mat_beta", 0.0) * np.clip(self.mat_z, -3, 3)
        if cfg.get("state_beta", 0.0):
            tilt += cfg["state_beta"] * np.clip(self.state_z, -3, 3)
        for t, s in sh.items():
            idx = np.where(self.ct9 == t)[0]
            e = np.exp(tilt[idx] - tilt[idx].max())
            w[idx] = s * e / e.sum()
        return w / w.sum(), sh

    def generate(self, cfg, n=5000, seed=0):
        rng = np.random.default_rng(seed)
        w, sh = self.weights(cfg)
        donors = rng.choice(len(self.ct9), size=n, replace=True, p=w)
        C = self.C9[donors].tocsr().astype(np.float64)
        c = cfg.get("c", 0.0); phi = cfg.get("phi", 0.0)
        if c or phi:
            rows = np.repeat(np.arange(n), np.diff(C.indptr))
            ct = self.ct9[donors]
            fac = np.ones(C.data.shape[0])
            for t in set(self.type_delta) | set(getattr(self, "late_delta", {}) if phi else {}):
                sel = ct[rows] == t
                if not sel.any(): continue
                lg = np.zeros(sel.sum())
                if c and t in self.type_delta: lg += c * self.type_delta[t][C.indices[sel]]
                if phi and t in getattr(self, "late_delta", {}): lg += phi * self.late_delta[t][C.indices[sel]]
                fac[sel] = np.exp(lg)
            lam = C.data * fac
            # zero-preserving: down-shifts thin the existing counts, up-shifts add Poisson mass on top
            down = fac < 1
            new = C.data.copy()
            new[down] = rng.binomial(C.data[down].astype(np.int64), fac[down])
            up = ~down
            new[up] = C.data[up] + rng.poisson(lam[up] - C.data[up])
            C.data = new
        kappa = cfg.get("kappa", 1.0)
        if kappa < 1:
            C.data = rng.binomial(C.data.astype(np.int64), kappa).astype(np.float64)
        C.eliminate_zeros()
        rs = np.asarray(C.sum(1)).ravel()
        keep = rs > 0
        X = lognorm(C[keep])
        return X, self.ct9[donors][keep], donors[keep], sh
