# Manual upload kit — Virtual Embryo Challenge P3 shot 2 (kit 2026-10-30_final; team Second Heart Field)

**Status of the allowance (30 Oct):** P2 is permanently locked. P3: 1 official shot left on each of the four boards (2 per board for the whole phase; the website and the API share the count; rejected uploads and free format checks spend nothing). Final deadline 2 Dec 2026 23:59 UTC; team plan: upload 18–21 Nov, nothing after 30 Nov.

**Nothing in this kit has been uploaded.** All four boards are DECIDED (user, 30 Oct). Rebuild with `PYTHONPATH=. python harness_v16/make_upload_kit.py --tag <date>` if anything changes.

## 0. Before the first upload
1. Account page → accept the current Rules and Terms if prompted.
2. Decide the two name fields (optional, never change a score, but **Architecture is what the Generality Award is grouped by**): Model name `SHF-donor-transport-v17`; Architecture `Real-cell donor transport with lineage-family composition and within-state change` — pick the *existing* P2 architecture string from the dropdown if it is offered (it already qualifies T1·T2·T3); only type a new one if that string is absent. Use the same two strings on all four boards. The P2 dropdown also lists other qualifying names ('opus 4.6' T1·T2·T3, 'donor-transport-k3' T1·T3, 'Opus 5.5' T1·T2); any one works for the award — what matters is that all four P3 entries carry the same one.
3. Submission target must read **Final test (P3)**.
4. Have the three evidence files from `evidence/` open in Finder — they must be attached to each submission **within 10 minutes** of the upload (prize eligibility; kinds trajectory / prompts / harness). If the website has no evidence attachment, send me the submission id right after the upload and I will attach them through the API — only after your explicit go.
5. Optional free check first: the API `format_only=true` probe reports the `bundle_key` the file would land on; on the website use the format check if offered. It spends nothing.

## 1. Upload order and per-board fields

### 1. T3:bcatenin
- Shot 1 already scored: 55.07 (K-A pan-tissue Gata4 template, id 469588d2…)
- **File:** `predictions/T3__bcatenin/T3_bcatenin_shot2_K-2B_pan_plus_cardiac_50pct_m3.h5ad` — K-2B pan-tissue + Gata4 cardiac component in Cre lineages, 50 % of cells × 3, 7,000 cells
- sha256 `c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9` (= frozen target ✓, rebuilt bit-identically by locked run B) · 7000 cells (board accepts 1000–7449) · 500 genes · format gate **PASS**
- Website fields: task **T3** · target **bcatenin** · model name `SHF-donor-transport-v17` · architecture `Real-cell donor transport with lineage-family composition and within-state change`
- Expected: ≈ 62 if the Gata4 cardiac direction transfers to β-catenin (p ≈ 0.4); otherwise shot 1 (55.07) stands
- Decision: DECIDED by user 30 Oct (C_T3_REPORT.md §4)
- Alternatives (upload only if the decision changes):
  - `predictions/T3__bcatenin/alternatives/ALT_T3_K-2A_pan_mean_30pct_m3.h5ad` — K-2A pan mean 30 % × 3 (+1 near-certain) · sha256[:16] `2452e72418379d1d` · 7000 cells · gate PASS
  - `predictions/T3__bcatenin/alternatives/ALT_T3_K-2C_split_30pct_m3.h5ad` — K-2C same bet, 30 % × 3 · sha256[:16] `b2be86eecee44531` · 7000 cells · gate PASS
- After upload: attach evidence ×3 within 10 min → wait for status `scored` → record headline + per-metric skills + rank in `runB/RUNB_REVIEW.md` → confirm the ⋯ detail shows the evidence attached and the model/architecture names.

### 2. T2:heart:test_extrap
- Shot 1 already scored: 48.43 (H-A E10.5 cells x1.65, 20,000 cells, id 841e22d0…)
- **File:** `predictions/T2__heart__test_extrap/T2_heart_test_extrap_shot2_H-2A_E9.5cells_x2.00_n20000.h5ad` — H-2A E9.5 cells scaled x2.0, 20,000 cells
- sha256 `68c3eff7c0891e2b38669b5d85530f1e2c217cca532c982c357f30691eb18efc` (= frozen target ✓, rebuilt bit-identically by locked run B) · 20000 cells (board accepts 1000–34641) · 500 genes · format gate **WARN** (warn: contract cells [1000, 34641] differ from the scorer's real limits [500, 25179] (observed rejection 29 Oct))
- Website fields: task **T2** · setting **heart** · mode **extrap** · model name `SHF-donor-transport-v17` · architecture `Real-cell donor transport with lineage-family composition and within-state change`
- Expected: 52–55 (floor 50 guaranteed by E9.5 cells + scale)
- Note: the sha you approved on 30 Oct was `b2f5c4a41f9f07e8`; the locked file is a content-identical rebuild (X, coordinates, obs equal) whose sha changed to `68c3eff7…` only because the donor path stored in `uns` became relative (harness fix E3).
- Decision: DECIDED by user 30 Oct (D1 note: x2.0 from ladder + atlas only). **Locked-run reviewer verdict: FAIL on an R1 interpretation** — it objects that the choice of E9.5 donors (over E10.5) was informed by shot-1 per-metric skills; build, sha, caps and scale derivation all passed. The file is bit-identical to the frozen target. **31 Oct — DO NOT UPLOAD (recommendation reversed).** Official Rules p. 5 prohibit using score returns to solve for a property of a held-out target — explicitly including differencing scores across submissions — and then building from it. The E9.5 donor choice was inferred from shot-1's per-metric pattern vs other teams' E10.5-based entries (the held-out reference stage), so this file falls under that clause and a P3 submission cannot be withdrawn. HOLD the heart shot; shot 1 (48.43) stands. The file stays in the kit for the record only.
- Alternatives (upload only if the decision changes):
  - `predictions/T2__heart__test_extrap/alternatives/ALT_T2_heart_E9.5cells_x1.00_n20000.h5ad` — E9.5 cells unscaled (pure floor = 50) · sha256[:16] `4333a93c0376c908` · 20000 cells · gate WARN
- After upload: attach evidence ×3 within 10 min → wait for status `scored` → record headline + per-metric skills + rank in `runB/RUNB_REVIEW.md` → confirm the ⋯ detail shows the evidence attached and the model/architecture names.

### 3. T2:embryo:test_interp
- Shot 1 already scored: 63.42 (E-A E7.5-shape 80:20, 1,000 cells, id 0ee8e2c2…; occupancy 3.2)
- **File:** `predictions/T2__embryo__test_interp/T2_embryo_test_interp_shot2_E-RM_E8.0shape_realcells_both_n1000.h5ad` — E-RM: E8.0-shape Dice-optimal voxel set (80:20) filled with real cells of both brackets 50:50, 1,000 cells
- sha256 `c979f9e8f3074c4c8bda32c0b2dd3ef5d80b5106b970f89b10c3a197835a3c30` (= frozen target ✓, rebuilt bit-identically by locked run B) · 1000 cells (board accepts 1000–5000) · 497 genes · format gate **PASS**
- Website fields: task **T2** · setting **embryo** · mode **interp** · model name `SHF-donor-transport-v17` · architecture `Real-cell donor transport with lineage-family composition and within-state change`
- Expected: ≈ 71 (65.5–74): +2–3 on MMD/DES from real cells, +8 if E7.75 is E8.0-shaped (p ≈ 0.6–0.7)
- Decision: DECIDED by user 30 Oct (B_embryo_REPORT.md §3)
- Alternatives (upload only if the decision changes):
  - `predictions/T2__embryo__test_interp/alternatives/ALT_T2_embryo_E-PM50_plain_realcell_mixture_n1000.h5ad` — E-PM50 plain real-cell 50:50 mixture (68–70, low variance) · sha256[:16] `47ce0bc622f65d43` · 1000 cells · gate PASS
  - `predictions/T2__embryo__test_interp/alternatives/ALT_T2_embryo_E-2A_E8.0primary_80_20_n1000.h5ad` — E-2A E8.0-primary 80:20 (dominated by E-RM) · sha256[:16] `3ece281881b04be1` · 1000 cells · gate PASS
- After upload: attach evidence ×3 within 10 min → wait for status `scored` → record headline + per-metric skills + rank in `runB/RUNB_REVIEW.md` → confirm the ⋯ detail shows the evidence attached and the model/architecture names.

### 4. T1:test
- Shot 1 already scored: 68.56 (T1-A transport λ1 h1 κ1, id 313ee4e6…)
- **File:** `predictions/T1__test/T1_test_shot2_T1-DN_depthneutral_l1_h1_k1.h5ad` — T1-DN depth-neutral transport λ1 h1 κ1, 5,000 cells
- sha256 `f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd` (= frozen target ✓, rebuilt bit-identically by locked run B) · 5000 cells (board accepts 638–5118) · 32285 genes · format gate **PASS**
- Website fields: task **T1** · model name `SHF-donor-transport-v17` · architecture `Real-cell donor transport with lineage-family composition and within-state change`
- Expected: 71–72 (falsifier: < 69.4)
- Decision: DECIDED by user 30 Oct (A1–A5 closed)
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

Contract source for the gate: live (https://virtualembryo.ai/challenge/panels/index.json) == index_2026-10-30.json. Files in `predictions/` are byte-identical copies of the frozen candidates (see MANIFEST.json).
