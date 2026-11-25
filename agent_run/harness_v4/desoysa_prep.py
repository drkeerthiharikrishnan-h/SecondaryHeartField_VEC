"""de Soysa et al. 2019 (Nature 572:120), GEO GSE126128, WT cardiac 10x: stage check, then conversion.

Step 1 reads ONLY the header (cell barcodes) and records the stage / genotype evidence in the governance
manifest. Step 2 converts the dense CSV (genes x cells) to a sparse h5ad of WT cells at E7.75, E8.25, E9.25,
all <= E9.5 and therefore outside T1's protected window (E9.5, E13.5].

    uv run python -I harness_v3/desoysa_prep.py header | convert
"""
from __future__ import annotations

import collections
import gzip
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "external/desoysa2019/raw/GSE126128_AllTimePoints_WT_10X.csv.gz"
OUT = ROOT / "external/desoysa2019/desoysa_WT.h5ad"
MAN = ROOT / "external/acquisition_manifest.json"


# GEO GSE126128 series matrices (GPL21103, GPL19057): in supplementary file #1 (AllTimePoints_WT_10X), 10x
# gem groups 1-5 = E775_WT1-5 (cardiac crescent), 6-7 = E825_WT1-2 (heart tube + SHF), 8-9 = E925_WT1-2 (looped
# heart, SHF, pharyngeal arches); all genotype Wild-Type. The gem group is the barcode suffix "-N".
GEM_STAGE = {1: "E7.75", 2: "E7.75", 3: "E7.75", 4: "E7.75", 5: "E7.75", 6: "E8.25", 7: "E8.25", 8: "E9.25", 9: "E9.25"}


def stage_of(barcode):
    m = re.search(r"-(\d+)$", barcode)
    return GEM_STAGE.get(int(m.group(1))) if m else None


def header():
    with gzip.open(RAW, "rt") as f:
        cols = f.readline().rstrip("\n").split(",")
    cells = [c.strip('"') for c in cols[1:]]
    st = collections.Counter(stage_of(c) for c in cells)
    tags = collections.Counter(re.sub(r"[ACGT]{8,}", "", c)[:20] for c in cells)
    print("n_cells", len(cells), "stages", dict(st), "examples", cells[:3], "tags", tags.most_common(12))
    return cells, st


def convert():
    import anndata as ad
    import numpy as np
    import pandas as pd
    from scipy import sparse
    cells, st = header()
    stages = [stage_of(c) for c in cells]
    assert set(stages) <= {"E7.75", "E8.25", "E9.25"}, f"unexpected stages {set(stages)}"
    genes, rows = [], []
    with gzip.open(RAW, "rt") as f:
        f.readline()
        for line in f:
            g, *v = line.rstrip("\n").split(",")
            genes.append(g.strip('"'))
            rows.append(sparse.csr_matrix(np.asarray(v, dtype=np.float32)))
    X = sparse.vstack(rows).T.tocsr()
    X.eliminate_zeros()
    # the GEO file holds Seurat LogNormalize values ln(1 + 1e4 * count / library); recover integer counts per cell:
    # the smallest nonzero value in a cell is one count (same exact inversion as for the released T1 stages)
    ex = np.expm1(X.data.astype(np.float64))
    row = np.repeat(np.arange(X.shape[0]), np.diff(X.indptr))
    mn = np.full(X.shape[0], np.inf); np.minimum.at(mn, row, ex)
    cnt = np.rint(ex / mn[row]).astype(np.float32); cnt[cnt < 1] = 1
    X = sparse.csr_matrix((cnt, X.indices, X.indptr), shape=X.shape)
    lib = np.asarray(X.sum(1)).ravel()
    print("recovered counts: median library", float(np.median(lib)), "max count", float(cnt.max()))
    a = ad.AnnData(X=X, obs=pd.DataFrame({"stage": stages}, index=cells), var=pd.DataFrame(index=genes))
    a.var_names_make_unique()
    a.write_h5ad(OUT)
    man = json.loads(MAN.read_text())
    man.setdefault("additional_sources", []).append({
        "source": "de Soysa TN et al. 2019 Nature 572:120, GEO GSE126128 (GSE126128_AllTimePoints_WT_10X.csv.gz)",
        "stages_kept": dict(collections.Counter(stages)), "genotype": "wild type only (file contains WT cells)",
        "rule": "all stages <= E9.5: outside the T1 protected window (E9.5, E13.5]; used for test boards and DE-predictor weights only",
        "stage_evidence": "barcode gem-group suffix mapped to GEO samples E775_WT1-5, E825_WT1-2, E925_WT1-2 (series matrices GPL21103/GPL19057), checked from the header before any expression was read"})
    MAN.write_text(json.dumps(man, indent=1))
    print(a)


if __name__ == "__main__":
    {"header": header, "convert": convert}[sys.argv[1]]()
