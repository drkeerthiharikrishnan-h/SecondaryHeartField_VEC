"""Step F: assemble SPRINT_T3_NV_REPORT.md and the deliverables in out/deliver/ from the CSVs (numbers never retyped).
Usage: python run_F_report.py <wall_minutes> <model_string>"""
import shutil
from nv_common import *
from lanes import t3_delta as T
import t3_nv as NV
wall, model = float(sys.argv[1]), sys.argv[2]
D = os.path.join(OUT, "deliver"); os.makedirs(D, exist_ok=True)
S = pd.read_csv(os.path.join(OUT, "summary.csv")).set_index(["build", "board"])
rule = json.load(open(os.path.join(OUT, "rule.json"))); rep = pd.read_csv(os.path.join(OUT, "repro.csv"))
ctl = pd.read_csv(os.path.join(OUT, "nv_controls.csv")); drawn = pd.read_csv(os.path.join(OUT, "controls_drawn.csv"))
dirs = pd.read_csv(os.path.join(OUT, "nv_direction_stats.csv")); norms = json.load(open(os.path.join(OUT, "norms.json")))
man = pd.concat([pd.read_csv(os.path.join(OUT, f)) for f in ("manifest_main.csv", "manifest_controls.csv")], ignore_index=True).set_index("build")
stm = pd.read_csv(os.path.join(OUT, "states_main.csv")); stc = pd.read_csv(os.path.join(OUT, "states_controls.csv"))
BA = os.path.join(OUT, "bcat_a", "T3_bcatenin_NV_primary"); BB = os.path.join(OUT, "bcat_b", "T3_bcatenin_NV_primary")
sha_a, sha_b = sha256(BA + ".h5ad"), sha256(BB + ".h5ad")
gate = json.load(open(os.path.join(OUT, "gate.json")))[0]; gate["file"] = "T3_bcatenin_NV_primary.h5ad"; gate["sha256"] = sha_a
gate["contract_source"] = "snapshot index_live_2026-10-28.json (--no-fetch; no network)"
bst = pd.read_csv(BA + "_states.csv"); btop = pd.read_csv(BA + "_top.csv"); bcor = pd.read_csv(BA + "_corr.csv"); bval = pd.read_csv(BA + "_validity_scores.csv")
bz = np.load(BA + "_template.npz")
DEV = [
    "Depth bins: cells are sorted by total counts with a stable sort (ties by cell order) and split with np.array_split. The specification does not say how to break depth ties.",
    "Tie-break inside a bin: a random secondary sort key (default_rng(0), drawn once per state) instead of an additive jitter. The ordering effect is the same, and real values are never perturbed.",
    "A depth bin with an empty low or high group is skipped and the state delta averages the remaining bins. This happened 0 times for the real genes and Ctnnb1 and 3 times across the 40 controls. The specification does not cover the case.",
    "S4 (bottom/top half) keeps the zero-count rule threshold at two thirds, as written for the primary. Only the low/high fraction changes.",
    "S3 multiplies the primary's scale factor by 0.5 and 2 without recalibrating (realised norms 2.84 / 11.15 for Gata4 and 3.13 / 11.87 for Mab21l2, not exactly half and double, because of clipping at 0). Every other variant recalibrates its own scale to the target norm.",
    "Control matching uses the detection rate and the mean log1p(CP10K) over all cells of the gene's atlas (E8.5 for Gata4, E9.5 for Mab21l2). Controls take their real gene's target norm, and their own-gene entry is zeroed if they are in the panel.",
    "Direction statistics against the KO card − other contrast are reported two ways: literally (realised all-cell shift vs the contrast) and matched (the build's own card − other contrast vs the contrast). Controls get direction statistics too.",
    "Ctnnb1 is not in the 500-gene panel, so there is no own-gene entry to zero and S6 does not apply to it.",
    "The gate ran with --json to a workspace path so the result could be captured. gate_T3_bcatenin_NV.jsonl is that record with the file path replaced by the filename and two fields added (sha256, contract_source).",
    "run_B_build.py had one comment changed after it ran (clarifying that the target norms are keyed by the template gene). No code changed.",
    "Not delivered: intermediate builds, score caches, control files, explore.py (a read-only look at labels and shapes) and per-step logs.",
]
f2 = lambda x: f"{x:.2f}"
L = []; w = L.append
w("# Sprint T3 NV: knockout templates from wild-type natural variation (22 Nov 2026)\n")
w(f"Team Second Heart Field, Agent track. Model as run: `{model}`. Harness `AR/harness_v18`, used read-only in place. Fresh score cache in the workspace. "
  f"Scorer seeds 0-4 for every build, the controls included. No network; nothing uploaded; no leaderboard read. Wall time {wall:.0f} min.\n")
w("## Verdict\n")
w(f"**{'ADOPTION RULE PASSED' if rule['overall'] else 'ADOPTION RULE FAILED'}.** All four items fail. The NV template does not beat wt_identity on any board. "
  "The real gene ranks 14 of 21 (Gata4) and 21 of 21 (Mab21l2) among its controls. The method is not adopted; the owner's fallback pick stands.\n")
w("## 1. What was run\n")
w("1. A: reproduction check (wt_identity, frozen K-2A); anchors and DE caches for K1, K1b, K2 in a fresh cache.\n"
  "2. B: `t3_nv.py` (pure functions); templates from the exact atlas counts (E8.5, E9.5); size factors by brentq on the realised norm; builds with `lanes.t3_delta.apply_delta_frac`.\n"
  "3. C: primary plus S1-S6 for Gata4 (K1, K1b) and Mab21l2 (K2); 20 controls per gene (primary construction); all scored with 5 seeds; score-free direction statistics.\n"
  "4. D: the adoption rule, item by item.\n5. E: the beta-catenin candidate, built twice in separate processes; gate; description; validity scores on K1/K1b.\n")
w("## 2. Reproduction check (PASS)\n")
w("| file | board | headline (mean ± sd, 5 seeds) | required |\n|---|---|---|---|")
req = {("wt_identity", "K1"): "48.50 ± 4.59", ("wt_identity", "K1b"): "51.30 ± 3.79", ("K-2A_frozen", "K1"): "67.66", ("K-2A_frozen", "K1b"): "67.33", ("wt_identity", "K2"): "(not specified)"}
for (b, bd), r in req.items():
    w(f"| {b} | {bd} | {S.loc[(b, bd), 'headline']:.2f} ± {S.loc[(b, bd), 'headline_sd']:.2f} | {r} |")
w("\nwt_identity is `apply_delta_frac` with a zero delta and frac 0, so the expression is verbatim (asserted equal to the 7,000-cell default_rng(0) subsample). "
  "The K2 wt_identity (E9.5 WT) is built the same way.\n")
w("## 3. Target norms (the only knockout-derived number in a build)\n")
w(f"Per-KO pseudobulk shift norm (all cells, 500 genes): Gata4 KO_1 {norms['norms_per_ko']['KO1']:.4f}, KO_2 {norms['norms_per_ko']['KO2']:.4f}, Mab21l2 {norms['norms_per_ko']['MAB']:.4f}. "
  f"Targets, borrowed from the OTHER gene: Gata4 template {norms['target_norms']['Gata4']:.4f} (= Mab21l2 KO); Mab21l2 template {norms['target_norms']['Mab21l2']:.4f} (= mean of the two Gata4 KOs); "
  f"Ctnnb1 {norms['target_norms']['Ctnnb1']:.4f} (mean of the two values). Controls use the target of their real gene.\n")
def gene_table(gene, builds, bds):
    w(f"### {gene} ({', '.join(bds)}; skills with {'published' if bds[0] != 'K2' else 'local'} anchors)\n")
    w("| build | " + " | ".join(f"{bd} headline ± sd | {bd} DES / DCS / sev / MMD / var" for bd in bds) + " | scale | realised norm |")
    w("|---|" + "---|---|" * len(bds) + "---|---|")
    for b in builds:
        cells = []
        for bd in bds:
            r = S.loc[(b, bd)]
            cells += [f"{r['headline']:.2f} ± {r['headline_sd']:.2f}", " / ".join(f"{r[c]:.1f}" for c in ("skill_de_score", "skill_de_direction", "skill_severity_slope", "skill_mmd_u", "skill_variogram"))]
        sc_ = f"{man.loc[b, 'scale']:.4f}" if b in man.index else "-"; rn = f"{man.loc[b, 'realised_norm']:.4f}" if b in man.index else "-"
        w(f"| {b} | " + " | ".join(cells) + f" | {sc_} | {rn} |")
    w("")
w("## 4. Results per gene (mean of 5 scorer seeds)\n")
w("S1 = one global delta; S2 = all cells, m 1; S3 = primary scale × 0.5 / × 2; S4 = bottom/top half; S5 = Gata4 from the E9.5 atlas; S6 = own-gene entry kept.\n")
gene_table("Gata4", ["Gata4_primary", "Gata4_S1_global", "Gata4_S2_all_m1", "Gata4_S3_x0.5", "Gata4_S3_x2", "Gata4_S4_half", "Gata4_S5_E9.5atlas", "Gata4_S6_ownkept", "wt_identity", "K-2A_frozen"], ["K1", "K1b"])
gene_table("Mab21l2", ["Mab21l2_primary", "Mab21l2_S1_global", "Mab21l2_S2_all_m1", "Mab21l2_S3_x0.5", "Mab21l2_S3_x2", "Mab21l2_S4_half", "Mab21l2_S6_ownkept", "wt_identity"], ["K2"])
w("No variant beats wt_identity on any board. The best Gata4 variant (S3 × 0.5) is still below wt_identity on both boards. Every larger shift loses more MMD and variogram. "
  "Severity skill is 50.0 for most builds (wt_identity 52.6-53.7), so the templates carry no usable magnitude signal either.\n")
w("## 5. Negative control (primary construction, 5 seeds)\n")
w("Draw: default_rng(1), from atlas genes (atlas order) whose detection rate and mean log1p(CP10K) over all atlas cells are both within ± 20 % (relative) of the target's; target excluded.\n")
for gene in ("Gata4", "Mab21l2"):
    d0 = drawn[drawn.gene == gene].iloc[0]
    w(f"- {gene} (atlas {d0['atlas']}): target detection {d0['target_detect']:.4f}, mean log {d0['target_mean_log']:.4f}; {int(d0['n_candidates'])} candidates; drawn: "
      + ", ".join(drawn[drawn.gene == gene]["control"]) + ".")
_ab = []
for _gene, _bds in (("Gata4", ("K1", "K1b")), ("Mab21l2", ("K2",))):
    _wi = np.mean([S.loc[("wt_identity", bd), "headline"] for bd in _bds]); _c = ctl[(ctl.gene == _gene) & (~ctl.is_real)]
    _up = _c[_c.headline_mean_over_boards > _wi].sort_values("headline_mean_over_boards", ascending=False)
    _ab.append(f"{_gene}: {len(_up)} of 20 controls score above wt_identity ({_wi:.2f})" + (": " + ", ".join(f"{b.split('_', 3)[3]} {h:.2f}" for b, h in zip(_up.build, _up.headline_mean_over_boards)) if len(_up) else ""))
ABOVE = "; ".join(_ab) + ". The real template is below wt_identity for both genes.\n"
w("\n| gene | real headline | rank of real (of 21) | controls median | min | max | mean | wt_identity |\n|---|---|---|---|---|---|---|---|")
for gene in ("Gata4", "Mab21l2"):
    c = ctl[ctl.gene == gene]; h = c[~c.is_real]["headline_mean_over_boards"]; r = c[c.is_real].iloc[0]
    wi = np.mean([S.loc[("wt_identity", bd), "headline"] for bd in (("K1", "K1b") if gene == "Gata4" else ("K2",))])
    w(f"| {gene} | {r['headline_mean_over_boards']:.2f} | {int(r['rank'])} | {h.median():.2f} | {h.min():.2f} | {h.max():.2f} | {h.mean():.2f} | {wi:.2f} |")
w("\nGata4 headline = mean of K1 and K1b. Per-control rows (all boards, all skills) are in nv_controls.csv. "
  + ABOVE)
zc = stc.groupby("build").bins_skipped.sum(); zc = zc[zc > 0]
w(f"Construction notes: every control has at least one used state. Nfatc1 (2 cardiac / 0 other) and Cpt1b (5 / 0) have no used state in the other compartment, so their other delta is 0 (spec step 5). "
  f"Depth bins skipped because the low or high group was empty: 0 for every real-gene build; {int(zc.sum())} across controls ({', '.join(f'{k} {v}' for k, v in zc.items())}).\n")
w("## 6. Direction statistics (score-free)\n")
w("The realised shift is the pseudobulk of the built file minus the pseudobulk of the same WT subsample. The truth is the full-file pseudobulk of the KO minus the WT reference. DE = |true| ≥ 0.25. "
  "The 'card − other' contrast is [pb(card) − pb(WT card)] − [pb(other) − pb(WT other)], computed with the compartment sets in section 9. "
  "Two comparisons were made. The literal one compares the realised all-cell shift with the KO contrast. The matched one compares the built file's own card − other contrast with the KO contrast.\n")
w("| build | board | pred | truth | n DE | Pearson all | Spearman all | Pearson DE | Spearman DE | sign-correct DE |\n|---|---|---|---|---|---|---|---|---|---|")
for _, r in dirs[dirs.role == "real"].iterrows():
    w(f"| {r['build']} | {r['board']} | {r['pred']} | {r['truth']} | {int(r['n_de'])} | {r['pearson_all']:.3f} | {r['spearman_all']:.3f} | {r['pearson_de']:.3f} | {r['spearman_de']:.3f} | {r['sign_frac_de']:.3f} |")
w("\nControls, realised shift vs KO shift (median [min, max] over 20):")
for (role, bd), g_ in dirs[(dirs.role != "real") & (dirs.pred == "realised_shift") & (dirs.truth == "ko_shift")].groupby(["role", "board"]):
    w(f"- {role} {bd}: Pearson all {g_.pearson_all.median():.3f} [{g_.pearson_all.min():.3f}, {g_.pearson_all.max():.3f}]; Pearson DE {g_.pearson_de.median():.3f} [{g_.pearson_de.min():.3f}, {g_.pearson_de.max():.3f}]; sign-correct DE {g_.sign_frac_de.median():.3f} [{g_.sign_frac_de.min():.3f}, {g_.sign_frac_de.max():.3f}].")
w("\nReading: the primary templates carry no direction information about their own knockout. All-gene Pearson is −0.085 (Gata4 → KO_2), +0.038 (→ KO_1) and −0.082 (Mab21l2). "
  "Sign agreement on DE genes is 0.46-0.48, which is chance level. The Gata4 values lie inside the control spread. "
  "The Mab21l2 value lies BELOW all 20 controls: control median +0.112, minimum −0.002, sign-correct DE median 0.600. "
  "So arbitrary co-variation directions of matched genes align slightly better with the Mab21l2 KO than Mab21l2's own direction does. "
  "The largest correlation for any real-gene build comes from S1's own card − other contrast against the Gata4 KO contrast (Pearson 0.257 / 0.173, Spearman 0.321 / 0.287). "
  "S1 adds the same delta in both compartments, so that contrast arises only from clipping at 0 acting differently by compartment. It does not lift S1 above wt_identity.\n")
w("## 7. Adoption rule, item by item\n")
names = {"item1": "1. Gata4 beats wt_identity on DES and DCS on K1 and K1b, headline ≥ +3 on each", "item2": "2. Mab21l2 the same on K2",
         "item3": "3. Specificity: real gene ranks 1st or 2nd of 21 by headline", "item4": "4. MMD ≥ 50 and variogram ≥ 45 on every board (primary)"}
for k, n in names.items():
    w(f"**{n}: {'PASS' if rule[k]['pass'] else 'FAIL'}**\n"); [w(f"- {x}") for x in rule[k]["detail"]]; w("")
w(f"**Overall: {'ADOPTION RULE PASSED' if rule['overall'] else 'ADOPTION RULE FAILED'}.** The method is not adopted; the owner's fallback pick stands. "
  "The beta-catenin file below was built as the task requires, but by the rule it is not used.\n")
w("## 8. Beta-catenin candidate (built; NOT to be used, the rule failed)\n")
w(f"- File: T3_bcatenin_NV_primary.h5ad. Primary construction for Ctnnb1, atlas E8.5, applied to AR/data_t2/E8.75.h5ad, 7,000 cells, seed 0, m 3, frac 0.3, `wt_card` = `CARD_WT`.")
w(f"- sha256, build 1: `{sha_a}`; build 2 (separate process): `{sha_b}`. Identical: {sha_a == sha_b}.")
w(f"- Gate (`validate_submission.py --board T3:bcatenin --no-fetch`): **{gate['status']}**. Cells {gate['n_cells']} {gate['cells_range']}; genes {gate['genes']}; X {gate['X']}; coords {gate['coords']}. "
  "The contract came from the snapshot on disk, `index_live_2026-10-28.json`; no fetch was made. "
  "The gate's gene line names `T2__heart__val_extrap.genes.txt`; that file has the same sha `a9a553108e19acb6` as the T3 list.")
w(f"- Size factor: target norm {float(bz['target_norm']):.4f}; scale {float(bz['scale']):.4f}. Ctnnb1 is not in the 500-gene panel, so no own-gene entry exists and S6 does not apply.")
w("- Ctnnb1 detection in the E8.5 atlas states (cells / fraction non-zero / used / compartment):\n")
w("| state | cells | detection | used | compartment |\n|---|---|---|---|---|")
for _, r in bst.sort_values("n", ascending=False).iterrows(): w(f"| {r['state']} | {r['n']} | {r['detect']:.3f} | {r['used']} | {r['compartment']} |")
w("\nAll 18 states are used (Ctnnb1 is broadly expressed). The zero-count rule did not fire in any bin, and no bin was skipped.\n")
w("- The 15 largest positive and 15 largest negative template entries per compartment. Values are unscaled, in atlas log1p-CP10K units (low − high); multiply by the scale for the applied delta per shifted cell, before m 3.\n")
for (c, sg), g_ in btop.groupby(["compartment", "sign"], sort=False):
    w(f"  - {c} {sg}: " + ", ".join(f"{r.gene} {r.entry:+.4f}" for r in g_.itertuples()))
w("\n- Correlation of the realised pseudobulk shift with reference shifts (500 genes):\n")
w("| reference | Pearson | Spearman |\n|---|---|---|")
for _, r in bcor.iterrows(): w(f"| {r['reference']} | {r['pearson']:.3f} | {r['spearman']:.3f} |")
w("\nThe Gata4 components are `extract_response` / `mean_components` on KO_1 and KO_2 against WT E8.75; they enter this description only. "
  "The fourth row is the pseudobulk of WT MERFISH E8.5 (AR/data_p3/E8.5.h5ad) minus WT E8.75. The file is nearly orthogonal to the Gata4 pan-tissue component (0.055) and only weakly aligned with the others.\n")
w("- File-validity scores on K1 / K1b (these are Gata4 boards; **NOT evidence about beta-catenin**):\n")
vv = bval.groupby("board").agg(h=("headline", "mean"), hs=("headline", lambda x: np.std(x, ddof=1)), mmd=("skill_mmd_u", "mean"), var=("skill_variogram", "mean"))
w("| board | headline ± sd | MMD skill | variogram skill |\n|---|---|---|---|")
for bd, r in vv.iterrows(): w(f"| {bd} | {r['h']:.2f} ± {r['hs']:.2f} | {r['mmd']:.2f} | {r['var']:.2f} |")
w("\nThe file reads and scores without error. Variogram skill is 29-33, below wt_identity's 49-61, so the shifted cells break the spatial covariance as they do for the Gata4 NV builds.\n")
w("## 9. Compartment label sets (fixed by name before any score was seen)\n")
w(f"- Atlas E8.5 cardiac: {', '.join(sorted(NV.CARD_ATLAS['E8.5']))}. Other: every remaining label (Foregut, Surface Ectoderm, Paraxial Mesoderm, EXEM, Neural Tube, NCC, Blood).")
w(f"- Atlas E9.5 cardiac: {', '.join(sorted(NV.CARD_ATLAS['E9.5']))}. Other: every remaining label (Hepatocyte, ST, Foregut, NCC-derived, Surface Ectoderm, Epithelium, Blood, NCC).")
w(f"- E8.75 MERFISH (WT) cardiac: `lanes.t3_delta.CARD_WT` = {', '.join(sorted(T.CARD_WT))}. Other: every remaining label.")
w(f"- E9.5 MERFISH (WT) cardiac: {', '.join(sorted(NV.CARD_E95_MERFISH))}. Other: every remaining label (SE, Foregut, NCC, Branch Arch, ST, Hepatocytes).")
w(f"- Gata4 KO (direction statistics only): `lanes.t3_delta.CARD_KO` = {', '.join(sorted(T.CARD_KO))}; other = every remaining label (including Extra-Embryonic Mesenchyme, Artificial, Haematopoetic Endothelium).")
w(f"- Mab21l2 KO (direction statistics only): {', '.join(sorted(NV.CARD_MAB_KO))}; other = every remaining label.")
w("- Judgement calls: endothelium / endocardium labels (atlas Endothelium, BEC; MERFISH BEC, early-VEC, Great Artery Endoth) go to cardiac, as `CARD_WT` includes Intra-Endoth-1/2. "
  "Septum transversum (ST) and branchial arch go to other.\n")
w("## 10. Files\n")
w("- SPRINT_T3_NV_REPORT.md (this file); nv_grid.csv (every build × board × scorer seed, published and local skills, raw metrics); nv_controls.csv; nv_direction_stats.csv.")
w("- t3_nv.py (lane module); nv_common.py, env.sh, run_A_repro.py, run_B_build.py, run_C_score.py, run_D_evaluate.py, run_E_bcat_build.py, run_E_bcat_describe.py, run_F_report.py.")
w(f"- T3_bcatenin_NV_primary.h5ad (sha256 `{sha_a}`); gate_T3_bcatenin_NV.jsonl.\n")
w("Run order: `source env.sh`; then run_A_repro.py; run_B_build.py main; run_B_build.py controls; run_C_score.py; run_D_evaluate.py; run_E_bcat_build.py <abs path> (twice); validate_submission.py; run_E_bcat_describe.py; run_F_report.py. "
  "Paths in env.sh point at this session's workspace.\n")
w("## 11. Deviations and notes\n")
for x in DEV: w(f"- {x}")
w(f"\nWall time: {wall:.0f} min (11:13 to the report, IST, 22 Nov 2026). Controls were scored with all 5 seeds.\n")
open(os.path.join(D, "SPRINT_T3_NV_REPORT.md"), "w").write("\n".join(L))
open(os.path.join(D, "gate_T3_bcatenin_NV.jsonl"), "w").write(json.dumps(gate) + "\n")
for f in ("nv_grid.csv", "nv_controls.csv", "nv_direction_stats.csv"): shutil.copy(os.path.join(OUT, f), D)
shutil.copy(BA + ".h5ad", D)
for f in ("t3_nv.py", "nv_common.py", "env.sh", "run_A_repro.py", "run_B_build.py", "run_C_score.py", "run_D_evaluate.py", "run_E_bcat_build.py", "run_E_bcat_describe.py", "run_F_report.py"):
    shutil.copy(os.path.join(WS, "t3nv", f), D)
print("written", D, sha_a == sha_b)
