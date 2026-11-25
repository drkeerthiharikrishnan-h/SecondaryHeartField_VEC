"""Step E (description): correlations of the beta-catenin file's realised pseudobulk shift with the Gata4 pan-tissue and lineage
components (lanes.t3_delta.extract_response / mean_components on KO_1, KO_2) and with the WT E8.5-minus-E8.75 MERFISH shift; top
template entries; file-validity scores on K1 and K1b (NOT evidence for beta-catenin). Usage: python run_E_bcat_describe.py <file>"""
from nv_common import *
from scipy.stats import pearsonr, spearmanr
from lanes import t3_delta as T
import t3_nv as NV
f = sys.argv[1]; z = np.load(f.replace(".h5ad", "_template.npz"))
wt8 = ad.read_h5ad(P["E8.75"]); o = ad.read_h5ad(f)
rs = NV.realised_shift(o, wt8)
comps = T.mean_components([T.extract_response(wt8, ad.read_h5ad(P[k])) for k in ("KO1", "KO2")])
e85 = dense(ad.read_h5ad(P["E8.5m"])).astype(np.float64).mean(0) - dense(wt8).astype(np.float64).mean(0)
cor = []
for name, v in (("gata4_pan_tissue", comps["pan_tissue"]), ("gata4_lineage", comps["lineage"]), ("gata4_global", comps["global"]),
                ("wt_E8.5_minus_E8.75", e85)):
    cor.append(dict(reference=name, pearson=float(pearsonr(rs, v)[0]), spearman=float(spearmanr(rs, v)[0])))
top = []
for comp in ("card", "other"):
    d = z[comp]; g = z["genes"]; idx = np.argsort(d)
    for rank, i in enumerate(idx[::-1][:15]): top.append(dict(compartment=comp, sign="positive", rank=rank + 1, gene=str(g[i]), entry=float(d[i]), scaled=float(d[i] * z["scale"])))
    for rank, i in enumerate(idx[:15]): top.append(dict(compartment=comp, sign="negative", rank=rank + 1, gene=str(g[i]), entry=float(d[i]), scaled=float(d[i] * z["scale"])))
sc = scorer_fresh(); rows = []
for b in ("K1", "K1b"): rows += score_rows(sc, "T3_bcatenin_NV_primary", f, b)
g = pd.DataFrame(rows)
base = f.replace(".h5ad", "")
pd.DataFrame(cor).to_csv(base + "_corr.csv", index=False); pd.DataFrame(top).to_csv(base + "_top.csv", index=False); g.to_csv(base + "_validity_scores.csv", index=False)
print(pd.DataFrame(cor).round(3).to_string()); print("realised norm", round(float(np.linalg.norm(rs)), 4), "n_cells", o.n_obs)
print(g.groupby("board")[["headline", "skill_mmd_u", "skill_variogram"]].mean().round(2).to_string())
