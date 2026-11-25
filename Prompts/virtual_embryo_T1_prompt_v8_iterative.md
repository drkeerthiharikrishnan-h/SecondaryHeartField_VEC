VIRTUAL EMBRYO CHALLENGE - TASK 1 TEMPORAL - AGENT TEAM (TRACK 2) - PROMPT v8 (ITERATIVE, AUTONOMOUS)

This prompt is the only human instruction. After start, no human reads results or relays scores. You submit to the validation board yourself, read the responses yourself, and decide the next round yourself, under the rules below. Do not ask questions. Run until the stop rule fires, then deliver.

======================================================================
0. PRE-START CONDITIONS (set by the operator before launch; verify, never request later)
======================================================================
- A board credential stored as a generic credential named "vec_board" (the OAuth session token for virtualembryo.ai). Read it with host.credentials.get("vec_board")["value"].
  - Never print, log or write the token.
  - Send it only to virtualembryo.ai.
- Network access to virtualembryo.ai. Request it ONCE at the very start with request_network_access if needed.
- If either is missing at start: record the gap and run the single-pass fallback (Section 7).

INPUTS (artifact version ids):
- Challenge data: E8.5 51e15b3c, E9.5 370902cd, gene panel bd3fce8f.
- v6 harness 1a5d7252 (harness.zip). It contains:
  - model.py with four knobs and --k3_depth;
  - derive_from_5646.py;
  - t1v6.py;
  - scorer6.py (veckit-exact);
  - run_boards.py, aggregate6.py;
  - validate_submission6.py;
  - governance/preflight.py plus manifest and allow/denylists.
- The 56.46 LS-WOT file fccf00fb, and its code 7587efc5 + 9a61ccbd.
- Pre-built E10.5 candidates (contract-checked):
  - D1 98098d37;
  - D7 96b998c8;
  - D4 1a132f49;
  - D5 fd46dfbb;
  - D6 f43da5fc.
- Governance and literature from v6: rules_matrix.csv, DATA_SOURCES.md, checksums.sha256, literature_priors.tsv.
- Eligible external data: Imaz-Rosshandler 2024 subset ccb82afd, de Soysa 2019 90b7c72e (both ≤ E9.5), Feng 2022 E14.5 40d1999c.
- DENIED: atlas_CM_permitted.

======================================================================
1. KNOWN BOARD FACTS (fixed inputs, written before this run)
======================================================================
| file | de_score | de_direction | mmd_u | variogram | headline |
|---|---|---|---|---|---|
| 56.46 (LS-WOT: λ 1, forward gene delta slope 0.63, depth 1) | 47.9 | 58.8 | 61.0 | 57.5 | 56.46 |
| C3 (LS-WOT λ 0.25, gene means E9.5+composition, thinned κ 0.63) | 43.1 | 58.1 | 53.0 | 67.2 | 54.63 |

Headline = 0.25 DES + 0.30 MMD + 0.25 DCS + 0.20 variogram.

F1 Depth. The target is shallower than E9.5: thinning raised the variogram by 9.7. The optimal κ is unknown in [0.5, 0.75].

F2 Depth term in the pseudobulk.
- Thinning lowers every expressed gene's mean log by up to 0.068 (rank correlation −0.94 with pb(ref)).
- It cannot be removed under exact CP10K rows (infeasible).
- If the biological delta is weak, it dominates the de_score extremes, which collapse onto the expression null.
- Every candidate must therefore have:
  - |rank correlation(delta, pb_ref)| < 0.3;
  - at least 30 genes with |delta| ≥ 0.25.

F3 Forward progression is rewarded. λ 1 with forward means gave MMD 61; pulling toward E9.5 gave 53. The forward delta was better for de_score and equal for de_direction.

F4 Proxies are mis-calibrated for MMD and de_score. They reproduced the per-metric pattern of the 56.46 file on 0/7 boards, and they preferred "hold E9.5", which the board contradicted.
- E10.5 decisions use board numbers only.
- Proxies are used only for (a) K4 mechanism checks and (b) E12.5 relative ranking.

F5 Scorer (veckit 46d41e63f42a).
- de metrics use the pseudobulk only.
- MMD: 2,000 cells in a 30-PC space fitted on the truth.
- Variogram: 1,500 cells × 20,000 gene pairs, detection-driven.
- The board scores a file deterministically; resubmitting the identical file gives the identical score.
- Emission randomness (a different thinning or resampling seed) DOES change the score. Measure it (Section 3, round 1).

======================================================================
2. RULES FOR ITERATION (governance gate; run first, ≤ 10% of effort)
======================================================================
1. Re-read the rules PDFs and FAQ via the v6 rules_matrix.csv. Look for any new or explicit text on validation-board use, quotas or probing.
   - If the rules forbid iterative model selection on the validation board, STOP iterating and use the single-pass fallback.
2. Validation-board use is permitted here as MODEL SELECTION ONLY:
   - Every submitted file is a genuine prediction from the knob space in Section 4, made only from transformed or resampled real E9.5 cells.
   - Never submit a probe designed to measure target properties, for example single-gene perturbations, shuffled or constant files, or files built to isolate one gene or cell type.
3. Pre-registration per round. Before any file of a round is submitted, write the round's candidate list to decision_log.md and board_probe_log.json: file hash, knob vector, the hypothesis it tests, and the update rule to be applied to its result. Then submit. Never add a candidate to a round after seeing any of that round's scores.
4. Quota: at most 8 submissions per UTC day, including failures. Keep 1 slot per day in reserve for a final pick.
5. Every file passes preflight.py and validate_submission6.py before upload.
6. E12.5 is never submitted to a board (hidden test). E10.5 results may change E12.5 only through mechanism-level rules (Section 5), never by copying E10.5-tuned values.
7. Protected data window unchanged: no measured data from after E9.5 to E13.5 inclusive, including aliases. External cells never enter a submission. Credit challenge data to Dr Qingquan Zhang and Dr Neil Chi (UCSD).

======================================================================
3. THE LOOP (at least 70% of effort)
======================================================================
Board client:
- Discover the submission endpoint, required form fields (model, framework, evidence attachments) and the score/status endpoint from the Submissions PDF and FAQ.
- Implement submit(file) -> submission_id and poll(submission_id) -> per-metric skills + headline, with backoff.
- Test on ONE real candidate (D1). Nothing else is submitted until the client works.
- Log every call's status code, but never the token.
- Agent Team evidence: attach the trajectory-to-date and harness if the form requires evidence per submission.

State: a table with one row per scored file: hash, knob vector (κ, c, λ, K1, emission seed, source), DES, DCS, MMD, variogram, headline, round, timestamp.

Round 1 (pre-built, submit in this order):
1. D1: 56.46 + κ 0.63.
2. D7: D1 with means back to E9.5 (c −0.63).
3. D4: D1 with stronger forward mean (c +0.37).
4. D5: κ 0.50.
5. D6: κ 0.75.
6. D1-seed2: D1 rebuilt with --seed 12. It measures emission noise σ_e = |headline(D1) − headline(D1-seed2)| per metric.

Update rules, applied after each round. Write them down with numbers.
- κ (variogram): fit a quadratic in log κ to the variogram skill of every scored file that shares the same c and λ. Next κ = argmax, clipped to [0.45, 0.85]. If the optimum is at the edge, step 0.07 further out.
- c (de_score + de_direction): among the scored c values at the best κ, take the best (DES+DCS)/2. If it is at an edge, extend by the same step (for example +0.37 → +0.74). If it is interior, bisect toward the better neighbour.
- λ (MMD): if MMD(D7) ≥ MMD(D1) − σ_e, the MMD gain is in the cell states, not the means. Then test λ 1.25 and 1.5 emissions (model.py --k1 lswot --lam 1.25/1.5 --rate 1 --k3_depth 1, with the best c applied through a forward correction and the best κ). Otherwise keep λ 1 and test c instead.
- A change is real only if it exceeds 2 σ_e on the headline (or on the metric concerned). Otherwise keep the simpler setting.
- Hard constraint on every candidate: F2 (|rank correlation| < 0.3, at least 30 genes with |delta| ≥ 0.25) and a pseudobulk-target error < 5% of the delta SD.

Round k ≥ 2: at most 6 candidates.
- Combine the current best κ, c and λ.
- Add at most one step per knob in the direction the update rules indicate.
- Add ≤ 1 composition variant (LS-WOT + literature priors β 0.2, or LS-WOT damp 0.8) once κ, c and λ have stopped moving.
- Pre-register, then submit, then update.

Stop rule: stop when either
- two consecutive rounds improve the best headline by < max(0.5, 2 σ_e); or
- 4 rounds have run; or
- wall-clock exceeds 20 h.

Then freeze the final E10.5 as the best-scoring file. If two files are within 2 σ_e, prefer the one with fewer departures from the 56.46 base.

======================================================================
4. KNOB SPACE (all real E9.5 cells; derive from fccf00fb where possible)
======================================================================
- K4 κ ∈ [0.45, 0.85]: binomial thinning of recovered counts (derive_from_5646.py --kappa).
- c ∈ [−0.63, +1.1]: forward gene-mean shift c·(pb E9.5 − pb E8.5) on top of the thinned file's own pseudobulk, depth term kept (--k3 forward --c). Sex genes (Xist, Tsix, Ddx3y, Eif2s3y, Kdm5d, Uty) have zero delta.
- λ ∈ {1, 1.25, 1.5}: LS-WOT within-state quantile displacement (model.py). Rebuilt emissions lose the "one knob from fccf00fb" property, so always pair a λ change with a λ 1 rebuild of the same seed.
- K1: LS-WOT with the 56.46 rates (default); literature priors; damp ∈ {0.7, 0.8}.
- Fixed: 5,000 cells, log1p(CP10K) float32, rows exactly 1e4, panel order, no obsm.

======================================================================
5. E12.5 (rebuilt once, after the loop; never board-submitted)
======================================================================
Use rules, not E10.5 copies:
- λ: the E10.5 decision on λ (1 or higher) transfers as a direction. Choose λ_E12 ∈ {0.5, 0.75, 1} by minimax regret on the h = 2 proxies (med_8.75-9.0-9.5, de Soysa), restricted to candidates that satisfy F2.
- c: E10.5 best c × damped-horizon factor 2.19, capped at slope 1.5.
- κ: 1.0 unless the E10.5 loop shows the depth optimum is stable across c and λ (a sample-level effect).
  - If κ_E10 ≤ 0.63 and stable, use κ 0.8 as the hedge.
  - Report the minimax-regret table over the truth depth variants.
- Composition: LS-WOT (a = 2.19) + literature priors β 0.4 + Feng 2022 E14.5 lineage-mapped endpoint at an effective blend of 0.3.
  - Lineage mapping: fibroblast, pericyte, SMC → EPICARDIAL; valve interstitial → ENDOTHELIAL; neural crest not blended.
- Report family shares, the F2 statistics and a sensitivity table. State that no 3-day proxy exists.

======================================================================
6. OPERATIONS (binding; lessons from v6)
======================================================================
- At most 3 concurrent heavy processes; OMP/VECLIB threads = 2. Check host.get_local_compute_stats() first.
- Never start detached (nohup/&) processes: use background cells so work can be interrupted.
- Builds are about 1-5 min each. Build a whole round, contract-check it, pre-register it, then submit.
- Checkpoint the state table and board log after every poll, and save them as artifacts.
- If host.delegate is unavailable, run the roles yourself. The independent reviewer is a separate fresh-context model call plus scripted reproduction of 3 random proxy scores. It must also verify, from the board log, that every scored file was pre-registered before submission.

======================================================================
7. SINGLE-PASS FALLBACK (no credential, or rules forbid iteration)
======================================================================
- Final E10.5 = D1 (56.46 + κ 0.63).
- Freeze the round-1 list and the update rules in board_probe_log.json so an operator can run them unchanged.
- Build E12.5 per Section 5 with λ 1 and c = 0 (native forward).
- State in the report that the knob signs are unresolved.

======================================================================
8. DELIVERABLES
======================================================================
- submission_E10.5.h5ad (best board file) and submission_E12.5.h5ad.
- model.py and derive_from_5646.py, with knob CLI.
- board_client.py (token read from the credential store only).
- board_probe_log.json: every round's pre-registration and every response.
- state_table.csv.
- decision_log.md, with update-rule arithmetic per round.
- methods_report.md, reviewer_findings.md.
- format_validation.json.
- trajectory.zip (native, complete), prompts.zip (this prompt plus every sub-agent and reviewer prompt), harness.zip.
- Governance files, README.md with one-command reproduction of the final files.

Return:
- artifact version ids;
- the per-round table (files, knob vectors, per-metric responses);
- the final E10.5 and E12.5 knob vectors with the rule that selected each;
- σ_e;
- the reviewer verdict and limitations.

END OF PROMPT
