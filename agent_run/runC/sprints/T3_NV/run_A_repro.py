"""Step A: reproduction check. wt_identity (E8.75 and E9.5, 7,000 cells, default_rng(0), expression verbatim) and frozen K-2A.
Also computes anchors / DE caches for K1, K1b, K2 in one process (so later parallel workers only write score files)."""
import time
from nv_common import *
from lanes import t3_delta as T
import t3_nv as NV
sc = scorer_fresh(); t0 = time.time(); rows = []
for st, card in (("E8.75", T.CARD_WT), ("E9.5", NV.CARD_E95_MERFISH)):
    wt = ad.read_h5ad(P[st]); o = T.apply_delta_frac(wt, delta=np.zeros(wt.n_vars, np.float32), m=0.0, frac=0.0, n_cells=7000, seed=0, wt_card=card)
    assert np.array_equal(dense(o), NV.wt_subsample_X(wt)[0])
    o.write_h5ad(os.path.join(BUILDS, f"wt_identity_{st}.h5ad"))
for lab, path, bks in (("wt_identity", os.path.join(BUILDS, "wt_identity_E8.75.h5ad"), ("K1", "K1b")),
                       ("wt_identity", os.path.join(BUILDS, "wt_identity_E9.5.h5ad"), ("K2",)),
                       ("K-2A_frozen", P["K2A"], ("K1", "K1b"))):
    for b in bks:
        t1 = time.time(); rr = score_rows(sc, lab, path, b); rows += rr
        h = [r["headline"] for r in rr]; print(lab, b, round(np.mean(h), 2), round(np.std(h, ddof=1), 2), f"{time.time()-t1:.0f}s", flush=True)
pd.DataFrame(rows).to_csv(os.path.join(OUT, "repro.csv"), index=False)
print("wall", round(time.time() - t0), "s")
