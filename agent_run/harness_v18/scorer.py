"""scorer -- cached, veckit-exact local replica of the Virtual Embryo Challenge board scorer (harness_v15).

Pinned metric code: harness_v15/veckit_pin (veckit 0.1.1, commit 46d41e63f42a9aab815db20b742feeccd249cb17;
PIN.json carries per-file sha256).  Every raw metric is computed by the pinned functions themselves
(common/core_metrics.py, common/shape_metrics.py, T2/metrics.py); the only re-implemented piece is the
truth-side DE gene selection (`de_genes`, the Mann-Whitney scan over the gene panel), which depends only on
(truth half, reference) and is therefore cached per (board, seed).  `verify_against_veckit()` checks that this
cache reproduces the pinned `de_score`/`de_direction`/`severity_slope` bit-for-bit on a real prediction.

Official evaluation protocol emulated per seed (see PRELOCK_CONTEXT.md, "Scorer facts"):
  * every stage is subsampled to 10 %:  n_sub = round(0.1 * n)   (matches the published ref_cells /
    truth_cells of every val board: E9.5 RNA 17057 -> 1706, heart E9.5 53742 -> 5374, E8.75 24826 -> 2483,
    E7.25 13295 -> 1330, E8.25_late 58716 -> 5872);
  * the truth subsample is split in half with common.core_metrics.split_half(n, seed): the FIRST half
    (idx[:n//2]) is the truth a submission is scored against, the SECOND half is the ceiling input;
  * floor  = copy_last (T1/T2: the reference subsample, scored with reference = itself) or wt_identity (T3:
    the WT subsample) against the truth half;
  * ceiling = the truth's other half against the truth half, with the real reference;
  * skill  = d_floor / (d_floor + d) (common.core_metrics.skill; 0.5 at the floor, 1.0 at the ceiling,
    clipped above); two-sided metrics (scale_log_ratio, severity_slope: 0 is ideal) are mapped on |value|
    with lower-is-better; a missing metric (None/NaN) contributes skill 0;
  * headline = sum_k w_k * skill_k, with the weights below (confirmed against board records, see WEIGHTS).

Inputs : board_spec = {name, task, reference_path, target_path, panel_genes_path, published_anchors (opt),
         weights (opt), setting (opt)}; prediction .h5ad (X log-normalised cells x panel genes, var_names in
         panel order; obsm['spatial_3D'] for T2/T3).
Outputs: JSON dicts; per-(file, board, seed) raw metrics cached at AR/cache_v15/scores/<sha256>_<board>_<seed>.json,
         anchors at AR/cache_v15/anchors/<board>_<seed>.json.

CLI:  python -m scorer anchors --board R0 [--seeds 0 1 2 3 4]
      python -m scorer score   --board R0 --pred file.h5ad [--seeds ...] [--full-panel] [--json out.json]
      python -m scorer verify  --board R0 --pred file.h5ad          (bit-exactness vs. pinned veckit)
      python -m scorer boards
Boards are registered in harness_v15/boards_v15.json (replica registry, released data only).
"""
from __future__ import annotations
import argparse, hashlib, json, os, sys, time, types, importlib.util
from pathlib import Path
import numpy as np
import scipy.sparse as sp

HERE = Path(__file__).resolve().parent
AR = HERE.parent
ROOT = AR.parent
PIN = HERE / "veckit_pin"
CACHE = AR / "cache_v15"
sys.path.insert(0, str(PIN))
if str(HERE) not in sys.path: sys.path.append(str(HERE))
import workdir as W                        # noqa: E402  (VEC_WORK_DIR write redirection; identity when unset)
if W.active(): os.environ.setdefault("NUMBA_CACHE_DIR", W.numba_cache_dir())
from common import core_metrics as CM      # noqa: E402  (pinned)
from common import shape_metrics as SM     # noqa: E402  (pinned)

PIN_INFO = json.load(open(PIN / "PIN.json"))
VECKIT_COMMIT = PIN_INFO["commit"]
VECKIT_VERSION = PIN_INFO["version"]

# ------------------------------------------------------------------------------------------------ constants
# Headline weights (percent).  Sources: T1 -- reproduces AR/logs_v14/board_R1_detail.json (57.6485) exactly;
# T2 -- reproduces 5/8 per-metric board records in AR/logs_t2/state.json exactly (HX1-3, HI2, EI2), the
# distribution split 15/10 and the shape split 25/3 each are pinned by those records; T3 -- reproduces 8/8
# records in AR/logs_t3/state.json exactly (distribution split 12/8).  veckit itself emits raw metrics only.
WEIGHTS = {
    "T1": {"de_score": 25.0, "de_direction": 25.0, "mmd_u": 30.0, "variogram": 20.0},
    "T2": {"de_score": 12.5, "de_direction": 12.5, "mmd_u": 15.0, "variogram": 10.0,
           "d2_shape": 25 / 3, "occupancy_dice": 25 / 3, "scale_log_ratio": 25 / 3, "neighborhood_mmd": 25.0},
    "T3": {"de_score": 30.0, "de_direction": 25.0, "severity_slope": 25.0, "mmd_u": 12.0, "variogram": 8.0},
}
GROUPS = {
    "T1": {"de_score": "de_score", "de_direction": "de_direction", "mmd_u": "mmd_u", "variogram": "variogram"},
    "T2": {"de_score": "expression", "de_direction": "expression", "mmd_u": "distribution", "variogram": "distribution",
           "d2_shape": "shape", "occupancy_dice": "shape", "scale_log_ratio": "shape", "neighborhood_mmd": "local"},
    "T3": {"de_score": "recovery", "de_direction": "direction", "severity_slope": "magnitude",
           "mmd_u": "distribution", "variogram": "distribution"},
}
LOWER_IS_BETTER = {"mmd_u", "variogram", "d2_shape", "neighborhood_mmd", "energy_distance", "sliced_wasserstein",
                   "pb_rel_err"}
TWO_SIDED = {"scale_log_ratio", "severity_slope", "count_log_ratio"}      # 0 is ideal; skill on |value|
FLOOR_MODEL = {"T1": "copy_last", "T2": "copy_last", "T3": "wt_identity"}
NEED_COORDS = {"T1": False, "T2": True, "T3": True}
SUBSAMPLE_FRAC = 0.10


def n_subsample(n: int) -> int:
    return int(round(SUBSAMPLE_FRAC * n))


# ------------------------------------------------------------------------------------------------ pinned veckit
def _load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, str(path))
    m = importlib.util.module_from_spec(spec); sys.modules[name] = m; spec.loader.exec_module(m); return m


_TASK_MODS = {}


def task_metrics(task):
    """Pinned `{task}/metrics.py` + `metrics_v2.py`, loaded exactly as veckit's score_h5ad._load_task_metrics does."""
    if task in _TASK_MODS: return _TASK_MODS[task]
    for name in ("_reuse", "metrics", "metrics_v2"): sys.modules.pop(name, None)
    t1 = _load_module("t1_metrics", PIN / "T1" / "metrics.py")
    reuse = types.ModuleType("_reuse"); reuse.t1_metrics = t1; sys.modules["_reuse"] = reuse
    if task in ("T2", "T3"): reuse.t2_metrics = _load_module("t2_metrics", PIN / "T2" / "metrics.py")
    metrics = t1 if task == "T1" else _load_module("metrics", PIN / task / "metrics.py")
    sys.modules["metrics"] = metrics
    v2 = _load_module("metrics_v2", PIN / task / "metrics_v2.py")
    _TASK_MODS[task] = (metrics, v2)
    return metrics, v2


# ------------------------------------------------------------------------------------------------ helpers
def sha256_file(path, chunk=1 << 24):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        while True:
            b = f.read(chunk)
            if not b: break
            h.update(b)
    return h.hexdigest()


def genes_sha16(genes):
    """Board contract convention: first 16 hex of sha256('\\n'.join(genes)) -- verified on all 5 val lists."""
    return hashlib.sha256("\n".join(map(str, genes)).encode()).hexdigest()[:16]


def read_genes(path):
    return [l for l in open(path, encoding="utf-8").read().split("\n") if l != ""]


def dense32(X):
    return (X.toarray() if sp.issparse(X) else np.asarray(X)).astype(np.float32, copy=False)


def load_h5ad(path, need_coords=False, genes=None):
    """Stage/prediction loader. Returns dict(X csr float32, C float32 or None, ct str array, genes list, n).
    Gene panel is checked exactly as veckit's _prediction (order matters; no reorder)."""
    import anndata as ad
    a = ad.read_h5ad(path)
    g = [str(x) for x in a.var_names]
    if genes is not None and g != [str(x) for x in genes]:
        exp = [str(x) for x in genes]
        missing = [x for x in exp if x not in set(g)][:5]; extra = [x for x in g if x not in set(exp)][:5]
        raise ValueError(f"{path}: var_names do not match the panel/order (expected {len(exp)}, got {len(g)}; "
                         f"missing head={missing}, extra head={extra})")
    X = a.X
    X = sp.csr_matrix(X, dtype=np.float32) if sp.issparse(X) else np.asarray(X, dtype=np.float32)
    if sp.issparse(X):
        if not np.isfinite(X.data).all(): raise ValueError(f"{path}: X contains NaN/inf")
        if (X.data < 0).any(): raise ValueError(f"{path}: X contains negative values")
    else:
        if not np.isfinite(X).all(): raise ValueError(f"{path}: X contains NaN/inf")
        if (X < 0).any(): raise ValueError(f"{path}: X contains negative values")
    ct = np.asarray(a.obs["celltype"]).astype(str) if "celltype" in a.obs else np.array(["NA"] * a.n_obs)
    C = None
    if need_coords:
        if "spatial_3D" not in a.obsm: raise KeyError(f"{path}: obsm['spatial_3D'] required")
        C = np.asarray(a.obsm["spatial_3D"], dtype=np.float32)
        if C.ndim != 2 or C.shape[0] != a.n_obs or C.shape[1] < 3:
            raise ValueError(f"{path}: obsm['spatial_3D'] must be cells x >=3, got {C.shape}")
        C = C[:, :3]
        if not np.isfinite(C).all(): raise ValueError(f"{path}: spatial_3D contains NaN/inf")
    return {"X": X, "C": C, "ct": ct, "genes": g, "n": a.n_obs, "path": str(path)}


def rows(X, idx):
    Y = X[idx]
    return (Y.toarray() if sp.issparse(Y) else np.asarray(Y)).astype(np.float32, copy=False)


# ------------------------------------------------------------------------------------------------ boards
def load_board_registry():
    p = HERE / "boards_v15.json"
    return json.load(open(p)) if p.exists() else {}


def resolve_board(spec_or_name):
    if isinstance(spec_or_name, str):
        reg = load_board_registry()
        if spec_or_name not in reg: raise KeyError(f"unknown board {spec_or_name!r}; known: {sorted(reg)}")
        spec = dict(reg[spec_or_name]); spec.setdefault("name", spec_or_name)
    else:
        spec = dict(spec_or_name)
    for k in ("reference_path", "target_path", "panel_genes_path"):
        if k in spec and spec[k]:
            spec[k] = str(spec[k]).replace("$ROOT", str(ROOT)).replace("$AR", str(AR))
    spec.setdefault("weights", WEIGHTS[spec["task"]])
    spec.setdefault("published_anchors", None)
    spec.setdefault("setting", None)
    return spec


def board_id(spec):
    core = {k: spec.get(k) for k in ("task", "reference_path", "target_path", "panel_genes_path")}
    h = hashlib.sha256(json.dumps(core, sort_keys=True).encode()).hexdigest()[:8]
    return f"{spec.get('name', 'board')}-{h}"


_STAGE_CACHE = {}


class BoardSeed:
    """Everything that depends only on (board, seed): the emulated reference subsample, the truth half, the
    ceiling half, and the cached truth-side DE selection."""

    def __init__(self, spec, seed, _stages=None):
        self.spec, self.seed, self.task = spec, seed, spec["task"]
        need = NEED_COORDS[self.task]
        genes = read_genes(spec["panel_genes_path"]) if spec.get("panel_genes_path") else None
        stages = _stages if _stages is not None else _STAGE_CACHE      # in-process cache: stages load once
        ref = stages.get(spec["reference_path"])
        if ref is None: ref = stages[spec["reference_path"]] = load_h5ad(spec["reference_path"], need, genes)
        tgt = stages.get(spec["target_path"])
        if tgt is None: tgt = stages[spec["target_path"]] = load_h5ad(spec["target_path"], need, genes)
        self.genes = ref["genes"] if genes is None else [str(g) for g in genes]
        self.G = len(self.genes)
        # --- official 10 % stage subsample, one RNG stream per seed: reference first, then target
        rng = np.random.default_rng(seed)
        self.ref_idx = np.sort(rng.choice(ref["n"], n_subsample(ref["n"]), replace=False))
        tgt_sub = np.sort(rng.choice(tgt["n"], n_subsample(tgt["n"]), replace=False))
        h1, h2 = CM.split_half(len(tgt_sub), seed)
        self.truth_idx, self.ceil_idx = tgt_sub[h1], tgt_sub[h2]
        self.ref_X = rows(ref["X"], self.ref_idx); self.ref_ct = ref["ct"][self.ref_idx]
        self.ref_C = ref["C"][self.ref_idx] if need else None
        self.true_X = rows(tgt["X"], self.truth_idx); self.true_ct = tgt["ct"][self.truth_idx]
        self.true_C = tgt["C"][self.truth_idx] if need else None
        self.ceil_X = rows(tgt["X"], self.ceil_idx); self.ceil_ct = tgt["ct"][self.ceil_idx]
        self.ceil_C = tgt["C"][self.ceil_idx] if need else None
        self.n_ref, self.n_true, self.n_ceil = len(self.ref_idx), len(self.truth_idx), len(self.ceil_idx)
        self._de = None; self._probe = None

    # ---- cached truth-side DE selection (the expensive Mann-Whitney scan; identical inputs -> identical output)
    def de(self):
        if self._de is None:
            cpath = CACHE / "boards" / f"{board_id(self.spec)}_{self.seed}_de.npz"
            if W.cached(cpath).exists():
                z = np.load(W.cached(cpath)); self._de = (z["up"], z["dn"], z["lfc"])
            else:
                up, dn, lfc = CM.de_genes(self.true_X, self.ref_X)
                W.out(cpath).parent.mkdir(parents=True, exist_ok=True)
                np.savez(W.out(cpath), up=up, dn=dn, lfc=lfc); self._de = (up, dn, lfc)
        return self._de

    def probe(self):
        if self._probe is None:
            metrics, _ = task_metrics(self.task)
            self._probe = metrics.train_frozen_probe(self.true_X, self.true_ct)
        return self._probe

    def describe(self):
        return {"board": board_id(self.spec), "seed": self.seed, "task": self.task, "n_genes": self.G,
                "n_ref": self.n_ref, "n_truth_half": self.n_true, "n_ceiling_half": self.n_ceil,
                "ref_idx_sha": hashlib.sha256(self.ref_idx.tobytes()).hexdigest()[:12],
                "truth_idx_sha": hashlib.sha256(self.truth_idx.tobytes()).hexdigest()[:12]}


# ------------------------------------------------------------------------------------------------ DE metrics with cached selection
# These three reproduce CM.de_score / CM.de_direction / CM.severity_slope line-for-line, with the truth-side
# `de_genes` call replaced by the cached (up, dn).  verify_against_veckit() asserts equality.
def _de_score_cached(pred_X, true_X, ref_X, up_t, dn_t):
    G = int(true_X.shape[1]); nan = float("nan")
    n_true = len(up_t) + len(dn_t)
    out = {"score": nan, "raw": nan, "chance": nan, "chance_uniform": nan, "n_up": len(up_t), "n_dn": len(dn_t), "n_true": n_true}
    if n_true == 0: return out
    dp = CM.pseudobulk(pred_X) - CM.pseudobulk(ref_X)
    dt = CM.pseudobulk(true_X) - CM.pseudobulk(ref_X)
    pb_ref = CM.pseudobulk(ref_X)
    c_up, _ = CM._signed_overlap(pb_ref, up_t, dn_t); c_dn, _ = CM._signed_overlap(-pb_ref, up_t, dn_t)
    chance = max(c_up, c_dn); out["chance"] = float(chance); out["chance_uniform"] = float(n_true / G)
    if np.std(dt) < 1e-12: return out
    if np.std(dp) < 1e-2 * np.std(dt): out.update(score=0.0, raw=0.0); return out
    raw, _ = CM._signed_overlap(dp, up_t, dn_t); out["raw"] = float(raw)
    out["score"] = float((raw - chance) / (1 - chance)) if chance < 1 else nan
    return out


def _severity_slope_cached(pred_X, true_X, ref_X, up_t, dn_t):
    idx = np.concatenate([up_t, dn_t]).astype(int); nan = float("nan")
    if len(idx) < 5: return nan, nan
    dp_all = CM.pseudobulk(pred_X) - CM.pseudobulk(ref_X); dt_all = CM.pseudobulk(true_X) - CM.pseudobulk(ref_X)
    if np.std(dt_all) < 1e-12: return nan, nan
    if np.std(dp_all) < 1e-2 * np.std(dt_all): return CM.SEVERITY_LOG_WORST, 0.0
    dp, dt = dp_all[idx], dt_all[idx]
    ss = float(dt @ dt)
    if ss < 1e-12: return nan, nan
    beta = float(dt @ dp) / ss; resid = dp - beta * dt
    r2 = 1.0 - float(resid @ resid) / max(float(((dp - dp.mean()) ** 2).sum()), 1e-12)
    if beta <= 0 or r2 <= 0.01: return CM.SEVERITY_LOG_WORST, round(r2, 4)
    return float(np.log(beta)), round(r2, 4)


# ------------------------------------------------------------------------------------------------ raw metric panel
def raw_metrics(bs: BoardSeed, pred_X, pred_C, ref_X=None, full_panel=False, seed=None):
    """Raw metric panel for one prediction on one BoardSeed.  `ref_X` defaults to the board's reference
    subsample (the real reference); pass the prediction itself for the copy_last/wt_identity floor model, as
    veckit does when --reference is omitted.  Rounding follows the pinned metrics_v2 panels."""
    task = bs.task; seed = bs.seed if seed is None else seed
    ref_X = bs.ref_X if ref_X is None else ref_X
    true_X = bs.true_X
    up, dn, _ = bs.de()
    de = _de_score_cached(pred_X, true_X, ref_X, up, dn)
    r = lambda v, d: (round(float(v), d) if (v is not None and np.isfinite(v)) else None)
    out = {"de_score": r(de["score"], 4), "de_direction": r(CM.de_direction(pred_X, true_X, ref_X), 4)}
    if task == "T3":
        slope, r2 = _severity_slope_cached(pred_X, true_X, ref_X, up, dn)
        out["severity_slope"] = r(slope, 4); out["_slope_r2"] = r2
    out["mmd_u"] = r(CM.mmd_unbiased(pred_X, true_X, seed=seed), 5)
    out["variogram"] = r(CM.variogram_score(pred_X, true_X, seed=seed), 6)
    if task in ("T2", "T3"):
        metrics, _ = task_metrics(task)
        sw, sw_spread = SM.sliced_wasserstein(pred_C, bs.true_C, seed=seed)
        dice, vox = SM.occupancy_dice(pred_C, bs.true_C, seed=seed)
        out.update({"d2_shape": r(SM.d2_distance(pred_C, bs.true_C, seed=seed), 5),
                    "sliced_wasserstein": r(sw, 5), "occupancy_dice": r(dice, 4),
                    "scale_log_ratio": r(SM.scale_log_ratio(pred_C, bs.true_C), 4),
                    "count_log_ratio": r(SM.count_log_ratio(pred_X.shape[0], true_X.shape[0]), 4),
                    "neighborhood_mmd": r(metrics.neighborhood_mmd(pred_X, pred_C, true_X, bs.true_C), 5),
                    "_sw_flip_spread": r(sw_spread, 5), "_dice_voxel_over_nn": r(vox, 1)})
    # constraint / diagnostic terms (cheap)
    out.update({"energy_distance": r(CM.energy_distance(pred_X, true_X, seed=seed), 5),
                "pb_rel_err": r(CM.pb_rel_err(pred_X, true_X), 4),
                "library_size_ratio": r(CM.library_size_ratio(pred_X, true_X), 3),
                "variance_ratio": r(CM.variance_ratio(pred_X, true_X), 3),
                "pseudobulk_pearson": r(CM.pseudobulk_pearson(pred_X, true_X) if hasattr(CM, "pseudobulk_pearson")
                                        else task_metrics(task)[0].pseudobulk_pearson(pred_X, true_X), 4),
                "_de_raw": r(de["raw"], 4), "_de_chance": r(de["chance"], 4), "_n_up": int(de["n_up"]), "_n_dn": int(de["n_dn"]),
                "n_pred_cells": int(pred_X.shape[0]), "n_truth_half": int(true_X.shape[0]), "n_ref": int(ref_X.shape[0])})
    if full_panel:  # frozen-probe composition (slow at 32,285 genes) and Moran's I agreement
        metrics, _ = task_metrics(task)
        out["composition_JSD"] = r(metrics.composition_jsd(pred_X, bs.probe(), bs.true_ct), 4)
        if task == "T2":
            out["morans_I_agreement"] = r(metrics.morans_I_agreement(pred_X, pred_C, true_X, bs.true_C), 4)
    return out


# ------------------------------------------------------------------------------------------------ skill / headline
def skill_value(metric, value, floor, ceiling):
    """Published hyperbolic skill; two-sided metrics on |value|; missing -> 0."""
    if value is None or floor is None or ceiling is None: return 0.0
    v, f, c = float(value), float(floor), float(ceiling)
    if not np.all(np.isfinite([v, f, c])): return 0.0
    if metric in TWO_SIDED:
        s = CM.skill(abs(v), abs(f), abs(c), lower_is_better=True)
    else:
        s = CM.skill(v, f, c, lower_is_better=(metric in LOWER_IS_BETTER))
    return 0.0 if not np.isfinite(s) else float(s)


def skills_and_headline(raw, anchors, weights):
    """anchors = {metric: {"floor": f, "ceiling": c}}; weights = {metric: percent}. Returns dict of per-metric
    skill (0-100) and 'headline'."""
    out = {}; h = 0.0
    for k, w in weights.items():
        a = anchors.get(k) or {}
        s = 100 * skill_value(k, raw.get(k), a.get("floor"), a.get("ceiling"))
        out[k] = round(s, 4); h += w * s / 100.0
    out["headline"] = round(h, 4)
    return out


# ------------------------------------------------------------------------------------------------ anchors
def _anchor_metrics(task):
    return list(WEIGHTS[task])


def make_anchors_seed(bs: BoardSeed, full_panel=False):
    task = bs.task
    if FLOOR_MODEL[task] == "copy_last":
        floor_raw = raw_metrics(bs, bs.ref_X, bs.ref_C, ref_X=bs.ref_X, full_panel=full_panel)
    else:   # wt_identity: the WT subsample IS the reference, de/severity read 'no response' exactly as veckit
        floor_raw = raw_metrics(bs, bs.ref_X, bs.ref_C, ref_X=bs.ref_X, full_panel=full_panel)
    ceil_raw = raw_metrics(bs, bs.ceil_X, bs.ceil_C, ref_X=bs.ref_X, full_panel=full_panel)
    keys = [k for k in floor_raw if not k.startswith("_") and k in ceil_raw and k not in ("n_pred_cells", "n_truth_half", "n_ref")]
    anchors = {k: {"floor": floor_raw[k], "ceiling": ceil_raw[k]} for k in keys}
    return {"board": board_id(bs.spec), "seed": bs.seed, "task": task, "floor_model": FLOOR_MODEL[task],
            "emulation": bs.describe(), "anchors": anchors, "floor_raw": floor_raw, "ceiling_raw": ceil_raw}


def make_anchors(board_spec, seeds=(0, 1, 2, 3, 4), full_panel=False, verbose=True, _stages=None):
    """Floor/ceiling per metric by the published recipe, emulated per seed; cached per (board, seed).
    Returns {per_seed: [...], mean: {metric: {floor, ceiling, floor_sd, ceiling_sd}}, board, task}."""
    spec = resolve_board(board_spec); bid = board_id(spec); per = []
    for s in seeds:
        cpath = CACHE / "anchors" / f"{bid}_{s}.json"
        if W.cached(cpath).exists():
            per.append(json.load(open(W.cached(cpath)))); continue
        t0 = time.time(); bs = BoardSeed(spec, s, _stages); rec = make_anchors_seed(bs, full_panel)
        rec["wall_s"] = round(time.time() - t0, 1)
        W.out(cpath).parent.mkdir(parents=True, exist_ok=True); json.dump(rec, open(W.out(cpath), "w"), indent=1)
        per.append(rec)
        if verbose: print(f"[anchors] {bid} seed {s}: {rec['wall_s']} s  n_ref={bs.n_ref} n_truth={bs.n_true} n_ceil={bs.n_ceil}", file=sys.stderr)
    mean = {}
    for k in per[0]["anchors"]:
        f = [p["anchors"][k]["floor"] for p in per if p["anchors"].get(k, {}).get("floor") is not None]
        c = [p["anchors"][k]["ceiling"] for p in per if p["anchors"].get(k, {}).get("ceiling") is not None]
        mean[k] = {"floor": float(np.mean(f)) if f else None, "ceiling": float(np.mean(c)) if c else None,
                   "floor_sd": float(np.std(f, ddof=1)) if len(f) > 1 else 0.0,
                   "ceiling_sd": float(np.std(c, ddof=1)) if len(c) > 1 else 0.0, "n": len(f)}
    return {"board": bid, "task": spec["task"], "seeds": list(seeds), "per_seed": per, "mean": mean,
            "published_anchors": spec.get("published_anchors")}


# ------------------------------------------------------------------------------------------------ scoring
def score_file(pred_path, board_spec, seeds=(0, 1, 2, 3, 4), full_panel=False, verbose=True, _stages=None):
    """Score one prediction on a board over seeds.  Returns raw metrics per seed, mean/sd, per-seed skill with
    the seed's own local anchors (primary), skill with the mean local anchors, skill with published anchors if
    the board has them, and headline mean/sd for each anchor set."""
    spec = resolve_board(board_spec); task = spec["task"]; bid = board_id(spec); weights = spec["weights"]
    sha = sha256_file(pred_path)
    anchors = make_anchors(spec, seeds, full_panel=False, verbose=verbose, _stages=_stages)
    per_seed_anch = {p["seed"]: p["anchors"] for p in anchors["per_seed"]}
    genes = read_genes(spec["panel_genes_path"]) if spec.get("panel_genes_path") else None
    pred = None; raws = {}; timing = {}
    for s in seeds:
        cpath = CACHE / "scores" / f"{sha}_{bid}_{s}.json"
        if W.cached(cpath).exists():
            rec = json.load(open(W.cached(cpath)))
            if rec.get("full_panel", False) or not full_panel:
                raws[s] = rec["raw"]; timing[s] = rec.get("wall_s"); continue
        t0 = time.time()
        if pred is None:
            pred = load_h5ad(pred_path, NEED_COORDS[task], genes); pred_X = dense32(pred["X"])
        bs = BoardSeed(spec, s, _stages)
        raw = raw_metrics(bs, pred_X, pred["C"], full_panel=full_panel)
        rec = {"pred_sha256": sha, "pred_path": str(pred_path), "board": bid, "seed": s, "task": task,
               "veckit_commit": VECKIT_COMMIT, "full_panel": full_panel, "emulation": bs.describe(),
               "raw": raw, "wall_s": round(time.time() - t0, 1)}
        W.out(cpath).parent.mkdir(parents=True, exist_ok=True); json.dump(rec, open(W.out(cpath), "w"), indent=1)
        raws[s] = raw; timing[s] = rec["wall_s"]
        if verbose: print(f"[score] {os.path.basename(pred_path)} {bid} seed {s}: {rec['wall_s']} s", file=sys.stderr)
    # summaries
    keys = [k for k in raws[seeds[0]] if not k.startswith("_")]
    raw_mean = {}
    for k in keys:
        v = [raws[s][k] for s in seeds if raws[s].get(k) is not None]
        raw_mean[k] = {"mean": float(np.mean(v)) if v else None, "sd": float(np.std(v, ddof=1)) if len(v) > 1 else 0.0, "n": len(v)}
    sk_local = {s: skills_and_headline(raws[s], per_seed_anch[s], weights) for s in seeds}
    sk_meanA = {s: skills_and_headline(raws[s], anchors["mean"], weights) for s in seeds}
    res = {"pred_path": str(pred_path), "pred_sha256": sha, "board": bid, "task": task, "seeds": list(seeds),
           "weights": weights, "veckit_commit": VECKIT_COMMIT, "raw_per_seed": raws, "raw_summary": raw_mean,
           "skill_local_per_seed": sk_local, "skill_meananchor_per_seed": sk_meanA,
           "headline_local": _ms([sk_local[s]["headline"] for s in seeds]),
           "headline_meananchor": _ms([sk_meanA[s]["headline"] for s in seeds]),
           "skill_local_mean": {k: float(np.mean([sk_local[s][k] for s in seeds])) for k in weights},
           "wall_s_per_seed": timing}
    if spec.get("published_anchors"):
        pa = spec["published_anchors"]
        sk_pub = {s: skills_and_headline(raws[s], pa, weights) for s in seeds}
        res["skill_published_per_seed"] = sk_pub
        res["headline_published"] = _ms([sk_pub[s]["headline"] for s in seeds])
    return res


def _ms(v):
    v = [float(x) for x in v]
    return {"mean": float(np.mean(v)), "sd": float(np.std(v, ddof=1)) if len(v) > 1 else 0.0, "values": v}


# ------------------------------------------------------------------------------------------------ verification
def verify_against_veckit(pred_path, board_spec, seed=0, full_panel=True):
    """Run the pinned metrics_v2.score_taskN_v2 verbatim on the same emulated arrays and compare every
    shared key with raw_metrics(). Returns (ours, veckit, max_abs_diff_per_key)."""
    spec = resolve_board(board_spec); task = spec["task"]
    genes = read_genes(spec["panel_genes_path"]) if spec.get("panel_genes_path") else None
    bs = BoardSeed(spec, seed)
    pred = load_h5ad(pred_path, NEED_COORDS[task], genes); pX = dense32(pred["X"])
    ours = raw_metrics(bs, pX, pred["C"], full_panel=full_panel)
    metrics, v2 = task_metrics(task)
    probe = bs.probe() if full_panel else metrics.train_frozen_probe(bs.true_X, bs.true_ct)
    if task == "T1":
        theirs = v2.score_task1_v2(pX, pred["ct"], bs.true_X, bs.true_ct, bs.ref_X, probe=probe, seed=seed)
    elif task == "T2":
        theirs = v2.score_task2_v2(pX, pred["C"], pred["ct"], bs.true_X, bs.true_C, bs.true_ct, bs.ref_X, probe=probe, seed=seed)
    else:
        theirs = v2.score_task3_v2(pX, pred["C"], pred["ct"], bs.true_X, bs.true_C, bs.true_ct, bs.ref_X, probe=probe, seed=seed)
    diffs = {}
    for k in theirs:
        if k in ours:
            a, b = ours[k], theirs[k]
            diffs[k] = (0.0 if a is None and b is None else (float("inf") if (a is None) != (b is None) else abs(float(a) - float(b))))
    return ours, theirs, diffs


# ------------------------------------------------------------------------------------------------ CLI
def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    a = sub.add_parser("anchors"); a.add_argument("--board", required=True); a.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    a.add_argument("--json")
    s = sub.add_parser("score"); s.add_argument("--board", required=True); s.add_argument("--pred", required=True)
    s.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4]); s.add_argument("--full-panel", action="store_true"); s.add_argument("--json")
    v = sub.add_parser("verify"); v.add_argument("--board", required=True); v.add_argument("--pred", required=True); v.add_argument("--seed", type=int, default=0)
    sub.add_parser("boards")
    args = ap.parse_args(argv)
    if args.cmd == "boards":
        print(json.dumps(load_board_registry(), indent=1)); return
    if args.cmd == "anchors":
        res = make_anchors(args.board, tuple(args.seeds))
        txt = json.dumps({"board": res["board"], "task": res["task"], "mean": res["mean"]}, indent=1); print(txt)
        if args.json: Path(W.mkparent(args.json)).write_text(json.dumps(res, indent=1))
        return
    if args.cmd == "score":
        res = score_file(args.pred, args.board, tuple(args.seeds), full_panel=args.full_panel)
        brief = {k: res[k] for k in ("pred_sha256", "board", "headline_local", "headline_meananchor", "skill_local_mean", "raw_summary")}
        if "headline_published" in res: brief["headline_published"] = res["headline_published"]
        print(json.dumps(brief, indent=1))
        if args.json: Path(W.mkparent(args.json)).write_text(json.dumps(res, indent=1))
        return
    if args.cmd == "verify":
        ours, theirs, diffs = verify_against_veckit(args.pred, args.board, args.seed)
        print(json.dumps({"ours": ours, "veckit": theirs, "abs_diff": diffs}, indent=1))


if __name__ == "__main__":
    main()
