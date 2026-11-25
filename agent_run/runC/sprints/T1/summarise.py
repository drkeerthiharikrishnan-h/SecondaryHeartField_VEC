"""Assemble T1_composition_grid.csv (one row per variant x board x build seed x scorer seed, paired deltas vs BASE = T1-DN analogue)
and T1_composition_summary.csv (paired mean/sd over 15 = 3 build x 5 scorer seeds, per-metric skill deltas, adoption-rule flag)."""
import os, pandas as pd
D = os.path.dirname(os.path.abspath(__file__))
M = ["de_score", "de_direction", "mmd_u", "variogram"]; KEY = ["board", "build_seed", "scorer_seed"]
g = pd.concat([pd.read_csv(f"{D}/grid_B.csv"), pd.read_csv(f"{D}/grid_C.csv")], ignore_index=True)
base = g[g.variant == "BASE"].set_index(KEY); gi = g.set_index(KEY)
g["d_headline"] = (gi["headline"] - base.loc[gi.index, "headline"]).values
for m in M: g["d_" + m] = (gi[m] - base.loc[gi.index, m]).values
out = []
for (v, b), x in g[g.variant != "BASE"].groupby(["variant", "board"]):
    r = dict(variant=v, board=b, n_pairs=len(x), headline_mean=x.headline.mean(), base_mean=base.loc[x.set_index(KEY).index, "headline"].mean(),
             d_headline_mean=x.d_headline.mean(), d_headline_sd=x.d_headline.std(ddof=1), d_headline_min=x.d_headline.min(),
             d_by_build_seed=" ".join(f"{s}:{y:+.2f}" for s, y in x.groupby("build_seed").d_headline.mean().items()))
    for m in M: r["d_" + m] = x["d_" + m].mean()
    r["rule_pass"] = bool(r["d_headline_mean"] >= 1.5 and min(r["d_" + m] for m in M) >= -1.0)
    out.append(r)
S = pd.DataFrame(out)
ren = {"de_score": "DES_skill", "de_direction": "DCS_skill", "mmd_u": "MMD_skill", "variogram": "VAR_skill",
       "d_de_score": "d_DES", "d_de_direction": "d_DCS", "d_mmd_u": "d_MMD", "d_variogram": "d_VAR"}
g = g.rename(columns=ren); S = S.rename(columns=ren)
order = {v: i for i, v in enumerate(["BASE", "V0null", "ORACLE", "V1g05", "V1g10", "V2g05", "V2g10", "V3"])}
g = g.sort_values(["variant", "board", "build_seed", "scorer_seed"], key=lambda c: c.map(order) if c.name == "variant" else c)
S = S.sort_values(["variant", "board"], key=lambda c: c.map(order) if c.name == "variant" else c)
g.to_csv(f"{D}/T1_composition_grid.csv", index=False); S.to_csv(f"{D}/T1_composition_summary.csv", index=False)
b = pd.concat([pd.read_csv(f"{D}/grid_B.csv")]); b = b[b.variant == "BASE"]
print(b.groupby(["board", "build_seed"]).headline.agg(["mean", "std"]).round(3).to_string())
print(b.groupby("board")[["headline"] + M].mean().round(2).to_string())
print(S.round(2).to_string()); print(len(g), "grid rows")
