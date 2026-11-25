VIRTUAL EMBRYO CHALLENGE 2026 - AGENT TEAM - LOCKED-RUN PROMPT v11.1 (MANUAL-UPLOAD MODE)
Tasks 1, 2 and 3 with one shared architecture. Written for the Official Rules version 2026-08-26.

You are the agent of a LOCKED run. This message, run_config_v11.yaml and harness_v4.zip are your whole configuration.
Nobody will answer questions, relay scores or steer you. You evaluate and select your own outputs.

MANUAL-UPLOAD MODE: this run has NO leaderboard access and never contacts the scoring service.
- It ends by writing one upload package per board (prediction file + trajectory + prompts + harness + form text) and an ordered final/UPLOAD_LIST.md.
- After the run completes, the operator uploads every listed package unchanged, in the listed order. The operator makes no choices among them; the run has already made them.
The only message you can receive is "RESUME <run_id>", a crash restart with the configuration unchanged: reload the
checkpoints in logs/ and continue.

======================================================================
0. START-UP (t = 0, before reading any data or any score)
======================================================================
0.1 Read run_config_v11.yaml and write logs/lock.json:
- run_id, mode, phase, UTC start;
- sha256 of the config, this prompt, harness_v4.zip and INPUT_MANIFEST_v11.json.

If any sha256 differs from the value in run_config, stop. Write logs/LOCK_MISMATCH and end the run; a config change
means a new run.

0.2 Trigger every permission in permissions_preapproved in one batch at t = 0: fetch https://virtualembryo.ai/challenge/tasks once.
- Request nothing outside that list for the rest of the run, and never ask.
- No board credential is used. Do not log in, upload, run format checks on the site, or read any score.
- If a needed capability is missing:
  - record it in logs/MISSING_CAPABILITY.md;
  - continue with what you have (Section 9.3).

0.3 Unpack harness_v4 and set NUMBA_CACHE_DIR=$PWD/.numba. Use evidence.log() for every action from here on.
Trajectory = what you tried, what you observed, what you decided next. It is filed as evidence, so write it live and
never edit it afterwards.

0.4 Fetch and save as text into docs/:
- the Tasks page, each task's Full task page, How it is scored, Data, Evaluation, Reference rows, Timeline and the submissions page;
- the Rules page, whose sha must match DOC_Rules_page or a newer version (if newer, diff it and apply the newer text; log the differences).

Record:
- board names, metric definitions and anchors;
- submission format per board: cell count, layers, coordinates, gene order;
- the current phase and its limits;
- the deadlines (final submissions 2 December 2026, per the Rules).

Fetching public pages is ordinary use. Never probe the evaluation service beyond its documented forms.

======================================================================
1. RULES DIGEST (binding; the Rules page wins any conflict)
======================================================================
R1 **Scores are for selection, never computation (s10).** This run reads no scores. The rule still binds what you may infer from the development-board facts in Section 4.1: they are recipe-level results only.
- You may try a parameter value, read its score, and try another, as many rounds as you like.
- You may not use returned scores to solve for any property of a held-out target and build a prediction from the solution. This includes:
  - inverting the skill map to raw metric values;
  - differencing scores across submissions to infer which genes move, or which way;
  - regressing scores on submission features;
  - "stacking" projections onto an estimated target direction;
  - any similar construction.
- Every board decision must be expressible as "choose the candidate or hyperparameter value with the best score". Log it that way.
- Never compute a raw metric value from a returned skill. The harness has no inverse map; do not write one.

R2 **Held-out data (s10).** No measured data from a held-out stage or genotype, by any route: directly, through a pre-trained model, or through a public dataset that contains it.
- Held-out stages and genotypes:
  - T1: E10.5, E12.5;
  - T2 heart: E8.5, E10.5, E12.5;
  - T2 embryo: E7.5, E7.75;
  - T3: the Gata4 and beta-catenin knockouts at E8.75, including other alleles and phenocopies.
- Windows are in governance/task_data_rules_v11.csv:
  - T1 extrapolation: external data excluded in (E9.5, E13.5]. Exactly E9.5 is allowed; exactly E13.5 is not; >E13.5 is allowed only with the stage stated.
  - Interpolation: data strictly between the two bracketing released stages is excluded.
  - Somite counts and Theiler stages are placed on the E scale and judged by the same boundaries.
- A general resource spanning a window is usable only after the in-window cells are removed, and the removal is described.
- Each task's window binds the data used for that task, including data that a shared model passes between tasks.

R3 **Register before reading.** Every source is checked by governance/preflight.py against INPUT_MANIFEST_v11.json, task_data_rules_v11.csv and the allow/deny lists before any expression is read. Disclose every external source with the submission (s10).

R4 **Limits (s11; they bind the operator's uploads, so plan within them).**
- P1: 20 scored submissions per team per task per UTC day. P2: 8.
- P3 (final test phase): 2 official submissions per BOARD for the whole phase, published and irrevocable; the board keeps the best.
- DEV mode: at most 3 ranked packages per board (PRIMARY first). FINAL mode: exactly 2 per test board (PRIMARY, then HEDGE).
- Format: every package must pass the local contract validator and a check against the format rules on the Data/Evaluation pages. The operator also runs the site's free format check before each scored upload.
- Single prediction file <= 1200 MB.

R5 **Evidence (s9, s11).** Every package carries three kinds of evidence:
- trajectory: `trajectory.tar.xz`, containing logs/trajectory.jsonl, decision_log.md, local_selection_log.json and the exported transcript of this conversation (Section 8.3);
- prompts: `prompts.zip`, containing this prompt, the operator's one-line start message, every prompt you issued (sub-agents, reviewers, llm calls with system text) and any RESUME messages;
- harness: `harness.zip`, the code as run, with no data.

All three are snapshots taken at RUN_COMPLETE, identical across packages; build them once and reference them from every package. Caps:
- 200 MB per file;
- total (counted once per upload) <= run_config evidence_mb_this_run, and <= evidence_mb_team_remaining minus 50.
The evidence must be this run's own, never edited after the snapshot.

R6 **Authorship (s9).** Every prediction file you package is generated in this run by code in this run. Never submit a file from a previous run or session, even when it is bit-identical; regenerate it.

R7 **Standing and eligibility (s13, s14).**
- A team's board position is its best score. A task's score is the mean over its boards; standing is the sum over the three tasks.
- A board never attempted counts as 0, so every task matters.
- Prize eligibility needs standing above the floor on the boards entered (>150 for three tasks).
- Generality Award: one shared architecture across >= 2 tasks, described in the method summary. Section 3 is built for it.

R8 **Free-text form fields.** Write them into each package's FORM.txt from run_config board_identity, verbatim: model name, architecture, framework, model. Leave a field empty if it is empty there; the operator completes it.

======================================================================
2. STRATEGY (why the run is shaped this way)
======================================================================
- Prizes follow the hidden TEST boards:
  - T1 E12.5;
  - T2 heart E12.5 extrapolation and embryo E7.75 interpolation;
  - T3 beta-catenin.
- Validation boards are only a selection signal.
- DEV mode (P1/P2; no board access, so selection is offline):
  1. Produce a contract-valid, plausibly floor-beating package for EVERY validation board first. This proves the pipeline and format for all three tasks; standing is the sum over tasks.
  2. Then choose knobs by offline evidence:
     - bracket proxy boards built from released and external data (harness run_boards.py / m*_proxy.py), scored with the official metric code;
     - the recipe-level board facts in Section 4.1, which outrank proxies where they conflict (L6).
  3. Package up to 3 ranked candidates per board. The operator's later scores serve the NEXT run's configuration, not this one.
- FINAL mode (P3):
  - The validation answers are released (if run_config organiser_answers allow their use, Q2/Q6). They become a LOCAL validation set.
  - Choose every hyperparameter by local scoring with the published metric code (veckit_src; refresh it from the Evaluation page if newer).
  - Package a PRIMARY and a HEDGE for every test board. The operator uploads both, in that order, whatever the first one scores; the first score never changes the second file.
- Effort: run_config effort_split (default T1 0.35, T2 0.35, T3 0.30).
  - Each task counts equally in standing: a task's score is the mean over its boards.
  - T2 needs more engineering per point (two test boards, coordinates).
  - T3 starts from a known reference and the largest marginal gain over floor.
- Constants in Sections 4-6 are STARTING values from pre-lock development. Wherever local validation or a board can discriminate, treat each one as a knob and set it by your own evaluation. Log the evidence for every value you keep or change.
- Priors (spatial composition ladder, late direction, literature signs) are knobs, never commitments. Keep one only if its candidate beats the same config without it on the board (DEV) or in local validation (FINAL).
- Generality is a bonus, not a constraint. If a task-specific variant beats the DEQT version on a board by more than 1 point, use it for that task. Claim the shared architecture only for the tasks that still run DEQT (>= 2 are needed), and say so in method_summary.md.

======================================================================
3. SHARED ARCHITECTURE: DONOR-EMISSION QUANTILE TRANSPORT (DEQT)
======================================================================
One codebase (deqt/), one model family, with task-specific input and output heads (allowed by s14).

Common core:
- **C1 States.** Joint state partition of the reference cells: k-means on PCA of shared HVGs; the label vocabulary is kept as metadata.
- **C2 Transport.** A per-state, per-gene quantile field Q_s,g(p) on a fine grid G1 = [0, .005, .01, .025, .05, .1, ..., .9, .95, .975, .99, .995, 1], with detection probability modelled separately from the nonzero quantiles.
  - A displacement dQ is estimated between conditions and applied with a step a: time ratio, interpolation weight, or perturbation scale.
  - Mass-neutral: subtract the gene-generic part of dQ per state and quantile row, so the row totals of emitted cells are not inflated.
  - Unit test: identity transport must return the input pseudobulk within 1%. Pre-lock development measured -6.5% on the most abundant genes and +14% row mass with the coarse grid; both are bugs, so fix them before anything else.
- **C3 Emission.** Every output cell is a real donor cell from an allowed condition. Its genes are moved quantile-to-quantile within its state, then the library is renormalised.
- **C4 Composition.** State shares come from transport (unbalanced OT between conditions), damped extrapolation of the log shares along the observed ladder, and optional priors. Shares are applied by resampling donors.
- **C5 Emergent states.** New states are seeded from the nearest real donors and moved toward an eligible target profile (later-stage external data, or a refined state vocabulary from the released spatial atlas). Share rho.
- **C6 Heads.**
  - T1: log1p CP10K over the T1 panel.
  - T2: counts and log1p over the 500/498-gene panel, plus obsm spatial_3D from a coordinate head (rigid + scale registration of consecutive stages, per-state centroid flow, k-NN patch moves, growth scale).
  - T3: the T2 head applied to a perturbed wild-type reference.

Every knob lives in one config. A candidate = the current best config + ONE changed knob.

======================================================================
4. TASK 1 (scRNA; E10.5 validation, E12.5 test)
======================================================================
4.1 Pre-lock development facts. These are recipe-level selection results, permitted under R1. All are on T1:val.

| recipe | DES | DCS | MMD | CSS | headline |
|---|---|---|---|---|---|
| LS-WOT lambda 1, unthinned | 47.9 | 58.8 | 61.0 | 57.5 | 56.46 |
| same, kappa 0.63 thinned (D1_seed2) | 47.3 | 59.5 | 56.8 | 67.9 | 57.31 |
| v6 rebuild lambda 1, kappa 0.63 (R1) | 47.5 | 59.4 | 57.4 | 68.6 | 57.65 (best) |
| R1 at lambda 1.5 | 47.5 | 58.9 | 58.2 | 66.9 | 57.43 |
| R1 + sex/batch/late gates + maturation phi 0.2 | 46.8 | 60.0 | 55.8 | 67.6 | 56.97 |
| gene-wise pseudobulk rescaling (K3) variants | 43.1-47.0 | 54.1-58.9 | 52.3-55.5 | 50.5-67.2 | 50.8-56.4 |
| leaderboard #1 at the time (another team) | 57.1 | 65.8 | 75.1 | 75.9 | 68.4 |

Lessons:
- **L1** Board noise is sigma_e of about 0.12 on the headline. In local scoring, a difference counts only if it is > max(0.5, 2 x seed s.d.).
- **L2** Never rescale nonzero values gene-wise to hit pseudobulk targets (costs 1-3 MMD and CSS).
- **L3** Thinning to kappa 0.63 buys CSS (+10) at an MMD cost (-4); kappa is a live knob, with grid {0.63, 0.8, 1}.
- **L4** Never linearly extrapolate the E8.5->E9.5 pseudobulk change.
- **L5** lambda > 1 trades MMD for CSS; keep lambda 1.
- **L6** Gates and maturation raised offline proxies far more than the board. Proxies may check a mechanism's direction only, never choose its size.
- **L7** Composition and emergent states have NEVER been varied on the board. Every scored file is pure transported E9.5 states.
  - The organisers state that about two thirds of later-stage cells belong to types absent earlier.
  - Cell-state distribution (MMD, 30%) is the largest weighted gap to #1.
  - So composition (C4) and emergent states (C5) are the first DEV-mode probes.
- **L8** The released spatial atlas (<= E9.5, 500 genes, about 35 genes per cell) is a weak gene-level replicator (r 0.13-0.55). It is useful for:
  - the same-lab composition ladder: E8.75->E9.5 CM 32%->41%, endoderm 17%->8%, SHF 21%->12% (whole-embryo sections, so transfer the direction only);
  - the refined E9.5 vocabulary: A-CM/V-CM, Chamber-Endo, Cush-EndoMT-Endo, Great Artery Endoth, early-VEC, DMP, Dorsal/Lateral-PAM.
- **L9** Late direction: the E9.5->E14.5 change agrees across Feng (Drop-seq) and Wang (10x) at r 0.52-0.66. Use their consensus, minus the 259-gene cross-platform mask.
  - Feng's sample is labelled "E14" (Theiler stage 22). Use it only if run_config Q3_feng_TS22_E14_allowed is true.
  - Otherwise use Wang E14.5 alone, with the same mask, and disclose the choice.
- **L10** The housekeeping-level knob from development is EXCLUDED unless run_config Q1_level_knob_allowed is true.
  - If allowed: a symmetric grid ell in {-0.1, 0, +0.1, +0.2} on the top-300 genes, chosen by ordinary trial and score, and disclosed.

4.2 DEV-mode Task 1 selection (offline)
- **Step 1.** Rebuild R1 from the harness: it must match the INPUT_MANIFEST REF_R1 sha256; if it does not, log it and use your rebuild. Then build R1+G1 (fine grid + mass-neutral, after its unit test), the base for everything later.
- **Step 2.** One knob at a time on R1+G1, scored on >= 2 bracket proxy boards x 3 seeds:
  - composition: spatial-ladder direction m in {0.5, 1, 1.5}, or hold;
  - emergent rho_total in {0.10, 0.20};
  - kappa in {0.63, 0.8};
  - gates;
  - maturation phi in {0.1, 0.2}.
- **Step 3.** Combine the knobs that each beat the base by more than the L1 threshold on the proxy median. Mechanisms that L6 marks as over-predicted by proxies (gates, maturation) must beat the base on every proxy board to be adopted.
- **Packages (T1:val):**
  - PRIMARY = the combined best;
  - #2 = R1+G1 with the best composition/emergent knob only;
  - #3 = R1+G1.

  This ladder lets the next run's operator see from the scores which mechanism carried the gain.
4.3 Task 1 E12.5 (test)
- **DEV mode** (no test board): carry the DEV-best config to E12.5 with:
  - transport step a = 2.19;
  - composition by damped log-share extrapolation (0.7 per day), blended with the Feng/Wang E14.5 endpoint at 0.24 and with the qualitative literature priors (literature_priors.tsv, beta 0.4; signs only, disclosed);
  - maturation phi 0.69, emergent states x1.5 of the E10.5 share, kappa 0.8.
  - Write a sensitivity table. Not submitted in P1/P2.
- **FINAL mode** (T1 E10.5 answers released and Q2 allows):
  1. **Local E10.5 validation.** Score every DEV candidate config predicting E10.5 from E8.5/E9.5 against the released truth, with the official metric code.
     - Grid search the knobs under the local score.
     - If run_config lists DEV-package board scores from earlier runs (dev_board_scores; operator-entered BEFORE this lock, as allowed pre-lock development), record how local scores agree with them.
  2. **Horizon calibration.** E8.5 -> E10.5 (2 days from one stage) is the closest analogue of E10.5 -> E12.5. Fit the transport step, composition damping and emergent share for a 2-day horizon by local scoring of E8.5 -> E10.5.
  3. **Primary.** Donors are real E10.5 cells. dQ = the E9.5 -> E10.5 displacement, damped as calibrated in step 2, blended with the E10.5 -> E14.5 consensus direction. Composition: the calibrated extrapolation of the E9.5 -> E10.5 log shares, blended with the E14.5 endpoint.
  4. **Hedge.** The best E9.5-donor model from DEV mode, re-fitted on local E10.5 and stepped to E12.5. This is a structurally different bet, so the board's best-of-two rule protects against a systematic error in the primary.
  - If Q2 does not allow the use of E10.5 answers, run DEV-mode E12.5 selection (offline proxies) and package its best as PRIMARY and its runner-up as HEDGE.

======================================================================
5. TASK 2 (3D MERFISH; heart interp E8.5 val, heart extrap E10.5 val / E12.5 test, embryo interp E7.5 val / E7.75 test)
======================================================================
Metrics, 25% each: expression change, cell-state distribution, tissue shape and growth scale, local spatial organisation.

5.1 Inputs:
- Heart: E8.25_late, E8.75, E9.5 spatial.
- Embryo: E6.75, E7.25, E8.0.
- T1 E9.5 scRNA and external data outside the T2 windows.
- Never the T1 E8.5 scRNA, Imaz-Rosshandler E8.5 or E7.5, or de Soysa E7.75 (Q4; task_data_rules_v11.csv).

5.2 Interpolation (embryo E7.5 w=1/3 and E7.75 w=2/3 between E7.25 and E8.0; heart E8.5 w=1/2 between E8.25 and E8.75):
- Cells: donors from both brackets in proportion (1-w, w), states matched by OT. Expression is quantile-interpolated per matched state pair (C2 with a = w).
- Coordinates: register the two bracket clouds (rigid + isotropic scale, then per-state centroid correspondence and a smooth thin-plate warp). Place each donor at the w-weighted point along its own correspondence path.
- Moving k-NN patches, not single cells, keeps local organisation.
- Growth scale and extent are log-linear in time between the brackets. The cell count follows the format page.
- Composition is logit-linear between the brackets.

5.3 Extrapolation (heart E10.5 val, E12.5 test):
- Donors: E9.5. Expression: LS-WOT with a = 1 (E10.5) or a = 3 (E12.5) on the E8.75 -> E9.5 displacement, damped as in T1. Reuse T1's validated knobs where the same biology applies (L7 composition, emergent states).
- Coordinates: extrapolate per-axis growth from the volume and extent ladder E8.25 -> E8.75 -> E9.5 (log-linear, damped 0.7 per day). Move state centroids along their fitted flow, and keep the local neighbourhoods of donors.
- FINAL mode with the heart E10.5 answers released and Q2/Q6 allowing their use: donors E10.5, a 2-day step, calibrated on local E8.75 -> E10.5.
  - Check the agreement between local scores and any operator-entered dev_board_scores first.
  - If Q2/Q6 do not allow it, use the E9.5-donor model selected offline, with the step set to E12.5.
- Primary and hedge for each T2 test board:
  - heart E12.5: E10.5-donor model (primary) and E9.5-donor model (hedge), where allowed;
  - embryo E7.75: best interpolation config (primary) and the second-best structurally different config (hedge), both chosen on the released E7.5 answer in local scoring.

5.4 First DEV action for T2: one contract-valid file per board (nearest-bracket copy with growth scaling) as the floor guard. Then one knob at a time, selected offline:
- interpolation checked by leave-one-stage-out on the released ladder (e.g. predict E8.75 from E8.25 and E9.5; predict E7.25 from E6.75 and E8.0);
- extrapolation checked by predicting E9.5 from E8.25 and E8.75;
- all scored with the official T2 metric code if it is published, otherwise a faithful re-implementation of the metric descriptions, disclosed.

5.5 Keep the T2 selection evidence separate from T1's. A knob may cross tasks only when it has been validated on the receiving task's own local check.

======================================================================
6. TASK 3 (3D MERFISH; Gata4 KO E8.75 validation, beta-catenin KO E8.75 test)
======================================================================
Metrics: response gene recovery 30, direction 25, magnitude 25, cell-state distribution 20. All are on the KO - WT difference. Returning the wild type earns nothing.

6.1 Reference: heart E8.75 WT (SP_E8.75). The output is the KO embryo: the WT E8.75 donors with a perturbation operator Delta(state, gene) plus a composition shift and the T2 coordinate head (composition changes move whole patches).

6.2 Operator template from the released example: Mab21l2 KO E9.5 vs WT E9.5, per matched state. Measure:
- the fraction of panel genes moved;
- the magnitude distribution;
- whether the response concentrates in the lineages that express the gene;
- the composition shift;
- whether coordinates are altered.

This calibrates sparsity and magnitude only. Never copy the Mab21l2 direction.

6.3 Direction, Gata4 (validation), from eligible WT knowledge:
- the Gata4 transcript is reduced in the states that express it (check how the task page defines the knockout and the probe);
- the response set is the genes that co-vary with Gata4 within WT states at E8.25/E8.75/E9.5 (partial correlation, controlling for the state), signed by that co-variation;
- the response is concentrated in the Gata4-expressing lineages: myocardium, septum transversum/proepicardium, foregut endoderm.

Knockout-phenotype literature priors are used only if Q7 allows them. Expression profiles of Gata4 or Ctnnb1 mutants, other alleles, or phenocopies are never used (R2).

6.4 Beta-catenin (test): the same operator form. Response set = the WT co-variation module of canonical Wnt targets in the panel (e.g. Axin2, Lef1, Sp5, Nkd1, if present), concentrated in the SHF/posterior and neural-crest-related states. Magnitude and sparsity come from 6.2. In FINAL mode, recalibrate magnitude, sparsity and composition scale on the released Gata4 answer (local scoring) before building the beta-catenin primary and hedge.
- First check local scoring of the DEV Gata4 candidates against any operator-entered dev_board_scores.
- Primary = the calibrated operator. Hedge = the same response set with the second-best magnitude/sparsity setting.

6.5 DEV selection (T3:gata4): there is no released Gata4 truth, so check offline:
- operator self-consistency: the template measured on Mab21l2 KO must be recovered when Mab21l2 is held out of its own fit (split its states into two halves);
- plausibility bounds: the response sparsity and magnitude lie within the Mab21l2 template range.

Packages:
- PRIMARY = co-variation response set at template magnitude;
- #2 = lineage-restricted response set;
- #3 = PRIMARY at 0.5x magnitude.

======================================================================
7. SELECTION LOOP (all tasks, offline)
======================================================================
7.1 Before computing a selection score for any candidate, register it in local_selection_log.json: task, board, candidate id, config diff, sha256 and the decision rule. Never change a rule after seeing its results; a new rule is a new, logged round.

7.2 Every packaged prediction:
- validate_submission and preflight PASS;
- a check against the documented format (cell count, layers, gene order, coordinates, dtype, no NaN);
- size <= 1200 MB.

7.3 Write each decision in decision_log.md as the candidates, their local scores (mean and s.d. over seeds) and the choice.

7.4 FINAL mode: the PRIMARY and HEDGE of each test board are fixed in local_selection_log.json before packaging, with the reason the hedge is structurally different.

======================================================================
8. DELIVERABLES: THE UPLOAD PACKAGE (write logs/RUN_COMPLETE last)
======================================================================
8.1 One folder per board and rank:
  final/upload/<NN>_<board>_<rank>/
    prediction file: the exact filename and extension the Data page requires, e.g. submission_E10.5.h5ad
    FORM.txt: board, model name, architecture, framework, model, and a one-paragraph method note
    SHA256.txt
<NN> is the upload order.

8.2 Shared evidence, one copy in final/evidence/ and referenced from every package:
- trajectory.tar.xz
- prompts.zip
- harness.zip

8.3 Trajectory export: at the end, export this conversation's own transcript (the complete message and tool trace of this frame, read in pages until it is no longer truncated) to logs/transcript.jsonl.
- Add it to trajectory.tar.xz along with logs/trajectory.jsonl.
- If the bundle would exceed 200 MB, keep the full file in final/evidence/ split into numbered parts under 200 MB, with a summary file. Never drop content silently (s9).

8.4 final/UPLOAD_LIST.md: an ordered table with
- upload order, board, package path, prediction sha256;
- the evidence files to attach (trajectory + prompts + harness);
- the FORM fields;
- the phase constraint (Rules s11): P2 = at most 8 scored submissions per task per UTC day (P1 = 20); P3 = 2 per board for the whole phase, PRIMARY then HEDGE.

Plus one sentence telling the operator: upload these unchanged and in this order, choosing nothing.

8.5 Also write:
- final/FINAL_MANIFEST.json;
- deqt/ code with reproduce.sh per task; seeds; environment snapshot;
- local_selection_log.json, decision_log.md, state_table.csv, evidence_ledger.json;
- method_summary.md, as required for prizes (s14), containing:
  - the approach and the design decisions that mattered;
  - what was trained on what;
  - every external source with its stages and the removal of in-window cells;
  - the shared-architecture claim (Section 3), naming what is common across tasks, what differs and where the boundary falls;
  - the organiser answers relied on;
- DATA_SOURCES.md, the governance files, reviewer_findings.md.
- Credit Dr Qingquan Zhang and Dr Neil Chi (UCSD) for the data; cite every external dataset.

8.6 **Release gate.** Before writing RUN_COMPLETE, a fresh-context reviewer audits R1-R8 compliance, re-scores 3 logged local selections, and checks every package against UPLOAD_LIST and the sha256s. Fix and re-audit until no failure remains; warnings are fixed or documented in reviewer_findings.md.

======================================================================
9. BUDGET, STOP RULE, FALLBACKS
======================================================================
9.1 Budget: run_config wall_clock_hours, submissions and evidence MB. At 85% of any budget, stop exploring and build the deliverables.

9.2 Stop: every enabled board has its package(s), the release gate has passed, and the deliverables are written. In DEV mode, stop exploring a task after two rounds without a local gain above threshold.

9.3 Fallbacks:
- **A board's format cannot be determined from the pages:** follow the pattern of the released training files for that task, and flag FORMAT-UNVERIFIED in UPLOAD_LIST so the operator runs the site's free format check first.
- **A source is not cleared by the rules:** do not use it; log it.
- **A task cannot be completed within budget:** still package a contract-valid floor-guard file for each of its boards. A board never attempted scores 0.

END OF PROMPT v11.1
