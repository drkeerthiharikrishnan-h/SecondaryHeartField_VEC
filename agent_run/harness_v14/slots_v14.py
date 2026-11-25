"""slots_v14.py -- the code as run for the v14 T1 ladder (26 Oct 2026).

Every slot starts from the R1 generator (r1_rebuild.py: LS-WOT lambda 1.0, kappa 0.63, seed 7,
sha256 0746105b...) and applies ONE change. Only transformed or resampled real E9.5 challenge
cells are emitted; no external expression data enters any function here.

Slots built and SCORED on the T1:val board:
  S1  t_fix(R1)                      -> 56.1952   (lost; R1 = 57.6485)
  S2  maturation_tilt(beta=0.5)      -> 57.3612   (no win: -0.29, under the +0.30 bar)

Slots built and format-gated but NEVER SUBMITTED (board reached phase p3 before the slot ran):
  S3  lam=1.5                        -> not scored
  S4  kappa=0.50                     -> not scored
  S5  not built

Usage:
    python slots_v14.py <slot> <out_dir>      slot in {s1,s2,s3,s4}
"""
from __future__ import annotations
import os, sys, re, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, scipy.sparse as sp, anndata as ad, pandas as pd
from sklearn.decomposition import PCA
import data6, t1v6, vemodel

# ----------------------------------------------------------------- frozen gene panel (T-fix step 2)
# mt-*, Rpl*/Rps*, Hsp*/Dnaj*, Fos/Jun/Egr1/Ier*, Xist/Tsix/Ddx3y/Eif2s3y/Kdm5d/Uty, Malat1, Hba*/Hbb*
FROZEN_PATTERNS = [
    r'^mt-', r'^Rpl\d', r'^Rps\d', r'^Rpsa$', r'^Hsp', r'^Dnaj',
    r'^Fos$', r'^Fosb$', r'^Fosl', r'^Jun$', r'^Junb$', r'^Jund$',
    r'^Egr1$', r'^Ier',
    r'^Xist$', r'^Tsix$', r'^Ddx3y$', r'^Eif2s3y$', r'^Kdm5d$', r'^Uty$',
    r'^Malat1$', r'^Hba', r'^Hbb',
]


def frozen_mask(genes):
    m = np.zeros(len(genes), dtype=bool)
    for p in FROZEN_PATTERNS:
        for i, g in enumerate(genes):
            if re.match(p, g):
                m[i] = True
    return m


def t_fix(X_log, donor_idx, C_ref, pb_ref, fz):
    """T-fix (prompt 4.1): frozen-gene donor replacement + two-compartment renormalisation.

    X_log      emitted cells, log1p CP10K
    donor_idx  index of each emitted cell's E9.5 donor (obs['donor_cell'])
    C_ref      E9.5 UMI counts
    pb_ref     E9.5 pseudobulk (mean log1p)
    fz         frozen-gene boolean mask

    Compartment A = the 200 genes most expressed in E9.5 UNION the frozen genes; O = the rest.
    Frozen genes are pinned at their donor's CP10K value, so only the NON-frozen members of A are
    rescaled to make A's total equal the donor's A total; O then absorbs the remainder to 1e4.
    (Scaling all of A, frozen included, moves the frozen genes off their donor values and fails
    unit test (a) -- that was the first implementation and it is wrong.)
    """
    Xd = np.asarray(X_log.todense() if sp.issparse(X_log) else X_log, dtype=np.float64)
    E = np.expm1(Xd)

    s_d = np.asarray(C_ref[donor_idx].sum(1)).ravel()
    E_d = np.asarray(C_ref[donor_idx].todense(), dtype=np.float64) / s_d[:, None] * 1e4

    E_out = E.copy()
    E_out[:, fz] = E_d[:, fz]                                   # step 2: freeze

    A = np.zeros(len(fz), dtype=bool)
    A[np.argsort(-pb_ref)[:200]] = True
    A |= fz
    O = ~A
    A_fz, A_nf = A & fz, A & ~fz

    target_nf = E_d[:, A].sum(1) - E_out[:, A_fz].sum(1)        # step 3: compartment A
    curr_nf = E_out[:, A_nf].sum(1)
    E_out[:, A_nf] *= np.where(curr_nf > 0, np.maximum(target_nf, 0) / np.maximum(curr_nf, 1e-12), 1.0)[:, None]

    rem = 1e4 - E_out[:, A].sum(1)                              # step 3: compartment O -> row = 1e4
    curr_O = E_out[:, O].sum(1)
    E_out[:, O] *= np.where(curr_O > 0, np.maximum(rem, 0) / np.maximum(curr_O, 1e-12), 1.0)[:, None]

    return np.log1p(np.maximum(E_out, 0)).astype(np.float32)    # step 4


def maturation_weights(CH, fz, beta=0.5, n_pc=30, seed=0):
    """S2: per-E9.5-cell donor resampling weight exp(beta * z).

    z = standardised projection of the cell onto its lineage family's E8.5->E9.5 centroid direction,
    in a 30-PC space fitted on E8.5+E9.5 with the frozen genes excluded and each stage centred on its
    own mean (so the inter-embryo offset does not become the maturation axis).
    """
    nf = np.where(~fz)[0]
    X85 = np.asarray(data6.to_log(CH["E8.5"]["C"])[:, nf].todense(), dtype=np.float32)
    X95 = np.asarray(data6.to_log(CH["E9.5"]["C"])[:, nf].todense(), dtype=np.float32)
    n85 = X85.shape[0]
    Z = np.vstack([X85, X95])
    Z[:n85] -= X85.mean(0)
    Z[n85:] -= X95.mean(0)
    Pj = PCA(n_components=n_pc, random_state=seed, svd_solver="randomized").fit_transform(Z)
    P85, P95 = Pj[:n85], Pj[n85:]

    fam85 = np.array([vemodel.FAMILY.get(str(l), str(l)) for l in CH["E8.5"]["lab"]])
    fam95 = np.array([vemodel.FAMILY.get(str(l), str(l)) for l in CH["E9.5"]["lab"]])
    w = np.ones(P95.shape[0], dtype=np.float64)
    for fam in np.unique(np.concatenate([fam85, fam95])):
        i85, i95 = np.where(fam85 == fam)[0], np.where(fam95 == fam)[0]
        if len(i85) < 5 or len(i95) < 5:
            continue                                            # too few cells: keep uniform
        d = P95[i95].mean(0) - P85[i85].mean(0)
        nrm = np.linalg.norm(d)
        if nrm < 1e-8:
            continue
        proj = P95[i95] @ (d / nrm)
        w[i95] = np.exp(beta * (proj - proj.mean()) / max(proj.std(), 1e-8))
    return w


def emit_weighted(fit, share, CH, donor_w=None, lam=1.0, kappa=0.63, n=5000, seed=7):
    """fit.emit with an optional per-donor-cell sampling weight, then K4 depth transform.

    With donor_w=None and lam/kappa at R1's values this reproduces r1_rebuild.py exactly.
    """
    a_state = t1v6.a_glob(1.0, 0.7) * fit.rate
    plan = vemodel.build_plan(share, fit.avail, fit.ss.centroids_, knn=4)
    rng = np.random.default_rng(seed)
    fr = np.array([p[2] for p in plan]); fr /= fr.sum()
    cnt = np.floor(fr * n).astype(int)
    while cnt.sum() < n:
        cnt[np.argmax(fr * n - cnt)] += 1

    QG, nq = t1v6.QG, len(t1v6.QG)
    blocks, st_c, st_d, donors = [], [], [], []
    for (c, d, _), k in zip(plan, cnt):
        if k == 0:
            continue
        pool = np.where(fit.s1 == d)[0]
        if len(pool) == 0:
            continue
        if donor_w is None:
            pick = rng.choice(pool, k, replace=True)
        else:
            p = donor_w[pool] / donor_w[pool].sum()
            pick = rng.choice(pool, k, replace=True, p=p)
        Mt = fit.Q1[c] + lam * a_state[c] * fit.dQ[c]
        Qt = np.maximum.accumulate(np.maximum(Mt[:nq], 0), axis=0)
        Zt = np.clip(Mt[nq], 0.0, 1.0)
        Xd = np.asarray(fit.X1[pick].todense(), dtype=np.float32)
        Xo = vemodel.renorm_log1p(
            vemodel.ot_transport_block(Xd, fit.Q1[d, :nq], Qt, QG, lam=1.0, rng=rng, zt=Zt))
        Cf = np.expm1(Xo.astype(np.float64)) / 1e4 * fit.L1[pick][:, None]
        fl = np.floor(Cf)
        Cr = np.where(Cf > 0, np.maximum(fl + (rng.random(Cf.shape) < (Cf - fl)), 1.0), 0.0)
        blocks.append(sp.csr_matrix(Cr))
        st_c.append(np.full(k, c)); st_d.append(np.full(k, d)); donors.append(pick)

    Ce = sp.vstack(blocks).tocsr()
    meta = dict(state=np.concatenate(st_c), donor_state=np.concatenate(st_d),
                donor=np.concatenate(donors))
    Cd = t1v6.depth_transform(Ce, kappa, np.random.default_rng(seed + 1000))
    return data6.to_log(Cd), meta


def build(slot, out_dir):
    os.makedirs(out_dir, exist_ok=True)
    panel = [l.strip() for l in open(data6.PATHS["genes"]) if l.strip()]
    genes = np.array(panel)
    CH = data6.load_challenge()
    fz = frozen_mask(genes)
    pb_ref = np.asarray(data6.to_log(CH["E9.5"]["C"]).mean(0), dtype=np.float64).ravel()

    fit = t1v6.Fit(CH["E8.5"]["C"], CH["E9.5"]["C"], CH["E8.5"]["lab"], CH["E9.5"]["lab"],
                   genes, family_map=vemodel.FAMILY, rate=t1v6.RATE_CHALLENGE, seed=0)
    share = fit.compose("lswot", h=1.0)

    if slot == "s1":                      # T-fix on the R1 file itself
        R1 = ad.read_h5ad(os.path.join(HERE, "..", "out_v14", "R1", "R1.h5ad"))
        n2i = {n: i for i, n in enumerate(CH["E9.5"]["obs_names"])}
        didx = np.array([n2i[d] for d in R1.obs["donor_cell"].values])
        X = t_fix(R1.X, didx, CH["E9.5"]["C"], pb_ref, fz)
        obs, note = R1.obs.copy(), "R1 + T-fix (frozen genes + two-compartment renorm)"
    else:
        w = maturation_weights(CH, fz, beta=0.5) if slot == "s2" else None
        lam = 1.5 if slot == "s3" else 1.0
        kappa = 0.50 if slot == "s4" else 0.63
        X, meta = emit_weighted(fit, share, CH, donor_w=w, lam=lam, kappa=kappa, n=5000, seed=7)
        obs = pd.DataFrame(dict(celltype=pd.Categorical(CH["E9.5"]["lab"][meta["donor"]]),
                                state=meta["state"], donor_state=meta["donor_state"],
                                family=fit.st_fam[meta["state"]],
                                donor_cell=CH["E9.5"]["obs_names"][meta["donor"]]))
        obs.index = [f"E10.5_{slot}_{i:06d}" for i in range(len(obs))]
        note = {"s2": "R1 + maturation tilt beta 0.5", "s3": "LS-WOT lambda 1.5, kappa 0.63",
                "s4": "LS-WOT lambda 1.0, kappa 0.50"}[slot]

    o = ad.AnnData(X=sp.csr_matrix(X, dtype=np.float32), obs=obs,
                   var=pd.DataFrame(index=pd.Index(panel)))
    o.uns["method"] = note
    fp = os.path.join(out_dir, f"{slot.upper()}.h5ad")
    o.write_h5ad(fp)
    print(json.dumps(dict(slot=slot, file=fp, method=note,
                          sha256=hashlib.sha256(open(fp, "rb").read()).hexdigest())))


if __name__ == "__main__":
    build(sys.argv[1].lower(), sys.argv[2])
