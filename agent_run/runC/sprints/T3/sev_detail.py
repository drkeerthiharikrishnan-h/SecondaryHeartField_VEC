"""Diagnostic for step E: severity_slope internals (beta = OLS slope of predicted on true logFC over the truth DE genes, r2) per build x board x seed.
raw severity = log(beta) unless beta <= 0 or r2 <= 0.01, in which case the scorer returns the worst value log(1e-3) = -6.908."""
import os, glob
from sprint_common import *
import scorer
use_fresh_score_cache(scorer)
CMm = scorer.CM; B = boards(); rows = []
files = {'wt_identity': os.path.join(OUT, 'wt_identity_s0.h5ad'), 'K-2A': FROZEN['K-2A'], 'K-2B': FROZEN['K-2B']}
files.update({os.path.basename(p)[:-5]: p for p in sorted(glob.glob(os.path.join(OUT, 'builds', '*.h5ad')))})
spec = {b: scorer.resolve_board(s) for b, s in B.items()}
for b in B:
    for s in range(5):
        bs = scorer.BoardSeed(spec[b], s); up, dn, _ = bs.de(); idx = np.concatenate([up, dn]).astype(int)
        pr = CMm.pseudobulk(bs.ref_X); dt = CMm.pseudobulk(bs.true_X) - pr
        for k, p in files.items():
            Xp = scorer.dense32(scorer.load_h5ad(p, False, bs.genes)['X']); dp = CMm.pseudobulk(Xp) - pr
            a, t = dp[idx], dt[idx]; beta = float(t @ a) / float(t @ t); res = a - beta * t
            r2 = 1 - float(res @ res) / max(float(((a - a.mean()) ** 2).sum()), 1e-12)
            rows.append(dict(build=k, board=b, scorer_seed=s, n_de=len(idx), beta=beta, r2=r2, r_dp_dt_DE=float(np.corrcoef(a, t)[0, 1]),
                             norm_ratio_DE=float(np.linalg.norm(a) / np.linalg.norm(t))))
df = pd.DataFrame(rows); df.to_csv(os.path.join(OUT, 'severity_detail.csv'), index=False)
print(df.groupby(['board', 'build'], sort=False)[['beta', 'r2', 'r_dp_dt_DE', 'norm_ratio_DE']].mean().round(3).to_string())
