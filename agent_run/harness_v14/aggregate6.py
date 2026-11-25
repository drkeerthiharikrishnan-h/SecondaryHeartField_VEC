"""Aggregate frozen proxy-board logs into validation_results.{csv,json}, ablation_results.csv and figures.

    python aggregate6.py <frozen_csv_dir> <ablation_csv> <outdir>
"""
import sys, os, glob, json
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.ticker

src, abl_path, out = sys.argv[1], sys.argv[2], sys.argv[3]
os.makedirs(out, exist_ok=True)
WV = {"thin0.5": 0.6, "k1": 0.3, "pool2": 0.1}
METR = ["de_score", "de_direction", "mmd_u", "variogram"]
SK = [f"sk_hyp_{m}" for m in METR]
R = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(src, "*.csv")))], ignore_index=True)
R = R[~R.cand.str.contains("VERIFY|depthneutral")]
# Degenerate anchors: if on a (board, seed, truth) the ceiling sample scores WORSE than copy_last on a
# metric, that metric has no usable dynamic range there; its skill is set to 50 for every candidate.
LOWER = {"de_score": False, "de_direction": False, "mmd_u": True, "variogram": True}
Wt = {"de_score": 0.25, "mmd_u": 0.30, "de_direction": 0.25, "variogram": 0.20}
inv_log = []
for key, grp in R.groupby(["board", "seed", "truth"]):
    fl = grp[grp.cand == "copy_last"].iloc[0]; ce = grp[grp.cand == "ceiling"].iloc[0]
    for mtr in METR:
        bad = (ce[mtr] > fl[mtr]) if LOWER[mtr] else (ce[mtr] < fl[mtr])
        if bad:
            R.loc[grp.index, f"sk_hyp_{mtr}"] = 50.0; R.loc[grp.index, f"sk_lin_{mtr}"] = 50.0
            inv_log.append(dict(board=key[0], seed=int(key[1]), truth=key[2], metric=mtr))
for mode in ("hyp", "lin"):
    R[f"headline_{mode}"] = sum(w * R[f"sk_{mode}_{k}"] for k, w in Wt.items())
cov = R.groupby("board").seed.apply(lambda s: sorted(s.unique().tolist())).to_dict()
FINAL_E10 = "lswot|0.25|0.63|0.0"
PROXY_BEST = "hold|0.0|0.63|0.0"
NAMED = {"copy_last": "copy_last", "pseudobulk_shift": "pseudobulk_shift", "g5646": "56.46 generator",
         FINAL_E10: "final E10.5 (lswot, lam 0.25, alpha 0, kappa 0.63)", PROXY_BEST: "proxy-best C2 (hold, lam 0, alpha 0, kappa 0.63)", "hold|0.0|1.0|0.0": "E12.5-like (hold, lam 0, kappa 1)"}

# ---- per board x seed x truth rows for named candidates (raw, skills, headline)
vr = R[R.cand.isin(NAMED)].copy()
vr["label"] = vr.cand.map(NAMED)
cols = ["board", "seed", "truth", "label", "cand"] + METR + SK + ["headline_hyp", "headline_lin"]
vr[cols].sort_values(["board", "truth", "label", "seed"]).to_csv(os.path.join(out, "validation_results.csv"), index=False)

# ---- per candidate summary: median over seeds per board, then median + IQR over boards
per = R.groupby(["board", "cand", "truth"])[METR + SK + ["headline_hyp", "headline_lin"]].median().reset_index()
wide = per.pivot_table(index=["board", "cand"], columns="truth", values="headline_hyp")
wide["weighted"] = sum(wide[t] * w for t, w in WV.items())
g = wide.reset_index()
ref = g[g.cand == "g5646"].set_index("board")["weighted"]
g["vs5646"] = g.weighted - g.board.map(ref)


def iqr(s):
    return float(np.percentile(s, 75) - np.percentile(s, 25))


summ = g.groupby("cand").agg(median_weighted=("weighted", "median"), iqr_weighted=("weighted", iqr),
                             median_k1=("k1", "median"), median_thin05=("thin0.5", "median"), median_pool2=("pool2", "median"),
                             worst_board_vs5646=("vs5646", "min"), n_boards=("board", "nunique")).sort_values("median_weighted", ascending=False)
summ.to_csv(os.path.join(out, "candidate_summary.csv"))

named_summary = {}
for c, lab in NAMED.items():
    if c not in summ.index:
        continue
    row = summ.loc[c].to_dict()
    pm = per[per.cand == c].groupby("truth")[METR + SK + ["headline_hyp", "headline_lin"]].median().round(5).to_dict(orient="index")
    q = per[per.cand == c].groupby("truth")["headline_hyp"].agg(lambda s: [round(float(np.percentile(s, 25)), 2), round(float(np.percentile(s, 75)), 2)]).to_dict()
    named_summary[lab] = dict(cand=c, **{k: (round(v, 3) if isinstance(v, float) else v) for k, v in row.items()},
                              per_truth_median_over_boards=pm, per_truth_headline_IQR=q)
# ---- calibration check (4.4)
g56 = per[per.cand == "g5646"]
calib = dict(board_value_56_46=56.46, board_pattern="DES 47.9 < 50 < DCS 58.8; MMD 61.0; variogram 57.5",
             proxy_median_weighted=round(float(summ.loc["g5646", "median_weighted"]), 2),
             proxy_per_truth=g56.groupby("truth")[["headline_hyp", "sk_hyp_de_score", "sk_hyp_de_direction", "sk_hyp_mmd_u", "sk_hyp_variogram"]].median().round(2).to_dict(orient="index"),
             boards_with_DES_lt_50_lt_DCS={t: int(((d.sk_hyp_de_score < 50) & (d.sk_hyp_de_direction > 50)).sum()) for t, d in g56.groupby("truth")},
             n_boards=int(g56.board.nunique()))
calib["accepted_below_70"] = calib["proxy_median_weighted"] < 70
# ---- ablation: one row per knob, around the final E10.5 setting
def m(c):
    return float(summ.loc[c, "median_weighted"]) if c in summ.index else np.nan
abl = [
    dict(knob="K4 kappa 0.63 -> 1.0 (depth off)", base=FINAL_E10, variant="lswot|0.25|1.0|0.0"),
    dict(knob="K4 kappa 0.63 -> 0.8", base="lswot|0.25|0.63|0.0", variant="lswot|0.25|0.8|0.0"),
    dict(knob="K4 kappa 0.63 -> 0.5", base="lswot|0.25|0.63|0.0", variant="lswot|0.25|0.5|0.0"),
    dict(knob="K4 kappa 0.63 -> 2.0 (wrong direction)", base="lswot|0.25|0.63|0.0", variant="lswot|0.25|2.0|0.0"),
    dict(knob="K3 off (no pseudobulk correction)", base="lswot|0.25|0.63|0.0", variant="lswot|0.25|0.63|noK3"),
    dict(knob="K3 alpha 0 -> -0.15", base=FINAL_E10, variant="lswot|0.25|0.63|-0.15"),
    dict(knob="K3 alpha 0 -> +0.25", base=FINAL_E10, variant="lswot|0.25|0.63|0.25"),
    dict(knob="K2 lambda 0.25 -> 0", base=FINAL_E10, variant="lswot|0.0|0.63|0.0"),
    dict(knob="K2 lambda 0 -> 1.0 (lswot composition)", base="lswot|0.0|0.63|0.0", variant="lswot|1.0|0.63|0.0"),
    dict(knob="K1 lswot -> hold (lam 0.25)", base=FINAL_E10, variant="hold|0.25|0.63|0.0"),
    dict(knob="K1 hold -> uot (lam 0.25)", base="hold|0.25|0.63|0.0", variant="uot|0.25|0.63|0.0"),
    dict(knob="K1 hold -> mix (lam 0.25)", base="hold|0.25|0.63|0.0", variant="mix|0.25|0.63|0.0"),
    dict(knob="final vs 56.46 generator", base="g5646", variant=FINAL_E10),
    dict(knob="proxy-best C2 vs final", base=FINAL_E10, variant=PROXY_BEST),
]
for a in abl:
    a["base_median_weighted"] = round(m(a["base"]), 3); a["variant_median_weighted"] = round(m(a["variant"]), 3)
    a["delta"] = round(a["variant_median_weighted"] - a["base_median_weighted"], 3)
    a["scope"] = "7 proxy boards, D07 truth-weighting"
if abl_path and os.path.exists(abl_path):
    A = pd.read_csv(abl_path)
    B = R[(R.board == "deSoysa_7.75-8.25-9.25") & R.seed.isin(A.seed.unique())]
    AB = pd.concat([A, B])
    t = AB.groupby(["cand", "truth"]).headline_hyp.mean().unstack()
    t["w"] = sum(t[k] * w for k, w in WV.items())
    for kap in ("0.63", "1.0"):
        for base, var, lab in [(f"hold|0.25|{kap}|0.0", f"prior|0.25|{kap}|0.0", "literature priors on hold"),
                               (f"lswot|0.25|{kap}|0.0", f"lswot+prior|0.25|{kap}|0.0", "literature priors on lswot")]:
            if base in t.index and var in t.index:
                abl.append(dict(knob=f"{lab} (beta 0.2, kappa {kap})", base=base, variant=var,
                                base_median_weighted=round(float(t.loc[base, "w"]), 3),
                                variant_median_weighted=round(float(t.loc[var, "w"]), 3),
                                delta=round(float(t.loc[var, "w"] - t.loc[base, "w"]), 3),
                                scope=f"deSoysa board only (challenge families), seeds {sorted(A.seed.unique().tolist())}"))
pd.DataFrame(abl).to_csv(os.path.join(out, "ablation_results.csv"), index=False)
json.dump(dict(seed_coverage=cov, inverted_anchor_cells=inv_log, truth_weights=WV, named=named_summary, calibration_4_4=calib,
               top10=summ.head(10).round(3).reset_index().to_dict(orient="records")),
          open(os.path.join(out, "validation_results.json"), "w"), indent=1, default=float)

# ---- figure
plt.rcParams.update({"font.size": 9, "axes.spines.top": False, "axes.spines.right": False})
fig, ax = plt.subplots(1, 3, figsize=(13, 3.9), constrained_layout=True)
col = {"k1": "#4C72B0", "thin0.5": "#DD8452", "pool2": "#55A868"}
lab = {"k1": "truth at t1 depth", "thin0.5": "truth thinned (kappa 0.5)", "pool2": "truth pooled (kappa 2)"}
ks = [0.5, 0.63, 0.8, 1.0, 1.25, 1.6, 2.0]
for tv in WV:
    y = [per[(per.cand == f"lswot|0.25|{k}|0.0") & (per.truth == tv)].headline_hyp.median() for k in ks]
    ax[0].plot(ks, y, "o-", color=col[tv], label=lab[tv])
ax[0].axhline(50, color="0.6", lw=0.8, ls="--"); ax[0].set_xscale("log"); ax[0].set_xticks(ks); ax[0].set_xticklabels([str(k) for k in ks]); ax[0].xaxis.set_minor_formatter(matplotlib.ticker.NullFormatter()); ax[0].xaxis.set_minor_locator(matplotlib.ticker.NullLocator())
ax[0].set_xlabel("K4 depth factor kappa of the prediction"); ax[0].set_ylabel("headline (median over boards)")
ax[0].set_title("a  K4 depth: sign decides the variogram/MMD terms", loc="left"); ax[0].legend(frameon=False, fontsize=8)
ab = pd.DataFrame(abl[:14])
ax[1].barh(range(len(ab)), ab.delta, color=["#DD8452" if d < 0 else "#4C72B0" for d in ab.delta])
ax[1].set_yticks(range(len(ab))); ax[1].set_yticklabels(ab.knob, fontsize=7); ax[1].invert_yaxis()
ax[1].axvline(0, color="0.3", lw=0.8); ax[1].set_xlabel("change in weighted median headline")
ax[1].set_title("b  one-knob ablations (7 proxy boards)", loc="left")
order = ["copy_last", "pseudobulk_shift", "g5646", FINAL_E10, PROXY_BEST]
names = ["copy\nlast", "pseudobulk\nshift", "56.46\ngenerator", "final\nE10.5", "proxy-best\nC2"]
for i, c in enumerate(order):
    v = g[g.cand == c].weighted.values
    ax[2].scatter(np.full(len(v), i) + np.random.default_rng(i).uniform(-0.12, 0.12, len(v)), v, s=18, color="0.4", zorder=3)
    ax[2].hlines(np.median(v), i - 0.3, i + 0.3, color="#C44E52", lw=2, zorder=4)
ax[2].set_xticks(range(len(order))); ax[2].set_xticklabels(names, fontsize=7.5)
ax[2].axhline(50, color="0.6", lw=0.8, ls="--"); ax[2].set_ylabel("weighted headline per board (D07)")
ax[2].set_title("c  per-board headline, median in red", loc="left")
fig.savefig(os.path.join(out, "fig_v6_proxy_results.png"), dpi=200)
print(json.dumps(dict(coverage=cov, calib=calib["proxy_median_weighted"], final=round(m(FINAL_E10), 2), g5646=round(m("g5646"), 2))))
