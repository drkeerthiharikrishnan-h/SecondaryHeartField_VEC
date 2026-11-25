"""Steps B/C (builds) for sprint T3 NV: templates from the wild-type atlases, size factors, builds, direction statistics.
Writes: out/builds/*.h5ad, out/manifest.csv, out/states.csv, out/controls_drawn.csv, out/nv_direction_stats.csv, out/templates.npz.
Usage: python run_B_build.py [main|controls|all]"""
import time
from nv_common import *
from scipy.stats import pearsonr, spearmanr
from lanes import t3_delta as T
from lanes.t1_transport import load_counts
import t3_nv as NV
t0 = time.time(); which = sys.argv[1] if len(sys.argv) > 1 else "all"

# ---------------- data
ATL = {}
for st in ("E8.5", "E9.5"):
    C, lab = load_counts(P[f"A_{st}"], P[f"C_{st}"]); genes = list(ad.read_h5ad(P[f"A_{st}"], backed="r").var_names.astype(str))
    assert C.shape == (len(lab), len(genes)) == (C.shape[0], 32285), C.shape
    ATL[st] = dict(C=C, lab=lab, genes=genes)
WT = {"E8.75": ad.read_h5ad(P["E8.75"]), "E9.5": ad.read_h5ad(P["E9.5"])}
KO = {"KO1": ad.read_h5ad(P["KO1"]), "KO2": ad.read_h5ad(P["KO2"]), "MAB": ad.read_h5ad(P["MAB"])}
for a in list(WT.values()) + list(KO.values()): assert list(a.var_names) == PANEL
CARD_M = {"E8.75": T.CARD_WT, "E9.5": NV.CARD_E95_MERFISH}
print("loaded", round(time.time() - t0), "s", flush=True)

# ---------------- target norms (knockout data used for this one number only)
nrm = {k: NV.pseudobulk_norm_shift(KO[k], WT["E9.5" if k == "MAB" else "E8.75"]) for k in KO}
# keyed by the TEMPLATE gene that receives the size; size is borrowed from the OTHER gene (spec step 6):
# Gata4 template <- Mab21l2 KO norm; Mab21l2 template <- mean of the two Gata4 KO norms
NORM = {"Gata4": nrm["MAB"], "Mab21l2": (nrm["KO1"] + nrm["KO2"]) / 2}
NORM["Ctnnb1"] = (NORM["Mab21l2"] + nrm["MAB"]) / 2   # mean of the Gata4 KO value (mean of two embryos; = NORM["Mab21l2"]) and the Mab21l2 KO value (nrm["MAB"])
print("norms", nrm, NORM, flush=True)

# ---------------- truths for direction statistics
def comp_shift(A, B, card_A, card_B):
    """[pb(A_card) - pb(B_card)] - [pb(A_other) - pb(B_other)]; A, B AnnData on the panel."""
    XA, XB = dense(A).astype(np.float64), dense(B).astype(np.float64)
    la, lb = A.obs["celltype"].astype(str).values, B.obs["celltype"].astype(str).values
    ca, cb = np.isin(la, list(card_A)), np.isin(lb, list(card_B))
    return (XA[ca].mean(0) - XB[cb].mean(0)) - (XA[~ca].mean(0) - XB[~cb].mean(0))
TRUTH = {}
for bk, ko, st, kcard in (("K1", "KO2", "E8.75", T.CARD_KO), ("K1b", "KO1", "E8.75", T.CARD_KO), ("K2", "MAB", "E9.5", NV.CARD_MAB_KO)):
    TRUTH[bk] = dict(shift=dense(KO[ko]).astype(np.float64).mean(0) - dense(WT[st]).astype(np.float64).mean(0),
                     contrast=comp_shift(KO[ko], WT[st], kcard, CARD_M[st]), st=st)

def dstats(pred, true):
    de = np.abs(true) >= 0.25; o = dict(n_de=int(de.sum()))
    for tag, m in (("all", np.ones_like(de)), ("de", de)):
        ok = m & np.isfinite(pred)
        if ok.sum() > 2 and np.std(pred[ok]) > 0:
            o[f"pearson_{tag}"] = float(pearsonr(pred[ok], true[ok])[0]); o[f"spearman_{tag}"] = float(spearmanr(pred[ok], true[ok])[0])
        else: o[f"pearson_{tag}"] = o[f"spearman_{tag}"] = np.nan
    o["sign_frac_de"] = float(np.mean(np.sign(pred[de]) == np.sign(true[de]))) if de.any() else np.nan
    return o

# ---------------- templates
EXPR = {}
def template(gene, st, q=1 / 3, keep_own=False, compartments=True):
    A = ATL[st]; key = (gene, st)
    if key not in EXPR: EXPR[key] = NV.atlas_expression(A["C"], A["genes"], PANEL, gene)
    Xp, x_t, c_t, total, missing = EXPR[key]
    own = PANEL.index(gene) if gene in PANEL else None
    sd = NV.nv_state_deltas(Xp, x_t, c_t, total, A["lab"], own_index=own, keep_own=keep_own, q=q, seed=0)
    tp = NV.nv_template(sd, NV.CARD_ATLAS[st], compartments=compartments)
    return sd, tp, missing

manifest, states, dirrows, TEMPL = [], [], [], {}
def do_build(label, gene, role, variant, st_atlas, board_stage, boards_, q=1 / 3, keep_own=False, compartments=True, m=3.0, frac=0.3,
             size_mult=None, base_scale=None, norm=None):
    sd, tp, missing = template(gene, st_atlas, q, keep_own, compartments)
    for s, r in sd.items():
        states.append(dict(build=label, gene=gene, atlas=st_atlas, state=s, n=r["n"], detect=r["detect"], used=r["used"],
                           compartment="cardiac" if s in NV.CARD_ATLAS[st_atlas] else "other", bins_zero_rule=r["bins_zero_rule"],
                           bins_skipped=r["bins_skipped"]))
    wt = WT[board_stage]; card = CARD_M[board_stage]; tn = NORM[gene] if norm is None else norm
    if size_mult is None: c, rn = NV.size_factor(wt, tp["other"], tp["card"], tn, m, frac, 7000, 0, card, compartments)
    else: c = base_scale * size_mult; rn = None
    o = NV.build_nv_file(wt, tp["other"], tp["card"], c, m, frac, 7000, 0, card, compartments)
    path = os.path.join(BUILDS, f"{label}.h5ad"); o.write_h5ad(path)
    rs = NV.realised_shift(o, wt); rn = float(np.linalg.norm(rs))
    Xw, s_idx = NV.wt_subsample_X(wt); lab = o.obs["celltype"].astype(str).values; cm = np.isin(lab, list(card))
    Xo = dense(o).astype(np.float64); Xw = Xw.astype(np.float64)
    rcon = (Xo[cm].mean(0) - Xw[cm].mean(0)) - (Xo[~cm].mean(0) - Xw[~cm].mean(0))
    TEMPL[label] = dict(card=tp["card"], other=tp["other"], realised=rs.astype(np.float32), realised_contrast=rcon.astype(np.float32))
    manifest.append(dict(build=label, gene=gene, role=role, variant=variant, atlas=st_atlas, board_stage=board_stage, boards=";".join(boards_),
                         q=q, keep_own=keep_own, compartments=compartments, m=m, frac=frac, target_norm=tn, scale=c, realised_norm=rn,
                         used_card=";".join(tp["used_card"]), used_other=";".join(tp["used_other"]), n_used=len(tp["used_card"]) + len(tp["used_other"]),
                         missing_panel_in_atlas=len(missing), path=path, sha256=sha256(path)))
    for bk in boards_:
        tr = TRUTH[bk]
        for vs, tv in (("ko_shift", tr["shift"]), ("ko_card_minus_other", tr["contrast"])):
            dirrows.append(dict(build=label, gene=gene, role=role, variant=variant, board=bk, pred="realised_shift", truth=vs, **dstats(rs, tv)))
        dirrows.append(dict(build=label, gene=gene, role=role, variant=variant, board=bk, pred="realised_card_minus_other", truth="ko_card_minus_other",
                            **dstats(rcon, tr["contrast"])))
    print(label, "scale", round(c, 4), "norm", round(rn, 4), "used", len(tp["used_card"]), len(tp["used_other"]), round(time.time() - t0), "s", flush=True)
    return c

GB = {"Gata4": ("E8.5", "E8.75", ("K1", "K1b")), "Mab21l2": ("E9.5", "E9.5", ("K2",))}
if which in ("main", "all"):
    for g, (sa, sb, bks) in GB.items():
        c0 = do_build(f"{g}_primary", g, "real", "primary", sa, sb, bks)
        do_build(f"{g}_S1_global", g, "real", "S1", sa, sb, bks, compartments=False)
        do_build(f"{g}_S2_all_m1", g, "real", "S2", sa, sb, bks, m=1.0, frac=1.0)
        do_build(f"{g}_S3_x0.5", g, "real", "S3x0.5", sa, sb, bks, size_mult=0.5, base_scale=c0)
        do_build(f"{g}_S3_x2", g, "real", "S3x2", sa, sb, bks, size_mult=2.0, base_scale=c0)
        do_build(f"{g}_S4_half", g, "real", "S4", sa, sb, bks, q=1 / 2)
        if g == "Gata4": do_build(f"{g}_S5_E9.5atlas", g, "real", "S5", "E9.5", sb, bks)
        do_build(f"{g}_S6_ownkept", g, "real", "S6", sa, sb, bks, keep_own=True)
if which in ("controls", "all"):
    ctl_rows = []
    for g, (sa, sb, bks) in GB.items():
        det, mlog = NV.gene_stats(ATL[sa]["C"])
        ctl, ncand = NV.draw_controls(ATL[sa]["genes"], det, mlog, g, n=20, tol=0.20, seed=1)
        gi = ATL[sa]["genes"].index(g)
        for i, cg in enumerate(ctl):
            ci = ATL[sa]["genes"].index(cg)
            ctl_rows.append(dict(gene=g, atlas=sa, control_index=i, control=cg, n_candidates=ncand, detect=det[ci], mean_log=mlog[ci],
                                 target_detect=det[gi], target_mean_log=mlog[gi], in_panel=cg in PANEL))
            do_build(f"ctl_{g}_{i:02d}_{cg}", cg, f"control_of_{g}", "primary", sa, sb, bks, norm=NORM[g])
        EXPR.clear()
    pd.DataFrame(ctl_rows).to_csv(os.path.join(OUT, "controls_drawn.csv"), index=False)
tag = which
pd.DataFrame(manifest).to_csv(os.path.join(OUT, f"manifest_{tag}.csv"), index=False)
pd.DataFrame(states).to_csv(os.path.join(OUT, f"states_{tag}.csv"), index=False)
pd.DataFrame(dirrows).to_csv(os.path.join(OUT, f"direction_{tag}.csv"), index=False)
np.savez(os.path.join(OUT, f"templates_{tag}.npz"), genes=np.array(PANEL), **{f"{k}__{kk}": v for k, d in TEMPL.items() for kk, v in d.items()})
json.dump(dict(norms_per_ko=nrm, target_norms=NORM), open(os.path.join(OUT, "norms.json"), "w"), indent=1)
print("done", round(time.time() - t0), "s")
