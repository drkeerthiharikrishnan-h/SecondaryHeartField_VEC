# Manual upload kit — Virtual Embryo Challenge P3 shot 2 (kit 2026-10-29; team Second Heart Field)

**Status of the allowance (29 Oct):** P2 is permanently locked. P3: 1 official shot left on each of the four boards (2 per board for the whole phase; the website and the API share the count; rejected uploads and free format checks spend nothing). Final deadline 2 Dec 2026 23:59 UTC; team plan: upload 18–21 Nov, nothing after 30 Nov.

**Nothing in this kit has been uploaded.** Decisions marked PENDING wait for Sprint 2/3; the kit is rebuilt with `PYTHONPATH=. python harness_v16/make_upload_kit.py` after each decision.

## 0. Before the first upload
1. Account page → accept the current Rules and Terms if prompted.
2. Decide the two name fields (optional, never change a score, but **Architecture is what the Generality Award is grouped by**): Model name `SHF-donor-transport-v17`; Architecture `Real-cell donor transport with lineage-family composition and within-state change` — pick the *existing* P2 architecture string from the dropdown if it is offered (it already qualifies T1·T2·T3); only type a new one if that string is absent. Use the same two strings on all four boards.
3. Submission target must read **Final test (P3)**.
4. Have the three evidence files from `evidence/` open in Finder — they must be attached to each submission **within 10 minutes** of the upload (prize eligibility). Attach the run-B supplement as a fourth file if the form allows extra evidence.
5. Optional free check first: the API `format_only=true` probe reports the `bundle_key` the file would land on; on the website use the format check if offered. It spends nothing.

## 1. Upload order and per-board fields

### 1. T3:bcatenin
- Shot 1 already scored: 55.07 (K-A pan-tissue Gata4 template, id 469588d2…)
- **File:** `predictions/T3__bcatenin/T3_bcatenin_shot2_K-2A_pan30pct_m3.h5ad` — K-2A pan-mean, 30 % cells, magnitude 3, 7,000 cells
- sha256 `2452e72418379d1d471990f52e6000fe1082b52926eb0b7273b6d9ffe7b03699` · 7000 cells (board accepts 1000–7449) · 500 genes · format gate **PASS**
- Website fields: task **T3** · target **bcatenin** · model name `SHF-donor-transport-v17` · architecture `Real-cell donor transport with lineage-family composition and within-state change`
- Expected: 56–57
- Decision: PENDING Sprint 3 (C1/C2): adopt only if replica gain >= +1.5 over shot-1 recipe with variogram >= 45; otherwise HOLD (do not spend the shot)
- After upload: attach evidence ×3 within 10 min → wait for status `scored` → record headline + per-metric skills + rank in `runB/RUNB_REVIEW.md` → confirm the ⋯ detail shows the evidence attached and the model/architecture names.

### 2. T2:heart:test_extrap
- Shot 1 already scored: 48.43 (H-A E10.5 cells x1.65, 20,000 cells, id 841e22d0…)
- **File:** `predictions/T2__heart__test_extrap/T2_heart_test_extrap_shot2_E9.5cells_x2.00_n20000.h5ad` — E9.5 cells scaled x2.0, 20,000 cells
- sha256 `b2f5c4a41f9f07e867e4a7eb771299794a82d9bb46f5d8e5648742f65214cfb0` · 20000 cells (board accepts 1000–34641) · 500 genes · format gate **PASS**
- Website fields: task **T2** · setting **heart** · mode **extrap** · model name `SHF-donor-transport-v17` · architecture `Real-cell donor transport with lineage-family composition and within-state change`
- Expected: 52–55 (floor 50 guaranteed by E9.5 cells + scale)
- Decision: RECOMMENDED (D1: confirm x2.0 from ladder + atlas only; never from shot-1 skills)
- Alternatives (upload only if the decision changes):
  - `predictions/T2__heart__test_extrap/alternatives/ALT_T2_heart_E9.5cells_x1.00_n20000.h5ad` — E9.5 cells unscaled (pure floor) · sha256[:16] `4333a93c0376c908` · 20000 cells · gate PASS
- After upload: attach evidence ×3 within 10 min → wait for status `scored` → record headline + per-metric skills + rank in `runB/RUNB_REVIEW.md` → confirm the ⋯ detail shows the evidence attached and the model/architecture names.

### 3. T2:embryo:test_interp
- Shot 1 already scored: 63.42 (E-A E7.5-shape 80:20, 1,000 cells, id 0ee8e2c2…; occupancy 3.2)
- **File:** `predictions/T2__embryo__test_interp/T2_embryo_test_interp_shot2_E-2A_E8.0primary_80_20_n1000.h5ad` — E-2A E8.0-primary 80:20, 1,000 cells
- sha256 `3ece281881b04be15fb10a96abdd8291e71d83ba61e14d0346ecaf6ecb3cffab` · 1000 cells (board accepts 1000–5000) · 497 genes · format gate **PASS**
- Website fields: task **T2** · setting **embryo** · mode **interp** · model name `SHF-donor-transport-v17` · architecture `Real-cell donor transport with lineage-family composition and within-state change`
- Expected: ~71 if E7.75 is E8.0-shaped, else 63 stands (high-variance bet)
- Decision: PENDING Sprint 2 (B1–B3): choose between E-2A / E-2B / E-2C / E-B / union / plain mixture
- Alternatives (upload only if the decision changes):
  - `predictions/T2__embryo__test_interp/alternatives/ALT_T2_embryo_E-2B_E8.0primary_67_33_n1000.h5ad` — E-2B E8.0-primary 67:33 · sha256[:16] `5def3fda3904e63f` · 1000 cells · gate PASS
  - `predictions/T2__embryo__test_interp/alternatives/ALT_T2_embryo_E-2C_E8.0pure_n1000.h5ad` — E-2C E8.0 pure · sha256[:16] `bd6b5c0c9e1c5cc8` · 1000 cells · gate PASS
  - `predictions/T2__embryo__test_interp/alternatives/ALT_T2_embryo_E-B_E7.5primary_67_33_n1000.h5ad` — E-B E7.5-primary 67:33 · sha256[:16] `59837b4b0ece1228` · 1000 cells · gate PASS
- After upload: attach evidence ×3 within 10 min → wait for status `scored` → record headline + per-metric skills + rank in `runB/RUNB_REVIEW.md` → confirm the ⋯ detail shows the evidence attached and the model/architecture names.

### 4. T1:test
- Shot 1 already scored: 68.56 (T1-A transport λ1 h1 κ1, id 313ee4e6…)
- **File:** `predictions/T1__test/T1_test_shot2_T1-DN_depthneutral_l1_h1_k1.h5ad` — T1-DN depth-neutral transport λ1 h1 κ1, 5,000 cells
- sha256 `f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd` · 5000 cells (board accepts 638–5118) · 32285 genes · format gate **PASS**
- Website fields: task **T1** · model name `SHF-donor-transport-v17` · architecture `Real-cell donor transport with lineage-family composition and within-state change`
- Expected: 71–72 (falsifier: < 69.4)
- Decision: RECOMMENDED (A1–A5 closed 29 Oct: anchor, deep pool, λ/h all failed to beat it)
- Alternatives (upload only if the decision changes):
  - `predictions/T1__test/alternatives/ALT_T1_test_T1-0_E10.5_verbatim.h5ad` — T1-0 E10.5 cells verbatim (~69.4) · sha256[:16] `fef91458e1c2d701` · 5000 cells · gate PASS
- After upload: attach evidence ×3 within 10 min → wait for status `scored` → record headline + per-metric skills + rank in `runB/RUNB_REVIEW.md` → confirm the ⋯ detail shows the evidence attached and the model/architecture names.

## 2. Known traps
- T2 heart: the scorer actually accepts 500–25,179 cells although the contract says 1,000–34,641 (the 34,641-cell shot-1 upload was rejected). The kit file has 20,000 cells — inside both.
- T2 needs BOTH setting (heart/embryo) and mode (extrap/interp); T3 needs target = bcatenin; P3 POSTs via API need `confirm_final=true`.
- One board at a time; check the status line says the intended board (bundle_key) before confirming. Once both shots are used the board is closed.
- Do not upload a HOLD board just because a shot is left: the board keeps the better of the two, but a shot spent on a worse file buys nothing.
- Nothing is uploaded in the last 48 h before the deadline (team rule).

## 3. After all uploads
- Prize nomination: `nominations_open` is already true — on the account Submit page nominate the best entry per board (with evidence) and state the Generality Award claim.
- Update `docs/method_summary.md` with the final four files (ids, sha256) and the shared-architecture statement; external data disclosure stays as 'tested, not used in any submitted file'.

Contract source for the gate: live (https://virtualembryo.ai/challenge/panels/index.json) == index_2026-10-29.json. Files in `predictions/` are byte-identical copies of the frozen candidates (see MANIFEST.json).
