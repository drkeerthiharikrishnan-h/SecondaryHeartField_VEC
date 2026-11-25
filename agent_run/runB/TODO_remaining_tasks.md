# Remaining tasks — Virtual Embryo Challenge P3 (written 29 Oct 2026; companion to CONTINUATION_2026-10-29.md)

Status key: [ ] open · [~] in progress · [x] done. Deadline for final POSTs: user uploads manually on **25 Nov 2026** (decided 31 Oct); any new candidate work must be locked by 17 Nov; nothing after 30 Nov 23:59 UTC. Challenge deadline 2 Dec 23:59 UTC.
Nothing is POSTed without the user's explicit go; every POST needs the user's approval card.

## A. Sprint 1 — T1 (target: beat T1-DN's expected 71–72) · 3–7 Nov
- [x] A1 (29 Oct; `runB/A1_A2_anchor_REPORT.md`, `lanes/t1_anchor.py`) External E14.5 late anchor: load governed `AR/external/feng2022_heart_E14.5-E18.5.h5ad` (E14.5 samples only) and `AR/external/omg2024/omg_cardiomyocytes_allowed.h5ad` (≥ E14.0 only); log kept/removed counts; per-lineage matching to E10.5 cells over shared genes with platform-axis removal.
- [x] A2 (29 Oct; NOT adopted: every α/variant below no-anchor on B2, best −0.36, dense −0.8..−1.9) Validate the anchor direction on the exact val board B2 (ref E9.5 → target E10.5, published anchors): E9.5 donors + anchor at α ∈ {0.2, 0.35, 0.5}; adopt only if ≥ +1.0 over the matching no-anchor build.
- [x] A3 (29 Oct; `runB/A3_A4_depth_REPORT.md`; deep-60 % pool −7.6 on the depth replica → NOT combined) Combine depth-neutral transport with depth-matched donor selection (deep pool 60 %) on the depth replica (ref E8.5, donors E9.5 thinned ×0.607, target E10.5); report every metric.
- [x] A4 (29 Oct; flat 66.2–67.1 for λ≤1, λ1.5 h2 −2.9; default λ1 h1 kept) λ ∈ {0.5, 1.0, 1.5} and h ∈ {1, 2} sensitivity of depth-neutral transport on the depth replica.
- [x] A5 (29 Oct; recommendation T1-DN `f454057edf138945` re-verified, expected 71–72; user decision in F3) Decide final T1 shot-2 file (default T1-DN `f454057edf138945`); record sha256 and expected range in RUNB_REVIEW.md.

## B. Sprint 2 — T2 embryo (resolve the aspect bet) · 3–10 Nov
- [x] B1 (30 Oct; `runB/B_embryo_REPORT.md`; plain real-cell mixture best on E1 61.3 / E2 54.1 vs 58.2 / 50.3) Build low-variance alternatives: plain real-cell E7.5+E8.0 mixture (no consolidation), 50:50 deterministic union; measure all eight metrics on E1 and E2.
- [x] B2 (30 Oct; xy→log-mid model: +1.5 on E1, −0.5 on E2; not adopted alone) Aspect-interpolation model: keep z extent (≈ constant across E7.5/E8.0), interpolate xy only to the log-mid extent; test on E1/E2; compare canonical-axis profiles with E7.25/E8.0 family.
- [x] B3 (30 Oct; table in B_embryo_REPORT §3; recommend E-RM `c979f9e8f3074c4c`, alt E-PM50 `47ce0bc622f65d43`; user decides in F3) Decide between E-2A (E8.0 primary 80:20), E-2B, E-2C, E-B, union, or plain mixture; write expected value + spread table.
- [x] B4 (30 Oct; n = 1,000 kept) Re-check cell count assumption (truth half ≥ 1,000 from contract min_cells); keep n = 1,000 unless evidence changes.

## C. Sprint 3 — T3 · 10–12 Nov
- [x] C1 (30 Oct; `runB/C_T3_REPORT.md`; lineage restriction never helps; K-2A recipe +1.0 out-of-sample; split template 50%×3 = 75.7/73.2 Gata4→Gata4) Lineage-restricted pan-tissue variants and fraction/magnitude grid {20 %×4, 30 %×3, 50 %×2} on K1 and K1b (out-of-sample = single-embryo template).
- [x] C2 (30 Oct; rule → hold/K-2A (+1.0 < +1.5); bold K-2B `c9fa65c5fe12f53f` offered; user decides in F3) Decide K-2A (`2452e72418379d1d`) vs hold; adopt only if replica gain ≥ +1.5 over the shot-1 recipe with variogram ≥ 45.

## D. T2 heart · no further analysis (replica invalid for E10.5→E12.5)
- [x] D1 (30 Oct; `runB/D1_heart_scale_NOTE.md`; ×2.0 kept) Confirm final scale factor from permitted evidence only (ladder + atlas; default ×2.0 → `b2f5c4a41f9f07e8`); never infer from shot-1 skills.

## E. Harness fixes before lock · by 14 Nov
- [x] E1 (30 Oct) `board_client.submit`: add `confirm_final`, `mode`, `target`; probe helper reads `bundle_key`; poll handles `rejected` with `reject_reason`.
- [x] E2 (30 Oct; SCORER_CAPS) `validate_submission.py`: heart cell cap from the scorer's real limit (500–25,179) in addition to the contract; warn when they differ.
- [x] E3 (30 Oct) `lanes/t2_heart.py`: store donor path relative; `lanes/t2_embryo.py`: import `_PROPER_FLIPS` from `harness_v16/veckit_pin`.
- [x] E4 (30 Oct; INPUT_MANIFEST_v16.json) Add count caches (`cache/E9.5_counts.npz`, `cache_v15/counts/E10.5_counts.npz`) to the input manifest with sha256.
- [x] E6 (30 Oct; strings chosen, written into run_config_v17) Board identity (found 29 Oct: shot-1 POSTs carried model/architecture = "" → `model: null`): set `board_identity` in `run_config_v17.yaml` (user chooses model name; architecture = the exact P2 string already listed as qualifying, "Real-cell donor transport with lineage-family composition an…"); user checks the ⋯ menu on the four P3 rows for a post-hoc edit; verify T1 shot-1 (313ee4e6…) shows all three evidence files attached.
- [ ] E5 Daily: diff `https://virtualembryo.ai/challenge/panels/index.json` vs snapshot; read rules-watch issues (github.com/xxx12e/vec-community-kit); check `/challenge/phase` and quota (must stay 1/2 used per board).

## F. Lock, review, submit · 17–21 Nov
- [x] F1 (30 Oct; prompts_v17/, harness_v17.zip, LOCK_HASHES_v17.json; all four files verified bit-identical from a fresh process) Write `prompts_v17/virtual_embryo_prompt_v17.md` + `run_config_v17.yaml` naming the four final files (ids, build calls, sha256); zip `harness_v17.zip`; record lock hashes.
- [x] F2 (30 Oct; RUN_COMPLETE, 0 POSTs; 4/4 sha bit-identical; reviews PASS T1/embryo/T3, heart review FAIL on R1 interpretation → user decides; `final_v17/REPORT_v17.md`) Launch run B in a fresh session (operator start message); it rebuilds the four files bit-identically, gates, pre-registers, writes evidence; read `final_v17/REPORT_v17.md` only after `RUN_COMPLETE`.
- [x] F3 (30 Oct; decisions: T1-DN f454057edf138945 · H-2A 68c3eff7c0891e2b (content-identical to the approved b2f5c4a41f9f07e8; sha changed by the E3 relative donor path) · E-RM c979f9e8f3074c4c · K-2B c9fa65c5fe12f53f; model 'SHF-donor-transport-v17', architecture = P2 string) User reviews RUNB_REVIEW.md (final) and gives one decision per board.
- [~] F4 (31 Oct: heart recommendation REVERSED to HOLD — Rules p.5 score-differencing clause; upload T3, embryo, T1 only) (kit READY: `upload_kit/2026-10-30_final/` + .zip; awaiting the user's manual uploads) (user chose MANUAL website upload, 29 Oct: kit `AR/upload_kit/<tag>/` + zip from `harness_v16/make_upload_kit.py`; rebuild after B3/C2/D1 decisions and after F2 evidence) Submit in order T3 → heart → embryo → T1: format_only probe (check `bundle_key`) → POST with `confirm_final=true` → evidence ×3 within 10 min → poll; log to `logs_v17/operator_submission_log.jsonl`.
- [ ] F5 Verify each submission shows `scored` with evidence attached; record final per-board scores and standing.

## G. Wrap-up · by 30 Nov
- [ ] G1 Check the account Submit page for the prize **nomination** step and nominate the best entry per board with evidence.
- [ ] G2 Update `method_summary.md` (architecture: real-cell donor transport across T1/T2/T3 — Generality Award statement; external sources used, if A2 adopted; P2 opt-in release used; data credit Dr Qingquan Zhang & Dr Neil Chi, UCSD).
- [ ] G3 Final REPORT: shot-1 and shot-2 tables, what transferred and what did not, for the organisers' audit.
- [ ] G4 Optional: report the heart cell-cap discrepancy (contract 1,000–34,641 vs scorer 500–25,179) to virtual.embryo.moonshot@gmail.com.

## H. Schedule (decided 31 Oct 2026)
- [ ] H1 Until ~15 Nov: optional T3 direction work and a score-free heart reference-stage argument (contract-based only); anything adopted → new locked run + kit by 17 Nov; user review 18–21 Nov.
- [ ] H2 24 Nov: daily contract diff + rules-watch; rebuild kit `make_upload_kit.py --tag 2026-11-25`; confirm 3 (or 4) files PASS.
- [ ] H3 25 Nov: user uploads T3 → embryo → T1 (heart only if a rule-clean candidate exists) with evidence ×3 within 10 min each; record ids and scores (F5).
- [ ] H4 26–30 Nov: G1 nomination, G2 method summary final, G3 final report.
