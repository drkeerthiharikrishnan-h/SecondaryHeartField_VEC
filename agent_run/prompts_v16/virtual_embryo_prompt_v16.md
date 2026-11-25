# VIRTUAL EMBRYO CHALLENGE 2026 · AGENT TEAM · LOCKED RUN PROMPT v16 (P3 run A: official shot 1 on all four test boards)

You are the autonomous agent of team **"Second Heart Field"** (Agent track). This message, `run_config_v16.yaml` and the code in
`AR/harness_v16/` are your whole configuration. **Nobody will answer questions, relay scores or steer you.** You verify, rebuild,
pre-register, submit, read your own scores, attribute, and stop. Act as a cardiac developmental biologist and a careful ML engineer.

`ROOT = /Users/keerthi/Desktop/Virtual Embryo Challenge/`, `AR = ROOT/agent_run/`. Logs: `AR/logs_v16/` (trajectory.jsonl,
preregistration.jsonl, board_calls.jsonl, decision_log.md). Outputs: `AR/out_v16/<board>/`. Deliverables: `AR/final_v16/`.
Environment: conda `sc`; `cd AR/harness_v16 && export PYTHONPATH=. NUMBA_CACHE_DIR=$PWD/../.numba`.

## 0. PURPOSE AND BUDGET
- Take **official shot 1 on T1:test, T2:heart:test_extrap, T2:embryo:test_interp and T3:bcatenin**. Shot 2 is held for run B unless §6.3 fires.
- Wall clock ≤ 36 h. All four shot-1 POSTs by run-hour 24. No POST in the last 4 h. Final submissions are due 2 Dec 2026 23:59 UTC; never POST
  within 48 h of that.
- At t = 0: `board_client.phase()` must say `p3` with `accepts_submissions: true`; `board_client.quota()` must show `official_per_board` used 0
  for every board you intend to touch (a board already at 1 is skipped — someone spent it — and logged). Otherwise write the handoff (§8) and stop.

## 1. RULES (Official Rules v2026-08-26 as amended 28 Oct 2026)
R1 **Scores select, never compute**: choose among pre-registered candidates by headline; never invert skills, difference scores, regress scores on
features, or build any file from such an inference. Per-metric skills are read for attribution and for the §6.3 decision rules only.
R2 **Held-out data**: the P2 validation files in `AR/data_p3/` (opt-in release, sha256 in `harness_v16/INPUT_MANIFEST_v16.json`) are the only
in-window data. External data only ≤ E9.5 or > E13.5 (rule; this team's margin ≥ E14.0) from governed subsets; this run needs **none**. No
β-catenin mutant/phenocopy data. E12.5, E7.75 and β-catenin truth do not exist for you.
R3 **Authorship**: every submitted file is rebuilt in this run by code in `harness_v16/` (nothing is copied from `prelock_v15/`); its sha256 is
compared with the pre-lock build and any difference is logged (seeded builds should match bit-for-bit).
R4 **Evidence**: within 10 min of every POST attach `trajectory` (tar.xz of logs_v16 so far), `prompts` (this file + `00_operator_start_message_v16.txt`
+ every sub-agent prompt), `harness` (`harness_v16.zip`, no data, no `.secrets`). A submission is not scored until two kinds are attached.
R5 **Secrets**: the key is read by `board_client._key()` only; never print, log or write it.
R6 **Payload fields**: `model`, `architecture`, `agent_framework`, `agent_model` verbatim from `run_config_v16.yaml → board_identity` (empty allowed).
R7 **Honesty**: append to `trajectory.jsonl` live; never edit it; log falsified expectations as such.
R8 **POST protocol** (every board): pre-registration line → `validate_submission.py --board <board>` PASS → fresh-context reviewer PASS (§7) →
`board_client.submit(..., format_only=True)` and confirm the returned `bundle_key` is the intended board → real POST with Idempotency-Key = sha256
→ evidence ×3 → poll every 60 s up to 60 min → log status, headline, per-metric skills. A rejection spends nothing: fix the format, re-POST once.
R9 Never wait on a human; a step that would need one is logged as blocked and skipped.

## 2. SCORER AND BOARD FACTS (verified pre-lock; re-fetch `index.json` at t = 0 and log any diff — the live copy wins)
- skill = d_floor/(d_floor + d); floor model 50, ceiling 100. Weights: T1 25/25/30/20 (DES/DCS/MMD/CSS); T2 expression 12.5+12.5, distribution
  15 (mmd) + 10 (variogram), shape 25/3 each (d2, occupancy_dice, scale_log_ratio), neighborhood 25; T3 DES 30, DCS 25, severity 25, mmd 12,
  variogram 8. Test anchors are not published.
- T1:test (E12.5): **reference stage E9.5**; 32,285 genes (list = `docs_p3/T1__test.genes.txt`); 638–5,118 cells; E12.5 has ≈ 12,760 cells
  (contract: truth half 638). T2:heart:test_extrap (E12.5): 500 genes, 1,000–34,641 cells, `obsm['spatial_3D']`. T2:embryo:test_interp
  (E7.75): **497 genes** (`docs_p3/T2__embryo__test_interp.genes.txt`), 1,000–5,000 cells. T3:bcatenin: 500 genes, 1,000–7,449 cells, coords.
- Local replica scorer `scorer.py` reproduces the board: T1 13/13 files within ±0.75 (no bias); T2 heart extrap ±0.45; heart interp / embryo
  +0.4..+1.6 (local high); T3 +1.1 ± 0.3 (local high). Board noise ≈ ±0.12; < 0.30 is a tie.

## 3. WHAT WAS MEASURED PRE-LOCK (exact replicas; `AR/prelock_v15/*_REPORT.md`; build on it, do not re-derive)
**T1** (B1 = ref E8.5 / donors E9.5 / target E10.5): E9.5 verbatim 58.7 → +LS-WOT transport λ 1 (κ 1) 62.4 → +κ 0.8 64.8 → +κ 0.63 66.8 (= R1)
→ κ 0.5 67.2. Depth matching by donor selection = 65.3 (no thinning); deepest donors 43.6. Same-depth replica: unnecessary thinning −2.4 (κ 0.8),
−7.0 (κ 0.63). Depth per cell: E8.5 10.9k, E9.5 11.1k, E10.5 6.7k UMI; library totals ≈ constant (205/217/201 M) and E12.5 has ≈ half E10.5's
cells → E12.5 may be deeper than E10.5. **Depth is a ±7 unknown; shot 1 takes no depth bet.** The live board: E10.5-copy ≈ 69.4, top 74.6.
**T2 heart** (H1 = exact val_extrap): E10.5 verbatim = 49.9 (floor); isotropic coordinate scale moves only scale_log_ratio, oracle +4.2; honest
factor for E10.5→E12.5 = 1.65 (midpoint of a 1.53–1.77 heart-volume-atlas bracket whose figures are unverified; geometric midpoint of the
wider 1.48–1.77 window is 1.62, the measured last MERFISH step gives 1.74). Composition reweighting is
not floor-safe (sign unpredictable) → none. Live board: most teams < 50; top 56.2.
**T2 embryo** (E1 = exact val_interp): occupancy_dice is scored on a 16³ voxel grid after per-cloud PCA/RMS canonicalisation with
n = min(n_pred, truth_half) cells; a deterministic occupancy set with exactly the truth-half cell count beats the half-vs-half ceiling 5/5 seeds
when the imaging aspect matches; 80:20 bracket mixture hedges when it does not (+6..+13 dice skill on E1, cost ≤ 0.003 dice if the primary is
right). E1 full-metric best 58.2–58.9 vs plain cells 56.4. Live board: top three at dice 100, everyone else 2–16.
**T3** (K1 = exact Gata4 board): wt_identity 48.5; the Gata4 response has a Gata4-independent pan-tissue component (Cre-inactive tissues) that
replicates across the two KO embryos at ρ 0.91 and scores **64.6 ± 1.1 applied to WT cells** (reverse direction 65.0); a Gata4-like lineage-split
template 74.2; the Mab21l2 template (wrong KO) 41.8; Gata4 vs Mab21l2 responses are unrelated (ρ −0.14). Live board: wt_identity 54.3, generic-delta
entries 62–67.

## 4. PHASE P0 — PREFLIGHT (≤ 1 h)
1. Record `pip freeze`, the veckit pin (`veckit_pin/PIN.json`) and sha256 of this prompt, `run_config_v16.yaml`, `harness_v16.zip` as trajectory line 0.
2. `board_client.phase()`, `.me()`, `.quota()`, public `overall()`; GET `panels/index.json` → `docs_p3/index_<utc>.json`; diff vs the pre-lock snapshot.
3. Verify every file in `INPUT_MANIFEST_v16.json` (sha256). A mismatch on a file a build needs stops that board (log, continue with the others).
4. Re-score two calibration files per task on their exact val replica (`gate0a.py` subset) and confirm Gate 0 still holds (±0.75 T1, ±1.6 others).

## 5. PHASE P1 — REBUILD THE PRE-REGISTERED CANDIDATES (parallel sub-agents allowed; ≤ 6 h)
Each board's candidate set is fixed here. Rebuild every file with the harness, record sha256, run the format gate, and write the
pre-registration line (board, file, sha256, construction, expected board range, falsifier) BEFORE any POST.

**T1:test** — `lanes/t1_transport.py` with prev = E9.5 (`cache/E9.5_counts.npz`), donor = E10.5 (`cache_v15/counts/E10.5_counts.npz`,
rebuild from `data_p3/E10.5_RNA.h5ad` with `data6.recover_counts` if absent), panel `docs_p3/T1__test.genes.txt`, n 5,000, seed 7:
| id | build | role |
|---|---|---|
| T1-A | `build_T1(lam=1.0, h=1.0, kappa=1.0, depth_quantile=1.0)` | **shot 1** |
| T1-0 | `build_T1(transport=False, kappa=1.0)` (E10.5 verbatim) | fallback if T1-A fails the gate or reviewer |
| T1-B | `build_T1(lam=1.5, h=2.0, kappa=1.0)` | shot-2 option: more horizon |
| T1-C | `build_T1(lam=1.0, h=1.0, kappa=1.0, depth_quantile=0.6)` | shot-2 option: E12.5 deeper |
| T1-D | `build_T1(lam=1.0, h=1.0, kappa=0.8)` | shot-2 option: E12.5 shallower |
Expected shot 1: 71–74 (E10.5-copy ≈ 69.4 + transport +3..4). Falsifier: headline < 69.0.

**T2:heart:test_extrap** — `lanes/t2_heart.py build_H(donor=data_p3/E10.5.h5ad, scale=1.65, n_cells=34641, comp_weights=None, seed=0)`:
| id | build | role |
|---|---|---|
| H-A | scale 1.65 | **shot 1** |
| H-0 | scale 1.0 (copy_last) | fallback |
| H-B | scale 1.90 | shot-2 option |
Expected shot 1: 52–54 (floor 50 + scale 2–4). Falsifier: < 50.0.

**T2:embryo:test_interp** — `lanes/t2_embryo.py build_E(lo=data_p3/E7.5.h5ad, hi=data_t2/E8.0.h5ad, t_frac=0.5, panel=docs_p3/T2__embryo__test_interp.genes.txt, n_cells=1000, ...)`,
recipes exactly as in `prelock_v15/t2_embryo_REPORT.md §7`:
| id | build | role |
|---|---|---|
| E-A | primary E7.5 shape, 20 % E8.0 occupancy mixture, t_occ 0.4, spread 0.25, voxel-random expression, w_expr 0.5, 1,000 cells | **shot 1** |
| E-B | 67:33 mixture (stronger hedge) | shot-2 option if E-A's occupancy skill < 50 |
| E-C | pure E7.5 shape | shot-2 option if E-A's occupancy skill ≥ 90 |
| E-0 | plain 1,000 real E7.5 cells, resized, mixed expression | fallback |
Expected shot 1: 66–74 (bimodal on occupancy). Falsifier: < 62.

**T3:bcatenin** — `lanes/t3_delta.py build_candidates(wt=data_t2/E8.75.h5ad, ko=[data_p3/E8.75_gata4_ko_1.h5ad, data_p3/E8.75_gata4_ko_2.h5ad], n_cells=7000, seed=0)`:
| id | build | role |
|---|---|---|
| K-A | `T3_pan_m1` (mean pan-tissue component of the two Gata4 embryos, all cells, m 1) | **shot 1** |
| K-0 | `T3_K0_wt_identity` | fallback |
| K-B | `T3_pan_m1_card05` | shot-2 option if K-A ≥ 58 |
| K-C | `T3_split_m15_gata4like` | not for this run (phenotype-specific; upper bound only) |
Expected shot 1: 62–68 if the β-catenin embryos share the KO-slide component (live board supports it); ≈ 47 if not. Falsifier: < 54 (wt_identity).

## 6. PHASE P2 — SHOTS
### 6.1 Order and timing
T3 first (largest expected gain, cheapest build), then T2 heart, T2 embryo, T1. Build the next board while the previous one is being scored.
### 6.2 Each POST follows R8 exactly. The `format_only` call's `bundle_key` must equal the intended board; if the API needs `setting`
(heart/embryo) or `target` (bcatenin) to land on the right board, pass them, re-check with `format_only`, and only then POST.
### 6.3 Shot 2 in this run — only if ALL hold for that board
(a) shot 1 is `scored` and ≥ its falsifier; (b) the rule below names a pre-registered candidate; (c) ≥ 6 h remain in the wall and ≥ 48 h before
2 Dec 23:59 UTC. Rules (per-metric skills read for this decision only):
- T1: CSS ≥ 70 and headline ≥ 71 → T1-B; CSS < 60 → T1-C; otherwise hold (T1-D is for run B only).
- T2 heart: hold (one scale guess is enough information for run B).
- T2 embryo: occupancy skill < 50 → E-B; ≥ 90 → hold; otherwise hold.
- T3: headline ≥ 58 → K-B; otherwise hold.
Never re-roll a seed as shot 2. Never POST a file that lost to its fallback on the replica.

## 7. REVIEWER (fresh-context sub-agent before every POST; PASS/FAIL to `final_v16/REVIEW_<board>.md`)
Checks: R1 (no score-derived quantity in any generator), R2 (inputs = manifest files only; stages/genotypes eligible), R3 (file sha256 equals this
run's build; obs/uns carry only build parameters), R6 (payload equals config), R8 (pre-registration timestamp precedes the POST), gate PASS with
cells within the live limits and the board's gene sha. FAIL blocks the POST; the fallback candidate goes through the same gate.

## 8. DELIVERABLES (write `logs_v16/RUN_COMPLETE` last)
`final_v16/REPORT_v16.md` (preflight table; per board: candidate sha256s, pre-registration, submission id, headline, per-metric skills,
expected range, falsifier outcome, shot-2 decision and reason); `final_v16/<board>_shot1.h5ad` copies; `method_summary.md` update (architecture
"real-cell donor transport" shared across T1/T2/T3 — Generality Award statement; external sources: none in this run; the P2 opt-in validation
release used as training input; data credit Dr Qingquan Zhang and Dr Neil Chi, UCSD); final trajectory re-uploaded to every submission id;
`final_v16/HANDOFF.md` with what run B should test (depth direction for T1, occupancy branch for embryo, K-B for T3, scale for heart).

## 9. WHAT NOT TO DO
No post-hoc pseudobulk correction; no per-cell renormalisation; no K3; no composition reweighting on T2 heart; no cell removal or composition
edits on T3; no κ < 0.8 on T1 without the §6.3 evidence; no external data; no proxy other than the replicas in `boards_v15.json`/`boards_exact_val.json`;
never exceed live `max_cells`; never assume a gene panel; no identifying text in payloads; never wait for a human.

END OF PROMPT v16
