"""Step B: batch-versus-biology diagnostics for d_delay = mean(E8.5) - mean(E8.75) (WT only; Gata4 KO used descriptively in item 5)."""
import json, os
from sprint_common import *
from lanes import t3_delta as T
A = {k: ad.read_h5ad(P[k]) for k in ['E8.75', 'E8.5', 'E8.25_late', 'E9.5']}
SM = {k: state_means(a) for k, a in A.items()}       # (per-state means, pooled mean, X, ct)
cnt = {k: pd_counts for k, pd_counts in ((k, dict(zip(*np.unique(SM[k][3], return_counts=True)))) for k in SM)}
states = sorted(set(cnt['E8.75']) & set(cnt['E8.5']))
big = [s for s in states if cnt['E8.75'][s] >= 50 and cnt['E8.5'][s] >= 50]
r = lambda a, b: float(np.corrcoef(a, b)[0, 1])
d = {s: SM['E8.5'][0][s] - SM['E8.75'][0][s] for s in states}
d_pool = SM['E8.5'][1] - SM['E8.75'][1]
d_pool_cm = np.mean([d[s] for s in states], 0)         # composition-free: unweighted mean of per-state deltas
out = {'states': states, 'n_states': len(states), 'big_states': big, 'small_states': [s for s in states if s not in big],
       'counts': {s: [int(cnt['E8.75'][s]), int(cnt['E8.5'][s])] for s in states}}
# (1) vs E8.25_late - E8.75
e = {s: SM['E8.25_late'][0][s] - SM['E8.75'][0][s] for s in states if s in SM['E8.25_late'][0]}
e_pool = SM['E8.25_late'][1] - SM['E8.75'][1]
out['r1_pooled'] = r(d_pool, e_pool); out['r1_compfree'] = r(d_pool_cm, np.mean([e[s] for s in states], 0))
out['r1_per_state'] = {s: r(d[s], e[s]) for s in states}
# (2) vs E8.75 - E9.5 (shared states only)
s95 = [s for s in states if s in SM['E9.5'][0]]
l = {s: SM['E8.75'][0][s] - SM['E9.5'][0][s] for s in s95}
out['r2_states'] = s95; out['r2_pooled'] = r(d_pool, SM['E8.75'][1] - SM['E9.5'][1]); out['r2_per_state'] = {s: r(d[s], l[s]) for s in s95}
out['r2_compfree_shared'] = r(np.mean([d[s] for s in s95], 0), np.mean([l[s] for s in s95], 0))
# (3) share of per-state delta sum of squares explained by a common per-gene offset (mean over states)
def share(M):
    M = np.asarray(M); o = M.mean(0); return float(M.shape[0] * (o ** 2).sum() / (M ** 2).sum())
for tag, S in [('all', states), ('big', big)]:
    out[f'share_uniform_delay_{tag}'] = share([d[s] for s in S])
    out[f'share_uniform_early_{tag}'] = share([e[s] for s in S])     # same statistic for the E8.25_late - E8.75 axis
# noise reference: E8.75 split into two random halves, per-state half-difference (pure sampling noise; no common offset expected)
rng = np.random.default_rng(0); X75, ct75 = SM['E8.75'][2], SM['E8.75'][3]; h = rng.random(len(ct75)) < 0.5
out['share_uniform_null_halfsplit_big'] = share([X75[(ct75 == s) & h].mean(0) - X75[(ct75 == s) & ~h].mean(0) for s in big])
# reproducibility of the state-specific residual: split E8.5 cells in halves, residual (d_s - offset) in each half
X85, ct85 = SM['E8.5'][2], SM['E8.5'][3]; h85 = np.random.default_rng(1).random(len(ct85)) < 0.5
def resid(mask):
    M = np.array([X85[(ct85 == s) & mask].mean(0) - SM['E8.75'][0][s] for s in big]); return M - M.mean(0), M.mean(0)
(Ra, oa), (Rb, ob) = resid(h85), resid(~h85)
out['split_half_r_offset'] = r(oa, ob); out['split_half_r_state_residual'] = r(Ra.ravel(), Rb.ravel())
# (4) library size / detection (raw counts layer) and normalised totals
def lib(a):
    c = a.layers['counts']; c = c.toarray() if sp.issparse(c) else np.asarray(c); return c.sum(1), (c > 0).sum(1), c
L = {k: lib(A[k]) for k in A}
out['lib'] = {k: {'counts_median': float(np.median(L[k][0])), 'counts_mean': float(L[k][0].mean()), 'genes_detected_mean': float(L[k][1].mean()),
                  'detect_rate_X': float((SM[k][2] > 0).mean()), 'norm_total_median': float(np.median(np.expm1(SM[k][2]).sum(1)))} for k in A}
out['lib_ratio_E85_E875'] = {q: out['lib']['E8.5'][q] / out['lib']['E8.75'][q] for q in out['lib']['E8.5']}
out['lib_ratio_per_state_median'] = float(np.median([np.mean(L['E8.5'][0][ct85 == s]) / np.mean(L['E8.75'][0][ct75 == s]) for s in big]))
# depth-only reference: binomially thin E8.5 counts to the E8.75 mean depth, renormalise log1p-CP10K, recompute the pooled delta
p = out['lib']['E8.75']['counts_mean'] / out['lib']['E8.5']['counts_mean']
c85 = L['E8.5'][2].astype(np.int64); th = np.random.default_rng(2).binomial(c85, p); tt = np.maximum(th.sum(1, keepdims=True), 1)
X85t = np.log1p(th / tt * 1e4).astype(np.float32)
d_thin = X85t.mean(0) - SM['E8.75'][1]; depth_only = SM['E8.5'][1] - X85t.mean(0)     # change in E8.5 pseudobulk caused by depth alone
out['depth_thin_p'] = p; out['r_dpool_vs_depthonly'] = r(d_pool, -depth_only)
out['norm_dpool'] = float(np.linalg.norm(d_pool)); out['norm_dthin'] = float(np.linalg.norm(d_thin)); out['norm_depthonly'] = float(np.linalg.norm(depth_only))
out['r_dpool_vs_dthin'] = r(d_pool, d_thin)
# (5) descriptive: Gata4 components (KO - WT E8.75), and the delay analogue with the same tissue split
wt = A['E8.75']; kos = [ad.read_h5ad(P['KO1']), ad.read_h5ad(P['KO2'])]
g4 = T.mean_components([T.extract_response(wt, k) for k in kos])
dl = T.extract_response(wt, A['E8.5'], ko_card=T.CARD_WT, ko_non=T.NONCARD_WT)
out['r5'] = {'dpool~g4_global': r(d_pool, g4['global']), 'dpool~g4_pan': r(d_pool, g4['pan_tissue']), 'dpool~g4_lineage': r(d_pool, g4['lineage']),
             'dpool~g4_lineage_minus_pan': r(d_pool, g4['lineage'] - g4['pan_tissue']),
             'delay_pan~g4_pan': r(dl['pan_tissue'], g4['pan_tissue']), 'delay_lin~g4_lin': r(dl['lineage'], g4['lineage']),
             'delay_lin-pan~g4_lin-pan': r(dl['lineage'] - dl['pan_tissue'], g4['lineage'] - g4['pan_tissue']),
             'g4_pan~g4_lin': r(g4['pan_tissue'], g4['lineage'])}
out['norms'] = {'d_pool': float(np.linalg.norm(d_pool)), 'g4_pan': float(np.linalg.norm(g4['pan_tissue'])), 'g4_lineage': float(np.linalg.norm(g4['lineage'])),
                'per_state_median': float(np.median([np.linalg.norm(d[s]) for s in big]))}
genes = list(wt.var_names)
o = np.argsort(d_pool); out['top_down'] = [(genes[i], round(float(d_pool[i]), 3)) for i in o[:10]]; out['top_up'] = [(genes[i], round(float(d_pool[i]), 3)) for i in o[::-1][:10]]
np.savez(os.path.join(OUT, 'd_delay.npz'), genes=np.array(genes), pooled=d_pool, states=np.array(states), per_state=np.array([d[s] for s in states]))
json.dump(out, open(os.path.join(OUT, 'diag.json'), 'w'), indent=1)
for k, v in out.items():
    if k not in ('counts', 'r1_per_state', 'states'): print(k, v)
print('r1_per_state median', np.median(list(out['r1_per_state'].values())), 'range', min(out['r1_per_state'].values()), max(out['r1_per_state'].values()))
