"""Step A reproduction checks (run from ar_ws/harness_v16 with PYTHONPATH=$PWD)."""
import os, sys, json, time, numpy as np, scipy.sparse as sp, anndata as ad
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__))))
import t1comp as T
from lanes import t1_transport as L
WS = T.WS; B = os.path.join(WS, "sprint", "builds"); os.makedirs(B, exist_ok=True)
out = {}
def same(a, b):
    A, Bb = ad.read_h5ad(a), ad.read_h5ad(b)
    return dict(X_equal=bool((A.X != Bb.X).nnz == 0 and A.shape == Bb.shape), obs_equal=bool(A.obs.equals(Bb.obs)),
                var_equal=list(A.var_names) == list(Bb.var_names),
                uns_equal=json.dumps(A.uns, sort_keys=True, default=str) == json.dumps(Bb.uns, sort_keys=True, default=str))
def hl(res, pub):
    h = res["headline_published"] if pub else res["headline_local"]
    sk = res["skill_published_per_seed"] if pub else res["skill_local_per_seed"]
    m = {k: float(np.mean([sk[s][k] for s in sk])) for k in res["weights"]}
    return dict(mean=h["mean"], sd=h["sd"], values=h["values"], skills=m)

# anchors: force recomputation in this workspace copy
anc = os.path.join(WS, "cache_v15", "anchors"); anc_old = os.path.join(WS, "cache_v15", "anchors_copied_orig")
if os.path.isdir(anc) and not os.path.isdir(anc_old): os.rename(anc, anc_old); os.makedirs(anc)

t0 = time.time()
C85, l85 = T.load("E85"); C95, l95 = T.load("E95"); C105, l105 = T.load("E105")
print("loaded", C85.shape, C95.shape, C105.shape, round(time.time() - t0), "s", flush=True)
p_test = T.panel(os.path.join(WS, "docs_p3", "T1__test.genes.txt")); p_val = T.panel(os.path.join(WS, "docs", "T1__val.genes.txt"))
out["panel_test_eq_val"] = p_test == p_val
# A1 test-board T1-DN via the lane itself
o = L.build_T1(C95, C105, l95, l105, p_test, lam=1.0, h=1.0, kappa=1.0, n_cells=5000, seed=7, depth_neutral=True)
f = os.path.join(B, "A1_T1DN_test_rebuild.h5ad"); o.write_h5ad(f)
out["A1"] = dict(file=f, sha256=T.sha256(f), frozen_sha256=T.sha256(os.path.join(WS, "final_v17", "T1_shot2.h5ad")))
out["A1"]["match"] = out["A1"]["sha256"] == out["A1"]["frozen_sha256"]
if not out["A1"]["match"]: out["A1"]["diff"] = same(f, os.path.join(WS, "final_v17", "T1_shot2.h5ad"))
# mirror check: t1comp.build_fit + emit_baseline == build_T1
F = T.build_fit(C95, C105, l95, l105, p_test, seed=7); o2 = T.emit_baseline(F)
f2 = os.path.join(B, "A1_T1DN_test_mirror.h5ad"); o2.write_h5ad(f2); out["A1"]["mirror_sha256"] = T.sha256(f2)
out["A1"]["mirror_identical"] = out["A1"]["mirror_sha256"] == out["A1"]["sha256"]
del F, o, o2
print("A1", json.dumps(out["A1"]), flush=True)
# A2 depth replica
C95t = t1v6 = None
import t1v6
C95t = t1v6.depth_transform(C95, 6723 / 11080, np.random.default_rng(607))
out["A2_thinned_median_umi"] = float(np.median(np.asarray(C95t.sum(1)).ravel()))
sp.save_npz(os.path.join(B, "E95_thinned_607.npz"), C95t)
o = L.build_T1(C85, C95t, l85, l95, p_val, lam=1.0, h=1.0, kappa=1.0, n_cells=5000, seed=7, depth_neutral=True)
f = os.path.join(B, "A2_D2_dn_l1_h1_rebuild.h5ad"); o.write_h5ad(f)
ov = L.build_T1(C85, C95t, l85, l95, p_val, n_cells=5000, seed=7, transport=False)
fv = os.path.join(B, "A2_D2_verbatim_thinned_rebuild.h5ad"); ov.write_h5ad(fv)
ex_dn = os.path.join(WS, "cache_v15", "lanes_t1_runB", "D2_dn_l1_h1.h5ad"); ex_vb = os.path.join(WS, "cache_v15", "lanes_t1_runB", "D2_verbatim_thinned.h5ad")
out["A2"] = dict(rebuild_dn_sha=T.sha256(f), existing_dn_sha=T.sha256(ex_dn), dn_vs_existing=same(f, ex_dn),
                 rebuild_vb_sha=T.sha256(fv), existing_vb_sha=T.sha256(ex_vb), vb_vs_existing=same(fv, ex_vb))
for nm, p in [("dn_rebuild", f), ("dn_existing", ex_dn), ("vb_rebuild", fv), ("vb_existing", ex_vb)]:
    out["A2"][nm] = hl(T.score_fresh(p, T.BOARD_B1), False); print("A2", nm, out["A2"][nm]["mean"], flush=True)
# A3 B2 analogue
o = L.build_T1(C85, C95, l85, l95, p_val, lam=1.0, h=1.0, kappa=1.0, n_cells=5000, seed=7, depth_neutral=True)
f = os.path.join(B, "A3_B2_T1DN_analogue.h5ad"); o.write_h5ad(f)
ex = os.path.join(WS, "cache_v15", "lanes_t1_runB", "A2_B2_noanchor_a0.00_l1_k1.h5ad")
out["A3"] = dict(depth_ratio=o.uns["t1_build"]["depth_ratio"], rebuild_sha=T.sha256(f), existing_sha=T.sha256(ex), vs_existing=same(f, ex))
out["A3"]["rebuild"] = hl(T.score_fresh(f, T.BOARD_B2), True); out["A3"]["existing"] = hl(T.score_fresh(ex, T.BOARD_B2), True)
# anchors recomputed vs copied
diffs = []
for fn in sorted(os.listdir(anc)):
    po = os.path.join(anc_old, fn)
    if os.path.exists(po):
        a, b = json.load(open(os.path.join(anc, fn))), json.load(open(po))
        diffs.append((fn, json.dumps(a.get("anchors", a), sort_keys=True) == json.dumps(b.get("anchors", b), sort_keys=True)))
out["anchors_recomputed_equal_copied"] = diffs
json.dump(out, open(os.path.join(WS, "sprint", "stepA_results.json"), "w"), indent=1, default=str)
print(json.dumps({k: v for k, v in out.items()}, default=str)[:4000])
