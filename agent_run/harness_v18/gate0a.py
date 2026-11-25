"""Gate 0a: score every board-scored calibration file on its EXACT validation replica with the published anchors.
Inputs: AR/calibration/board_scores.json, AR/docs/index.json (published anchors), opt-in truth files in AR/data_p3.
Output: AR/prelock_v15/gate0a_results.json, AR/prelock_v15/GATE0A_REPORT.md
"""
import json, os, sys, time, numpy as np
sys.path.insert(0, os.path.dirname(__file__))
import scorer
import workdir as W   # VEC_WORK_DIR write redirection; identity when unset
AR = os.path.abspath(os.path.join(os.path.dirname(__file__), '..')); ROOT = os.path.dirname(AR)
idx = json.load(open(f"{AR}/docs/index.json"))
def spec(name, task, ref, tgt, panel, board_key, setting=None):
    s = {"name": name, "task": task, "reference_path": ref, "target_path": tgt, "panel_genes_path": panel,
         "published_anchors": idx[board_key]["anchors"]}
    if setting: s["setting"] = setting
    return s
E75 = W.cached(f"{AR}/cache_v15/stages/E7.5_valpanel498.h5ad")
if not os.path.exists(E75):
    import anndata as ad
    a = ad.read_h5ad(f"{AR}/data_p3/E7.5.h5ad"); genes=[l.strip() for l in open(f"{AR}/docs/T2__embryo__val_interp.genes.txt") if l.strip()]
    os.makedirs(os.path.dirname(W.out(E75)), exist_ok=True); a[:, genes].copy().write_h5ad(W.out(E75))
BOARDS = {
 "T1:val": spec("X_T1val","T1", f"{ROOT}/E9.5_RNA.h5ad", f"{AR}/data_p3/E10.5_RNA.h5ad", f"{AR}/docs/T1__val.genes.txt", "T1:val"),
 "T2:heart:val_extrap": spec("X_Hext","T2", f"{AR}/data_t2/E9.5.h5ad", f"{AR}/data_p3/E10.5.h5ad", f"{AR}/docs/T2__heart__val_extrap.genes.txt", "T2:heart:val_extrap", "heart"),
 "T2:heart:val_interp": spec("X_Hint","T2", f"{AR}/data_t2/E8.25_late.h5ad", f"{AR}/data_p3/E8.5.h5ad", f"{AR}/docs/T2__heart__val_interp.genes.txt", "T2:heart:val_interp", "heart"),
 "T2:embryo:val_interp": spec("X_Eint","T2", f"{AR}/data_t2/E7.25.h5ad", E75, f"{AR}/docs/T2__embryo__val_interp.genes.txt", "T2:embryo:val_interp", "embryo"),
 "T3:gata4": spec("X_K1","T3", f"{AR}/data_t2/E8.75.h5ad", f"{AR}/data_p3/E8.75_gata4_ko_2.h5ad", f"{AR}/docs/T3__gata4.genes.txt", "T3:gata4"),
}
json.dump(BOARDS, open(W.mkparent(f"{AR}/harness_v15/boards_exact_val.json"),"w"), indent=1)
cal = json.load(open(f"{AR}/calibration/board_scores.json"))
rows0 = cal["scored"]
seen=set(); rows=[]
for r in rows0:
    if r.get("sha256") in seen: continue
    seen.add(r.get("sha256")); rows.append(r)
out = []
stages_cache = {}
for r in rows:
    b = r.get("board"); fp = r.get("file_path"); 
    if b not in BOARDS or r.get("headline") is None: continue
    fp = fp if os.path.isabs(fp) else f"{AR}/{fp}"
    t0 = time.time()
    try:
        res = scorer.score_file(fp, BOARDS[b], seeds=(0,1,2,3,4), verbose=False, _stages=stages_cache.setdefault(b, {}))
    except TypeError:
        res = scorer.score_file(fp, BOARDS[b], seeds=(0,1,2,3,4), verbose=False)
    except Exception as e:
        out.append({"file": fp, "board": b, "board_headline": r["headline"], "error": str(e)[:300]}); print("ERR", os.path.basename(fp), str(e)[:200]); continue
    # find headline under published anchors
    hp = res.get("headline_published") or res.get("headline")
    if isinstance(hp, dict): hmean, hsd = hp.get("mean"), hp.get("sd")
    else: hmean, hsd = float(np.mean(hp)), float(np.std(hp))
    sk = res.get("skill_published_mean") or res.get("skill_local_mean") or {}
    out.append({"file": os.path.relpath(fp, AR), "board": b, "board_headline": r["headline"], "board_metrics": r.get("metrics"),
                "local_headline_mean": hmean, "local_headline_sd": hsd, "local_skill_mean": sk, "diff": (hmean - r["headline"]) if hmean is not None else None,
                "wall_s": round(time.time()-t0,1), "result_keys": list(res.keys())})
    print(f"{b:22s} {os.path.basename(fp):32s} board {r['headline']:7.3f} local {hmean:7.3f} ± {hsd:5.2f} diff {hmean-r['headline']:+6.2f}  [{time.time()-t0:.0f}s]")
json.dump(out, open(W.mkparent(f"{AR}/prelock_v15/gate0a_results.json"),"w"), indent=1, default=str)
ok = [o for o in out if o.get("diff") is not None]
within = sum(abs(o["diff"]) <= 0.5 for o in ok); within1 = sum(abs(o["diff"]) <= 1.0 for o in ok)
print(f"\nGate 0a: {len(ok)} scored; |diff|<=0.5: {within} ({within/len(ok):.0%}); |diff|<=1.0: {within1} ({within1/len(ok):.0%}); mean diff {np.mean([o['diff'] for o in ok]):+.3f}; mean |diff| {np.mean([abs(o['diff']) for o in ok]):.3f}")
