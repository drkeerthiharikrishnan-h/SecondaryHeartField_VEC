"""Virtual Embryo Challenge -- Task 1 model.

LS-PERT: Lineage-Stratified Program Extrapolation with covariance-preserving Residual Transport.

The model is a piecewise-constant developmental velocity field over a joint latent partition of the
released E8.5 and E9.5 heart-centred dissections, combined with a two-level (family / fine-state)
composition forecast. Predicted cells are always REAL challenge cells (resampled E9.5, or E8.5 in
the proxy) displaced by a state-specific mean shift; the within-state residual of every emitted cell
is the residual of a real cell, so within-state gene-gene covariance is carried over by construction
rather than modelled.

No external expression enters any function here. Nothing in this file reads any stage other than the
two matrices handed to `StateSpace.fit`.
"""
from __future__ import annotations
import numpy as np
import pandas as pd
import scipy.sparse as sp
from sklearn.decomposition import PCA
from sklearn.cluster import KMeans

# ---------------------------------------------------------------- lineage families
# Mapping from released cell-type labels onto lineage families. Families group labels that are the
# same developmental lineage across the two stages (including annotation-scheme changes), so that a
# family's abundance trend is a biological trend and not a relabelling artefact. Used ONLY for the
# composition forecast and for shrinkage targets; expression shifts are computed per fine state.
FAMILY = {
    "OFT/RV-CM": "CM_OFT_RV", "RV-CM": "CM_OFT_RV",
    "V-CM": "CM_VENT", "LV-CM": "CM_VENT",
    "SV-CM": "CM_INFLOW", "IFT-CM": "CM_INFLOW",
    "AVC-CM": "CM_AVC",
    "aSHF": "SHF_ANT", "aPHM": "SHF_ANT",
    "pSHF": "SHF_POST", "pPHM": "SHF_POST",
    "Paraxial Mesoderm": "PARAXIAL",
    "Endocardium": "ENDOTHELIAL", "Endothelium": "ENDOTHELIAL", "BEC": "ENDOTHELIAL",
    "JCF": "EPICARDIAL", "Proepicardium": "EPICARDIAL",
    "Pericardium": "PERICARDIUM",
    "ST": "MESENCHYME", "EXEM": "MESENCHYME",
    "NCC": "NEURAL_CREST", "NCC-derived": "NEURAL_CREST",
    "Foregut": "ENDODERM", "Hepatocyte": "ENDODERM",
    "Surface Ectoderm": "ECTODERM", "Epithelium": "ECTODERM",
    "Neural Tube": "NEURAL_TUBE",
    "Blood": "BLOOD",
}


def to_family(labels):
    return np.array([FAMILY.get(str(l), "OTHER") for l in labels])


# ---------------------------------------------------------------- joint latent partition
class StateSpace:
    """Joint HVG -> per-stage-centred PCA -> KMeans partition of two stages' cells.

    Per-stage centring is applied ONLY to define the correspondence (it removes the global offset
    between the two embryos so that the same biological state from either stage lands in the same
    cluster). Every expression quantity the model later uses is computed in the uncentred log space.
    """

    def __init__(self, n_hvg=3000, n_pc=50, n_states=60, seed=0):
        self.n_hvg, self.n_pc, self.n_states, self.seed = n_hvg, n_pc, n_states, seed

    def fit(self, X_list, stage_list, hvg_idx):
        self.hvg_idx = np.asarray(hvg_idx)
        Z = np.vstack([np.asarray(X[:, self.hvg_idx].todense(), dtype=np.float32)
                       if sp.issparse(X) else np.asarray(X[:, self.hvg_idx], dtype=np.float32)
                       for X in X_list])
        st = np.concatenate([np.repeat(s, X.shape[0]) for X, s in zip(X_list, stage_list)])
        self.stage_mean_ = {}
        for s in np.unique(st):
            m = st == s
            self.stage_mean_[s] = Z[m].mean(0)
            Z[m] -= self.stage_mean_[s]
        self.sd_ = Z.std(0); self.sd_[self.sd_ < 1e-8] = 1.0
        Z /= self.sd_
        self.pca_ = PCA(n_components=self.n_pc, random_state=self.seed,
                        svd_solver="randomized").fit(Z)
        P = self.pca_.transform(Z).astype(np.float32)
        self.km_ = KMeans(n_clusters=self.n_states, n_init=10, random_state=self.seed).fit(P)
        self.centroids_ = self.km_.cluster_centers_
        return self.km_.labels_, P, st

    def assign(self, X, stage):
        Z = (np.asarray(X[:, self.hvg_idx].todense(), dtype=np.float32)
             if sp.issparse(X) else np.asarray(X[:, self.hvg_idx], dtype=np.float32))
        mu = self.stage_mean_.get(stage)
        if mu is None:                      # unseen stage: centre on its own mean
            mu = Z.mean(0)
        Z = (Z - mu) / self.sd_
        P = self.pca_.transform(Z).astype(np.float32)
        return self.km_.predict(P), P


# ---------------------------------------------------------------- velocity field
def state_means(X, states, n_states):
    """Per-state mean expression in log space, and per-state cell counts."""
    G = X.shape[1]
    M = np.zeros((n_states, G), dtype=np.float64)
    n = np.zeros(n_states, dtype=int)
    for c in range(n_states):
        idx = np.where(states == c)[0]
        n[c] = len(idx)
        if len(idx):
            Xi = X[idx]
            M[c] = np.asarray(Xi.mean(0)).ravel() if sp.issparse(Xi) else Xi.mean(0)
    return M, n


def fit_velocity(M_from, n_from, M_to, n_to, centroids, n_min=15, rank=20,
                 shrink_n0=40.0, knn=6, knn_sigma=None):
    """Per-state expression velocity Dmu[c] = mu_to[c] - mu_from[c], over one stage interval.

    Three regularisers, in this order:
      1. states observed on both sides with >= n_min cells give a direct difference;
      2. rank-`rank` truncated SVD across states denoises the set of difference vectors, on the
         premise that development moves along a limited number of shared gene programs;
      3. states missing one side (emergence / loss) receive a distance-weighted kNN average of the
         observed neighbours' velocities in latent space -- a smooth field rather than a gap -- and
         every state is shrunk toward the global mean velocity by its own cell count.

    Returns (Dmu, observed_mask, weight) with Dmu in gene space.
    """
    n_states, G = M_from.shape
    obs = (n_from >= n_min) & (n_to >= n_min)
    D = np.zeros((n_states, G))
    D[obs] = M_to[obs] - M_from[obs]

    if rank and obs.sum() > rank:
        U, s, Vt = np.linalg.svd(D[obs], full_matrices=False)
        r = int(min(rank, len(s)))
        D[obs] = (U[:, :r] * s[:r]) @ Vt[:r]

    # global velocity, cell-count weighted over observed states
    w_obs = np.sqrt(np.minimum(n_from[obs], n_to[obs]).astype(float))
    g = (D[obs] * w_obs[:, None]).sum(0) / max(w_obs.sum(), 1e-9)

    oi = np.where(obs)[0]
    if len(oi) == 0:
        return np.tile(g, (n_states, 1)), obs, np.zeros(n_states)

    dist = np.linalg.norm(centroids[:, None, :] - centroids[None, oi, :], axis=2)
    if knn_sigma is None:
        knn_sigma = np.median(dist[dist > 0])
    for c in np.where(~obs)[0]:
        order = np.argsort(dist[c])[:knn]
        w = np.exp(-(dist[c, order] / (knn_sigma + 1e-9)) ** 2)
        w = w / max(w.sum(), 1e-9)
        D[c] = (D[oi[order]] * w[:, None]).sum(0)

    # count shrinkage toward the global velocity
    nc = np.minimum(np.where(obs, n_from, 0), np.where(obs, n_to, 0)).astype(float)
    lam = nc / (nc + shrink_n0)
    lam[~obs] = 0.35            # kNN-imputed states are trusted less than well-observed ones
    D = lam[:, None] * D + (1 - lam)[:, None] * g[None, :]
    return D, obs, lam


# ---------------------------------------------------------------- composition forecast
def _alr(p, eps=1e-6):
    p = np.asarray(p, float) + eps
    p = p / p.sum()
    return np.log(p)


def _softmax(v):
    v = v - v.max()
    e = np.exp(v)
    return e / e.sum()


def forecast_family_composition(p_from, p_to, dt, damp=0.55, cap=2.5, prior_logrates=None,
                                prior_w=0.0):
    """Damped log-ratio extrapolation of family shares on the simplex.

    r = log p_to - log p_from is the per-interval log growth rate. Continuing it undamped is
    exponential and unsustainable, so the forecast uses a saturating time factor
    a(dt) = (1 - damp**dt) / (1 - damp), normalised so a(1) = 1, and clips |r| at `cap`.
    `prior_logrates` optionally blends in an externally supplied (literature-derived, qualitative-
    sign) log-rate vector with weight `prior_w`.
    """
    lf, lt = _alr(p_from), _alr(p_to)
    r = np.clip(lt - lf, -cap, cap)
    if prior_logrates is not None and prior_w > 0:
        r = (1 - prior_w) * r + prior_w * np.asarray(prior_logrates, float)
    a = (1.0 - damp ** dt) / (1.0 - damp) if damp != 1.0 else float(dt)
    a = a / ((1.0 - damp ** 1) / (1.0 - damp)) if damp != 1.0 else a
    return _softmax(lt + a * r), a, r


def time_factor(dt, sat=0.6):
    """Saturating expression-shift multiplier: 1.0 at dt=1, sublinear after."""
    if sat >= 1.0:
        return float(dt)
    return (1.0 - sat ** dt) / (1.0 - sat) / ((1.0 - sat) / (1.0 - sat))


def shift_factor(dt, sat=0.6):
    num = (1.0 - sat ** dt) / (1.0 - sat)
    den = (1.0 - sat ** 1) / (1.0 - sat)
    return num / den


# ---------------------------------------------------------------- cell generation
def renorm_log1p(X, target_sum=1e4, clip_max=50.0):
    """Return X to the released convention log(1 + 1e4 * c / sum(c)) after a log-space shift."""
    C = np.expm1(np.clip(X, 0, clip_max))
    s = C.sum(1, keepdims=True)
    s[s <= 0] = 1.0
    C *= (target_sum / s)
    return np.log1p(C).astype(np.float32)


def state_count_means(X, states, n_states):
    """Per-state mean of expm1(x) -- i.e. mean CP10K count. expm1(0)=0, so sparsity is preserved."""
    C = X.copy() if sp.issparse(X) else np.expm1(X)
    if sp.issparse(C):
        C.data = np.expm1(C.data)
    M, n = state_means(C, states, n_states)
    return M, n


def state_quantiles(X, states, n_states, qgrid):
    """Per-state, per-gene empirical quantiles on `qgrid`. Shape (n_states, n_q, n_genes)."""
    G = X.shape[1]
    Q = np.zeros((n_states, len(qgrid), G), dtype=np.float32)
    n = np.zeros(n_states, int)
    for c in range(n_states):
        idx = np.where(states == c)[0]
        n[c] = len(idx)
        if len(idx) == 0:
            continue
        Xi = X[idx]
        Xi = np.asarray(Xi.todense(), np.float32) if sp.issparse(Xi) else np.asarray(Xi, np.float32)
        Q[c] = np.quantile(Xi, qgrid, axis=0).astype(np.float32)
    return Q, n


def apply_multiplicative(Xi, log_ratio, clip=None):
    """Zero-preserving shift: scale counts by exp(log_ratio), keeping exact zeros at zero.

    A log-space pseudobulk difference IS a log fold-change, so applying it as a multiplicative
    factor in count space -- rather than as an additive constant in log space -- both matches the
    intended change in mean expression and leaves the zero-inflation pattern of the real donor cell
    untouched. Adding a constant in log space instead turns every zero into the same positive value,
    which is what inflates the variogram term.
    """
    r = log_ratio if clip is None else np.clip(log_ratio, -clip, clip)
    C = np.expm1(np.clip(Xi, 0, 50))
    C *= np.exp(r).astype(np.float32)
    return np.log1p(C).astype(np.float32)


def apply_quantile_transport(Xi, Qd, Qt, qgrid, lam=1.0):
    """Within-state per-gene monotone (1-D optimal) transport of donor cells onto target marginals.

    For each gene the donor's empirical quantile function is mapped onto the target's, cell by cell.
    Because the map is monotone and applied per gene, every cell's *rank* within its state is
    preserved for every gene -- so the state's copula (the entire rank-dependence structure between
    genes) is carried over untouched while the marginals become the target's. `lam` interpolates
    between the donor marginal (0) and the target marginal (1), which is the shrinkage needed when
    a state's quantiles are estimated from few cells.
    """
    Qeff = ((1.0 - lam) * Qd + lam * Qt).astype(np.float32)
    Qd = np.maximum.accumulate(Qd.astype(np.float32), axis=0)
    Qeff = np.maximum.accumulate(Qeff, axis=0)
    out = Xi.astype(np.float32).copy()
    nq = Qd.shape[0]
    for k in range(nq - 1):
        lo, hi = Qd[k], Qd[k + 1]
        m = (Xi >= lo[None, :]) & (Xi <= hi[None, :])
        if not m.any():
            continue
        w = hi - lo
        frac = np.zeros_like(Xi)
        good = w > 1e-9
        frac[:, good] = (Xi[:, good] - lo[None, good]) / w[None, good]
        np.clip(frac, 0, 1, out=frac)
        val = Qeff[k][None, :] + frac * (Qeff[k + 1] - Qeff[k])[None, :]
        out[m] = val[m]
    top = Xi > Qd[-1][None, :]
    if top.any():
        scale = (Qeff[-1] + 1e-6) / (Qd[-1] + 1e-6)
        out[top] = (Xi * scale[None, :])[top]
    np.maximum(out, 0, out=out)
    out[Xi <= 0] = 0.0                      # exact zeros stay exact zeros
    return out


def state_zero_frac(X, states, n_states):
    """Per-state per-gene fraction of exact zeros. The zero atom is a first-class feature of the
    distribution -- a coarse quantile grid cannot resolve it, so it is carried separately."""
    X = sp.csr_matrix(X)
    K, G = n_states, X.shape[1]
    Z = np.zeros((K, G), np.float32)
    n = np.zeros(K, np.int64)
    for c in range(K):
        idx = np.where(states == c)[0]
        n[c] = len(idx)
        if len(idx) == 0:
            continue
        nz = np.asarray((X[idx] > 0).sum(0)).ravel()
        Z[c] = 1.0 - nz / len(idx)
    return Z, n


def ot_transport_block(Xi, Qd, Qt, qgrid, lam=1.0, rng=None, jitter=1e-6, zt=None):
    """Exact per-gene 1-D optimal transport of a block of donor cells onto target marginals.

    For every gene independently, the donor cells are ranked and the i-th ranked cell receives the
    target distribution's ((i+0.5)/k)-quantile. This is the monotone (optimal, in 1-D) coupling, so:

      * the target marginal is reproduced at the resolution of the donor block size, which is what
        the pseudobulk-delta metrics reward;
      * each cell keeps its *rank* for every gene, so the block's copula -- the entire rank
        dependence structure across all 32,285 genes, including which cells co-express what -- is
        the copula of real challenge cells, not a modelled one;
      * zero-inflation is handled correctly rather than destroyed: the donor's atom at zero is
        spread uniformly at random over the matching probability interval, so a gene switching on
        does so in a realistic subset of cells instead of every cell being nudged off zero.

    `lam` interpolates the target marginal toward the donor's, which is the shrinkage a state
    estimated from few cells needs.
    """
    rng = np.random.default_rng(0 if rng is None else rng)
    k, G = Xi.shape
    Xj = Xi.astype(np.float32) + (jitter * rng.random((k, G))).astype(np.float32)
    order = np.argsort(Xj, axis=0, kind="stable")

    Qeff = ((1.0 - lam) * Qd + lam * Qt).astype(np.float32)
    Qeff = np.maximum.accumulate(Qeff, axis=0)

    u = (np.arange(k, dtype=np.float64) + 0.5) / k
    qg = np.asarray(qgrid, float)
    b = np.clip(np.searchsorted(qg, u, side="right"), 1, len(qg) - 1)
    w = ((u - qg[b - 1]) / np.maximum(qg[b] - qg[b - 1], 1e-12)).astype(np.float32)
    V = Qeff[b - 1] * (1.0 - w[:, None]) + Qeff[b] * w[:, None]
    if zt is not None:
        # Exact 1-D OT between distributions that both carry an atom at zero. The donor's zeros
        # occupy the rank interval [0, z_donor) (ties are broken at random by the jitter above), so
        # every cell whose rank position falls below the target's zero fraction must land exactly on
        # zero. Linear interpolation across the grid bracket that straddles the zero/positive
        # boundary would instead smear that atom into small positive values and systematically
        # de-sparsify the prediction.
        V = np.where(u[:, None] < zt[None, :].astype(np.float64), 0.0, V).astype(np.float32)

    out = np.empty_like(V)
    np.put_along_axis(out, order, V, axis=0)
    np.maximum(out, 0, out=out)
    return out


def build_plan(share_target, avail, centroids, knn=4, min_pool=10):
    """Assign every predicted state a real source (donor) state to draw cells from.

    A state the source stage already contains is its own donor. A state that must EMERGE -- present
    in the predicted population but with no (or too few) real source cells, which is what a newly
    specified lineage looks like -- is served by its nearest neighbours in latent space that do have
    cells. Those donor cells are then displaced onto the emergent state's predicted mean, so the
    emergent population is made of real progenitor cells carrying real residual structure rather
    than of synthetic draws.

    Returns a list of (target_state, donor_state, fraction_of_total).
    """
    share = np.asarray(share_target, float)
    share = share / share.sum()
    ok = np.where(avail >= min_pool)[0]
    if len(ok) == 0:
        raise ValueError("no donor state has enough cells")
    plan = []
    for c in np.where(share > 0)[0]:
        if avail[c] >= min_pool:
            plan.append((c, c, float(share[c])))
            continue
        d = np.linalg.norm(centroids[ok] - centroids[c], axis=1)
        order = np.argsort(d)[:knn]
        w = np.exp(-(d[order] / (np.median(d) + 1e-9)) ** 2)
        w = w / w.sum()
        for k, o in enumerate(order):
            plan.append((c, int(ok[o]), float(share[c] * w[k])))
    return plan


def emit(X_src, states_src, mu_src, mu_target, plan, n_cells, rng=0, renormalise=True,
         resid_scale=1.0, clip_shift=None):
    """Emit `n_cells` predicted cells from a plan.

    For each (target c, donor d, fraction f) the emitter draws round(f * n_cells) real cells from
    donor state d and adds `mu_target[c] - mu_src[d]`, so the emitted subpopulation's mean is the
    predicted mean of state c while each cell's deviation from that mean is a real cell's deviation
    from its own state mean. Residual covariance is therefore inherited, not modelled.
    """
    rng = np.random.default_rng(rng)
    fr = np.array([p[2] for p in plan], float)
    fr = fr / fr.sum()
    counts = np.floor(fr * n_cells).astype(int)
    while counts.sum() < n_cells:
        counts[np.argmax(fr * n_cells - counts)] += 1
    rows, tgt = [], []
    for (c, d, _), k in zip(plan, counts):
        if k == 0:
            continue
        pool = np.where(states_src == d)[0]
        if len(pool) == 0:
            continue
        rows.append(rng.choice(pool, k, replace=True))
        tgt.append(np.full(k, c * 1000 + d, dtype=np.int64))
    rows = np.concatenate(rows); tgt = np.concatenate(tgt)
    Xi = X_src[rows]
    Xi = np.asarray(Xi.todense(), dtype=np.float32) if sp.issparse(Xi) else np.asarray(Xi, np.float32)
    if resid_scale != 1.0:
        for key in np.unique(tgt):
            m = tgt == key
            mu = Xi[m].mean(0)
            Xi[m] = mu + resid_scale * (Xi[m] - mu)
    S = np.zeros_like(Xi)
    for key in np.unique(tgt):
        c, d = int(key // 1000), int(key % 1000)
        s = mu_target[c] - mu_src[d]
        if clip_shift is not None:
            s = np.clip(s, -clip_shift, clip_shift)
        S[tgt == key] = s
    Xi += S.astype(np.float32)
    np.maximum(Xi, 0, out=Xi)
    if renormalise:
        Xi = renorm_log1p(Xi)
    return Xi, tgt, rows


def generate(X_src, states_src, Dmu, state_share, n_cells, shift_mult=1.0, rng=None,
             renormalise=True, resid_scale=1.0):
    """Emit `n_cells` predicted cells.

    For each fine state c, draw round(state_share[c] * n_cells) source cells with replacement from
    the real cells assigned to c and add shift_mult * Dmu[c]. Each emitted cell keeps its own
    residual about its state mean, so within-state covariance is inherited from real data. Negative
    values from the shift are clipped at 0 and the row is returned to the released library-size
    convention.
    """
    rng = np.random.default_rng(0 if rng is None else rng)
    n_states = Dmu.shape[0]
    share = np.asarray(state_share, float)
    avail = np.array([(states_src == c).sum() for c in range(n_states)])
    share = np.where(avail > 0, share, 0.0)
    if share.sum() <= 0:
        raise ValueError("no state has both a positive predicted share and available source cells")
    share = share / share.sum()
    counts = np.floor(share * n_cells).astype(int)
    while counts.sum() < n_cells:                      # distribute the remainder deterministically
        counts[np.argmax(share * n_cells - counts)] += 1
    rows, shifts = [], []
    for c in range(n_states):
        if counts[c] == 0:
            continue
        pool = np.where(states_src == c)[0]
        pick = rng.choice(pool, counts[c], replace=True)
        rows.append(pick)
        shifts.append(np.repeat(c, counts[c]))
    rows = np.concatenate(rows); shifts = np.concatenate(shifts)
    Xi = X_src[rows]
    Xi = np.asarray(Xi.todense(), dtype=np.float32) if sp.issparse(Xi) else np.asarray(Xi, np.float32)
    if resid_scale != 1.0:
        mu = np.zeros_like(Xi)
        for c in np.unique(shifts):
            m = shifts == c
            mu[m] = Xi[m].mean(0)
        Xi = mu + resid_scale * (Xi - mu)
    Xi += (shift_mult * Dmu[shifts]).astype(np.float32)
    np.maximum(Xi, 0, out=Xi)
    if renormalise:
        Xi = renorm_log1p(Xi)
    return Xi, shifts, rows
