
"""P1 build driver (run v16_P3_runA). Invocation only: every generator is harness_v16 code. Usage: python build_driver_v16.py {spatial|t1}"""
import os, sys, json, time, hashlib, numpy as np
ROOT = "/Users/keerthi/Desktop/Virtual Embryo Challenge"; AR = f"{ROOT}/agent_run"; H = f"{AR}/harness_v16"
os.chdir(H); sys.path.insert(0, H); os.environ.setdefault("NUMBA_CACHE_DIR", f"{AR}/.numba")
LOGS, OUT = f"{AR}/logs_v16", f"{AR}/out_v16"
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): h.update(b)
    return h.hexdigest()
def rec(board, cid, path, prelock, construction, extra=None):
    s = sha(path); ps = sha(prelock) if prelock and os.path.exists(prelock) else None
    r = dict(utc=time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()), board=board, id=cid, file=os.path.relpath(path, AR), sha256=s,
             bytes=os.path.getsize(path), prelock_file=(os.path.relpath(prelock, AR) if prelock else None), prelock_sha256=ps,
             matches_prelock=(s == ps) if ps else None, construction=construction, extra=extra or {})
    with open(f"{LOGS}/builds_v16.jsonl", "a") as f: f.write(json.dumps(r, default=str) + "\n")
    print(json.dumps({k: r[k] for k in ("board", "id", "sha256", "matches_prelock", "bytes")}), flush=True); return r
which = sys.argv[1]
if which == "spatial":
    import anndata as ad
    # ---- T3 ----
    from lanes import t3_delta
    od = f"{OUT}/T3_bcatenin"; t0 = time.time()
    files = t3_delta.build_candidates(f"{AR}/data_t2/E8.75.h5ad", [f"{AR}/data_p3/E8.75_gata4_ko_1.h5ad", f"{AR}/data_p3/E8.75_gata4_ko_2.h5ad"], od, n_cells=7000, seed=0)
    print("T3 built", round(time.time()-t0), "s", flush=True)
    for cid, name in [("K-A", "T3_pan_m1"), ("K-0", "T3_K0_wt_identity"), ("K-B", "T3_pan_m1_card05"), ("K-C", "T3_split_m15_gata4like")]:
        rec("T3:bcatenin", cid, files[name], f"{AR}/prelock_v15/t3_candidates/{name}.h5ad",
            f"lanes.t3_delta.build_candidates(wt=data_t2/E8.75.h5ad, ko=[data_p3/E8.75_gata4_ko_1.h5ad, data_p3/E8.75_gata4_ko_2.h5ad], n_cells=7000, seed=0)[{name}]")
    # ---- T2 heart ----
    from lanes import t2_heart
    od = f"{OUT}/T2_heart_test_extrap"; os.makedirs(od, exist_ok=True); donor = f"{AR}/data_p3/E10.5.h5ad"
    for cid, scale, pre in [("H-A", 1.65, f"{AR}/cache_v15/t2_heart/T2_heart_E12.5_fromE10.5_s1.65_n34641_seed0.h5ad"), ("H-0", 1.0, None), ("H-B", 1.90, None)]:
        t0 = time.time(); a = t2_heart.build_H(donor, scale, 34641, None, seed=0, panel_genes=f"{AR}/docs_p3/T2__heart__test_extrap.genes.txt")
        p = f"{od}/T2_heart_E12.5_fromE10.5_s{scale:.2f}_n34641_seed0.h5ad"; a.write_h5ad(p)
        rec("T2:heart:test_extrap", cid, p, pre, f"lanes.t2_heart.build_H(donor=data_p3/E10.5.h5ad, scale={scale}, n_cells=34641, comp_weights=None, seed=0, panel=docs_p3/T2__heart__test_extrap.genes.txt)",
            dict(shape=list(a.shape), rms=t2_heart.rms_radius(a.obsm["spatial_3D"]), wall_s=round(time.time()-t0, 1)))
    # ---- T2 embryo ----
    from lanes import t2_embryo
    od = f"{OUT}/T2_embryo_test_interp"; os.makedirs(od, exist_ok=True)
    panel = t2_embryo.read_genes(f"{AR}/docs_p3/T2__embryo__test_interp.genes.txt"); lo, hi = f"{AR}/data_p3/E7.5.h5ad", f"{AR}/data_t2/E8.0.h5ad"
    common = dict(t_frac=0.5, panel_genes=panel, n_cells=1000, n_half=1000, coords="lo", t_occ=0.4, spread=0.25, m_min=2, w_expr=None, n_sim=200, seed=0, expr_pick="voxel")
    specs = [("E-A", "T2_embryo_E7.75_primary_n1000_mix80_20", dict(mode="centre", mix_weights=(0.8, 0.2))),
             ("E-B", "T2_embryo_E7.75_hedge_n1000_mix67_33", dict(mode="centre", mix_weights=(2/3, 1/3))),
             ("E-C", "T2_embryo_E7.75_pure_n1000_E7.5shape", dict(mode="centre", mix_weights=(1.0, 0.0))),
             ("E-0", "T2_embryo_E7.75_baseline_plain_n1000", dict(mode="plain", mix_weights=(1.0, 0.0)))]
    stages = {}; infos = {}
    for cid, name, kw in specs:
        t0 = time.time(); a, info = t2_embryo.build_E(lo, hi, stages=stages, **common, **kw); p = f"{od}/{name}.h5ad"; a.write_h5ad(p); infos[name] = info
        rec("T2:embryo:test_interp", cid, p, f"{AR}/prelock_v15/t2_embryo/E7.75/{name}.h5ad",
            f"lanes.t2_embryo.build_E(lo=data_p3/E7.5.h5ad, hi=data_t2/E8.0.h5ad, t_frac=0.5, panel=docs_p3/T2__embryo__test_interp.genes.txt, n_cells=1000, n_half=1000, coords=lo, mode={kw['mode']}, mix_weights={list(kw['mix_weights'])}, t_occ=0.4, spread=0.25, m_min=2, w_expr=0.5 (default t_frac), n_sim=200, seed=0, expr_pick=voxel)",
            dict(info={k: v for k, v in info.items()}, wall_s=round(time.time()-t0, 1)))
    json.dump(infos, open(f"{od}/build_info.json", "w"), indent=1, default=float)
    print("SPATIAL DONE", flush=True)
elif which == "t1":
    from lanes import t1_transport
    od = f"{OUT}/T1_test"; os.makedirs(od, exist_ok=True)
    panel = [l.strip() for l in open(f"{AR}/docs_p3/T1__test.genes.txt") if l.strip()]
    t0 = time.time(); Cp, lp = t1_transport.load_counts(f"{ROOT}/E9.5_RNA.h5ad", f"{AR}/cache/E9.5_counts.npz")
    Cd, ld = t1_transport.load_counts(f"{AR}/data_p3/E10.5_RNA.h5ad", f"{AR}/cache_v15/counts/E10.5_counts.npz")
    print("T1 counts loaded", Cp.shape, Cd.shape, round(time.time()-t0), "s", flush=True)
    specs = [("T1-A", "T1_lswot_l1_h1_k1", dict(lam=1.0, h=1.0, kappa=1.0, depth_quantile=1.0)),
             ("T1-0", "T1_0_E10.5_verbatim_k1", dict(transport=False, kappa=1.0)),
             ("T1-B", "T1_lswot_l15_h2_k1", dict(lam=1.5, h=2.0, kappa=1.0)),
             ("T1-C", "T1_lswot_l1_h1_deepdonors", dict(lam=1.0, h=1.0, kappa=1.0, depth_quantile=0.6)),
             ("T1-D", "T1_lswot_l1_h1_k08", dict(lam=1.0, h=1.0, kappa=0.8))]
    for cid, name, kw in specs:
        t0 = time.time(); o = t1_transport.build_T1(Cp, Cd, lp, ld, panel, n_cells=5000, seed=7, **kw); p = f"{od}/{name}.h5ad"; o.write_h5ad(p)
        rec("T1:test", cid, p, f"{AR}/prelock_v15/t1_candidates/{name}.h5ad",
            f"lanes.t1_transport.build_T1(prev=E9.5 counts cache/E9.5_counts.npz, donor=E10.5 counts cache_v15/counts/E10.5_counts.npz, panel=docs_p3/T1__test.genes.txt, n_cells=5000, seed=7, {kw})",
            dict(shape=list(o.shape), uns=dict(o.uns["t1_build"]), wall_s=round(time.time()-t0, 1)))
    print("T1 DONE", flush=True)
