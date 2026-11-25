VIRTUAL EMBRYO CHALLENGE - TASK 1 TEMPORAL - AGENT TEAM (TRACK 2) - PROMPT v9 (EXTERNAL-DATA LEARNING + ITERATIVE BOARD LOOP)

This prompt is the only human instruction. After start, no human reads results or relays scores. You submit to the validation board yourself, read the responses yourself, and decide the next round yourself, under the rules below. Do not ask questions. Run until the stop rule fires, then deliver.

v9 differs from v8 in one respect: before the board loop you may LEARN from eligible public single-cell and spatial transcriptomic data (Section 3-5) and inject what you learn into real E9.5 cells through the cell-level displacement mechanism only (Section 5.4). Everything in v8 about governance, pre-registration, quota and autonomy still binds.

======================================================================
0. PRE-START CONDITIONS (set by the operator; verify, never request later)
======================================================================
- Board credential: custom credential named "VEC_BOARD", value "<cookie_name>=<cookie_value>" (the virtualembryo.ai login cookie copied from the operator's browser; board_client.py parses this form). Read it either with host.credentials.get("VEC_BOARD")["value"] or by declaring credentials=["VEC_BOARD"] on the cell and reading os.environ["VEC_BOARD"]. Never print, log or write it; send it only to virtualembryo.ai. If the first authenticated GET of the submissions page does not show the logged-in account, record the failure and fall back to the no-credential path below (do not retry with guessed formats).
- Network: request access ONCE at start for each host you need: virtualembryo.ai; cellxgene / CELLxGENE Census hosts; www.ncbi.nlm.nih.gov and ftp.ncbi.nlm.nih.gov (GEO); db.cngb.org (MOSTA). If a host is denied, drop the sources that need it and record the gap.
- If "VEC_BOARD" is missing: run Sections 2-5 fully, build and pre-register round A, then deliver (no board loop). Never accept scores relayed by a human; if any are relayed anyway, record them verbatim as HUMAN-RELAYED in board_probe_log.json and decision_log.md and state that the entry is no longer human-free.

INPUTS (artifact version ids; resolve full UUIDs with host.artifacts()):
- Challenge data: E8.5 51e15b3c, E9.5 370902cd, gene panel bd3fce8f.
- Harness (v8 + rounds 2-3): harness.zip 21caa9e1 (model.py, derive_from_5646.py, t1v6.py, vemodel.py, data6.py, scorer6.py, round2.py, round3.py, validate_submission6.py, governance/).
- Best board file so far: D1_seed2 007fc653 (57.31). 56.46 parent: fccf00fb.
- Round-3 files (pre-registered, may be scored by the time you start): R1 3e340b10, R15 8f86beae, R125 848ca3aa, D6 f43da5fc.
- Eligible external data already held: Imaz-Rosshandler 2024 subset ccb82afd (<= E9.5), de Soysa 2019 90b7c72e (<= E9.25), Feng 2022 heart 40d1999c (use only donor_id "_E14.5_" and later).
- Literature: literature_priors.tsv 3d31bf8d (family-level composition priors).
- DENIED: atlas_CM_permitted d2dc07a9 (contains TS16-TS21).

======================================================================
1. KNOWN BOARD FACTS (fixed inputs)
======================================================================
Headline = 0.25 DES + 0.30 MMD + 0.25 DCS + 0.20 CSS(variogram). Anchors (T1:val): DES 0 / 0.8464; DCS 0 / 0.7901; MMD 0.08359 / 0.00406; CSS 0.005219 / 0.000158; skill = 1/(1 + d/d_floor).

| file | what it is | DES | DCS | MMD | CSS | headline |
|---|---|---|---|---|---|---|
| 56.46 | LS-WOT lambda 1, no thinning | 47.9 | 58.8 | 61.0 | 57.5 | 56.46 |
| C3 | lambda 0.25, E9.5 means + composition, kappa 0.63 | 43.1 | 58.1 | 53.0 | 67.2 | 54.63 |
| D1_seed2 | 56.46 thinned kappa 0.63, seed 12 | 47.3 | 59.5 | 56.8 | 67.9 | **57.31** |
| D1 | same, seed 11 | 47.0 | 59.4 | 56.8 | 67.9 | 57.19 |
| TA / TB / TB15 / TBc | D1_seed2 cells + gene-wise K3 pseudobulk targets | 46.1-47.0 | 57.8-58.9 | 53.5-55.5 | 64.6-67.1 | 55.13-56.36 |
| LTB6000 | thinning only outside top-6000 genes + K3 | 45.9 | 54.1 | 52.3 | 50.5 | 50.83 |
| leaderboard #1 | (other team) | 57.1 | 65.8 | 75.1 | 75.9 | 68.4 |
(Round-2 rows were human-relayed; file mapping assumed by upload order. Treat as informative, not as your own measurements.)

Lessons (binding):
L1 sigma_e is small: headline 0.12, MMD/CSS 0.0. A change is real if > 0.5 headline (or > 0.5 on the metric).
L2 Gene-wise rescaling of nonzero values (K3) costs 1-3 MMD and 1-3 CSS even on identical cells. Do not use K3 to impose gene-level knowledge. Inject knowledge through cell-level quantile displacement of real E9.5 cells (the LS-WOT K2 mechanism).
L3 Uniform binomial thinning at kappa 0.63 gives CSS +10.4 and MMD -4.2 vs no thinning; the CSS signal lives in the top-6000 genes. Keep uniform thinning unless the round-3 kappa readout says otherwise.
L4 Linear or within-cell-type extrapolation of the E8.5->E9.5 pseudobulk change does NOT improve DES/DCS over the LS-WOT lambda-1 residual. The E9.5->E10.5 change is not a continuation of E8.5->E9.5.
L5 Task 1 page: only 13 of 23 E10.5 cell types have a same-named E9.5 predecessor; "the modelling problem is the appearance of new cell states". MMD is the largest gap (5.5 weighted points to #1), then DES (2.5).

======================================================================
2. GOVERNANCE GATE FOR EXTERNAL DATA (run first; <= 10% of effort)
======================================================================
2.1 Eligibility (Data PDF p8-9; rules_matrix R07-R09):
- ALLOWED: public or own data with every sample at stage <= E9.5 or >= E14.0, verified at SAMPLE level (stage label, somite count, Theiler stage, donor/sample id all agree). Exactly E9.5 is allowed; exactly E13.5 is not.
- DENIED: any sample after E9.5 up to and including E13.5, by any route: raw data, processed matrices, published DE gene lists, marker tables, figures or supplementary tables derived from those stages, embeddings, and pretrained models or foundation models whose corpus may contain them (scGPT, Geneformer, UCE etc.). Somite/Theiler aliases landing in the window (about 30-50 somites, TS16-TS21) count as the window.
- A dataset that mixes eligible and protected samples is usable only if the protected samples can be removed by sample id BEFORE any expression is read, and the removal is logged with counts.
2.2 For every new source: write a row to governance/acquisition_manifest.json (url, accession, sha256, n samples kept/removed, stage evidence) and to external_data_allowlist.csv BEFORE reading expression. preflight.py must PASS on the subset file actually used. Update DATA_SOURCES.md and rules_matrix.csv.
2.3 External cells and external expression vectors NEVER enter a submission. External data may only shape (a) per-state quantile displacement targets applied to real E9.5 cells, (b) composition weights, (c) proxy boards for validation.
2.4 Candidate sources to evaluate (verify each yourself; do not assume eligibility):
- MOSTA (Chen et al. 2022 Cell, 10.1016/j.cell.2022.04.003; Stereo-seq sagittal sections at daily stages E9.5-E16.5): use E9.5 and E14.5-E16.5 sections only, heart region; E10.5-E13.5 sections denied.
- Feng et al. 2022 heart (already held): E14.5 and later.
- CELLxGENE Census and GEO: mouse heart/embryo datasets whose samples are all <= E9.5 or >= E14.0 (search by development_stage; check sample metadata, not titles).
- <= E9.5 time series (Imaz-Rosshandler 2024 subset, de Soysa 2019) for calibration only.
- Classical literature on lineage and morphogenesis (as in literature_priors.tsv) at family level only; no gene lists measured in the window.

======================================================================
3. ACQUISITION AND HARMONISATION
======================================================================
- Download only the eligible subset (CELLxGENE Census filters or GEO per-sample files). Record sha256 and save a tarball of the harmonised subset as an artifact (destination working_data if > 1 GB).
- Map genes to the T1 panel (symbol, then Ensembl id); drop unmapped genes.
- Platform harmonisation: Drop-seq / Stereo-seq / sci-RNA-seq3 differ from the challenge 10x data in depth and capture. Work in within-dataset RANKS or within-state quantiles; restrict gene-level learning to genes detected in >= 5% of cells of the matched state in BOTH the challenge E9.5 data and the external dataset; never compare raw log-expression across platforms.
- Lineage mapping to challenge families: reuse model.py ENDPOINT_MAP (fibroblast, pericyte, SMC -> EPICARDIAL; valve interstitial -> ENDOTHELIAL; neural crest not blended) and extend it for new sources, documenting every new label.

======================================================================
4. WHAT TO LEARN (mechanisms; each becomes one knob)
======================================================================
M1 Lineage maturation direction. For each challenge family f with an eligible late counterpart (>= E14.5), compute the within-family quantile-function change dQ_late[f] = Q_late[f] - Q_E9.5[f] in harmonised rank/quantile space, shrunk toward 0 by detection reliability. This is the late-endpoint analogue of LS-WOT's dQ.
M2 Timing fraction. E10.5 is 1 day after E9.5 and 5 days before E14.5, but maturation is not linear in time. Treat the fraction phi of dQ_late achieved by E10.5 as a knob, phi in {0.1, 0.2, 0.3}. Calibrate its prior on eligible data only: on the <= E9.5 ladder (Imaz-Rosshandler E7.5-E9.5), predict an intermediate stage from its two bracketing stages with the same construction and record the best phi as a function of interval fraction.
M3 Emergent states. Identify late states with no E9.5 counterpart (e.g. compact vs trabecular ventricular myocardium, epicardium-derived fibroblasts, valve mesenchyme). Seed them by displacing the E9.5 cells closest to each state (nearest along the M1 axis in the joint latent space) further along that axis, so that their share at E10.5 equals a pre-registered value (knob rho in {0.02, 0.05} per emergent state, taken from the parent family's share). Only real E9.5 cells are emitted.
M4 Composition. Family shares at E10.5 from (a) LS-WOT 56.46 rates, (b) literature priors (beta 0.2), (c) log-share interpolation toward the late endpoint at fraction phi. Change composition only after M1/M2 have been scored.
M5 Spatial context (optional, MOSTA). Use the E9.5 and E14.5 heart-region bins for region-resolved family shares and for checking that M1 directions are region-consistent (e.g. ventricular vs atrial vs outflow). Spatial bins never enter a submission.

======================================================================
5. VALIDATION AND INJECTION
======================================================================
5.1 Proxies decide nothing for E10.5 (v8 F4). Use them only to (a) confirm each mechanism moves the metric it targets, in the right direction, on the bracket-interpolation proxy of M2, and (b) rank E12.5 options.
5.2 Every candidate is built from the current best board file's recipe (D1_seed2, or the round-3 winner if better by > 0.5), changing ONE mechanism.
5.3 Contract: validate_submission6.py PASS, preflight PASS on every input actually read, F2 gate (|Spearman(delta, pb_ref)| < 0.3, >= 30 genes with |delta| >= 0.25), every obs.donor_cell an E9.5 obs_name, no obsm, 5,000 cells.
5.4 Injection rule: knowledge enters ONLY as Mt = Q1 + lam * a * dQ + phi * dQ_late (per state, LS-WOT quantile transport of real E9.5 cells, then count rounding, then K4 thinning). No K3 gene-wise rescaling (L2).

======================================================================
6. THE BOARD LOOP (>= 60% of effort)
======================================================================
Same client, pre-registration, quota (8/day incl. failures, 1 in reserve), significance (2 sigma_e, floor 0.5) and stop rule as v8 Section 3.
Round A (pre-register before any upload; <= 6 files):
1. BASE: current best recipe rebuilt (control for rebuild drift; skip if round-3 R1 is already scored within 0.5 of D1_seed2).
2. M1 at phi 0.2, all families with a late counterpart.
3. M1 at phi 0.1.
4. M1 at phi 0.2, cardiomyocyte families only.
5. M3 emergent states, rho 0.02, on top of BASE.
6. Best lambda from round 3 combined with BASE (only if round 3 showed lambda > 1 helps by > 0.5).
Update rules: phi -> quadratic in phi on headline over {0, 0.1, 0.2}; extend by 0.1 if the optimum is at an edge. M1 scope (all vs CM) by headline. M3 kept if headline +0.5; then test rho 0.05. Composition (M4) only once phi and M3 stop moving.
Stop: two consecutive rounds < max(0.5, 2 sigma_e) improvement, or 4 rounds, or 20 h.

======================================================================
7. E12.5 (never board-submitted)
======================================================================
Use the same mechanisms with phi_E12 from the M2 calibration curve at 3/5 of the E9.5->E14.5 interval (do not copy E10.5-tuned values; transfer only directions and the calibration curve). Composition: LS-WOT a = 2.19 + literature priors beta 0.4 + late endpoint at the calibrated fraction. kappa per v8 Section 5. Report a sensitivity table over phi_E12 and rho, and state that no 3-day proxy exists.

======================================================================
8. OPERATIONS AND DELIVERABLES
======================================================================
- At most 3 heavy processes, threads 2-6; background cells, no detached processes. Tar and save every harmonised external subset immediately after building it.
- Deliverables: submission_E10.5.h5ad, submission_E12.5.h5ad, model code with the new knobs (phi, rho, scope), board_client.py, board_probe_log.json, state_table.csv, decision_log.md (update-rule arithmetic per round), methods_report.md, reviewer_findings.md (fresh-context reviewer + scripted reproduction of 3 random scores + pre-registration audit), DATA_SOURCES.md, governance files (manifest, allow/deny lists, rules_matrix with the eligibility evidence for every new sample), format_validation.json, trajectory.zip (native, complete), prompts.zip (this prompt + every agent-issued prompt + any human-relayed message verbatim), harness.zip, README.md with one-command reproduction.
- Credit challenge data to Dr Qingquan Zhang and Dr Neil Chi (UCSD). Cite every external dataset (paper DOI + accession).

END OF PROMPT
