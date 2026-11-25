"""Writes decision_log.md from the logged artifacts (board_probe_log.json, generation reports, proxy tables)."""
import json, pandas as pd

def md(df):
    cols = list(df.columns)
    return "\n".join(["| " + " | ".join(map(str, cols)) + " |", "|" + "---|" * len(cols)] +
                     ["| " + " | ".join(str(v) for v in r) + " |" for r in df.itertuples(index=False)])

L = json.load(open('board_probe_log.json')); rd = L['rounds'][0]
rep = json.load(open('out/E12_final/generation_report_E12.5.json'))
lr = pd.read_csv('results/tables/e12_minimax_regret_lambda_at_kappa1.csv')
kr = pd.read_csv('results/tables/e12_minimax_regret_kappa_truth_depth.csv')
t = ["# decision_log.md — Virtual Embryo Challenge T1, Agent Team, prompt v8 (iterative)\n",
     f"Run date (UTC): {rd['preregistered_utc'][:10]}. Every number below is copied from a file in this bundle.\n",
     "## D00 Pre-start conditions (Section 0)\n",
     "- The credential store holds one credential, `OpenAlex` (openalex). The generic credential **`vec_board` is absent**.\n"
     "- Consequence per Section 0: record the gap and run the single-pass fallback (Section 7). With no token there was nothing to send to virtualembryo.ai, so network access was **not** requested (the prompt allows one request 'if needed'; it was not needed). No question was put to the operator.\n",
     "## D01 Governance gate (Section 2)\n",
     "- Rules re-read from the nine local rule PDFs (Task 1, Task_T1, Submissions, submissions T1, Scoring T1, Data, Prizes, resources_T1, Community award) by keyword scan (validation, probe, quota, per day, leaderboard, tuning, API, endpoint, upload, FAQ) [governance/rules_hits.tsv]. No FAQ PDF is present locally.\n"
     "- No text forbids using validation-board scores for model selection. The only related wording is descriptive (validation stages are something one 'can only probe through the board', Data PDF p1) plus the 8/day T1:val counter (Submissions PDF p1). v6 rules_matrix R05 (rules silent -> board used only to choose among a frozen, pre-registered list) still applies. Iteration would have been permitted; only D00 blocks it.\n"
     "- The Submissions page documents a web form: Model name, Architecture, a T1:val file, Framework, Model, and Trajectory (REQUIRED) plus Prompts and/or Harness. No programmatic submit or score endpoint is documented, so board_client.py discovers the form at run time. The client is untested.\n"
     "- Negative control: preflight.py on atlas_CM_permitted.h5ad (DENIED) -> FAIL 'denylisted hash' [final/preflight_denied_check.json].\n",
     "## D02 Round-1 pre-registration, frozen (Sections 3 and 7)\n",
     "The round is frozen in board_probe_log.json (`rounds[0]`, status FROZEN, NOT SUBMITTED) so an operator with the credential can run it unchanged. D1-seed2 was built here (`derive_from_5646.py --kappa 0.63 --k3 none --seed 12`) so that its hash could be registered.\n"]
rows = []
for c in rd['candidates']:
    k = c['knobs']
    rows.append(dict(order=c['order'], id=c['id'], sha256_16=c['sha256'][:16], kappa=k['kappa'], c=k['c'], lam=k['lam'], seed=k['seed'],
                     validate=c['validate'], preflight=c['preflight'], F2_spearman=c['F2']['spearman'],
                     F2_n_absdelta_ge_0p25=c['F2']['n_absdelta_ge_0p25'], F2=('pass' if c['F2']['passed'] else 'FAIL'), fwd_slope=c['forward_slope']))
t += [md(pd.DataFrame(rows)), "\nReference: the 56.46 file itself gives Spearman −0.0591, 38 genes and slope 0.6326 [out/round1/f2_round1.json].\n",
      "- **Finding:** two of the prescribed pre-built candidates fail the F2 hard constraint: D5 (κ 0.50; Spearman −0.3998) and D7 (c −0.63; only 9 genes with |Δ| ≥ 0.25). They stay in the frozen list because the prompt prescribes it and they serve only to set knob direction. board_probe_log.json marks them `eligible_as_final: false`.\n"
      "- The update rules are written verbatim into `rounds[0].update_rules`: κ quadratic in log κ, c edge-extend/bisect, the λ rule on MMD(D7) vs MMD(D1) − σ_e, 2σ_e significance, the stop rule and the quota. They were not applied because no scores exist.\n",
      "## D03 Final E10.5 (Section 7)\n",
      "- Rule: 'Final E10.5 = D1 (56.46 + κ 0.63)'. The file is artifact 98098d37, copied unchanged. Its sha256 (c2b4aef689889aec…) equals the value in the v6 HARNESS_README. Knob vector: κ 0.63, c 0, λ 1, K1 LS-WOT (56.46 rates), thinning seed 11, source fccf00fb.\n"
      "- Contract: validate_submission6 PASS; preflight (E9.5, 56.46 file, panel) PASS; F2 pass (Spearman −0.2383, 81 genes).\n"
      "- The knob signs (κ within [0.5, 0.75], the sign of c, whether λ > 1 helps) are **unresolved**. Resolving them needed the board loop.\n",
      "## D04 Final E12.5 (Section 5 under Section 7)\n",
      "Command: `python model.py --target E12.5 --k1 lswot+prior --beta 0.4 --prior_json lit/prior_E12.5.json --lam 1 --alpha 0 --kappa 1.0 --k3_mode native --c 0 --endpoint_w 0.5 --rate 1 --seed 7`.\n",
      "- **λ = 1**, taken from Section 7, which overrides the Section 5 minimax choice. Minimax regret on the h = 2 proxies at κ 1.0 (3 seeds × 2 boards × 3 truth-depth variants; regret among the three λ):\n", md(lr.round(2)),
      "\n  Section 5 alone would pick λ 0.75. All three λ pass F2 on the challenge build (Spearman 0.243 / 0.147 / 0.072; 56 / 178 / 313 genes) [out/E12_sensitivity.csv]. Proxies prefer less movement than the board rewards (F4: they preferred 'hold E9.5', which the board contradicted, and they reproduced the 56.46 per-metric pattern on 0/7 boards). λ 1 is kept as the fallback requires, and the disagreement is recorded as a limitation.\n",
      f"- **c = 0 (native forward)**: no pseudobulk correction is applied. The emission's own means (LS-WOT displacement at a = 2.19) give a forward slope of {rep['delta_slope_on_E95_minus_E85']:.4f} on (pb E9.5 − pb E8.5), below the cap of 1.5. The Section 5 rule c_E12 = c_E10 × 2.19 cannot be evaluated because c_E10 is unresolved.\n",
      "- **κ = 1.0**: Section 5 says to use κ 1.0 unless the loop shows a stable depth optimum, and no loop ran. Minimax-regret table over truth-depth variants at λ 1 (headline = mean of the two boards' seed medians):\n", md(kr.round(2)),
      f"\n  Max regret: κ 0.8 = {kr['regret_kappa0.8'].max():.2f}; κ 1.0 = {kr['regret_kappa1.0'].max():.2f}. The proxies lean toward the κ 0.8 hedge. The rule (no stability evidence → κ 1.0) is applied as written.\n",
      "- **Composition**: LS-WOT (a = 2.19) + literature priors β 0.4 (lit/prior_E12.5.json = the literature_priors.tsv E12.5 prior_value column) + the Feng 2022 E14.5 endpoint. The endpoint uses 8,889 cells (donor_id `_E14.5_`, stage_day E14) at endpoint_w 0.5, i.e. an effective blend of 0.5 × 3/5 = 0.3. Lineage mapping: fibroblast, pericyte, SMC → EPICARDIAL; valve interstitial → ENDOTHELIAL; NEURAL_CREST not blended. Cardiac super-family shares, forecast → blended (endpoint): " +
      ", ".join(f"{k} {rep['endpoint']['forecast'][k]} → {rep['endpoint']['blended'][k]} ({rep['endpoint']['endpoint'][k]})" for k in rep['endpoint']['forecast']) + ".\n",
      f"- F2 on the final E12.5: Spearman {rep['F2']['spearman_delta_pbref']}, {rep['F2']['n_absdelta_ge_0p25']} genes, pass. Contract: validate_submission6 PASS; preflight (E8.5, E9.5, panel, Feng 2022) PASS.\n",
      "- **No 3-day proxy exists.** The longest available proxy horizon is h = 2 (Imaz medial 8.75→9.0→9.5; de Soysa 7.75→8.25→9.25), while E12.5 lies at h = 3 from E9.5.\n",
      "## D05 σ_e\n",
      "- **Not measured.** σ_e is defined as |metric(D1) − metric(D1-seed2)| on the board, and no board call was possible. Locally, D1 and D1-seed2 differ only in the thinning/rounding draw: F2 Spearman −0.2383 vs −0.2359, 81 vs 84 genes, slope 0.6421 vs 0.6419. For scale only, the seed-to-seed SD of the proxy headline over the E12.5 grid is median 0.35 and max 0.72. That is proxy sampling plus emission noise, not σ_e, and no decision uses it.\n"]
open('decision_log.md', 'w').write("\n".join(t))
