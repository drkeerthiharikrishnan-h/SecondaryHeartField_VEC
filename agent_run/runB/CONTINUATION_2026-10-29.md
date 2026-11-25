# Virtual Embryo Challenge — continuation brief (written 29 Oct 2026; read this first in a new session)

Team **Second Heart Field**, Agent track (captain Keerthi). ROOT = `/Users/keerthi/Desktop/Virtual Embryo Challenge/`, AR = `ROOT/agent_run/`.
Conda env `sc`; run code from `AR/harness_v16` with `PYTHONPATH=. NUMBA_CACHE_DIR=$PWD/../.numba`. API key: `AR/.secrets/vec_api_key` (never print).
Host grants needed: `ROOT` (rw). The user prefers short, plain answers; wants to review every candidate table before any POST; nothing is ever POSTed without an explicit go.

## 1. Where we are (29 Oct)
P3 (final test phase) since 27 Oct 16:00 UTC; **final submissions due 2 Dec 2026 23:59 UTC**; 2 official shots per board for the whole phase; board keeps the better.
**Shot 1 taken on all four boards (29 Oct); one shot left on each.** Standing **179.54, Agent rank 6/9** (top-5 cut 181.47; agent #1 191.46).
| board | shot-1 file | submission id | headline | per-metric skill |
|---|---|---|---|---|
| T1:test (E12.5) | T1-A `out_v16/T1_test/T1_lswot_l1_h1_k1.h5ad` | 313ee4e6688f468092464e5f87dfde3c | **68.56** (17/28) | DES 66.3 · DCS 76.7 · MMD 66.8 · CSS 63.9 |
| T2:heart:test_extrap (E12.5) | H-A E10.5 cells ×1.65, 20,000 cells | 841e22d0dbb64e8ba85ac7273ea022e5 | **48.43** (19/28) | DES 50.5 · DCS 59.7 · MMD 38.3 · var 51.5 · d2 65.2 · occ 45.1 · scale 55.4 · nbhd 45.2 |
| T2:embryo:test_interp (E7.75) | E-A E7.5-shape 80:20, 1,000 cells | 0ee8e2c221604d1196c289552a26dc49 | **63.42** (27/29) | DES 66.0 · DCS 69.0 · MMD 63.7 · var 63.0 · d2 71.9 · **occ 3.2** · scale 93.8 · nbhd 66.4 |
| T3:bcatenin (E8.75) | K-A pan-tissue Gata4 template | 469588d27fa14d63b80f65d0aef0bbff | **55.07** (14/27) | DES 52.0 · DCS 54.6 · sev 73.0 · MMD 37.4 · var 38.6 |
Evidence (trajectory, prompts, harness) attached to all four. Operator log: `AR/logs_v16/operator_submission_log.jsonl`. Run A report: `AR/final_v16/REPORT_v16.md`.
A rejected heart upload (34,641 cells; id b5b2aad8…) spent nothing.

## 2. Verified facts that drive every decision
- **T1:test reference = E9.5** (contract: max 5118 = 3×1706; truth half 638 → E12.5 ≈ 12,760 cells). E10.5 cells verbatim ≈ 69.4 on the board. Our transport lost CSS because the continued E9.5→E10.5 change carries the depth drop (E10.5 6.7k vs E9.5 11.1k UMI/cell).
- **Heart floor = E9.5 cells** (every E10.5-based entry sits at MMD≈38). E10.5 heart file is a different dissection (168k cells, 29 % pharyngeal mesoderm, 56 counts/cell). Local heart replica does NOT reflect the E10.5→E12.5 step — do not tune on it.
- **Embryo: E7.75 is not E7.5-shaped** (occupancy 3.2). Sectioning: E7.5 is the outlier (34×14 µm, near-isotropic canonical axes); E7.25 ≈ E8.0 share one aspect profile. occupancy_dice: 16³ voxel grid after per-cloud PCA/RMS canonicalisation, n = min(n_pred, truth_half) cells; deterministic occupancy with exactly truth-half cells beats the ceiling when the aspect matches.
- **T3:** Gata4 vs Mab21l2 responses unrelated (ρ −0.14); the Gata4 response has a pan-embryo component (Cre-inactive tissues, replicates ρ 0.91 across embryos); it transferred only weakly to β-catenin (+0.8 over wt_identity 54.3); dense shifts cost MMD/variogram ~12 each. Shifting 30 % of cells by 3× keeps the pseudobulk signal and recovers variogram (K1: 32→47).
- **Local scorer** `AR/harness_v16/scorer.py` reproduces the board on validation replicas (T1 ±0.75 no bias; heart extrap ±0.45; interp/embryo +0.4..1.6; T3 +1.1 constant). Exact val boards: `AR/harness_v16/boards_exact_val.json`; replicas: `boards_v15.json`.
- **API:** P3 POST needs `confirm_final=true`; T2 needs `setting` (heart/embryo) AND `mode` (extrap/interp); T3 `target=bcatenin`; `format_only=true` probe is free and returns `bundle_key`. Scorer heart cap is 500–25,179 cells although the contract says 1,000–34,641. Platform safety gate: every POST needs the user's approval card; the locked run cannot POST by itself — the operator submits the completed run's output (Rules §9 permits choosing which completed run to submit).
- **Rules:** scores select, never compute (no inverting skills to raw metrics — e.g. never derive the E12.5 heart size from the scale skill); external data only ≤ E9.5 or > E13.5 (team margin ≥ E14.0), disclosed; no β-catenin mutant/phenocopy data; evidence required for prizes; nothing POSTed in the last 48 h.

## 3. Shot-2 candidates already built and gated (frozen; sha256[:16])
| board | recommended | sha | path | expected |
|---|---|---|---|---|
| T1 | **T1-DN** depth-neutral transport λ1 h1 κ1 (validated +2.6 on the depth replica: verbatim 64.2 / naive 63.3 / depth-neutral 66.8) | f454057edf138945 | `out_v16/T1_test/T1_lswot_l1_h1_k1_depthneutral.h5ad` | 71–72 |
| T1 alt | T1-0 E10.5 verbatim | fef91458e1c2d701 | `out_v16/T1_test/T1_0_E10.5_verbatim_k1.h5ad` | ≈ 69.4 |
| heart | **E9.5 cells ×2.0, 20,000** (floor 50 guaranteed + scale) | b2f5c4a41f9f07e8 | `cache_v15/t2_heart_runB/T2_heart_E12.5_fromE9.5_s2.00_n20000_seed0.h5ad` | 52–55 |
| embryo | **E-2A** E8.0-primary 80:20 (high-variance bet) | 3ece281881b04be1 | `cache_v15/t2_embryo_runB/E7.75_hiprimary_mix80_20_n1000.h5ad` | 71 if E8.0-like, else 63 stands |
| embryo alts | E-2B 67:33 `5def3fda3904e63f`; E-2C pure `bd6b5c0c9e1c5cc8`; E-B (E7.5 primary 67:33) `59837b4b0ece1228` | | same folder | |
| T3 | **K-2A** pan-mean, 30 % cells, m 3, 7,000 cells (or hold) | 2452e72418379d1d | `cache_v15/t3_runB/T3_pan_mean_30pct_m3.h5ad` | 56–57 |
Review document with evidence: `AR/runB/RUNB_REVIEW.md` (v3). Lane code: `AR/harness_v16/lanes/{t1_transport,t2_heart,t2_embryo,t3_delta}.py` (`build_T1(..., depth_neutral=True)` is the new flag).

## 4. Agreed plan (user chose to use the month)
- **3–14 Nov sprints** (all locally validated): T1 external E14.5 anchor (Feng/OMG governed) on exact val board B2 + depth-matched donors with depth-neutral transport; embryo low-variance alternatives (plain real-cell mixture, 50:50 union) and an xy-only aspect-interpolation model tested on E1/E2; T3 lineage-restricted pan variants on K1/K1b; harness fixes (confirm_final, mode, scorer caps, relative paths); daily check of `https://virtualembryo.ai/challenge/panels/index.json` and the rules-watch feed (github xxx12e/vec-community-kit).
- **17 Nov: lock run B** (prompt v17 names the four final files; run rebuilds them bit-identically and files evidence). **18–21 Nov: user review → four POSTs** with approval cards (order T3 → heart → embryo → T1; format_only probe first). Hard stop 25 Nov; nothing after 30 Nov.
- Before the deadline: check the account Submit page for a prize **nomination** step (`nominations_open: true`).
- Safety net: the frozen files above can be locked and submitted in an afternoon if anything goes wrong.

## 5. Key documents (artifacts also exist in the project)
`AR/prompts_v15/VEC_P3_agentic_workflow.md` (master workflow, v3) · `AR/prompts_v16/virtual_embryo_prompt_v16.md` (locked prompt A) · `AR/prelock_v15/PRE_LOCK_REPORT.md`, `GATE0_REPORT.md`, `t1/t3/t2_heart/t2_embryo/scorer/calibration_REPORT.md` · `AR/final_v16/REPORT_v16.md`, `HANDOFF.md` · `AR/runB/RUNB_REVIEW.md`.
Live snapshots from 28 Oct: `AR/prompts_v15/live_snapshots_2026-10-28/`.

## 6. How to resume (paste into a new session)
"Read /Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/runB/CONTINUATION_2026-10-29.md and continue the Virtual Embryo Challenge work from section 4. Do not POST anything without my explicit go."

## 7. Task list
The remaining tasks with status boxes are in `AR/runB/TODO_remaining_tasks.md`; update the boxes as work lands.

## 8. Update 31 Oct 2026
Sprints 1–3 closed; locked run B (prompt v17) complete with 0 POSTs; manual upload kit at `AR/upload_kit/2026-10-30_final/` (+ .zip). Decisions: T1-DN, E-RM, K-2B to be uploaded; **heart HELD** (E9.5-donor inference falls under Rules p.5 score-differencing clause). **User uploads manually on 25 Nov 2026.** See `runB/TODO_remaining_tasks.md` §H and `runB/RUNB_REVIEW.md` (31 Oct correction).
