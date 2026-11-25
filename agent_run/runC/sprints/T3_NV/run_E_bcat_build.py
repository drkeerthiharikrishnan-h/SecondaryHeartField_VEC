"""Step E: beta-catenin candidate, PRIMARY NV construction for Ctnnb1 (atlas E8.5) applied to AR/data_t2/E8.75.h5ad, 7,000 cells, seed 0.
Target norm = mean of the Gata4 value (mean of the two Gata4 KO norms) and the Mab21l2 KO norm. No beta-catenin data of any kind.
Usage: python run_E_bcat_build.py <absolute output path>"""
from nv_common import *
from lanes import t3_delta as T
from lanes.t1_transport import load_counts
import t3_nv as NV
out = sys.argv[1]; assert os.path.isabs(out)
C, lab = load_counts(P["A_E8.5"], P["C_E8.5"]); genes = list(ad.read_h5ad(P["A_E8.5"], backed="r").var_names.astype(str))
wt8, wt9 = ad.read_h5ad(P["E8.75"]), ad.read_h5ad(P["E9.5"])
g4 = np.mean([NV.pseudobulk_norm_shift(ad.read_h5ad(P[k]), wt8) for k in ("KO1", "KO2")])
mab = NV.pseudobulk_norm_shift(ad.read_h5ad(P["MAB"]), wt9)
target_norm = (g4 + mab) / 2
Xp, x_t, c_t, total, missing = NV.atlas_expression(C, genes, PANEL, "Ctnnb1")
own = PANEL.index("Ctnnb1") if "Ctnnb1" in PANEL else None
sd = NV.nv_state_deltas(Xp, x_t, c_t, total, lab, own_index=own, seed=0)
tp = NV.nv_template(sd, NV.CARD_ATLAS["E8.5"])
c, rn = NV.size_factor(wt8, tp["other"], tp["card"], target_norm, 3.0, 0.3, 7000, 0, T.CARD_WT)
o = NV.build_nv_file(wt8, tp["other"], tp["card"], c, 3.0, 0.3, 7000, 0, T.CARD_WT)
o.write_h5ad(out)
print(json.dumps(dict(out=out, sha256=sha256(out), target_norm=target_norm, scale=c, realised_norm=rn, Ctnnb1_in_panel=own is not None,
                      panel_missing_in_atlas=len(missing), used_card=tp["used_card"], used_other=tp["used_other"])))
np.savez(out.replace(".h5ad", "_template.npz"), genes=np.array(PANEL), card=tp["card"], other=tp["other"], scale=c, target_norm=target_norm)
pd.DataFrame([dict(state=s, n=r["n"], detect=r["detect"], used=r["used"], compartment="cardiac" if s in NV.CARD_ATLAS["E8.5"] else "other",
                   bins_zero_rule=r["bins_zero_rule"], bins_skipped=r["bins_skipped"]) for s, r in sd.items()]).to_csv(out.replace(".h5ad", "_states.csv"), index=False)
