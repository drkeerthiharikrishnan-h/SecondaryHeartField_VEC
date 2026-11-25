"""Task 2 (3D MERFISH) with the T1 donor-emission core: every emitted cell is a real cell with its own measured
3D position, so local spatial organisation is inherited rather than synthesised.

  extrap  E9.5 heart donors -> E10.5: within-type continuation of the E8.75 -> E9.5 change in count space
          (c, as validated on T1) and an isotropic growth scale s on coordinates.
  interp  scaffold = one bracketing stage (positions kept); a time-weighted fraction of its cells takes the
          expression of a matched cell from the other bracket (k-NN in a shared expression PCA), and the cloud
          is resized log-linearly in time between the two brackets' RMS radii.

    uv run python harness_t2/t2.py build        # build + pre-register the round (no upload)
    uv run python harness_t2/t2.py submit       # upload the pre-registered round ONCE, attach evidence, poll
    uv run python harness_t2/t2.py report       # print the round's results

Operator instruction (hard-coded): a run submits ONE round, then stops and reports.
"""
from __future__ import annotations

import datetime as dt
import json
import sys
import tarfile
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "harness_v4"))

import anndata as ad
import numpy as np
import pandas as pd
from scipy import sparse

from vec import board
from vec.io import sha256

DATA = ROOT / "data_t2"
LOGS = ROOT / "logs_t2v2"
OUT = ROOT / "submissions_t2v2"
EVID = ROOT / "evidence_t2v2"
HARD_MAX_ROUNDS = 1
IDENT = {"model": "Shared heart donor-transport v3 (T2)", "framework": "Claude Code", "agent_model": "claude-opus-5-5",
         "architecture": "Real-cell donor transport with lineage-family composition and emergent-state tilts"}
BOARDS = {"heart_extrap": ("heart", "extrap", "T2__heart__val_extrap"),
          "heart_interp": ("heart", "interp", "T2__heart__val_interp"),
          "embryo_interp": ("embryo", "interp", "T2__embryo__val_interp")}

# one pre-registered round (8 = the P2 daily T2 quota across its three boards)
ROUND_V1_UNUSED = [
    {"id": "HX1", "board": "heart_extrap", "kind": "extrap", "c": 0.0, "s": 1.2},
    {"id": "HX2", "board": "heart_extrap", "kind": "extrap", "c": 1.5, "s": 1.2},
    {"id": "HX3", "board": "heart_extrap", "kind": "extrap", "c": 1.5, "s": 1.4},
    {"id": "HI1", "board": "heart_interp", "kind": "interp", "early": "E8.25_late", "late": "E8.75", "w": 0.5, "scaffold": "late", "swap": 1.0},
    {"id": "HI2", "board": "heart_interp", "kind": "interp", "early": "E8.25_late", "late": "E8.75", "w": 0.5, "scaffold": "early", "swap": 1.0},
    {"id": "HI3", "board": "heart_interp", "kind": "interp", "early": "E8.25_late", "late": "E8.75", "w": 0.5, "scaffold": "late", "swap": 0.0},
    {"id": "EI1", "board": "embryo_interp", "kind": "interp", "early": "E7.25", "late": "E8.0", "w": 1 / 3, "scaffold": "early", "swap": 1.0},
    {"id": "EI2", "board": "embryo_interp", "kind": "interp", "early": "E7.25", "late": "E8.0", "w": 1 / 3, "scaffold": "late", "swap": 1.0},
]


# round 2 (operator-reviewed): lessons from T2 round 1 plus the shared heart vocabulary
ROUND = [
    {"id": "HI4", "board": "heart_interp", "kind": "interp", "early": "E8.25_late", "late": "E8.75", "w": 0.5, "scaffold": "early", "swap": 1.4},
    {"id": "HI5", "board": "heart_interp", "kind": "interp", "early": "E8.25_late", "late": "E8.75", "w": 0.5, "scaffold": "early", "swap": 1.7},
    {"id": "HI6", "board": "heart_interp", "kind": "interp", "early": "E8.25_late", "late": "E8.75", "w": 0.5, "scaffold": "early", "swap": 1.4, "c": 1.0},
    {"id": "EI3", "board": "embryo_interp", "kind": "interp", "early": "E7.25", "late": "E8.0", "w": 1 / 3, "scaffold": "early", "swap": 1.5},
    {"id": "EI4", "board": "embryo_interp", "kind": "interp", "early": "E7.25", "late": "E8.0", "w": 1 / 3, "scaffold": "early", "swap": 2.0},
    {"id": "HX4", "board": "heart_extrap", "kind": "extrap", "c": 1.5, "s": 1.6},
    {"id": "HX5", "board": "heart_extrap", "kind": "extrap", "c": 1.5, "s": 1.4, "phi": 0.3},
    {"id": "HX6", "board": "heart_extrap", "kind": "extrap", "c": 1.5, "s": 1.4, "m_sp": 1.0},
]
# swap is relative to the time weight: fraction of scaffold cells swapped = min(1, frac * swap); for the
# E8.25 scaffold (frac 0.5) swap 1.4 -> 70 %, 1.7 -> 85 %; for E7.25 (frac 1/3) 1.5 -> 50 %, 2.0 -> 67 %.

# Feng 2022 late cell types -> MERFISH heart states they mature from (late direction shared with T1)
LATE_MAP_MERFISH = {
    "regular ventricular cardiac myocyte": ["V-CM", "OFT-CM"], "regular atrial cardiac myocyte": ["A-CM"],
    "myocyte of sinoatrial node": ["SV-CM"], "endocardial cell": ["Chamber-Endo", "Cush-EndoMT-Endo"],
    "valve endothelial cell": ["Cush-EndoMT-Endo"], "blood vessel endothelial cell": ["BEC", "early-VEC"],
    "endothelial cell of artery": ["Great Artery Endoth"], "mesothelial cell of epicardium": ["Proepi"],
}


def late_shift(e95, genes, phi):
    """Platform-corrected E9.5 -> E14.5 per-state direction on the MERFISH panel (one vote per lineage)."""
    from vec.states import MERFISH_FAMILY
    L = ad.read_h5ad(ROOT / "external/feng2022_heart_E14.5-E18.5.h5ad")
    L = L[L.obs["donor_stage"] == "E14.5"]
    pos = {g: i for i, g in enumerate(L.var_names)}
    cols = np.array([pos.get(g, -1) for g in genes]); have = cols >= 0
    XL = lognorm(sparse.csr_matrix(L.X)[:, np.where(have, cols, 0)]); X9 = lognorm(e95["C"])
    raw = {}
    for lt, sts in LATE_MAP_MERFISH.items():
        sl = (L.obs["cell_type"].astype(str) == lt).to_numpy()
        if sl.sum() < 50: continue
        mL = np.asarray(XL[sl].mean(0)).ravel()
        for t in sts:
            s9 = e95["ct"] == t
            if s9.sum() < 30: continue
            raw.setdefault(t, []).append(np.where(have, mL - np.asarray(X9[s9].mean(0)).ravel(), np.nan))
    R = {t: np.nanmean(np.vstack(v), 0) for t, v in raw.items()}
    fam = {}
    for t, v in R.items(): fam.setdefault(MERFISH_FAMILY.get(t, t), []).append(v)
    platform = np.nanmedian(np.vstack([np.nanmean(np.vstack(v), 0) for v in fam.values()]), 0)
    return {t: np.nan_to_num(np.clip(v - platform, -2, 2)) * phi for t, v in R.items()}


def ladder_weights(e875, e95, ct, m_sp):
    from vec.states import MERFISH_FAMILY
    f = lambda d: pd.Series(d["ct"]).map(MERFISH_FAMILY).dropna().value_counts(normalize=True)
    a, b = f(e875), f(e95); fams = a.index.intersection(b.index)
    lr = np.log((b[fams] / b[fams].sum()) / (a[fams] / a[fams].sum())) / 0.75        # per day
    fam = pd.Series(ct).map(MERFISH_FAMILY)
    return np.exp(m_sp * fam.map(lr).fillna(0.0).to_numpy())


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def log(event, **kw):
    LOGS.mkdir(exist_ok=True)
    with open(LOGS / "trajectory.jsonl", "a") as f:
        f.write(json.dumps({"t": now(), "event": event, **kw}, default=str) + "\n")
    print(f"[{now()}] {event} {json.dumps(kw, default=str)[:300]}", flush=True)


def panel(name):
    return [g for g in (ROOT / "docs" / f"{name}.genes.txt").read_text().split("\n") if g]


def load(stage, genes):
    a = ad.read_h5ad(DATA / f"{stage}.h5ad")
    a = a[:, genes].copy()
    C = sparse.csr_matrix(a.layers["counts"]).astype(np.float64)
    return {"C": C, "ct": a.obs["celltype"].astype(str).to_numpy(),
            "xyz": np.asarray(a.obsm["spatial_3D"], float)[:, :3], "n": a.n_obs}


def rms(xyz):
    X = xyz - xyz.mean(0)
    return float(np.sqrt((X ** 2).sum(1).mean()))


def lognorm(C):
    C = sparse.csr_matrix(C, dtype=np.float64)
    rs = np.asarray(C.sum(1)).ravel(); rs[rs == 0] = 1
    X = C.multiply(1e4 / rs[:, None]).tocsr(); X.data = np.log1p(X.data)
    return X.astype(np.float32)


def type_shift(src, dst, c, mask=None):
    """Per-type log-mean change src -> dst (same label), shrunk by expression, as in T1."""
    Xs, Xd = lognorm(src["C"]), lognorm(dst["C"])
    out = {}
    for t in np.unique(dst["ct"]):
        a, b = dst["ct"] == t, src["ct"] == t
        if a.sum() < 30 or b.sum() < 30: continue
        ma = np.asarray(Xd[a].mean(0)).ravel(); mb = np.asarray(Xs[b].mean(0)).ravel()
        shrink = np.clip(np.maximum(ma, mb) / 0.1, 0, 1)
        out[t] = np.clip((ma - mb) * shrink, -1, 1) * c
    return out


def apply_shift(C, ct, shifts, rng):
    C = C.tocsr().copy()
    rows = np.repeat(np.arange(C.shape[0]), np.diff(C.indptr))
    fac = np.ones(C.data.shape[0])
    for t, d in shifts.items():
        sel = ct[rows] == t
        if sel.any(): fac[sel] = np.exp(d[C.indices[sel]])
    down = fac < 1
    new = C.data.copy()
    new[down] = rng.binomial(C.data[down].astype(np.int64), fac[down])
    new[~down] = C.data[~down] + rng.poisson(C.data[~down] * (fac[~down] - 1))
    C.data = new; C.eliminate_zeros()
    return C


def build_one(spec, cache, seed=0):
    rng = np.random.default_rng(seed)
    setting, mode, pname = BOARDS[spec["board"]]
    genes = panel(pname)
    get = lambda s: cache.setdefault((s, pname), load(s, genes))
    if spec["kind"] == "extrap":
        e875, e95 = get("E8.75"), get("E9.5")
        n = int(round(0.1 * e95["n"]))                       # the scorer's own 10% working copy of a stage
        if spec.get("m_sp"):
            p = ladder_weights(e875, e95, e95["ct"], spec["m_sp"]); p /= p.sum()
            idx = rng.choice(e95["n"], n, replace=True, p=p)
        else:
            idx = rng.choice(e95["n"], n, replace=False)
        C = e95["C"][idx]; ct = e95["ct"][idx]
        shifts = type_shift(e875, e95, spec["c"]) if spec["c"] else {}
        if spec.get("phi"):
            for t, d in late_shift(e95, genes, spec["phi"]).items():
                shifts[t] = shifts.get(t, 0) + d
        if shifts: C = apply_shift(C, ct, shifts, rng)
        xyz = e95["xyz"][idx] * spec["s"]
    else:
        E, L = get(spec["early"]), get(spec["late"])
        w = spec["w"]
        scaf, other, frac = (L, E, 1 - w) if spec["scaffold"] == "late" else (E, L, w)
        n = min(int(round(0.1 * scaf["n"])), 5000)
        n = max(n, 1000 if setting == "heart" else 600)
        idx = rng.choice(scaf["n"], n, replace=False)
        C = scaf["C"][idx].tocsr(); ct = scaf["ct"][idx]
        if spec["swap"]:
            from sklearn.decomposition import TruncatedSVD
            from sklearn.neighbors import NearestNeighbors
            Xs, Xo = lognorm(scaf["C"][idx]), lognorm(other["C"])
            svd = TruncatedSVD(30, random_state=0).fit(sparse.vstack([Xs, Xo]))
            nn = NearestNeighbors(n_neighbors=10).fit(svd.transform(Xo))
            swap = np.where(rng.random(n) < min(1.0, frac * spec["swap"]))[0]
            _, nb = nn.kneighbors(svd.transform(Xs[swap]))
            pick = nb[np.arange(len(swap)), rng.integers(0, 10, len(swap))]
            rowsel = np.arange(n); rowsel[swap] = n + np.arange(len(swap))
            C = sparse.vstack([C, other["C"][pick]]).tocsr()[rowsel]
            ct = ct.copy(); ct[swap] = other["ct"][pick]
            if spec.get("c"):
                # move the cells that kept scaffold expression part of the way toward the other bracket
                keep_i = np.setdiff1d(np.arange(n), swap)
                src, dst = (scaf, other)
                sh = type_shift(src, dst, spec["c"] * frac)
                C = C.tolil(); C[keep_i] = apply_shift(C.tocsr()[keep_i], ct[keep_i], sh, rng); C = C.tocsr()
        # log-linear size in time between the brackets, applied to the scaffold's own geometry
        target = np.exp((1 - w) * np.log(rms(E["xyz"])) + w * np.log(rms(L["xyz"])))
        xyz = scaf["xyz"][idx] * (target / rms(scaf["xyz"][idx]))
    keep = np.asarray(C.sum(1)).ravel() > 0
    X = lognorm(C[keep]); xyz = xyz[keep]
    a = ad.AnnData(X=X, obs=pd.DataFrame(index=[f"c{i}" for i in range(X.shape[0])]), var=pd.DataFrame(index=genes))
    a.obsm["spatial_3D"] = xyz.astype(np.float32)
    path = OUT / f"{spec['id']}.h5ad"; OUT.mkdir(exist_ok=True); a.write_h5ad(path)
    return {"file": str(path), "sha256": sha256(path), "n_cells": int(X.shape[0]), "rms": round(rms(xyz), 1)}


def build():
    st_path = LOGS / "state.json"
    if st_path.exists(): print("round already built"); return
    cache = {}; st = {"round": 1, "candidates": []}
    for spec in ROUND:
        info = build_one(spec, cache)
        st["candidates"].append({**spec, **info, "status": "built"})
        log("BUILT", **{**spec, **info})
    with open(LOGS / "preregistration.jsonl", "a") as f:
        f.write(json.dumps({"t": now(), "round": 1, "candidates": [{k: c[k] for k in ("id", "board", "sha256")} for c in st["candidates"]],
                            "rule": "T2 round 2 (operator-reviewed): per board, the selected file is the candidate with the best board headline; one round only"}) + "\n")
    st_path.write_text(json.dumps(st, indent=1))


def build_evidence():
    EVID.mkdir(exist_ok=True)
    import re
    em = re.compile(r"[A-Za-z0-9._%+-]+@gmail\.com")
    traj = EVID / "trajectory.tar.xz"
    tmp = EVID / "transcripts"; tmp.mkdir(exist_ok=True)
    for d in sorted((Path.home() / ".claude/projects").glob("-Users-keerthi-Desktop-Virtual-Embryo-Challenge*")):
        for p in d.rglob("*.jsonl"):
            (tmp / f"{d.name}__{'__'.join(p.relative_to(d).parts)}").write_text(em.sub("<redacted-email>", p.read_text()))
    with tarfile.open(traj, "w:xz") as tf:
        tf.add(tmp, arcname="trajectory/transcripts")
        for p in sorted(LOGS.glob("*")): tf.add(p, arcname=f"trajectory/{LOGS.name}/{p.name}")
        for p in [ROOT / "external/acquisition_manifest.json", ROOT / "DATA_SOURCES.md", ROOT / "method_summary.md"]:
            if p.exists(): tf.add(p, arcname=f"trajectory/governance/{p.name}")
    prompts = EVID / "prompts.zip"
    with zipfile.ZipFile(prompts, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted((ROOT / "prompts").glob("*")): z.write(p, f"prompts/{p.name}")
        for p in [ROOT / "DATA_SOURCES.md", ROOT / "method_summary.md"]:
            if p.exists(): z.write(p, p.name)
    harness = EVID / "harness.zip"
    with zipfile.ZipFile(harness, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(HERE.rglob("*.py")):
            z.write(p, str(p.relative_to(ROOT)))
    return {"trajectory": traj, "prompts": prompts, "harness": harness}


def submit():
    st = json.loads((LOGS / "state.json").read_text())
    if st.get("submitted_round"):
        raise SystemExit(f"round {st['submitted_round']} already submitted; HARD_MAX_ROUNDS = {HARD_MAX_ROUNDS}")
    for c in st["candidates"]:
        if c.get("sub_id"): continue
        setting, mode, _ = BOARDS[c["board"]]
        with open(c["file"], "rb") as f:
            r = board._req("POST", "/challenge/submissions",
                           headers=board._h({"Idempotency-Key": f"t2-r2-{c['id']}-{c['sha256'][:12]}"}),
                           data={"task": "T2", "setting": setting, "mode": mode, "model": IDENT["model"],
                                 "architecture": IDENT["architecture"], "agent_framework": IDENT["framework"],
                                 "agent_model": IDENT["agent_model"]},
                           files={"file": (Path(c["file"]).name, f, "application/octet-stream")})
        resp = board._safe(r)
        log("SUBMIT", id=c["id"], code=r.status_code, resp={k: resp.get(k) for k in ("id", "status", "bundle_key", "detail", "problems")})
        if r.status_code == 429: break
        if r.status_code >= 400 or not resp.get("id"):
            c["status"] = "rejected"; c["error"] = resp; continue
        c["sub_id"] = resp["id"]; c["status"] = "submitted"
        (LOGS / "state.json").write_text(json.dumps(st, indent=1))
        ev = build_evidence()
        for kind in ("trajectory", "prompts", "harness"):
            code, e = board.evidence(c["sub_id"], kind, ev[kind], note=f"T2 round 2 {c['id']}")
            log("EVIDENCE", id=c["id"], kind=kind, code=code)
    if all(c.get("sub_id") or c.get("status") == "rejected" for c in st["candidates"]):
        st["submitted_round"] = 1
    (LOGS / "state.json").write_text(json.dumps(st, indent=1))
    for c in st["candidates"]:
        if c.get("sub_id"):
            d = board.poll(c["sub_id"], every=30)
            c["status"] = d.get("status"); c["headline"] = d.get("headline"); c["metrics"] = d.get("metrics")
            c["reject_reason"] = d.get("reject_reason")
            log("SCORED", id=c["id"], status=c["status"], headline=c["headline"])
            (LOGS / "state.json").write_text(json.dumps(st, indent=1))


def report():
    st = json.loads((LOGS / "state.json").read_text())
    for c in st["candidates"]:
        print(c["id"], c["board"], {k: c.get(k) for k in ("c", "s", "scaffold", "swap")}, c.get("status"), c.get("headline"), c.get("metrics"), c.get("reject_reason"))


if __name__ == "__main__":
    {"build": build, "submit": submit, "report": report}[sys.argv[1]]()
