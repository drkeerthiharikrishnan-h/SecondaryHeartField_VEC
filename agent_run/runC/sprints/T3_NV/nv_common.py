"""Sprint T3 NV (22 Nov 2026): shared run helpers. harness_v18 read-only in place; every write goes to the workspace."""
import os, sys, json, hashlib
H = os.environ["H"]; AR = os.environ["AR"]; ROOT = os.environ["ROOT"]; WS = os.environ["WS"]
os.chdir(H); sys.path.insert(0, H)
import numpy as np, scipy.sparse as sp, anndata as ad, pandas as pd
OUT = os.path.join(WS, "t3nv", "out"); BUILDS = os.path.join(OUT, "builds"); SCORECACHE = os.path.join(OUT, "scorecache")
for d in (OUT, BUILDS, SCORECACHE): os.makedirs(d, exist_ok=True)
P = {"E8.75": f"{AR}/data_t2/E8.75.h5ad", "E9.5": f"{AR}/data_t2/E9.5.h5ad", "E8.5m": f"{AR}/data_p3/E8.5.h5ad",
     "KO1": f"{AR}/data_p3/E8.75_gata4_ko_1.h5ad", "KO2": f"{AR}/data_p3/E8.75_gata4_ko_2.h5ad", "MAB": f"{AR}/data_t3/E9.5_mab21l2_ko.h5ad",
     "A_E8.5": f"{ROOT}/E8.5_RNA.h5ad", "A_E9.5": f"{ROOT}/E9.5_RNA.h5ad",
     "C_E8.5": f"{AR}/cache/E8.5_counts.npz", "C_E9.5": f"{AR}/cache/E9.5_counts.npz",
     "panel": f"{AR}/docs_p3/T3__bcatenin.genes.txt", "K2A": f"{AR}/cache_v15/t3_runB/T3_pan_mean_30pct_m3.h5ad"}
PANEL = [l for l in open(P["panel"]).read().split("\n") if l]
SEEDS = (0, 1, 2, 3, 4)
MET = ["de_score", "de_direction", "severity_slope", "mmd_u", "variogram"]


def sha256(p, chunk=1 << 24):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(chunk), b""): h.update(b)
    return h.hexdigest()


def boards():
    spec = json.load(open(os.path.join(H, "boards_exact_val.json")))["T3:gata4"]
    k1 = dict(spec); k1b = dict(spec); k1b["name"] = "K1b_gata4_ko1"; k1b["target_path"] = P["KO1"]
    k2 = dict(json.load(open(os.path.join(H, "boards_v15.json")))["K2"]); k2["name"] = "K2"
    return {"K1": k1, "K1b": k1b, "K2": k2}


def scorer_fresh():
    import scorer
    from pathlib import Path
    scorer.CACHE = Path(SCORECACHE)
    return scorer


def score_rows(scorer, label, path, board_key, meta=None, seeds=SEEDS):
    """One row per seed. Headline / skills: published anchors on K1 and K1b, local anchors on K2 (both kept as columns)."""
    spec = boards()[board_key]
    r = scorer.score_file(path, spec, seeds=seeds, verbose=False)
    rows = []
    for s in seeds:
        raw = r["raw_per_seed"][s]; loc = r["skill_local_per_seed"][s]; pub = r.get("skill_published_per_seed", {}).get(s)
        use = pub if pub is not None else loc
        row = dict(build=label, board=board_key, scorer_seed=s, sha256=r["pred_sha256"], anchors="published" if pub is not None else "local",
                   headline=use["headline"], headline_local=loc["headline"], **(meta or {}))
        row.update({f"skill_{k}": use[k] for k in MET}); row.update({f"skill_local_{k}": loc[k] for k in MET})
        row.update({f"raw_{k}": raw.get(k) for k in MET})
        rows.append(row)
    return rows


def dense(a):
    return (a.X.toarray() if sp.issparse(a.X) else np.asarray(a.X)).astype(np.float32)
