"""Step E/G: score builds on K1 and K1b (5 scorer seeds; headline = published anchors, as in the 30 Oct report). One row per build x board x seed."""
import os, sys, json
from sprint_common import *
import scorer
use_fresh_score_cache(scorer)
B = boards(); SEEDS = (0, 1, 2, 3, 4); MET = ['de_score', 'de_direction', 'severity_slope', 'mmd_u', 'variogram']
def score_rows(label, path, meta):
    rows = []
    for b, spec in B.items():
        r = scorer.score_file(path, spec, seeds=SEEDS, verbose=False)
        for s in SEEDS:
            raw = r['raw_per_seed'][s]; pub = r['skill_published_per_seed'][s]; loc = r['skill_local_per_seed'][s]
            row = dict(build=label, board=b, scorer_seed=s, sha256=r['pred_sha256'], **meta,
                       headline_published=pub['headline'], headline_local=loc['headline'])
            row.update({f'raw_{k}': raw.get(k) for k in MET + ['pb_rel_err', 'pseudobulk_pearson', 'energy_distance', 'variance_ratio']})
            row.update({f'skill_{k}': pub[k] for k in MET}); row.update({f'skill_local_{k}': loc[k] for k in MET})
            rows.append(row)
    return rows
if __name__ == '__main__':
    import build
    which = sys.argv[1] if len(sys.argv) > 1 else 'grid'
    rows = []
    if which == 'grid':
        refs = {'wt_identity': os.path.join(OUT, 'wt_identity_s0.h5ad'), 'K-2A': FROZEN['K-2A'], 'K-2B': FROZEN['K-2B']}
        for k, p in refs.items(): rows += score_rows(k, p, dict(construction='reference', frac=None, m=None, build_seed=0))
        for (c, f, m, sd), p in build.build_all().items():
            rows += score_rows(build.name(c, f, m, sd), p, dict(construction=c, frac=f, m=m, build_seed=sd)); print('scored', p, flush=True)
        pd.DataFrame(rows).to_csv(os.path.join(OUT, 'T3_delay_grid.csv'), index=False)
    else:   # build-seed spread: argv[2] = json list of [construction, frac, m]
        grid = [tuple(x) for x in json.loads(sys.argv[2])]
        for (c, f, m, sd), p in build.build_all(grid, seeds=(0, 1, 2), outdir=os.path.join(OUT, 'seeds')).items():
            rows += score_rows(build.name(c, f, m, sd), p, dict(construction=c, frac=f, m=m, build_seed=sd)); print('scored', p, flush=True)
        pd.DataFrame(rows).to_csv(os.path.join(OUT, 'T3_delay_seedspread.csv'), index=False)
