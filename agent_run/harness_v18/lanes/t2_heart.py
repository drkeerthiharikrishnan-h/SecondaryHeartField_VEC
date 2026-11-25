"""t2_heart -- T2 heart lane (harness_v15): base H-0 (reference verbatim) + isotropic growth-scale ladder +
composition-continuation donor reweighting.  NO expression edits anywhere in this module.

Inputs : heart MERFISH stages (500-gene panel, obsm['spatial_3D'], obs['celltype']):
           AR/data_t2/E8.25_late.h5ad, E8.75.h5ad, E9.5.h5ad  and the opt-in AR/data_p3/E8.5.h5ad, E10.5.h5ad
         panel = AR/docs/T2__heart__val_extrap.genes.txt (sha a9a553108e19acb6, identical to the E12.5 test list)
Outputs: AR/prelock_v15/t2_heart_sizes.json      (per-stage size ladder + growth-law fits)
         AR/prelock_v15/t2_heart_scores.json     (replica scores, raw + skill, per seed)
         AR/cache_v15/t2_heart/<name>.h5ad        (built submissions that were scored via scorer.score_file)

Public API
    build_H(donor_path, scale, n_cells, comp_weights=None, seed=0, panel_genes=None) -> anndata.AnnData
        Reference/donor cells verbatim (X unchanged, panel order checked), `n_cells` sampled without
        replacement (uniformly, or with per-cell probability proportional to comp_weights[celltype]),
        coordinates centred on the donor centroid and multiplied by `scale` (isotropic), then re-translated
        to the donor centroid.  Runs unchanged on E10.5 donors for the E12.5 board (cell cap 34,641).
    size_ladder(stage_paths) / fit_growth(ladder, stages) -> isotropic growth law log(RMS radius) = a + b*t
    comp_weights_from_ladder(stage_paths, stage_t, ref_stage, target_t, lam=1.0, clip=(0.25, 4.0))
        Composition continuation: per-label log-proportion trend on the ladder, extrapolated to target_t,
        turned into donor weights q(ct)/p_ref(ct).  lam in [0,1] damps the extrapolated log step.
    oracle_comp_weights(ref_adata, tgt_adata) -> upper-bound weights from the target's own composition
        (shared labels only; replica diagnostics ONLY -- never usable on a real board).
    score_arrays(spec, X, C, seeds) -> scorer-exact raw metrics + skills (local own-seed anchors, mean
        anchors, published anchors if the board has them), cached by array sha.

CLI (run from AR/harness_v15; the sandbox sets PYTHONSAFEPATH=1, so export PYTHONPATH=$PWD first):
      python -m lanes.t2_heart sizes
      python -m lanes.t2_heart build --donor AR/data_p3/E10.5.h5ad --scale 1.65 --n-cells 34641 --out file.h5ad
      (the H1/H2 variant grid of the report was run through score_arrays() in-session; results in
       AR/prelock_v15/t2_heart_scores.json, raw per-seed caches in AR/cache_v15/scores/)
"""
from __future__ import annotations
import argparse, hashlib, json, os, sys, time
from pathlib import Path
import numpy as np
import scipy.sparse as sp

HERE = Path(__file__).resolve().parent            # harness_v15/lanes
H15 = HERE.parent                                  # harness_v15
AR = H15.parent
ROOT = AR.parent
sys.path.insert(0, str(H15))
import workdir as W                                # noqa: E402  (VEC_WORK_DIR write redirection; identity when unset)
os.environ.setdefault("NUMBA_CACHE_DIR", W.numba_cache_dir())
import scorer as SC                                # noqa: E402  (calibrated scorer service, pinned veckit)

PANEL = AR / "docs" / "T2__heart__val_extrap.genes.txt"
STAGES = {"E8.25": AR / "data_t2" / "E8.25_late.h5ad", "E8.5": AR / "data_p3" / "E8.5.h5ad",
          "E8.75": AR / "data_t2" / "E8.75.h5ad", "E9.5": AR / "data_t2" / "E9.5.h5ad",
          "E10.5": AR / "data_p3" / "E10.5.h5ad"}
STAGE_T = {"E8.25": 8.25, "E8.5": 8.5, "E8.75": 8.75, "E9.5": 9.5, "E10.5": 10.5, "E12.5": 12.5}
OUT_DIR = AR / "prelock_v15"
BUILD_DIR = AR / "cache_v15" / "t2_heart"

# Lane decision (AR/prelock_v15/t2_heart_REPORT.md, 28 Oct 2026): E12.5 shot = E10.5 donors verbatim, cap 34,641,
# isotropic coordinate scale 1.65 (log 0.50; window 1.48-1.77 from the measured E9.5->E10.5 step and the 3D atlas
# PII S0012160612002473 volumes), NO composition reweighting (oracle/shuffle/honest-ladder tests show the sign is unpredictable).
RECOMMENDED_E125 = {"donor": str(STAGES["E10.5"]), "scale": 1.65, "n_cells": 34641, "comp_weights": None, "seed": 0}

_AD = {}


def load_stage(path):
    import anndata as ad
    path = str(path)
    if path not in _AD:
        _AD[path] = ad.read_h5ad(path)
    return _AD[path]


# ------------------------------------------------------------------------------------------- size ladder
def rms_radius(C):
    C = np.asarray(C, float); X = C - C.mean(0)
    return float(np.sqrt((X ** 2).sum(1).mean()))


def size_stats(C):
    C = np.asarray(C, float)[:, :3]; Cc = C - C.mean(0)
    r = np.linalg.norm(Cc, axis=1)
    q = np.percentile(Cc, [2.5, 97.5], axis=0); ext = q[1] - q[0]
    return {"rms_radius": rms_radius(C), "median_radius": float(np.median(r)), "r95": float(np.percentile(r, 95)),
            "extent_2.5-97.5_xyz": [float(e) for e in ext], "extent_gm": float(np.exp(np.log(ext).mean())),
            "centroid": [float(v) for v in C.mean(0)]}


def size_ladder(stage_paths=STAGES):
    out = {}
    for k, p in stage_paths.items():
        a = load_stage(p)
        st = size_stats(a.obsm["spatial_3D"]); st.update({"t": STAGE_T[k], "n_cells": int(a.n_obs),
                                                          "log_rms": float(np.log(st["rms_radius"])),
                                                          "log_n": float(np.log(a.n_obs)), "path": str(p)})
        out[k] = st
    return out


def fit_growth(ladder, stages, col="log_rms"):
    t = np.array([ladder[s]["t"] for s in stages]); y = np.array([ladder[s][col] for s in stages])
    if len(stages) < 2: raise ValueError("need >= 2 stages")
    b, a = np.polyfit(t, y, 1); resid = y - (a + b * t)
    return {"stages": list(stages), "col": col, "slope_per_day": float(b), "intercept": float(a),
            "rmse": float(np.sqrt((resid ** 2).mean())), "n": int(len(stages))}


def scale_from_fit(fit, dt):
    return float(np.exp(fit["slope_per_day"] * dt))


# ------------------------------------------------------------------------------------------- composition
def composition(adata, label="celltype"):
    vc = adata.obs[label].astype(str).value_counts(normalize=True)
    return {str(k): float(v) for k, v in vc.items()}


def comp_weights_from_ladder(stage_paths, stage_t, ref_stage, target_t, label="celltype", lam=1.0,
                             clip=(0.25, 4.0), p_floor=1e-4):
    """Log-linear per-label proportion trend over `stage_paths` (all must share the label vocabulary),
    extrapolated to target_t, damped by lam (lam=1 full step, 0.5 half step), converted to donor weights
    w(ct) = q(ct)/p_ref(ct), clipped.  Returns (weights dict, extrapolated composition q, fit table)."""
    comps = {s: composition(load_stage(p), label) for s, p in stage_paths.items()}
    labels = sorted(set().union(*[set(c) for c in comps.values()]))
    t = np.array([stage_t[s] for s in stage_paths]); t_ref = stage_t[ref_stage]
    p_ref = comps[ref_stage]; q = {}; table = {}
    for ct in labels:
        y = np.log(np.array([max(comps[s].get(ct, 0.0), p_floor) for s in stage_paths]))
        b, a = np.polyfit(t, y, 1)
        log_ref = np.log(max(p_ref.get(ct, 0.0), p_floor))
        step = b * (target_t - t_ref)
        q[ct] = float(np.exp(log_ref + lam * step)); table[ct] = {"slope_per_day": float(b), "p_ref": p_ref.get(ct, 0.0)}
    Z = sum(q.values()); q = {k: v / Z for k, v in q.items()}
    w = {}
    for ct in labels:
        pr = p_ref.get(ct, 0.0)
        w[ct] = float(np.clip(q[ct] / pr, *clip)) if pr > 0 else 0.0
        table[ct].update({"q_target": q[ct], "weight": w[ct]})
    return w, q, table


def oracle_comp_weights(ref_adata, tgt_adata, label="celltype", clip=(0.0, 4.0)):
    """REPLICA DIAGNOSTIC ONLY: weights that move the reference composition to the target's composition on
    shared labels (reference-only labels -> weight 0, i.e. dropped).  Upper bound of label reweighting."""
    p = composition(ref_adata, label); q = composition(tgt_adata, label)
    shared = [k for k in p if k in q]; Zq = sum(q[k] for k in shared)
    return {k: (float(np.clip((q[k] / Zq) / p[k], *clip)) if k in q else 0.0) for k in p}


# ------------------------------------------------------------------------------------------- builder
def _rel(p):
    """E3 (30 Oct 2026): store donor paths relative to the agent_run root so the file is reproducible across machines."""
    import os
    try: return os.path.relpath(str(p), str(AR))
    except Exception: return str(p)

def build_H(donor_path, scale, n_cells, comp_weights=None, seed=0, panel_genes=None, label="celltype"):
    """Reference/donor cells verbatim with isotropically scaled coordinates (see module docstring)."""
    import anndata as ad
    a = load_stage(donor_path)
    genes = SC.read_genes(panel_genes or PANEL)
    if [str(g) for g in a.var_names] != genes:
        raise ValueError(f"{donor_path}: var_names differ from the panel/order ({len(a.var_names)} vs {len(genes)})")
    n = a.n_obs; n_cells = int(min(n_cells, n))
    rng = np.random.default_rng(seed)
    if comp_weights is None:
        idx = rng.choice(n, n_cells, replace=False)
    else:
        ct = a.obs[label].astype(str).values
        w = np.array([comp_weights.get(c, 0.0) for c in ct], float)
        if w.sum() <= 0: raise ValueError("comp_weights give zero total mass")
        n_pos = int((w > 0).sum()); n_cells = min(n_cells, n_pos)
        idx = rng.choice(n, n_cells, replace=False, p=w / w.sum())
    idx = np.sort(idx)
    X = a.X[idx]; X = sp.csr_matrix(X, dtype=np.float32)
    C = np.asarray(a.obsm["spatial_3D"], float)[:, :3]
    c0 = C.mean(0)                                   # donor centroid (full donor, not the subsample)
    Cs = (C[idx] - c0) * float(scale) + c0
    obs = a.obs.iloc[idx][[c for c in (label, "cm_celltype") if c in a.obs]].copy()
    out = ad.AnnData(X=X, obs=obs, var=a.var[[]].copy())
    out.obsm["spatial_3D"] = Cs.astype(np.float32)
    out.uns["t2_heart_build"] = {"donor": _rel(donor_path), "scale": float(scale), "n_cells": int(n_cells), "seed": int(seed),
                                 "comp_weights": None if comp_weights is None else {k: float(v) for k, v in comp_weights.items()},
                                 "expression_edits": "none"}
    return out


# ------------------------------------------------------------------------------------------- scoring
def h1_spec():
    reg = SC.load_board_registry()["H1_valextrap"]
    spec = dict(reg); spec["name"] = "H1_valextrap"; spec["target_path"] = str(STAGES["E10.5"])  # file on disk is E10.5.h5ad
    return SC.resolve_board(spec)


def h2_spec():
    return SC.resolve_board("H2")


def _arr_sha(X, C):
    h = hashlib.sha256()
    Xd = X.toarray() if sp.issparse(X) else np.asarray(X)
    h.update(np.ascontiguousarray(Xd, dtype=np.float32).tobytes()); h.update(np.ascontiguousarray(C, dtype=np.float32).tobytes())
    return h.hexdigest()


def score_arrays(spec, X, C, seeds=(0, 1, 2, 3, 4), tag="", verbose=False):
    """scorer-exact scoring of an in-memory prediction (X cells x panel, C cells x 3). Same outputs as
    scorer.score_file (raw per seed, skills with own-seed local anchors / mean anchors / published anchors)."""
    spec = SC.resolve_board(spec); bid = SC.board_id(spec); weights = spec["weights"]
    sha = _arr_sha(X, C)
    anchors = SC.make_anchors(spec, seeds, verbose=verbose)
    per_seed_anch = {p["seed"]: p["anchors"] for p in anchors["per_seed"]}
    Xd = SC.dense32(X); Cf = np.asarray(C, np.float32)
    raws, timing = {}, {}
    for s in seeds:
        cpath = SC.CACHE / "scores" / f"{sha}_{bid}_{s}.json"
        if W.cached(cpath).exists():
            rec = json.load(open(W.cached(cpath))); raws[s] = rec["raw"]; timing[s] = rec.get("wall_s"); continue
        t0 = time.time(); bs = SC.BoardSeed(spec, s)
        raw = SC.raw_metrics(bs, Xd, Cf)
        rec = {"pred_sha256": sha, "pred_path": f"<array:{tag}>", "board": bid, "seed": s, "task": spec["task"],
               "veckit_commit": SC.VECKIT_COMMIT, "full_panel": False, "emulation": bs.describe(), "raw": raw,
               "wall_s": round(time.time() - t0, 1)}
        W.out(cpath).parent.mkdir(parents=True, exist_ok=True); json.dump(rec, open(W.out(cpath), "w"), indent=1)
        raws[s] = raw; timing[s] = rec["wall_s"]
    keys = [k for k in raws[seeds[0]] if not k.startswith("_")]
    raw_mean = {k: SC._ms([raws[s][k] for s in seeds if raws[s].get(k) is not None]) for k in keys}
    sk_local = {s: SC.skills_and_headline(raws[s], per_seed_anch[s], weights) for s in seeds}
    sk_meanA = {s: SC.skills_and_headline(raws[s], anchors["mean"], weights) for s in seeds}
    res = {"tag": tag, "pred_sha256": sha, "board": bid, "task": spec["task"], "seeds": list(seeds), "weights": weights,
           "n_pred_cells": int(Xd.shape[0]), "raw_per_seed": raws, "raw_summary": raw_mean,
           "skill_local_per_seed": sk_local, "skill_meananchor_per_seed": sk_meanA,
           "headline_local": SC._ms([sk_local[s]["headline"] for s in seeds]),
           "headline_meananchor": SC._ms([sk_meanA[s]["headline"] for s in seeds]),
           "skill_local_mean": {k: float(np.mean([sk_local[s][k] for s in seeds])) for k in weights},
           "wall_s_per_seed": timing}
    if spec.get("published_anchors"):
        pa = spec["published_anchors"]
        sk_pub = {s: SC.skills_and_headline(raws[s], pa, weights) for s in seeds}
        res["skill_published_per_seed"] = sk_pub
        res["headline_published"] = SC._ms([sk_pub[s]["headline"] for s in seeds])
        res["skill_published_mean"] = {k: float(np.mean([sk_pub[s][k] for s in seeds])) for k in weights}
    return res


def score_adata(spec, adata, seeds=(0, 1, 2, 3, 4), tag=""):
    return score_arrays(spec, adata.X, adata.obsm["spatial_3D"], seeds, tag=tag)


# ------------------------------------------------------------------------------------------- CLI
def main(argv=None):
    ap = argparse.ArgumentParser(); sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("sizes")
    b = sub.add_parser("build"); b.add_argument("--donor", required=True); b.add_argument("--scale", type=float, required=True)
    b.add_argument("--n-cells", type=int, required=True); b.add_argument("--out", required=True); b.add_argument("--seed", type=int, default=0)
    b.add_argument("--comp-weights-json", default=None)
    a = ap.parse_args(argv)
    if a.cmd == "sizes":
        lad = size_ladder()
        fits = {"all5": fit_growth(lad, ["E8.25", "E8.5", "E8.75", "E9.5", "E10.5"]),
                "le_E9.5": fit_growth(lad, ["E8.25", "E8.5", "E8.75", "E9.5"]), "le_E8.75": fit_growth(lad, ["E8.25", "E8.5", "E8.75"]),
                "E8.5-E10.5": fit_growth(lad, ["E8.5", "E8.75", "E9.5", "E10.5"]), "E8.75-E10.5": fit_growth(lad, ["E8.75", "E9.5", "E10.5"]),
                "E9.5-E10.5": fit_growth(lad, ["E9.5", "E10.5"]), "E8.75-E9.5": fit_growth(lad, ["E8.75", "E9.5"])}
        e125 = {k: scale_from_fit(f, 2.0) for k, f in fits.items()}; e125["recommended"] = RECOMMENDED_E125["scale"]
        W.out(OUT_DIR).mkdir(parents=True, exist_ok=True)
        json.dump({"ladder": lad, "fits": fits, "E12.5_scale_candidates": e125,
                   "composition_celltype": {k: composition(load_stage(p)) for k, p in STAGES.items()}},
                  open(W.out(OUT_DIR / "t2_heart_sizes.json"), "w"), indent=1)
        for k, f in fits.items(): print(f"{k:12s} slope {f['slope_per_day']:+.4f}/day rmse {f['rmse']:.4f}  E12.5 factor {e125[k]:.3f}")
    elif a.cmd == "build":
        w = json.load(open(a.comp_weights_json)) if a.comp_weights_json else None
        out = build_H(a.donor, a.scale, a.n_cells, w, seed=a.seed)
        out.write_h5ad(W.mkparent(a.out)); print(f"wrote {W.out(a.out)}: {out.shape}, rms={rms_radius(out.obsm['spatial_3D']):.2f}")


if __name__ == "__main__":
    main()
