"""assess_spatial -- is the challenge spatial release (Task 2/3 training files, 500-gene imaging panel, <= E9.5) useful for Task 1?

    python assess_spatial.py out/v9/spatial_paths.json out/v9/spatial_assessment
Writes composition_ladder.csv (same-lab cardiac composition E8.0 -> E9.5) and replication_500.csv (within-family E8.5->E9.5
change of the Task 1 data vs the spatial E8.75->E9.5 change and the de Soysa E8.25->E9.25 change, on the 500 shared genes).
Preflight runs first; only registered files are read.
"""
import os, sys, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, pandas as pd, scipy.sparse as sp, anndata as ad
import data6, late, vemodel, model

SMAP = {'V-CM': 'CM_V', 'IFT-CM': 'CM_A/IFT', 'A-CM': 'CM_A/IFT', 'SV-CM': 'CM_A/IFT', 'OFT-CM': 'CM_OFT', 'FHF': 'CM_V',
        'Endo': 'ENDO', 'Chamber-Endo': 'ENDO', 'Cush-EndoMT-Endo': 'ENDO', 'BEC': 'ENDO', 'early-VEC': 'ENDO', 'Great Artery Endoth': 'ENDO',
        'Intra-Endoth-1': 'ENDO', 'Intra-Endoth-2': 'ENDO', 'Intra-Endoth': 'ENDO', 'Proepi': 'EPI', 'JCF': 'EPI', 'Peri': 'PERI',
        'aPHM': 'SHF', 'pPHM': 'SHF', 'SHF': 'SHF', 'DMP': 'SHF', 'ST': 'ST', 'Hepatocytes': 'ENDODERM', 'Foregut': 'ENDODERM',
        'D-FG': 'ENDODERM', 'a-FG': 'ENDODERM', 'Lateral FG': 'ENDODERM', 'V-FG': 'ENDODERM'}
T1MAP = {'CM_VENT': 'CM_V', 'CM_OFT_RV': 'CM_V', 'CM_INFLOW': 'CM_A/IFT', 'ENDOTHELIAL': 'ENDO', 'EPICARDIAL': 'EPI', 'PERICARDIUM': 'PERI',
         'SHF_ANT': 'SHF', 'SHF_POST': 'SHF', 'ENDODERM': 'ENDODERM'}


def main(paths, out):
    os.makedirs(out, exist_ok=True)
    assert model.preflight(list(paths.values()) + [data6.PATHS["E85"], data6.PATHS["E95"], data6.PATHS["deSoysa2019_WT_panel.h5ad"]])["verdict"] == "PASS"
    comp = {}
    for k in ["E8.0", "E8.25_late", "E8.75", "E9.5"]:
        A = ad.read_h5ad(paths[k], backed="r"); comp[k] = A.obs["celltype"].astype(str).map(SMAP).dropna().value_counts(normalize=True); A.file.close()
    pd.DataFrame(comp).fillna(0).to_csv(os.path.join(out, "composition_ladder.csv"))
    E85 = ad.read_h5ad(data6.PATHS["E85"]); E95 = ad.read_h5ad(data6.PATHS["E95"]); panel = list(E95.var_names)
    C85, _ = data6.recover_counts(E85.X); C95, _ = data6.recover_counts(E95.X)
    f85 = E85.obs.celltype.astype(str).map(vemodel.FAMILY).values; f95 = E95.obs.celltype.astype(str).map(vemodel.FAMILY).values
    A875 = ad.read_h5ad(paths["E8.75"]); A95 = ad.read_h5ad(paths["E9.5"]); genes = list(A95.var_names)
    gi = {g: i for i, g in enumerate(panel)}; P = np.array([gi[g] for g in genes])
    S = {k: (sp.csr_matrix(A.layers["counts"]), A.obs.celltype.astype(str).map(SMAP).values) for k, A in (("E8.75", A875), ("E9.5", A95))}
    DS = ad.read_h5ad(data6.PATHS["deSoysa2019_WT_panel.h5ad"]); Cds, _ = data6.recover_counts(DS.X)
    dst = DS.obs.stage.astype(str).values; fds = DS.obs.predicted_celltype.astype(str).map(vemodel.FAMILY).values
    z = np.zeros(len(P), bool); I = np.arange(len(P)); rows = []
    for fs in ["CM_V", "CM_A/IFT", "ENDO", "EPI", "PERI", "SHF", "ENDODERM"]:
        tf = [f for f, s in T1MAP.items() if s == fs]
        a, b = np.isin(f85, tf), np.isin(f95, tf)
        lt, _ = late.harmonised_lfc(C85[a][:, P], C95[b][:, P], I, len(P), tech=z)
        sa, sb = S["E8.75"][1] == fs, S["E9.5"][1] == fs
        ls, _ = late.harmonised_lfc(S["E8.75"][0][sa], S["E9.5"][0][sb], I, len(P), tech=z)
        da, db = np.isin(fds, tf) & (dst == "E8.25"), np.isin(fds, tf) & (dst == "E9.25")
        ld = late.harmonised_lfc(Cds[da][:, P], Cds[db][:, P], I, len(P), tech=z)[0] if min(da.sum(), db.sum()) >= 30 else np.zeros(len(P))
        bs, bd = (lt != 0) & (ls != 0), (lt != 0) & (ld != 0); big = bs & (np.abs(lt) > 0.3)
        rows.append(dict(family=fs, n_genes=int(bs.sum()), r_T1_vs_spatial=float(np.corrcoef(lt[bs], ls[bs])[0, 1]),
                         sign_agree_big=float((np.sign(lt[big]) == np.sign(ls[big])).mean()), n_big=int(big.sum()),
                         r_T1_vs_deSoysa=float(np.corrcoef(lt[bd], ld[bd])[0, 1]) if bd.sum() > 10 else np.nan))
    R = pd.DataFrame(rows); R.to_csv(os.path.join(out, "replication_500.csv"), index=False); print(R.round(3).to_string())
    json.dump(dict(spatial_E95_median_counts=float(np.median(np.asarray(S["E9.5"][0].sum(1)).ravel())),
                   spatial_E95_median_genes=float(np.median(np.diff(S["E9.5"][0].indptr)))), open(os.path.join(out, "spatial_depth.json"), "w"))


if __name__ == "__main__":
    main(json.load(open(sys.argv[1])), sys.argv[2])
