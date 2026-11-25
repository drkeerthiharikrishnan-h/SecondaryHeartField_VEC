"""build_wang_subset -- harmonise the two registered GSE294340 CONTROL samples (E14.5 ventricle, 10x 3' v3.1).

Steps: preflight on the raw files -> read MTX -> QC as the authors (200-7000 genes, mito <= 20%) -> map genes to the T1
panel by symbol -> Leiden clusters on log CP10K -> lineage label per cluster from canonical marker scores (documented
below) -> write ext_raw/wang2026_E145_ctrl_panel.h5ad (counts, panel genes only). The subset is then registered.
Labels (canonical markers; family mapping as model.ENDPOINT_MAP / late.M1_COUNTERPART):
  ventricular CM: Tnnt2 Myl2 Myh7 Actc1 | endocardial/endothelial: Pecam1 Cdh5 Kdr Npr3 | fibroblast: Col1a1 Pdgfra Tcf21 Dcn
  epicardium: Upk3b Msln Wt1 | mural: Rgs5 Pdgfrb Kcnj8 Acta2 | valve mesenchyme: Postn Sox9 Twist1 | blood: Hba-a1 Hbb-bs
  immune: Ptprc Fcgr1 C1qa
"""
import os, sys, json, gzip
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, pandas as pd, scipy.sparse as sp, scipy.io as sio, anndata as ad, scanpy as sc
import data6, model

RAW = os.path.join(HERE, "..", "ext_raw", "GSE294340")
SAMPLES = ["GSM8902707_CT1", "GSM8902708_CT2"]
MARK = {"regular ventricular cardiac myocyte": ["Tnnt2", "Myl2", "Myh7", "Actc1"],
        "endocardial cell": ["Pecam1", "Cdh5", "Kdr", "Npr3"],
        "fibroblast of cardiac tissue": ["Col1a1", "Pdgfra", "Tcf21", "Dcn"],
        "mesothelial cell of epicardium": ["Upk3b", "Msln", "Wt1"],
        "pericyte": ["Rgs5", "Pdgfrb", "Kcnj8", "Acta2"],
        "valve interstitial cell": ["Postn", "Sox9", "Twist1"],
        "erythrocyte": ["Hba-a1", "Hbb-bs", "Hbb-bt"],
        "macrophage": ["Ptprc", "Fcgr1", "C1qa"]}


def main():
    files = [os.path.join(RAW, f"{s}.{x}") for s in SAMPLES for x in ("matrix.mtx.gz", "features.tsv.gz", "barcodes.tsv.gz")]
    assert model.preflight(files)["verdict"] == "PASS"
    panel = [l.strip() for l in open(data6.PATHS["genes"]) if l.strip()]
    As = []
    for s in SAMPLES:
        M = sio.mmread(os.path.join(RAW, f"{s}.matrix.mtx.gz")).T.tocsr().astype(np.float32)   # cells x genes
        fe = pd.read_csv(os.path.join(RAW, f"{s}.features.tsv.gz"), sep="\t", header=None)
        bc = pd.read_csv(os.path.join(RAW, f"{s}.barcodes.tsv.gz"), sep="\t", header=None)[0].astype(str).values
        A = ad.AnnData(M, obs=pd.DataFrame(index=[f"{s}_{b}" for b in bc]), var=pd.DataFrame(dict(ens=fe[0].values), index=fe[1].astype(str).values))
        A.var_names_make_unique(); A.obs["sample"] = s
        As.append(A)
    A = ad.concat(As, join="inner"); A.obs_names_make_unique()
    n_raw = A.n_obs
    ng = np.asarray((A.X > 0).sum(1)).ravel()
    mt = np.asarray(A[:, A.var_names.str.startswith("mt-")].X.sum(1)).ravel() / np.maximum(np.asarray(A.X.sum(1)).ravel(), 1)
    keep = (ng >= 200) & (ng <= 7000) & (mt <= 0.20)
    A = A[keep].copy()
    # panel mapping by symbol
    idx = pd.Index(panel).get_indexer(A.var_names)
    A = A[:, idx >= 0].copy()
    B = A.copy(); sc.pp.normalize_total(B, target_sum=1e4); sc.pp.log1p(B)
    sc.pp.highly_variable_genes(B, n_top_genes=2000, batch_key="sample"); sc.pp.pca(B, n_comps=30, mask_var="highly_variable")
    sc.pp.neighbors(B, n_neighbors=15); sc.tl.leiden(B, resolution=1.0, key_added="cl", flavor="igraph", n_iterations=2, directed=False)
    scores = {}
    for k, gs in MARK.items():
        gs = [g for g in gs if g in B.var_names]
        sc.tl.score_genes(B, gs, score_name=k, random_state=0)
        scores[k] = B.obs[k].values
    S = pd.DataFrame(scores, index=B.obs_names); S["cl"] = B.obs["cl"].values
    cm = S.groupby("cl").mean()
    lab_cl = cm.idxmax(1); margin = cm.apply(lambda r: r.sort_values().iloc[-1] - r.sort_values().iloc[-2], axis=1)
    A.obs["cluster"] = B.obs["cl"].values
    A.obs["cell_type"] = A.obs["cluster"].map(lab_cl).values
    A.obs["stage"] = "E14.5"
    out = os.path.join(HERE, "..", "ext_raw", "wang2026_E145_ctrl_panel.h5ad")
    A.X = sp.csr_matrix(A.X)
    A.write_h5ad(out)
    rep = dict(n_barcodes=int(n_raw), n_qc=int(A.n_obs), n_genes_panel=int(A.n_vars), per_sample=A.obs["sample"].value_counts().to_dict(),
               labels=A.obs["cell_type"].value_counts().to_dict(), cluster_label=lab_cl.to_dict(), cluster_margin=margin.round(3).to_dict(),
               median_umi=float(np.median(np.asarray(A.X.sum(1)).ravel())), out=out)
    json.dump(rep, open(os.path.join(HERE, "out/v9/wang_subset_report.json"), "w"), indent=1)
    print(json.dumps(rep))


if __name__ == "__main__":
    main()
