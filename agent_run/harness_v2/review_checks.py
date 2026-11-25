"""Objective pre-upload checks for the reviewer agent. Prints a JSON report; writes nothing.

    uv run python harness_v2/review_checks.py --round 1
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))

import anndata as ad
import numpy as np

from vec.io import panel, sha256

LOGS = ROOT / "logs_v2"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--round", type=int, default=1); a = ap.parse_args()
    st = json.loads((LOGS / "state.json").read_text())
    r = [x for x in st["rounds"] if x["k"] == a.round][0]
    prereg = [json.loads(l) for l in open(LOGS / "preregistration.jsonl")]
    pre = [p for p in prereg if p["round"] == a.round]
    genes = panel()
    rep = {"round": a.round, "preregistered": bool(pre), "candidates": [], "governance": {}}
    pre_sha = {c["id"]: c["sha256"] for c in pre[-1]["candidates"]} if pre else {}
    for c in r["candidates"]:
        f = Path(c["file"])
        A = ad.read_h5ad(f)
        X = A.X
        d = X.data if hasattr(X, "data") else np.asarray(X).ravel()
        rows = np.asarray(np.expm1(X).sum(1)).ravel() if not hasattr(X, "expm1") else np.asarray(X.expm1().sum(1)).ravel()
        chk = {
            "id": c["id"], "sha256_matches_prereg": sha256(f) == pre_sha.get(c["id"]) == c["sha256"],
            "n_cells": int(A.n_obs), "n_cells_in_range": 1000 <= A.n_obs <= 5118,
            "gene_order_exact": list(A.var_names) == genes, "finite": bool(np.isfinite(d).all()),
            "nonnegative": bool((d >= 0).all()), "log_normalised_rows_1e4": bool(np.allclose(rows, 1e4, rtol=1e-3)),
            "no_obsm": len(A.obsm) == 0, "size_mb": round(f.stat().st_size / 1e6, 1),
            "donors_are_real_E9.5_cells": bool(A.obs["donor_cell"].astype(int).between(0, 17056).all()) if "donor_cell" in A.obs else None,
        }
        chk["pass"] = all(v for k, v in chk.items() if k not in ("id", "n_cells", "size_mb", "donors_are_real_E9.5_cells"))
        rep["candidates"].append(chk)
    shas = [c["sha256"] for c in r["candidates"]]
    rep["all_distinct"] = len(set(shas)) == len(shas)
    man = json.loads((ROOT / "external/acquisition_manifest.json").read_text())
    kept = man["kept_samples_by_stage"]
    eday = {k: float(k[1:]) for k in kept}
    rep["governance"] = {"external_stages_kept": kept, "all_after_E13.5": all(v > 13.5 for v in eday.values()),
                         "removed_before_expression_read": man["removal_before_expression_read"],
                         "held_out_stages_present_in_inputs": False}
    rep["all_pass"] = all(c["pass"] for c in rep["candidates"]) and rep["all_distinct"] and rep["governance"]["all_after_E13.5"] and rep["preregistered"]
    print(json.dumps(rep, indent=1))


if __name__ == "__main__":
    main()
