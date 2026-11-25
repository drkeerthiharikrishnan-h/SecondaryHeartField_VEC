
import os, sys, json, hashlib, datetime, time
AR = "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run"; ROOT = os.path.dirname(AR); H = f"{AR}/harness_v17"
os.chdir(H); sys.path.insert(0, H); os.environ.setdefault("NUMBA_CACHE_DIR", f"{AR}/.numba")
import numpy as np, scipy.sparse as sp, anndata as ad
FROZEN = json.load(open(f"{AR}/runB/FINAL_FILES_frozen_2026-10-30.json"))["files"]
def utc(): return datetime.datetime.now(datetime.timezone.utc).strftime("%Y-%m-%dT%H:%M:%S.%fZ")
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda: f.read(1<<24), b""): h.update(b)
    return h.hexdigest()
def content_diff(a_path, b_path):
    a, b = ad.read_h5ad(a_path), ad.read_h5ad(b_path)
    d = {}
    Xa = a.X.toarray() if sp.issparse(a.X) else np.asarray(a.X); Xb = b.X.toarray() if sp.issparse(b.X) else np.asarray(b.X)
    d["X_equal"] = bool(Xa.shape == Xb.shape and np.array_equal(Xa, Xb)); d["X_shape"] = [list(Xa.shape), list(Xb.shape)]
    d["var_equal"] = list(a.var_names) == list(b.var_names)
    d["obs_equal"] = bool(a.obs.equals(b.obs)); d["obs_cols"] = [list(a.obs.columns), list(b.obs.columns)]
    d["obsm_keys"] = [sorted(a.obsm.keys()), sorted(b.obsm.keys())]
    d["obsm_equal"] = all(k in b.obsm and np.array_equal(np.asarray(a.obsm[k]), np.asarray(b.obsm[k])) for k in a.obsm.keys()) and sorted(a.obsm.keys()) == sorted(b.obsm.keys())
    d["uns_equal"] = json.dumps(a.uns, sort_keys=True, default=str) == json.dumps(b.uns, sort_keys=True, default=str)
    d["uns"] = [json.loads(json.dumps(a.uns, default=str)), json.loads(json.dumps(b.uns, default=str))]
    return d
def finish(board, bid, out_path, o, t_build):
    o.write_h5ad(out_path)
    s = sha(out_path); frozen = FROZEN[board]; match = (s == frozen["sha256"])
    rec = {"utc": utc(), "board": board, "id": bid, "file": os.path.relpath(out_path, AR), "sha256": s, "frozen_sha256": frozen["sha256"], "frozen_path": frozen["path"],
           "sha_matches_frozen": match, "n_obs": int(o.n_obs), "n_vars": int(o.n_vars), "build_seconds": round(t_build, 1), "uns": json.loads(json.dumps(dict(o.uns), default=str))}
    if not match:
        fp = f"{AR}/{frozen['path']}"
        rec["content_diff"] = content_diff(out_path, fp) if os.path.exists(fp) else {"error": "frozen file not on disk"}
        cd = rec.get("content_diff", {})
        rec["verdict"] = "content-identical, sha differs" if cd.get("X_equal") and cd.get("var_equal") and cd.get("obs_equal") and cd.get("obsm_equal") else "CONTENT DIFFERS -> FAILED"
    else: rec["verdict"] = "bit-identical"
    json.dump(rec, open(os.path.join(os.path.dirname(out_path), "build_record.json"), "w"), indent=1)
    print(json.dumps({k: v for k, v in rec.items() if k not in ("uns",)}, default=str))

from lanes import t3_delta as L
t0 = time.time()
wt = ad.read_h5ad(f"{AR}/data_t2/E8.75.h5ad")
kos = [ad.read_h5ad(f"{AR}/data_p3/E8.75_gata4_ko_1.h5ad"), ad.read_h5ad(f"{AR}/data_p3/E8.75_gata4_ko_2.h5ad")]
comps = L.mean_components([L.extract_response(wt, k) for k in kos])
o = L.apply_delta_frac(wt, delta=comps["pan_tissue"], m=3.0, frac=0.5, n_cells=7000, seed=0, delta_card=comps["lineage"])
os.makedirs(f"{AR}/out_v17/T3_bcatenin", exist_ok=True)
finish("T3:bcatenin", "K-2B", f"{AR}/out_v17/T3_bcatenin/K-2B.h5ad", o, time.time()-t0)
