"""Step D: summary tables, control ranks, direction statistics, adoption rule (exactly as pre-registered).
Reads out/nv_grid.csv, out/manifest_*.csv, out/direction_*.csv. Writes out/summary.csv, out/nv_controls.csv, out/nv_direction_stats.csv,
out/rule.json. Skills: published anchors on K1/K1b, local anchors on K2 (column 'headline' / 'skill_*')."""
from nv_common import *
g = pd.read_csv(os.path.join(OUT, "nv_grid.csv"))
cols = ["headline", "skill_de_score", "skill_de_direction", "skill_severity_slope", "skill_mmd_u", "skill_variogram"]
agg = g.groupby(["build", "board"]).agg(gene=("gene", "first"), role=("role", "first"), variant=("variant", "first"),
                                        headline_sd=("headline", lambda x: float(np.std(x, ddof=1))), n_seeds=("scorer_seed", "nunique"),
                                        **{c: (c, "mean") for c in cols}).reset_index()
agg.to_csv(os.path.join(OUT, "summary.csv"), index=False)
A = agg.set_index(["build", "board"])
def v(b, bd, c="headline"): return float(A.loc[(b, bd), c])
WTI = "wt_identity"; R = {}
# ---- items 1 and 2
def beats(build, boards_):
    out = []; ok = True
    for bd in boards_:
        dh = v(build, bd) - v(WTI, bd); dd = v(build, bd, "skill_de_score") - v(WTI, bd, "skill_de_score")
        dc = v(build, bd, "skill_de_direction") - v(WTI, bd, "skill_de_direction")
        p = dd > 0 and dc > 0 and dh >= 3.0; ok &= p
        out.append(f"{bd}: headline {v(build, bd):.2f} vs {v(WTI, bd):.2f} (diff {dh:+.2f}, need >= +3); DES {v(build, bd, 'skill_de_score'):.2f} vs "
                   f"{v(WTI, bd, 'skill_de_score'):.2f} ({dd:+.2f}); DCS {v(build, bd, 'skill_de_direction'):.2f} vs {v(WTI, bd, 'skill_de_direction'):.2f} ({dc:+.2f}) -> {'pass' if p else 'fail'}")
    return ok, out
R["item1"] = beats("Gata4_primary", ("K1", "K1b")); R["item2"] = beats("Mab21l2_primary", ("K2",))
# ---- item 3: controls
ctl_rows = []; R["item3"] = [True, []]
for gene, bds in (("Gata4", ("K1", "K1b")), ("Mab21l2", ("K2",))):
    sub = agg[(agg["build"] == f"{gene}_primary") | (agg["role"] == f"control_of_{gene}")]
    h = sub.groupby("build")["headline"].mean().sort_values(ascending=False)   # Gata4: mean of K1 and K1b
    rank = int(list(h.index).index(f"{gene}_primary")) + 1
    for b, val in h.items():
        r = dict(gene=gene, build=b, is_real=b == f"{gene}_primary", headline_mean_over_boards=val, rank=int(list(h.index).index(b)) + 1)
        for bd in bds:
            r.update({f"{bd}_{c}": v(b, bd, c) for c in cols}); r[f"{bd}_headline_sd"] = v(b, bd, "headline_sd")
        ctl_rows.append(r)
    hc = h.drop(f"{gene}_primary")
    R["item3"][0] &= rank <= 2
    R["item3"][1].append(f"{gene}: real {h[f'{gene}_primary']:.2f} ranks {rank} of {len(h)}; controls median {hc.median():.2f}, min {hc.min():.2f}, "
                         f"max {hc.max():.2f}, mean {hc.mean():.2f} (wt_identity {np.mean([v(WTI, bd) for bd in bds]):.2f}); "
                         f"controls above real: {int((hc > h[f'{gene}_primary']).sum())} -> {'pass' if rank <= 2 else 'fail'}")
pd.DataFrame(ctl_rows).to_csv(os.path.join(OUT, "nv_controls.csv"), index=False)
# ---- item 4
R["item4"] = [True, []]
for b, bd in (("Gata4_primary", "K1"), ("Gata4_primary", "K1b"), ("Mab21l2_primary", "K2")):
    mm, vg = v(b, bd, "skill_mmd_u"), v(b, bd, "skill_variogram"); p = mm >= 50 and vg >= 45; R["item4"][0] &= p
    R["item4"][1].append(f"{bd}: MMD {mm:.2f} (>= 50), variogram {vg:.2f} (>= 45) -> {'pass' if p else 'fail'}")
R["overall"] = all(R[k][0] for k in ("item1", "item2", "item3", "item4"))
json.dump({k: (vv if k == "overall" else {"pass": bool(vv[0]), "detail": vv[1]}) for k, vv in R.items()}, open(os.path.join(OUT, "rule.json"), "w"), indent=1)
# ---- direction stats
d = pd.concat([pd.read_csv(os.path.join(OUT, f)) for f in ("direction_main.csv", "direction_controls.csv")], ignore_index=True)
d.to_csv(os.path.join(OUT, "nv_direction_stats.csv"), index=False)
for k in ("item1", "item2", "item3", "item4"): print(k, "PASS" if R[k][0] else "FAIL", *R[k][1], sep="\n  ")
print("OVERALL", "PASSED" if R["overall"] else "FAILED")
