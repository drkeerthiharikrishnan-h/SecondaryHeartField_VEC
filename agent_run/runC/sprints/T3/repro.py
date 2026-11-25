"""Step C: reproduce wt_identity, frozen K-2A / K-2B and the out-of-sample K-2A recipe on K1 and K1b (5 scorer seeds, fresh cache)."""
import sys, os, json
from sprint_common import *
import scorer
from lanes import t3_delta as T
use_fresh_score_cache(scorer)
B = boards(); SEEDS = (0, 1, 2, 3, 4)
wt = ad.read_h5ad(P['E8.75'])
# wt_identity: 7,000-cell uniform subsample, default_rng(0), expression verbatim
idp = os.path.join(OUT, 'wt_identity_s0.h5ad')
T.apply_delta(wt, np.zeros(wt.n_vars, np.float32), m=0.0, n_cells=7000, seed=0).write_h5ad(idp)
# rebuild K-2A from WT E8.75 (data_t2) + mean pan-tissue component of KO_1/KO_2, to confirm the source WT file
kos = [ad.read_h5ad(P['KO1']), ad.read_h5ad(P['KO2'])]
comps = T.mean_components([T.extract_response(wt, k) for k in kos])
k2a_re = os.path.join(OUT, 'K2A_rebuild.h5ad')
T.apply_delta_frac(wt, comps['pan_tissue'], m=3.0, frac=0.3, n_cells=7000, seed=0).write_h5ad(k2a_re)
files = {'wt_identity': idp, 'K-2A': FROZEN['K-2A'], 'K-2B': FROZEN['K-2B'], 'K-2A_rebuild': k2a_re}
shas = {k: sha256(p) for k, p in files.items()}; shas.update({f'OOS_{b}': sha256(p) for b, p in OOS.items()})
print(json.dumps(shas, indent=1))
rows = []
for bname, spec in B.items():
    todo = dict(files); todo['K-2A_oos'] = OOS[bname]
    for k, p in todo.items():
        r = scorer.score_file(p, spec, seeds=SEEDS, verbose=False)
        rows.append(dict(board=bname, board_id=r['board'], file=k, sha16=r['pred_sha256'][:16],
                         pub_mean=r['headline_published']['mean'], pub_sd=r['headline_published']['sd'],
                         loc_mean=r['headline_local']['mean'], loc_sd=r['headline_local']['sd']))
        print(rows[-1], flush=True)
json.dump({'shas': shas, 'rows': rows}, open(os.path.join(OUT, 'repro.json'), 'w'), indent=1)
