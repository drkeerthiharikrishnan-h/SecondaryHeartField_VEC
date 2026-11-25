"""Step D: wild-type developmental-delay builds (WT E8.5 + WT E8.75 only). Conventions of lanes.t3_delta.apply_delta_frac:
uniform 7,000-cell WT E8.75 subsample (default_rng(seed)), selection mask default_rng(seed+1).random(n) < frac, coordinates verbatim.
  (i)    shift : selected cells X' = clip(X + m * d_delay[state], 0), d_delay[state] = mean_E8.5(state) - mean_E8.75(state) (log1p-CP10K)
  (ii-a) blendA: selected cells take the expression of a random real E8.5 cell of the same state (donor rng default_rng(seed+2);
                 without replacement inside a state when the E8.5 pool is large enough, otherwise with replacement); obs celltype unchanged
  (ii-b) blendB: selected cells take the expression of a random E8.5 cell drawn uniformly from all E8.5 cells (default_rng(seed+2),
                 without replacement); coordinates of the replaced E8.75 cell are kept; obs celltype = donor's E8.5 state."""
import os, sys
from sprint_common import *

def _sub(wt, n_cells, seed):
    rng = np.random.default_rng(seed); n = min(n_cells, wt.n_obs)
    return np.sort(rng.choice(wt.n_obs, n, replace=False))

def _pack(wt, s, X, ct, meta):
    obs = wt.obs[['celltype']].iloc[s].copy()
    obs['celltype'] = pd.Categorical(ct)
    out = ad.AnnData(X=sp.csr_matrix(X.astype(np.float32)), obs=obs, var=wt.var[[]].copy())
    out.obsm['spatial_3D'] = np.asarray(wt.obsm['spatial_3D'], dtype=np.float32)[s]
    out.uns['t3_build'] = meta; return out

def delay_deltas(wt, e85):
    X75, X85 = dense(wt), dense(e85); c75, c85 = wt.obs['celltype'].astype(str).values, e85.obs['celltype'].astype(str).values
    pooled = X85.mean(0) - X75.mean(0); per = {}; fallback = []
    for st in np.unique(c75):
        if (c85 == st).sum() > 0: per[st] = X85[c85 == st].mean(0) - X75[c75 == st].mean(0)
        else: per[st] = pooled; fallback.append(st)
    return per, pooled, fallback

def build_shift(wt, per, m, frac, n_cells=7000, seed=0):
    s = _sub(wt, n_cells, seed); n = len(s); X = dense(wt)[s].copy(); ct = wt.obs['celltype'].astype(str).values[s]
    sel = np.random.default_rng(seed + 1).random(n) < frac
    D = np.stack([per[c] for c in ct]).astype(np.float32)
    X[sel] = np.clip(X[sel] + m * D[sel], 0, None)
    return _pack(wt, s, X, ct, {'construction': 'shift_per_state_delay', 'm': float(m), 'frac': float(frac), 'n_cells': int(n), 'seed': int(seed),
                                'n_shifted': int(sel.sum()), 'source': 'WT E8.5 - WT E8.75 per-state pseudobulk'})

def build_blend(wt, e85, frac, mode, n_cells=7000, seed=0):
    s = _sub(wt, n_cells, seed); n = len(s); X = dense(wt)[s].copy(); ct = wt.obs['celltype'].astype(str).values[s].copy()
    sel = np.random.default_rng(seed + 1).random(n) < frac; rng = np.random.default_rng(seed + 2)
    X85 = dense(e85); c85 = e85.obs['celltype'].astype(str).values; idx = np.where(sel)[0]; n_repl_states = []
    if mode == 'state':
        for st in sorted(set(ct[idx])):
            tgt = idx[ct[idx] == st]; pool = np.where(c85 == st)[0]
            rep = len(pool) < len(tgt)
            if rep: n_repl_states.append(st)
            X[tgt] = X85[rng.choice(pool, len(tgt), replace=rep)]
    else:
        don = rng.choice(len(c85), len(idx), replace=False); X[idx] = X85[don]; ct[idx] = c85[don]
    return _pack(wt, s, X, ct, {'construction': 'blend_state_matched' if mode == 'state' else 'blend_E85_composition', 'frac': float(frac),
                                'n_cells': int(n), 'seed': int(seed), 'n_replaced': int(sel.sum()), 'with_replacement_states': n_repl_states,
                                'source': 'real WT E8.5 cells (expression) on WT E8.75 coordinates'})

GRID = ([('shift', f, m) for f in (0.3, 0.5, 1.0) for m in (1, 2, 3)] + [('blendA', f, None) for f in (0.3, 0.5, 1.0)] + [('blendB', f, None) for f in (0.3, 0.5, 1.0)])
def name(c, f, m, seed=0): return f"{c}_f{f}" + (f"_m{m}" if m is not None else "") + (f"_s{seed}" if seed else "")

def build_all(grid=GRID, seeds=(0,), outdir=os.path.join(OUT, 'builds')):
    os.makedirs(outdir, exist_ok=True)
    wt, e85 = ad.read_h5ad(P['E8.75']), ad.read_h5ad(P['E8.5'])
    per, pooled, fb = delay_deltas(wt, e85); files = {}
    for seed in seeds:
        for c, f, m in grid:
            a = build_shift(wt, per, m, f, seed=seed) if c == 'shift' else build_blend(wt, e85, f, 'state' if c == 'blendA' else 'comp', seed=seed)
            p = os.path.join(outdir, name(c, f, m, seed) + '.h5ad'); a.write_h5ad(p); files[(c, f, m, seed)] = p
            print(name(c, f, m, seed), a.uns['t3_build'].get('n_shifted', a.uns['t3_build'].get('n_replaced')), a.uns['t3_build'].get('with_replacement_states', ''), flush=True)
    print('states using pooled delta (absent from E8.5):', fb)
    return files

if __name__ == '__main__':
    build_all()
