"""t1v6 -- LS-WOT with four separately tunable knobs.

K1 composition   : weights over the joint t0/t1 fine states (hold | lswot | prior | lswot+prior | mix | uot)
K2 within-state  : LS-WOT quantile displacement with strength lambda (0 = raw real t1 cells)
K3 pseudobulk    : exact gene-wise count-space correction to pb_target = pb(t1) + comp delta + alpha*residual
K4 depth         : kappa < 1 binomial thinning of counts; kappa > 1 within-state neighbour pooling

Only transformed or resampled real t1 cells are ever emitted. No external expression enters here.
"""
from __future__ import annotations
import numpy as np
import scipy.sparse as sp
import anndata as ad
import os, workdir as W   # VEC_WORK_DIR: numba (pulled in by scanpy) caches under the work dir; nothing changes when unset
if W.active(): os.environ.setdefault("NUMBA_CACHE_DIR", W.numba_cache_dir())
import scanpy as sc
import vemodel
from data6 import to_log, SEX_GENES

QG = np.array([0.0, .1, .2, .3, .4, .5, .6, .7, .8, .9, .95, 1.0])
RATE_CHALLENGE = {"EPICARDIAL": 1.15, "ENDOTHELIAL": 1.10, "MESENCHYME": 1.10, "NEURAL_CREST": 1.10,
                  "ENDODERM": 1.15, "BLOOD": 1.10, "CM_VENT": 1.05, "CM_AVC": 1.00, "CM_OFT_RV": 1.00,
                  "CM_INFLOW": 1.00, "PERICARDIUM": 1.00, "SHF_ANT": 0.90, "SHF_POST": 0.90,
                  "PARAXIAL": 0.85, "NEURAL_TUBE": 0.85, "ECTODERM": 0.85}


def a_glob(h, damp=0.7):
    """Damped interval sum: sum_{k<h} damp^k (h=1 -> 1, h=2 -> 1.7, h=3 -> 2.19)."""
    return float((1 - damp ** h) / (1 - damp))


def pbm(X):
    return np.asarray(X.mean(0), dtype=np.float64).ravel()


class Fit:
    def __init__(self, C0, C1, lab0, lab1, genes, family_map=None, n_states=60, n_hvg=3000, n_pc=50,
                 seed=0, rank=20, shrink_n0=40.0, impute_knn=6, n_min=15, rate=None, verbose=False):
        self.genes = np.asarray(genes); self.G = len(genes)
        self.C0, self.C1 = sp.csr_matrix(C0), sp.csr_matrix(C1)
        self.L1 = np.asarray(self.C1.sum(1)).ravel()
        X0, X1 = to_log(self.C0), to_log(self.C1)
        self.X1 = X1
        A = ad.AnnData(sp.vstack([X0, X1]).tocsr())
        A.obs["stage"] = ["t0"] * X0.shape[0] + ["t1"] * X1.shape[0]
        sc.pp.highly_variable_genes(A, n_top_genes=n_hvg, flavor="seurat", batch_key="stage")
        hv = np.where(A.var.highly_variable.values)[0]
        del A
        self.ss = vemodel.StateSpace(n_hvg=n_hvg, n_pc=n_pc, n_states=n_states, seed=seed)
        lab, self.P, st = self.ss.fit([X0, X1], ["t0", "t1"], hv)
        self.s0, self.s1 = lab[st == "t0"], lab[st == "t1"]
        self.P1 = self.P[st == "t1"]
        K = self.K = n_states
        fm = family_map or {}
        f0 = np.array([fm.get(str(l), str(l)) for l in lab0]); f1 = np.array([fm.get(str(l), str(l)) for l in lab1])
        self.fam1 = f1
        st_fam = []
        for c in range(K):
            v = list(f1[self.s1 == c]) or list(f0[self.s0 == c])
            vals, cnt = np.unique(v, return_counts=True) if len(v) else (np.array(["NA"]), np.array([1]))
            st_fam.append(vals[np.argmax(cnt)])
        self.st_fam = np.array(st_fam)
        self.rate = np.array([(rate or {}).get(f, 1.0) for f in self.st_fam])
        # quantile functions + zero atom
        Q0, self.n0 = vemodel.state_quantiles(X0, self.s0, K, QG)
        Q1, self.n1 = vemodel.state_quantiles(X1, self.s1, K, QG)
        Z0, _ = vemodel.state_zero_frac(X0, self.s0, K)
        Z1, _ = vemodel.state_zero_frac(X1, self.s1, K)
        nq = self.nq = len(QG)
        Q0 = np.concatenate([Q0, Z0[:, None, :]], axis=1)
        Q1 = np.concatenate([Q1, Z1[:, None, :]], axis=1)
        dQ = (Q1 - Q0).reshape(K, -1)
        obs = (self.n0 >= n_min) & (self.n1 >= n_min)
        if obs.sum() > rank:
            Y = dQ[obs]; w, V = np.linalg.eigh(Y @ Y.T)
            Vr = V[:, np.argsort(-w)[:rank]]
            dQ[obs] = Vr @ (Vr.T @ Y)
        Cen = self.ss.centroids_
        for c in np.where(~obs)[0]:
            d = np.linalg.norm(Cen - Cen[c], axis=1)
            cand = [j for j in np.argsort(d) if obs[j] and j != c][:impute_knn]
            if not cand:
                dQ[c] = 0.0; continue
            wt = 1.0 / (d[cand] + 1e-6); wt /= wt.sum()
            dQ[c] = (wt[:, None] * dQ[cand]).sum(0)
        shr = (np.minimum(self.n0, self.n1) / (np.minimum(self.n0, self.n1) + shrink_n0))[:, None]
        dQ = dQ * np.where(obs[:, None], 1.0, shr)
        self.dQ = dQ.reshape(K, nq + 1, self.G).astype(np.float32)
        self.Q1 = Q1.astype(np.float32)
        self.obs_both = obs
        # shares, state means
        self.sh0 = np.bincount(self.s0, minlength=K) / len(self.s0)
        self.sh1 = np.bincount(self.s1, minlength=K) / len(self.s1)
        self.M0, _ = vemodel.state_means(X0, self.s0, K)
        self.M1, _ = vemodel.state_means(X1, self.s1, K)
        self.pb0, self.pb1 = pbm(X0), pbm(X1)
        # exact decomposition of the observed t0->t1 pseudobulk change
        wres = np.where(obs, self.sh0, 0.0)
        self.resid = (wres[:, None] * (self.M1 - self.M0)).sum(0)
        self.delta01 = self.pb1 - self.pb0
        self.comp01 = self.delta01 - self.resid
        self.sex = np.isin(self.genes, SEX_GENES)
        self.avail = np.bincount(self.s1, minlength=K)

    # ------------------------------------------------------------------ K1
    def compose(self, mode="lswot", h=1.0, prior_state=None, beta=0.0, damp=0.7, clip=1.0, bound=0.63,
                mix_w=0.5, uot_eps=0.05, uot_tau=1.0):
        sh1, sh0 = self.sh1, self.sh0
        a = a_glob(h, damp)
        eps = 1.0 / len(self.s1)
        lr = np.clip(np.log((sh1 + eps) / (sh0 + eps)), -clip, clip)
        pri = np.zeros(self.K) if prior_state is None else np.asarray(prior_state, float)

        def bounded(share):
            share = np.where(sh1 > 0, share, 0.0); share = share / share.sum()
            bnd = float(np.exp(bound * a))
            ratio = np.where(sh1 > 0, share / np.maximum(sh1, 1e-12), 1.0)
            share = np.where(sh1 > 0, sh1 * np.clip(ratio, 1 / bnd, bnd), 0.0)
            return share / share.sum()

        if mode == "hold":
            return sh1.copy()
        if mode == "lswot":
            return bounded(sh1 * np.exp(a * lr) * np.exp(beta * pri))
        if mode == "prior":
            return bounded(sh1 * np.exp(beta * pri))
        if mode == "mix":
            s = bounded(sh1 * np.exp(a * lr) * np.exp(beta * pri))
            return mix_w * s + (1 - mix_w) * sh1
        if mode == "uot":
            return self._uot(h, damp, uot_eps, uot_tau, pri, beta, bound)
        raise ValueError(mode)

    def _uot(self, h, damp, eps, tau, pri, beta, bound):
        """Lineage-aware unbalanced OT (t0 states -> t1 states, entropic, KL-relaxed marginals) on the
        joint latent centroids. The fitted Markov kernel T (with per-state growth) is applied once more to
        the t1 mass with the damped horizon factor. Mass reaching states with no t1 cells is emitted from
        latent neighbours (build_plan)."""
        Cen = self.ss.centroids_
        Cst = ((Cen[:, None, :] - Cen[None, :, :]) ** 2).sum(-1)
        Cst = Cst / np.median(Cst[Cst > 0])
        a0 = self.sh0 + 1e-9; b1 = self.sh1 + 1e-9
        Kr = np.exp(-Cst / eps)
        u = np.ones(self.K); v = np.ones(self.K); fi = tau / (tau + eps)
        for _ in range(2000):
            u = (a0 / (Kr @ v + 1e-300)) ** fi
            v = (b1 / (Kr.T @ u + 1e-300)) ** fi
        pi = u[:, None] * Kr * v[None, :]
        rows = pi.sum(1, keepdims=True)
        T = np.where(rows > 1e-12, pi / np.maximum(rows, 1e-300), np.eye(self.K))   # fate kernel
        g = rows.ravel() / a0                                                   # relative growth
        g = np.where(self.sh0 > 0, g, 1.0)
        # states first seen at t1 have no fitted kernel: they persist (identity) with unit growth
        new = (self.sh0 <= 0) & (self.sh1 > 0)
        T[new] = np.eye(self.K)[new]; g[new] = 1.0
        a = a_glob(h, damp)
        m1 = self.sh1
        step = (m1 * g) @ T
        step = step / step.sum()
        m2 = (1 - min(a, 1.0) * 0.5) * m1 + min(a, 1.0) * 0.5 * step if a <= 1 else None
        if m2 is None:
            m2 = m1.copy()
            for _ in range(int(np.ceil(h))):
                s = (m2 * g) @ T; s /= s.sum()
                m2 = 0.5 * m2 + 0.5 * s
        m2 = m2 * np.exp(beta * pri)
        m2 = m2 / m2.sum()
        # bound as in LS-WOT, but allow emergent states (m1 = 0) up to 2% each
        bnd = float(np.exp(bound * a))
        ratio = np.where(m1 > 0, m2 / np.maximum(m1, 1e-12), 1.0)
        m2 = np.where(m1 > 0, m1 * np.clip(ratio, 1 / bnd, bnd), np.minimum(m2, 0.02))
        return m2 / m2.sum()

    # ------------------------------------------------------------------ K2 emission
    def emit(self, share, lam=0.25, h=1.0, n=5000, seed=7, damp=0.7, raw_lswot=False, donor_knn=4):
        """Returns (counts CSR, meta dict). raw_lswot=True returns the LS-WOT log matrix exactly as the
        56.46 generator (no count rounding) in meta['X_log']."""
        a_state = a_glob(h, damp) * self.rate
        plan = vemodel.build_plan(share, self.avail, self.ss.centroids_, knn=donor_knn)
        rng = np.random.default_rng(seed)
        fr = np.array([p[2] for p in plan]); fr /= fr.sum()
        cnt = np.floor(fr * n).astype(int)
        while cnt.sum() < n:
            cnt[np.argmax(fr * n - cnt)] += 1
        nq = self.nq
        blocks, st_c, st_d, donors = [], [], [], []
        for (c, d, _), k in zip(plan, cnt):
            if k == 0:
                continue
            pool = np.where(self.s1 == d)[0]
            if len(pool) == 0:
                continue
            pick = rng.choice(pool, k, replace=True)
            if lam == 0 and not raw_lswot:
                blocks.append(self.C1[pick])
            else:
                Mt = self.Q1[c] + lam * a_state[c] * self.dQ[c]
                Qt = np.maximum.accumulate(np.maximum(Mt[:nq], 0), axis=0)
                Zt = np.clip(Mt[nq], 0.0, 1.0)
                Xd = np.asarray(self.X1[pick].todense(), dtype=np.float32)
                Xo = vemodel.ot_transport_block(Xd, self.Q1[d, :nq], Qt, QG, lam=1.0, rng=rng, zt=Zt)
                Xo = vemodel.renorm_log1p(Xo)
                if raw_lswot:
                    blocks.append(sp.csr_matrix(Xo))
                else:
                    Cf = np.expm1(Xo.astype(np.float64)) / 1e4 * self.L1[pick][:, None]
                    fl = np.floor(Cf)
                    Cr = fl + (rng.random(Cf.shape) < (Cf - fl))       # unbiased stochastic rounding
                    Cr = np.where(Cf > 0, np.maximum(Cr, 1.0), 0.0)    # detection = OT zero atom exactly
                    blocks.append(sp.csr_matrix(Cr))
            st_c.append(np.full(k, c)); st_d.append(np.full(k, d)); donors.append(pick)
        M = sp.vstack(blocks).tocsr()
        meta = dict(state=np.concatenate(st_c), donor_state=np.concatenate(st_d),
                    donor=np.concatenate(donors), plan=plan)
        if raw_lswot:
            meta["X_log"] = M.astype(np.float32)
            return None, meta
        # guard: a rounded cell can in principle lose all counts; resample it from its donor's raw counts
        L = np.asarray(M.sum(1)).ravel()
        if (L <= 0).any():
            M = M.tolil()
            for i in np.where(L <= 0)[0]:
                M[i] = self.C1[meta["donor"][i]]
            M = M.tocsr()
        M.eliminate_zeros()
        return M, meta

    def plan_pb(self, share, donor_knn=4):
        """Composition-implied pseudobulk (K2 = 0 expectation): sum over the plan of frac * M1[donor]."""
        plan = vemodel.build_plan(share, self.avail, self.ss.centroids_, knn=donor_knn)
        fr = np.array([p[2] for p in plan]); fr /= fr.sum()
        return sum(f * self.M1[d] for (c, d, _), f in zip(plan, fr))

    def pb_target(self, share, alpha=0.0, h=1.0, damp=0.7, sex_neutral=True):
        t = self.plan_pb(share) + alpha * a_glob(h, damp) * self.resid
        if sex_neutral:
            t[self.sex] = self.pb1[self.sex]
        return t


# ---------------------------------------------------------------------- K4 depth
def depth_transform(C, kappa, rng, state=None, donor=None, emb=None):
    """kappa < 1: exact binomial thinning of integer counts. kappa > 1: add Binomial(neighbour counts,
    kappa-1) from the nearest emitted cell of the same state with a different donor (PCA embedding)."""
    C = sp.csr_matrix(C, copy=True)
    if kappa == 1:
        return C
    if kappa < 1:
        C.data = rng.binomial(C.data.astype(np.int64), kappa).astype(np.float64)
        C.eliminate_zeros()
        L = np.asarray(C.sum(1)).ravel()
        if (L <= 0).any():                         # keep at least one UMI (never observed in practice)
            C = C.tolil(); C[np.where(L <= 0)[0], 0] = 1; C = C.tocsr()
        return C
    assert kappa <= 2.0 + 1e-9
    n = C.shape[0]
    nn = np.arange(n)
    from sklearn.neighbors import NearestNeighbors
    for s in np.unique(state):
        ix = np.where(state == s)[0]
        if len(ix) < 2:
            continue
        E = emb[ix]
        k = min(len(ix), 12)
        _, J = NearestNeighbors(n_neighbors=k).fit(E).kneighbors(E)
        for a, i in enumerate(ix):
            cand = [ix[j] for j in J[a][1:] if donor[ix[j]] != donor[i]]
            nn[i] = cand[0] if cand else ix[J[a][1]] if k > 1 else i
    Nb = C[nn]
    if kappa < 2.0 - 1e-9:
        Nb = sp.csr_matrix(Nb, copy=True)
        Nb.data = rng.binomial(Nb.data.astype(np.int64), kappa - 1.0).astype(np.float64)
        Nb.eliminate_zeros()
    out = (C + Nb).tocsr()
    out.eliminate_zeros()
    return out


def embed_counts(fit, C):
    """PCA embedding of emitted cells in the fit's joint latent space (t1 centring)."""
    X = to_log(C)
    _, P = fit.ss.assign(X, "t1")
    return P


# ---------------------------------------------------------------------- K3 pseudobulk correction
def k3_correct(C, target, tol=1e-4, max_iter=400, max_log_factor=np.log(8.0), verbose=False, newton=3, omega=1.0):
    """Gene-wise multiplicative correction of NONZERO values in CP10K space so that
    mean_i log1p(CP10K_ig) == target_g (to `tol`), with rows kept at exactly 1e4 CP10K.
    Alternates per-gene Newton solves (in log-factor u_g) with row renormalisation, all on the CSC data
    vector. Zero entries stay zero, so K4's sparsity pattern is never undone. A gene's cumulative factor
    is bounded to [1/8, 8]; genes that would need more (target unreachable at the emitted detection
    rate), have no detected cell, or have target <= 0 are reported, not forced."""
    Yc = sp.csc_matrix(to_log(C), dtype=np.float64)
    Yc.data = np.expm1(Yc.data)                          # CP10K
    n, G = Yc.shape
    target = np.asarray(target, np.float64)
    col_nnz = np.diff(Yc.indptr)
    colid = np.repeat(np.arange(G), col_nnz)
    rowid = Yc.indices
    ok = (col_nnz > 0) & (target > 0)
    U = np.zeros(G)                                       # cumulative log factor per gene
    hist = []
    for it in range(max_iter):
        u = np.zeros(G)
        for _ in range(newton):
            v = Yc.data * np.exp(u[colid])
            f = np.bincount(colid, np.log1p(v), minlength=G) / n - target
            df = np.bincount(colid, v / (1 + v), minlength=G) / n
            step = np.where(ok & (df > 1e-12), f / np.maximum(df, 1e-12), 0.0)
            u = u - np.clip(step, -1, 1)
        u = np.clip(U + omega * u, -max_log_factor, max_log_factor) - U
        U += u
        Yc.data *= np.exp(u[colid])
        rs = np.bincount(rowid, Yc.data, minlength=n)
        Yc.data *= (1e4 / rs)[rowid]
        cur = np.bincount(colid, np.log1p(Yc.data), minlength=G) / n
        free = ok & (np.abs(U) < max_log_factor - 1e-9)
        err = np.abs(cur - target)[free]
        hist.append(float(err.max()) if err.size else 0.0)
        if verbose and it % 20 == 0:
            print(it, hist[-1])
        if hist[-1] < tol:
            break
    Yc.data = np.log1p(Yc.data)
    X = Yc.tocsr().astype(np.float32)
    pb = np.asarray(X.mean(0), dtype=np.float64).ravel()
    capped = ok & ~free
    info = dict(iters=len(hist), max_abs_err_reachable=float(np.abs(pb - target)[free].max()),
                n_unreachable=int((~ok).sum()), n_capped=int(capped.sum()),
                max_abs_err_all=float(np.abs(pb - target).max()),
                mean_abs_err_all=float(np.abs(pb - target).mean()),
                unreachable_target_mass=float(target[~ok].clip(0).sum()))
    return X, info
