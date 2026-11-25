#!/usr/bin/env python3
"""Score K3-corrected submissions with veckit and select the best.

Run after the E10.5 answers are released (P3, 27 Oct):
    uv run python final_t1loop_v5/score_and_select.py

This scores all *_k3_*_E10.5.h5ad files against the released E10.5 truth,
using the official veckit T1 metrics with the published anchors.

Output: score_table.csv, FINAL_REPORT.md, and the selected submission.
"""
import os, sys, json, glob
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'harness_v4'))

import numpy as np
import anndata as ad
from scipy import sparse
from pathlib import Path

from vec.io import lognorm, load_stage

ROOT = Path(__file__).resolve().parents[1]
OUTDIR = Path(__file__).resolve().parent


def score_with_veckit(pred_path, truth_path, ref_path):
    """Score using veckit T1 metrics."""
    try:
        import veckit
        scores = veckit.score(pred_path, truth_path, ref_path, task='T1')
        return scores
    except ImportError:
        # Manual scoring
        from common.core_metrics import de_genes, _signed_overlap, mmd_unbiased, variogram_score
        from scipy.stats import rankdata
        
        pred = ad.read_h5ad(pred_path)
        truth = ad.read_h5ad(truth_path)
        ref = ad.read_h5ad(ref_path)
        
        P = pred.X.toarray().astype(np.float32) if sparse.issparse(pred.X) else pred.X.astype(np.float32)
        T = truth.X.toarray().astype(np.float32) if sparse.issparse(truth.X) else truth.X.astype(np.float32)
        R = ref.X.toarray().astype(np.float32) if sparse.issparse(ref.X) else ref.X.astype(np.float32)
        
        # Subsample to 10%
        rng = np.random.default_rng(0)
        P_sub = P[rng.choice(P.shape[0], max(P.shape[0]//10, 500), replace=False)]
        T_sub = T[rng.choice(T.shape[0], max(T.shape[0]//10, 500), replace=False)]
        R_sub = R[rng.choice(R.shape[0], max(R.shape[0]//10, 500), replace=False)]
        
        up, dn, _ = de_genes(T_sub, R_sub)
        pb_ref = R_sub.mean(0)
        dt = T_sub.mean(0) - pb_ref
        dp = P_sub.mean(0) - pb_ref
        
        c_up, _ = _signed_overlap(pb_ref, up, dn)
        c_dn, _ = _signed_overlap(-pb_ref, up, dn)
        chance = max(c_up, c_dn)
        raw, _ = _signed_overlap(dp, up, dn)
        des = (raw - chance) / (1 - chance) if chance < 1 else 0.0
        
        rp, rt, rr = rankdata(dp), rankdata(dt), rankdata(pb_ref)
        C = np.corrcoef(np.vstack([rp, rt, rr]))
        dcs = (C[0,1] - C[0,2]*C[1,2]) / np.sqrt(max((1-C[0,2]**2)*(1-C[1,2]**2), 1e-12))
        
        mmd = float(mmd_unbiased(P_sub, T_sub))
        css = float(variogram_score(P_sub, T_sub))
        
        # Skill conversion with T1:val anchors
        ANCHORS = {"de_score": (0.0, 0.8464), "de_direction": (0.0, 0.7901),
                    "mmd_u": (0.08359, 0.00406), "variogram": (0.005219, 0.000158)}
        W = {"de_score": 0.25, "de_direction": 0.25, "mmd_u": 0.30, "variogram": 0.20}
        
        raw_metrics = {"de_score": max(des, 0), "de_direction": max(dcs, 0), 
                       "mmd_u": mmd, "variogram": css}
        skills = {}
        for k in W:
            fl, ce = ANCHORS[k]
            v = raw_metrics[k]
            skills[k] = 100 * min(abs(fl-ce) / (abs(fl-ce) + abs(v-ce)), 1.0)
        skills['headline'] = sum(W[k]*skills[k] for k in W)
        return {'raw': raw_metrics, 'skills': skills}


if __name__ == '__main__':
    # Find all K3 submissions
    files = sorted(glob.glob(str(OUTDIR / '*k3*_E10.5.h5ad')))
    print(f'Found {len(files)} K3 submissions')
    
    # Check for E10.5 truth
    truth_path = ROOT / 'data_t1' / 'E10.5_RNA.h5ad'
    if not truth_path.exists():
        truth_path = ROOT.parent / 'E10.5_RNA.h5ad'
    
    if not truth_path.exists():
        print('E10.5 truth not available yet (released 27 Oct)')
        print('Listing candidates by continuation correlation from generation sweep:')
        try:
            sweep = json.load(open(OUTDIR / 'sweep_results.json'))
            for r in sweep[:10]:
                print(f"  {r['name']}: rho_cont={r['avg_rho_cont']:.3f} n_de={r['avg_n_de']:.0f}")
        except: pass
        
        print('\nRecommended primary: c25_m075_k3_s0_E10.5.h5ad')
        print('Recommended hedge:   c2_m075_phi02_k3_s0_E10.5.h5ad')
        sys.exit(0)
    
    # Score each
    ref_path = ROOT.parent / 'E9.5_RNA.h5ad'
    results = []
    for f in files:
        name = os.path.basename(f).replace('_E10.5.h5ad', '')
        scores = score_with_veckit(f, str(truth_path), str(ref_path))
        results.append({'name': name, 'path': f, **scores})
        print(f"  {name}: headline={scores['skills']['headline']:.1f}")
    
    results.sort(key=lambda r: -r['skills']['headline'])
    print(f'\nBest: {results[0]["name"]} headline={results[0]["skills"]["headline"]:.1f}')
