# Remaining tasks — Virtual Embryo Challenge P3 (written 29 Oct 2026; companion to CONTINUATION_2026-10-29.md)

Status key: [ ] open · [~] in progress · [x] done. Deadline for final POSTs: 21 Nov (hard stop 25 Nov). Challenge deadline 2 Dec 23:59 UTC.
Nothing is POSTed without the user's explicit go; every POST needs the user's approval card.

## A. Sprint 1 — T1 (target: beat T1-DN's expected 71–72) · 3–7 Nov
- [x] A1 (29 Oct; `runB/A1_A2_anchor_REPORT.md`, `lanes/t1_anchor.py`) External E14.5 late anchor: load governed `AR/external/feng2022_heart_E14.5-E18.5.h5ad` (E14.5 samples only) and `AR/external/omg2024/omg_cardiomyocytes_allowed.h5ad` (≥ E14.0 only); log kept/removed counts; per-lineage matching to E10.5 cells over shared genes with platform-axis removal.
- [x] A2 (29 Oct; NOT adopted: every α/variant below no-anchor on B2, best −0.36, dense −0.8..−1.9) Validate the anchor direction on the exact val board B2 (ref E9.5 → target E10.5, published anchors): E9.5 donors + anchor at α ∈ {0.2, 0.35, 0.5}; adopt only if ≥ +1.0 over the matching no-anchor build.
- [x] A3 (29 Oct; `runB/A3_A4_depth_REPORT.md`; deep-60 % pool −7.6 on the depth replica → NOT combined) Combine depth-neutral transport with depth-matched donor selection (deep pool 60 %) on the depth replica (ref E8.5, donors E9.5 thinned ×0.607, target E10.5); report every metric.
- [x] A4 (29 Oct; flat 66.2–67.1 for λ≤1, λ1.5 h2 −2.9; default λ1 h1 kept) λ ∈ {0.5, 1.0, 1.5} and h ∈ {1, 2} sensitivity of depth-neutral transport on the depth replica.
- [x] A5 (29 Oct; recommendation T1-DN `f454057edf138945` re-verified, expected 71–72; user decision in F3) Decide final T1 shot-2 file (default T1-DN `f454057edf138945`); record sha256 and expected range in RUNB_REVIEW.md.

## B. Sprint 2 — T2 embryo (resolve the aspect bet) · 3–10 Nov
- [ ] B1 Build low-variance alternatives: plain real-cell E7.5+E8.0 mixture (no consolidation), 50:50 deterministic union; measure all eight metrics on E1 and E2.
- [ ] B2 Aspect-interpolation model: keep z extent (≈ constant across E7.5/E8.0), interpolate xy only to the log-mid extent; test on E1/E2; compare canonical-axis profiles with E7.25/E8.0 family.
- [ ] B3 Decide between E-2A (E8.0 primary 80:20), E-2B, E-2C, E-B, union, or plain mixture; write expected value + spread table.
- [ ] B4 Re-check cell count assumption (truth half ≥ 1,000 from contract min_cells); keep n = 1,000 unless evidence changes.

## C. Sprint 3 — T3 · 10–12 Nov
- [ ] C1 Lineage-restricted pan-tissue variants and fraction/magnitude grid {20 %×4, 30 %×3, 50 %×2} on K1 and K1b (out-of-sample = single-embryo template).
- [ ] C2 Decide K-2A (`2452e72418379d1d`) vs hold; adopt only if replica gain ≥ +1.5 over the shot-1 recipe with variogram ≥ 45.

## D. T2 heart · no further analysis (replica invalid for E10.5→E12.5)
- [ ] D1 Confirm final scale factor from permitted evidence only (ladder + atlas; default ×2.0 → `b2f5c4a41f9f07e8`); never infer from shot-1 skills.

## E. Harness fixes before lock · by 14 Nov
- [ ] E1 `board_client.submit`: add `confirm_final`, `mode`, `target`; probe helper reads `bundle_key`; poll handles `rejected` with `reject_reason`.
- [ ] E2 `validate_submission.py`: heart cell cap from the scorer's real limit (500–25,179) in addition to the contract; warn when they differ.
- [ ] E3 `lanes/t2_heart.py`: store donor path relative; `lanes/t2_embryo.py`: import `_PROPER_FLIPS` from `harness_v16/veckit_pin`.
- [ ] E4 Add count caches (`cache/E9.5_counts.npz`, `cache_v15/counts/E10.5_counts.npz`) to the input manifest with sha256.
- [ ] E6 Board identity (found 29 Oct: shot-1 POSTs carried model/architecture = "" → `model: null`): set `board_identity` in `run_config_v17.yaml` (user chooses model name; architecture = the exact P2 string already listed as qualifying, "Real-cell donor transport with lineage-family composition an…"); user checks the ⋯ menu on the four P3 rows for a post-hoc edit; verify T1 shot-1 (313ee4e6…) shows all three evidence files attached.
- [ ] E5 Daily: diff `https://virtualembryo.ai/challenge/panels/index.json` vs snapshot; read rules-watch issues (github.com/xxx12e/vec-community-kit); check `/challenge/phase` and quota (must stay 1/2 used per board).

## F. Lock, review, submit · 17–21 Nov
- [ ] F1 Write `prompts_v17/virtual_embryo_prompt_v17.md` + `run_config_v17.yaml` naming the four final files (ids, build calls, sha256); zip `harness_v17.zip`; record lock hashes.
- [ ] F2 Launch run B in a fresh session (operator start message); it rebuilds the four files bit-identically, gates, pre-registers, writes evidence; read `final_v17/REPORT_v17.md` only after `RUN_COMPLETE`.
- [ ] F3 User reviews RUNB_REVIEW.md (final) and gives one decision per board.
- [ ] F4 Submit in order T3 → heart → embryo → T1: format_only probe (check `bundle_key`) → POST with `confirm_final=true` → evidence ×3 within 10 min → poll; log to `logs_v17/operator_submission_log.jsonl`.
- [ ] F5 Verify each submission shows `scored` with evidence attached; record final per-board scores and standing.

## G. Wrap-up · by 30 Nov
- [ ] G1 Check the account Submit page for the prize **nomination** step and nominate the best entry per board with evidence.
- [ ] G2 Update `method_summary.md` (architecture: real-cell donor transport across T1/T2/T3 — Generality Award statement; external sources used, if A2 adopted; P2 opt-in release used; data credit Dr Qingquan Zhang & Dr Neil Chi, UCSD).
- [ ] G3 Final REPORT: shot-1 and shot-2 tables, what transferred and what did not, for the organisers' audit.
- [ ] G4 Optional: report the heart cell-cap discrepancy (contract 1,000–34,641 vs scorer 500–25,179) to virtual.embryo.moonshot@gmail.com.
