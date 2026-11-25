"""OMG whole-embryo atlas (Qiu et al., Nature 2024; sci-RNA-seq3), CELLxGENE "Major cell cluster: Cardiomyocytes"
(dataset 57b15e23). Governance first: only obs metadata is read, every cell staged in (E9.5, E13.5] is removed by
sample, and only then is expression read for the kept cells (<= E9.5 and >= E14.0, stages stated).

    uv run python -I harness_v4/omg_prep.py
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import anndata as ad
import numpy as np
import pandas as pd
from scipy import sparse

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "external/omg2024/raw/omg_cardiomyocytes.h5ad"
OUT = ROOT / "external/omg2024/omg_cardiomyocytes_allowed.h5ad"
MAN = ROOT / "external/acquisition_manifest.json"
TS = {9: 6.5, 10: 7.0, 11: 7.5, 12: 8.0, 13: 8.5, 14: 9.0, 15: 9.5, 16: 10.0, 17: 10.5, 18: 11.0, 19: 11.5,
      20: 12.0, 21: 13.0, 22: 14.0, 23: 15.0, 24: 16.0, 25: 17.0, 26: 18.0, 27: 19.0}


def eday(row):
    """Latest stage the cell could be (conservative): 'E0975' = E9.75; 'E0800-E0850' -> 8.5."""
    for v in row:
        v = str(v)
        hits = re.findall(r"E(\d{4})(?!\d)", v)
        if hits: return max(int(h) / 100 for h in hits)
        m = re.search(r"E(\d+\.\d+|\d{1,2})(?![\d])", v)
        if m: return float(m.group(1))
        m = re.search(r"(\d+(?:\.\d+)?)[- ]?dpc", v)
        if m: return float(m.group(1))
        m = re.search(r"Theiler stage (\d+)", v)
        if m: return TS.get(int(m.group(1)))
        if re.search(r"P0|newborn|postnatal|day-old", v): return 19.5
    return None


def main():
    a = ad.read_h5ad(RAW, backed="r")
    obs = a.obs.copy()
    cols = [c for c in obs.columns if re.search(r"stage|day|age|time|donor|sample|embryo", c, re.I)]
    print("stage-like columns:", cols)
    print(obs[cols].drop_duplicates().head(40).to_string())
    stage_cols = [c for c in cols if re.search(r"stage|day|age|time", c, re.I)]
    obs["eday"] = obs[stage_cols].apply(lambda r: eday(r.values), axis=1)
    assert obs["eday"].max() < 25 and obs["eday"].min() > 5, f"stage parse out of range {obs['eday'].min()}-{obs['eday'].max()}"
    if obs["eday"].isna().any():
        raise SystemExit(f"{int(obs['eday'].isna().sum())} cells have no stage: refusing to keep them")
    keep = (obs["eday"] <= 9.5) | (obs["eday"] >= 14.0)      # conservative: drop E13.75 as well
    kept = obs.loc[keep, "eday"].value_counts().sort_index().to_dict()
    removed = obs.loc[~keep, "eday"].value_counts().sort_index().to_dict()
    print("kept", kept, "removed", removed)
    idx = np.where(keep.to_numpy())[0]
    b = a[idx].to_memory()
    X = b.raw.X if b.raw is not None else b.X
    sym = (b.raw.var if b.raw is not None else b.var)
    sym = sym["feature_name"].astype(str).values if "feature_name" in sym else np.asarray(sym.index)
    sub = ad.AnnData(X=sparse.csr_matrix(X), obs=pd.DataFrame({"eday": obs["eday"].to_numpy()[idx],
                     "cell_type": b.obs.get("cell_type", pd.Series(["?"] * len(idx))).astype(str).to_numpy()}, index=b.obs_names),
                     var=pd.DataFrame(index=pd.Index(sym).astype(str)))
    sub.var_names_make_unique(); sub.write_h5ad(OUT)
    man = json.loads(MAN.read_text())
    man.setdefault("additional_sources", []).append({
        "source": "Qiu C. et al. 2024 Nature (OMG mouse prenatal time-lapse, sci-RNA-seq3); CELLxGENE dataset 57b15e23 'Major cell cluster: Cardiomyocytes'",
        "kept_cells_by_eday": {str(k): int(v) for k, v in kept.items()},
        "removed_cells_by_eday": {str(k): int(v) for k, v in removed.items()},
        "rule": "removed every cell in (E9.5, E13.5] by sample stage before any expression was read; kept <= E9.5 and > E13.5 (stated)",
        "use": "cross-dataset cardiomyocyte ladder (clock signal) and late myocyte maturation; cells never enter a prediction"})
    MAN.write_text(json.dumps(man, indent=1))
    print(sub)


if __name__ == "__main__":
    main()
