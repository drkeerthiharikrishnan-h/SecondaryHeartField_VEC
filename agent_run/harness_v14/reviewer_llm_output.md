# Independent Review — Virtual Embryo Challenge T1, Agent Team, Prompt v8

## 1. Compliance with Section 0 / 2 / 7 fallback logic

**Section 0 (pre-start).** The evidence correctly identifies that the credential store holds only an `OpenAlex` credential and that the generic credential `vec_board` is absent. Per Section 0 this is the trigger condition for the single-pass fallback, and the log records that outcome, states network access was correctly *not* requested (nothing to send), and that no question was put to the operator. This matches the letter of Section 0 ("verify, never request later").

**Section 2 (governance gate).** Although fallback was already forced by the missing credential, the team still ran the governance re-read (rules_hits.tsv) and found no explicit prohibition on board-based model selection — consistent with the v6 rules_matrix. This is unnecessary-but-harmless extra diligence; it does not contradict the fallback trigger. The negative-control preflight run against the denylisted `atlas_CM_permitted` correctly returns FAIL, confirming the denylist gate is live.

**Section 7 (fallback).** All four fallback mandates are satisfiable from the evidence:
- Final E10.5 = D1 (56.46 + κ 0.63) — done, hash-traced (`c2b4aef6…`) consistently across `decision_log.md`, `board_probe_log.json`, and `format_validation.json`.
- Round‑1 list and update rules frozen, unexecuted (`status: FROZEN, NOT SUBMITTED`, 0 board calls logged) — correct; no premature or partial board contact occurred.
- E12.5 built per Section 5 with λ=1, c=0 — confirmed in `generation_report_E12.5.json` (`lam: 1.0`, `c: 0.0`).
- Report explicitly states knob signs (κ, sign of c, λ>1 benefit) are "unresolved" — present in D03.

One process note: the round list still includes a freshly-built `D1_seed2` (for future σ_e measurement) with no `artifact_version_id` (null) — only a hash is given. This is not a rule violation (nothing was submitted, no quota touched) but it is a traceability gap I could not independently verify.

## 2. Final knobs vs. stated rule

| Target | Knob | Value | Rule applied | Correct? |
|---|---|---|---|---|
| E10.5 | κ, c, λ, K1 | 0.63, 0, 1, LS-WOT(56.46 rates) | Section 7 literal ("D1 = 56.46+κ0.63") | Yes |
| E12.5 | λ | 1.0 | Section 7 overrides Section 5's own minimax pick (which the team computed as 0.75) | Yes — override is explicit and documented, not silently substituted |
| E12.5 | c | 0.0 | Section 7 literal; Section 5's `c_E10×2.19` rule is inapplicable since c_E10 is unresolved | Yes, correctly flagged as inapplicable rather than guessed |
| E12.5 | κ | 1.0 | Section 5 default (no E10.5 loop ⇒ no stability evidence ⇒ 1.0) | Yes — rule followed even though the team's own proxy hedge analysis leaned toward 0.8, which they correctly declined to substitute |
| E12.5 | composition | LS-WOT a=2.19 + priors β0.4 + Feng2022 endpoint, effective blend 0.3 | Section 5 literal (w=0.5 × days/t_end = 0.5×3/5 = 0.3) | Yes, arithmetic checks out |

The one place discretion crept in is running the Section 5 minimax-regret machinery at all under a Section 7 fallback that specifies fixed values directly — reasonable as documentation of "what would have been chosen," but it's added scope beyond what Section 7 required, and the underlying proxy-score tables it depends on are not present in the bundle for me to check independently (see §4/5).

## 3. Data-governance risks

- **Protected window (E9.5<t≤E13.5):** No measured data from that window is used anywhere in the pipeline. E12.5 build inputs are E8.5/E9.5 challenge data, literature priors, and Feng 2022 **E14.5** (outside the protected window, explicitly whitelisted in Section 0). No violation identified.
- **External cells in submissions:** Feng 2022 is used only as aggregate family-share proportions (`endpoint_shares`) to log-linearly interpolate the *composition* of synthetically emitted E9.5-derived cells (`apply_endpoint`); no literal Feng/Imaz/de Soysa cells are written into either .h5ad. `format_validation.json` confirms both submissions pass `no_obsm`/loader/shape checks consistent with synthetic emission. This is compliant, but I flag it as a risk surface worth double-checking directly against the actual `.h5ad` `obs`/provenance fields, which were not in the evidence bundle.
- **Proxies (Imaz-Rosshandler, de Soysa):** used only for E12.5 relative ranking (minimax regret) and K-mechanism checks — consistent with F4's restriction. Not used to set E10.5 board decisions (there were none, since no board contact occurred).
- **Denied data:** `atlas_CM_permitted` correctly rejected by preflight with "denylisted hash."
- **Token handling:** no token string appears anywhere in the bundle; consistent with the no-log/no-print requirement — though this is also trivially satisfied because no board call was ever made.

## 4. Numeric inconsistencies between files

I found the cross-file numbers to be **internally consistent** everywhere they overlap:
- sha256 for D1/E10.5 submission matches across `decision_log.md`, `board_probe_log.json`, and `format_validation.json`.
- E12.5 sha256, F2 Spearman/gene-count (0.0718 / 313), and forward slope (1.1396047414158363) match exactly across `decision_log.md`, `generation_report_E12.5.json`, and `E12_sensitivity.csv`.
- All reported family-share and endpoint-blend distributions sum to 1.0 (checked by hand).
- The κ minimax-regret arithmetic (regret = row-max minus cell value) is internally correct for all three truth variants (k1, pool2, thin0.5).
- `review_reproduction_e12.json` shows exact (≤1e‑16) agreement between "logged" and "recomputed" metrics for 3 spot-checked proxy scores, satisfying the Section 6 reviewer-reproduction requirement — though this reproduction is for candidates/truths (`lswot|0.5|0.8|native`) that are not the final chosen knob combination, so it validates scorer-arithmetic fidelity, not the final decision itself.

One **anomaly, not a contradiction**: `generation_report_E12.5.json` reports `runtime_s: 1359.7` (~22.7 min) for the E12.5 build, well outside Section 6's stated "builds are about 1–5 min each" expectation. This may simply reflect the extra endpoint/minimax computation bundled into that run, but it's unexplained in the evidence and worth the operator's attention as a possible compute-budget or looping issue.

## 5. Limitations

- σ_e is (correctly) reported as **not measured** — board contact never happened, so the only true σ_e definition (board-metric delta between D1 and D1‑seed2) cannot exist. The local F2/proxy deltas offered "for scale only" are explicitly and correctly disclaimed as not substitutes.
- Two of the operator-prescribed Round‑1 pre-built candidates (D5, D7) **fail the F2 hard constraint** stated in Section 1. The bundle handles this reasonably (marks them `eligible_as_final: false`, keeps them only for knob-direction diagnostics) but this exposes a latent tension in the operator's own Section 3 vs. Section 1 requirements that a future iterating run will have to resolve explicitly, not just document.
- Several Section 8 deliverables referenced by the prompt (state_table.csv, methods_report.md, reviewer_findings.md, board_client.py content, README.md, trajectory.zip, prompts.zip, harness.zip, the full board_probe_log.json, and the UCSD data-credit statement) are **not present in the evidence bundle** given to me. I cannot confirm their existence or content, only that the subset provided is internally consistent.
- The λ minimax-regret table for E12.5 is reported only as summary max/mean values, with no per-truth-variant breakdown (unlike the κ table), so I could not independently recompute or sanity-check it the way I could for κ.
- The `D1_seed2` build lacks an artifact version id, weakening traceability for the one file meant to anchor a future σ_e measurement.

**VERDICT: PASS-WITH-FINDINGS**