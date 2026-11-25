"""Task 3 (Gata4 knockout at E8.75, 3D MERFISH) with the shared donor-transport core.

Donors are real wild-type E8.75 cells with their own 3D positions. The perturbation operator acts only in
Mesp1-lineage (mesodermal) states, as the conditional deletion does (Mesp1-Cre; Gata4 F/F; Gata6 F/+):
  * Gata4 is reduced toward zero and Gata6 halved in those states;
  * the response set is the genes that co-vary with Gata4 within wild-type states (E8.25, E8.75, E9.5; state
    means removed, so the co-variation is not cell identity), signed by that co-variation;
  * magnitude and sparsity are calibrated on the released Mab21l2 KO vs WT E9.5 template (how many panel genes
    a specific knockout moves, and by how much), never on its direction.
No Gata4/Gata6/beta-catenin mutant expression or phenotype data is used (held-out genotypes, Rules s10).

    uv run python harness_v3/t3.py build | submit | report
"""
from __future__ import annotations

import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import anndata as ad
import numpy as np
import pandas as pd
from scipy import sparse

import t2_v2 as t2
from vec import board
from vec.io import sha256
from vec.states import MERFISH_FAMILY

t2.LOGS = LOGS = ROOT / "logs_t3r2"
t2.EVID = ROOT / "evidence_t3r2"
OUT = ROOT / "submissions_t3r2"
HARD_MAX_ROUNDS = 1
PANEL = "T3__gata4"

MESO = {"V-CM", "IFT-CM", "Endo", "Intra-Endoth-1", "Intra-Endoth-2", "aPHM", "pPHM", "PAM-1", "PAM-2", "PAM-3",
        "PAM-4", "JCF", "Peri", "d-CSE", "V-CSE", "LPM", "ExEM-1", "ExEM-2", "HEM-Endoth", "Allantois"}
KO_FAMILY = {"vCM": "CM", "SV-CM": "CM", "OFT/RV-CM": "CM", "Endocardium": "ENDO", "Endothelium": "ENDO",
             "Pericardium": "PERI", "Proepicardium": "EPI", "DPM": "SHF", "LPM": "SHF", "Branchial Arch": "NCC",
             "Foregut": "ENDODERM", "Hepatocyte": "ENDODERM", "Surface Ectoderm": "ECTO", "Neural Tube": "ECTO"}

ROUND_R1_UNUSED = [
    {"id": "G1", "set": "covar", "mag": 1.0, "k": 50},
    {"id": "G2", "set": "covar", "mag": 0.5, "k": 50},
    {"id": "G3", "set": "covar", "mag": 2.0, "k": 50},
    {"id": "G4", "set": "lineage", "mag": 1.0, "k": 50},
    {"id": "G5", "set": "covar", "mag": 1.0, "k": 25},
    {"id": "G6", "set": "covar", "mag": 1.0, "k": 100},
    {"id": "G7", "set": "none", "mag": 0.0, "k": 0},
    {"id": "G8", "set": "covar", "mag": 1.0, "k": 50, "down_weight": 0.2},
]


# round 2: the released Mab21l2 KO proxy (harness_v3/proxy.py, proxy_results/t3.json) showed that genes
# co-varying with the knocked-out gene move OPPOSITE to it (compensation), and that composition-led ablation
# hurts; the Gata4 board's round 1 agreed (every "follow" candidate below floor). sign -1 = opposite.
ROUND = [
    {"id": "G9", "set": "covar", "mag": 1.0, "k": 50, "sign": -1},
    {"id": "G10", "set": "covar", "mag": 0.5, "k": 50, "sign": -1},
    {"id": "G11", "set": "covar", "mag": 2.0, "k": 50, "sign": -1},
    {"id": "G12", "set": "covar", "mag": 1.0, "k": 100, "sign": -1},
    {"id": "G13", "set": "covar", "mag": 1.0, "k": 25, "sign": -1},
    {"id": "G14", "set": "lineage", "mag": 1.0, "k": 50, "sign": -1},
    {"id": "G15", "set": "covar", "mag": 1.0, "k": 50, "sign": -1, "gata6": False},
    {"id": "G16", "set": "none", "mag": 0.0, "k": 0, "gata4_level": 0.3},
]


def template(genes):
    """Mab21l2 KO vs WT E9.5, per lineage family: fraction of panel genes moved and their |change| quantiles."""
    ko = ad.read_h5ad(ROOT / "data_t3/E9.5_mab21l2_ko.h5ad")[:, genes]
    wt = ad.read_h5ad(ROOT / "data_t2/E9.5.h5ad")[:, genes]
    Xk, Xw = t2.lognorm(sparse.csr_matrix(ko.layers["counts"])), t2.lognorm(sparse.csr_matrix(wt.layers["counts"]))
    fk = ko.obs["celltype"].astype(str).map(KO_FAMILY).to_numpy(); fw = wt.obs["celltype"].astype(str).map(MERFISH_FAMILY).to_numpy()
    d = []
    for f in ["CM", "ENDO", "PERI", "EPI", "SHF"]:
        a, b = fk == f, fw == f
        if a.sum() > 200 and b.sum() > 200:
            d.append(np.asarray(Xk[a].mean(0)).ravel() - np.asarray(Xw[b].mean(0)).ravel())
    D = np.abs(np.vstack(d))
    moved = D >= 0.25
    return {"frac_moved": float(moved.mean()), "q50": float(np.quantile(D[moved], 0.5)) if moved.any() else 0.25,
            "q90": float(np.quantile(D[moved], 0.9)) if moved.any() else 0.5}


def gata4_covariation(genes):
    """Mean within-state correlation of each gene with Gata4 across WT E8.25 / E8.75 / E9.5 (state means removed)."""
    gi = genes.index("Gata4")
    rs = []
    for s in ["E8.25_late", "E8.75", "E9.5"]:
        a = ad.read_h5ad(ROOT / f"data_t2/{s}.h5ad")[:, genes]
        X = np.asarray(t2.lognorm(sparse.csr_matrix(a.layers["counts"])).todense())
        ct = a.obs["celltype"].astype(str).to_numpy()
        Z = np.zeros_like(X); keep = np.zeros(len(ct), bool)
        for t in np.unique(ct):
            m = ct == t
            if m.sum() < 50 or X[m, gi].mean() < 0.2: continue       # Gata4-expressing states only
            Z[m] = X[m] - X[m].mean(0); keep |= m
        Z = Z[keep]
        sd = Z.std(0); sd[sd == 0] = 1
        r = (Z * Z[:, [gi]]).mean(0) / (sd * sd[gi])
        rs.append(r)
    r = np.mean(rs, 0); r[gi] = 0
    return r


def build_one(spec, wt, genes, tmpl, r, rng):
    n = int(round(0.1 * wt["n"]))
    ct = wt["ct"]; gi = genes.index("Gata4"); g6 = genes.index("Gata6")
    meso = np.isin(ct, list(MESO))
    X = t2.lognorm(wt["C"])
    g4 = np.asarray(X[:, gi].todense()).ravel()
    p = np.ones(wt["n"])
    if spec.get("down_weight"):
        hi = meso & (g4 > np.quantile(g4[meso], 0.75))
        p[hi] *= 1 - spec["down_weight"]
    p /= p.sum()
    idx = rng.choice(wt["n"], n, replace=False, p=p)
    C = wt["C"][idx]; cti = ct[idx]; mi = meso[idx]
    shifts = {}
    for t in np.unique(cti[mi]):
        d = np.zeros(len(genes))
        d[gi] = np.log(spec.get("gata4_level", 0.1))
        if spec.get("gata6", True): d[g6] = np.log(0.5)
        if spec["set"] != "none":
            top = np.argsort(-np.abs(r))[: spec["k"]]
            scale = spec["mag"] * tmpl["q90"] / max(np.abs(r[top]).max(), 1e-9)
            resp = np.zeros(len(genes)); resp[top] = -spec.get("sign", 1) * r[top] * scale   # sign +1: follow Gata4 down; -1: opposite
            if spec["set"] == "lineage":
                frac = np.asarray(X[ct == t][:, gi].mean()).item()
                resp *= min(1.0, frac / 1.0)                              # scale by the state's own Gata4 level
            d += resp
        shifts[t] = d
    sub_ct = cti.copy(); sub_ct[~mi] = "__non_meso__"
    C = t2.apply_shift(C, sub_ct, shifts, rng)
    keep = np.asarray(C.sum(1)).ravel() > 0
    a = ad.AnnData(X=t2.lognorm(C[keep]), obs=pd.DataFrame(index=[f"c{i}" for i in range(int(keep.sum()))]),
                   var=pd.DataFrame(index=genes))
    a.obsm["spatial_3D"] = wt["xyz"][idx][keep].astype(np.float32)
    OUT.mkdir(exist_ok=True); path = OUT / f"{spec['id']}.h5ad"; a.write_h5ad(path)
    return {"file": str(path), "sha256": sha256(path), "n_cells": int(keep.sum())}


def build():
    if (LOGS / "state.json").exists(): print("round already built"); return
    genes = t2.panel(PANEL)
    wt = t2.load("E8.75", genes)
    tmpl = template(genes); r = gata4_covariation(genes)
    top = np.argsort(-np.abs(r))[:20]
    t2.log("T3_TEMPLATE", **tmpl, top_covarying={genes[i]: round(float(r[i]), 3) for i in top})
    st = {"round": 1, "candidates": [], "template": tmpl}
    for spec in ROUND:
        info = build_one(spec, wt, genes, tmpl, r, np.random.default_rng(0))
        st["candidates"].append({**spec, "board": "gata4", **info, "status": "built"}); t2.log("BUILT", **spec, **info)
    with open(LOGS / "preregistration.jsonl", "a") as f:
        f.write(json.dumps({"t": t2.now(), "round": 1, "candidates": [{k: c[k] for k in ("id", "sha256")} for c in st["candidates"]],
                            "rule": "T3 round 2 (operator-reviewed): the selected file is the best board headline; one round only"}) + "\n")
    (LOGS / "state.json").write_text(json.dumps(st, indent=1))


def submit():
    st = json.loads((LOGS / "state.json").read_text())
    if st.get("submitted_round"): raise SystemExit("round already submitted; HARD_MAX_ROUNDS = 1")
    for c in st["candidates"]:
        if c.get("sub_id"): continue
        with open(c["file"], "rb") as f:
            rq = board._req("POST", "/challenge/submissions", headers=board._h({"Idempotency-Key": f"t3-r2-{c['id']}-{c['sha256'][:12]}"}),
                            data={"task": "T3", "target": "gata4", "model": "Shared heart donor-transport v3 (T3, round 2)",
                                  "architecture": t2.IDENT["architecture"], "agent_framework": t2.IDENT["framework"],
                                  "agent_model": t2.IDENT["agent_model"]},
                            files={"file": (Path(c["file"]).name, f, "application/octet-stream")})
        resp = board._safe(rq); t2.log("SUBMIT", id=c["id"], code=rq.status_code, resp={k: resp.get(k) for k in ("id", "status", "bundle_key", "detail")})
        if rq.status_code == 429: break
        if rq.status_code >= 400 or not resp.get("id"): c["status"] = "rejected"; c["error"] = resp; continue
        c["sub_id"] = resp["id"]; (LOGS / "state.json").write_text(json.dumps(st, indent=1))
        ev = t2.build_evidence()
        for kind in ("trajectory", "prompts", "harness"):
            code, _ = board.evidence(c["sub_id"], kind, ev[kind], note=f"T3 round 2 {c['id']}"); t2.log("EVIDENCE", id=c["id"], kind=kind, code=code)
    if all(c.get("sub_id") or c.get("status") == "rejected" for c in st["candidates"]):
        st["submitted_round"] = 1; (LOGS / "state.json").write_text(json.dumps(st, indent=1))
    for c in st["candidates"]:
        if c.get("sub_id"):
            d = board.poll(c["sub_id"], every=30)
            c.update(status=d.get("status"), headline=d.get("headline"), metrics=d.get("metrics"), reject_reason=d.get("reject_reason"))
            t2.log("SCORED", id=c["id"], status=c["status"], headline=c["headline"]); (LOGS / "state.json").write_text(json.dumps(st, indent=1))


def report():
    st = json.loads((LOGS / "state.json").read_text())
    for c in st["candidates"]:
        print(c["id"], {k: c.get(k) for k in ("set", "mag", "k", "down_weight")}, c.get("status"), c.get("headline"), c.get("metrics"))


if __name__ == "__main__":
    {"build": build, "submit": submit, "report": report}[sys.argv[1]]()
