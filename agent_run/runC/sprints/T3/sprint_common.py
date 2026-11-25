"""Sprint T3 delay (21 Nov 2026): shared helpers. Imports harness_v16 lanes/scorer from the workspace copy; never writes under AR."""
import os, sys, json, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); WS = os.path.dirname(HERE); H = os.path.join(WS, 'harness_v16')
sys.path.insert(0, H)
import numpy as np, scipy.sparse as sp, anndata as ad, pandas as pd
AR = "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run"
P = {'E8.75': f'{AR}/data_t2/E8.75.h5ad', 'E8.5': f'{AR}/data_p3/E8.5.h5ad', 'E8.25_late': f'{AR}/data_t2/E8.25_late.h5ad',
     'E9.5': f'{AR}/data_t2/E9.5.h5ad', 'KO1': f'{AR}/data_p3/E8.75_gata4_ko_1.h5ad', 'KO2': f'{AR}/data_p3/E8.75_gata4_ko_2.h5ad'}
FROZEN = {'K-2A': f'{AR}/cache_v15/t3_runB/T3_pan_mean_30pct_m3.h5ad', 'K-2B': f'{AR}/final_v17/T3_shot2.h5ad'}
OOS = {'K1': f'{AR}/cache_v15/t3_runB/sprint3/pan_ko1_all_m3_f0.3.h5ad', 'K1b': f'{AR}/cache_v15/t3_runB/sprint3/pan_ko2_all_m3_f0.3.h5ad'}
OUT = os.path.join(HERE, 'out'); os.makedirs(OUT, exist_ok=True)

def sha256(p, chunk=1 << 24):
    h = hashlib.sha256()
    with open(p, 'rb') as f:
        for b in iter(lambda: f.read(chunk), b''): h.update(b)
    return h.hexdigest()

def boards():
    spec = json.load(open(os.path.join(H, 'boards_exact_val.json')))['T3:gata4']
    k1 = dict(spec)                                   # name X_K1 -> board id X_K1-3a06f4e6
    k1b = dict(spec); k1b['name'] = 'K1b_gata4_ko1'; k1b['target_path'] = P['KO1']   # same published anchors
    return {'K1': k1, 'K1b': k1b}

def use_fresh_score_cache(scorer, path=os.path.join(HERE, 'scorecache')):
    """Point the scorer's cache (anchors, DE selection, scores) at an empty directory of our own so every number is computed in this session."""
    from pathlib import Path
    os.makedirs(path, exist_ok=True); scorer.CACHE = Path(path); return path

def dense(a):
    return (a.X.toarray() if sp.issparse(a.X) else np.asarray(a.X)).astype(np.float32)

def state_means(a, min_cells=1):
    X = dense(a); ct = a.obs['celltype'].astype(str).values
    return {s: X[ct == s].mean(0) for s in np.unique(ct) if (ct == s).sum() >= min_cells}, X.mean(0), X, ct
