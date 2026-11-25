# Scorer-service track report (harness_v15) — 28 Oct 2026, P3 pre-lock

Every number below was produced by code in `AR/harness_v15/` and is stored in `AR/prelock_v15/scorer_validation_v15.json`, `scorer_unit_checks_v15.json`, `format_gate_v15.json` (+ `format_gate_v15.md`). Caches: `AR/cache_v15/{anchors,scores,boards}`.

## 1. Pinned metric code

- veckit **0.1.1**, commit **`46d41e63f42a9aab815db20b742feeccd249cb17`** (pip record `direct_url.json` in conda env `sc`; HARNESS_README.md names the same commit). `AR/harness_v14/veckit_src` is a byte-identical *subset* of that install (score_h5ad.py, veckit.py, common/, T1/) and **lacks T2/ and T3/**; the full pinned package is now vendored at `AR/harness_v15/veckit_pin/` with per-file sha256 in `PIN.json` (core_metrics 3be7099a…, shape_metrics bd80ef27…, T2/metrics_v2 5d06e68f…, T3/metrics_v2 ebc0882a…). The stale copy in `AR/.venv` differs (core_metrics 8233b6f6…) and is not used.
- veckit emits raw metrics only; it contains no headline, weights, anchors or subsampling code. Those were taken from the context facts and **confirmed against board records that carry per-metric skills** (`scorer_unit_checks_v15.json`):

| task | weights (percent) | evidence |
|---|---|---|
| T1 | de_score 25, de_direction 25, mmd_u 30, variogram 20 | `logs_v14/board_R1_detail.json`: recomputed 57.6485 = published 57.6485 |
| T2 | expression: de_score 12.5, de_direction 12.5 · distribution: mmd_u 15, variogram 10 · shape: d2_shape 25/3, occupancy_dice 25/3, scale_log_ratio 25/3 · local: neighborhood_mmd 25 | `logs_t2/state.json`: HX1, HX2, HX3, HI2, EI2 reproduced to 4 dp (HX1→HX3 pins w_scale = 8.333, EI2 pins w_d2 = w_dice = 8.333); **HI1, HI3, EI1 do not reproduce** (diff −1.28, −2.12, −0.79) under any fixed-weight scheme tried (equal-within-group, flat, 3:2) — unexplained; see §6 |
| T3 | recovery: de_score 30 · direction: de_direction 25 · magnitude: severity_slope 25 · distribution: mmd_u 12, variogram 8 | `logs_t3/state.json`: 8/8 records reproduced to 4 dp (equal 10/10 split leaves residuals 0.013–0.035) |

The distribution group is split 3:2 (mmd_u:variogram) in all three tasks (30/20, 15/10, 12/8).

- Skill map (`scorer.skill_value`): `common.core_metrics.skill` (hyperbolic, 0.5 at floor, 1.0 at ceiling, clipped above); higher-is-better: de_score, de_direction, occupancy_dice; lower-is-better: mmd_u, variogram, d2_shape, neighborhood_mmd; **two-sided on |value|** (lower-is-better on |v|, |floor|, |ceiling|): scale_log_ratio, severity_slope; missing/None/NaN → skill 0. Unit checks with the published anchors: value=floor → 50.0, value=ceiling → 100.0, beyond ceiling → 100.0 (clip), all missing → 0.0, for T1:val, T2:heart:val_extrap, T3:gata4; severity_slope ±0.0088 → identical skill 1.0.
- Emulation (per seed s): `rng = default_rng(s)`; reference subsample `rng.choice(n_ref, round(0.1·n_ref))`, then target subsample `round(0.1·n_tgt)`; `split_half(n, s)` → first half = scored truth, second half = ceiling input; metric RNG seed = s. The `round(0.1·n)` rule reproduces every published ref/truth count: E9.5 RNA 17057→1706, heart E9.5 53742→5374, E8.75 24826→2483, E7.25 13295→1330, E8.25_late 58716→5872. Which half is scored vs. ceiling is an assumption (unverifiable; both have equal size for even n).
- Exactness vs. pinned veckit (`python -m scorer verify`): the only re-implemented piece is the cached truth-side `de_genes` selection; everything else calls the pinned functions. T1 (`out_v14/S1_tfix.h5ad` on R0, seed 0, full panel incl. frozen-probe composition_JSD): **max |diff| = 0.0 over 14 keys** (de_score 0.6981, de_direction 0.611, mmd_u 0.02566, variogram 0.002527, …). T2 (`submissions_t2/HI1.h5ad` on H2, seed 0, full panel): **max |diff| = 0.0 over 23 keys**. T3 exactness was not run (no T3 replica was exercised; the T3 path uses the same pinned functions plus a cached `severity_slope` that copies `core_metrics.severity_slope` line-for-line).
- API: `score_file(pred_path, board_spec, seeds=(0,1,2,3,4), full_panel=False)`, `make_anchors(board_spec, seeds)`, `skills_and_headline(raw, anchors, weights)`, `verify_against_veckit(pred, board, seed)`; cache `AR/cache_v15/scores/<sha256>_<board-id>_<seed>.json` (cached rerun of a 5-seed T1 file: 0.05 s). Board registry `harness_v15/boards_v15.json`: R0, H2, E0, K2 (released-only) and B2_T1val / H1_valextrap (exact val geometry; targets absent until opt-in; published anchors attached).

## 2. Anchor validation on released-only replicas (5 seeds: 0–4)

### R0 — `R0-3330bf34` (T1): T1 released-only replica: reference E8.5 -> target E9.5 (smoke test; NOT the val geometry)

Emulated sizes per seed: n_ref = 1679, truth half = 853, ceiling half = 853, genes = 32285. Wall per seed (floor + ceiling panel, incl. stage load on the first): [4.4, 4.9, 4.8, 4.9, 5.0] s.

| metric | w | floor mean ± sd | ceiling mean ± sd | floor per seed | ceiling per seed |
|---|---|---|---|---|---|
| de_score | 25.000 | 0 ± 0 | 0.81762 ± 0.04 | [0.0, 0.0, 0.0, 0.0, 0.0] | [0.8302, 0.8136, 0.7925, 0.7742, 0.8776] |
| de_direction | 25.000 | 0 ± 0 | 0.66772 ± 0.0081 | [0.0, 0.0, 0.0, 0.0, 0.0] | [0.658, 0.6665, 0.6792, 0.6633, 0.6716] |
| mmd_u | 30.000 | 0.029024 ± 0.0019 | 0.005858 ± 0.0012 | [0.02733, 0.02784, 0.02974, 0.032, 0.02821] | [0.0076, 0.00444, 0.00516, 0.0065, 0.00559] |
| variogram | 20.000 | 0.001053 ± 4.8e-05 | 0.000214 ± 1.4e-05 | [0.001065, 0.00102, 0.001031, 0.001131, 0.001018] | [0.000235, 0.000206, 0.000209, 0.000221, 0.000199] |

- Floor model re-scored with its own seed's anchors → headline [50.0, 50.0, 50.0, 50.0, 50.0]; ceiling half → [100.0, 100.0, 100.0, 100.0, 100.0].
- Re-scored with the **mean** anchors over seeds (single-draw board noise): floor [50.498, 50.594, 49.905, 48.651, 50.481] (mean 50.026), ceiling [97.055, 99.832, 99.255, 97.6, 100.0] (mean 98.748).
### H2 — `H2-42952669` (T2): T2 heart released-only replica: reference E8.75 -> target E9.5

Emulated sizes per seed: n_ref = 2483, truth half = 2687, ceiling half = 2687, genes = 500. Wall per seed (floor + ceiling panel, incl. stage load on the first): [4.2, 2.1, 2.1, 2.1, 2.1] s.

| metric | w | floor mean ± sd | ceiling mean ± sd | floor per seed | ceiling per seed |
|---|---|---|---|---|---|
| de_score | 12.500 | 0 ± 0 | 0.9127 ± 0.014 | [0.0, 0.0, 0.0, 0.0, 0.0] | [0.8971, 0.9077, 0.9315, 0.9041, 0.9231] |
| de_direction | 12.500 | 0 ± 0 | 0.97632 ± 0.00089 | [0.0, 0.0, 0.0, 0.0, 0.0] | [0.9762, 0.9773, 0.9749, 0.9765, 0.9767] |
| mmd_u | 15.000 | 0.059704 ± 0.0017 | 0.000198 ± 7.3e-05 | [0.05922, 0.06021, 0.06007, 0.0618, 0.05722] | [0.00025, 9e-05, 0.00027, 0.00016, 0.00022] |
| variogram | 10.000 | 0.0581596 ± 0.0034 | 0.0006794 ± 8.1e-05 | [0.056115, 0.059174, 0.055938, 0.063767, 0.055804] | [0.000722, 0.000609, 0.000776, 0.000583, 0.000707] |
| d2_shape | 8.333 | 0.052118 ± 0.0039 | 0.003474 ± 0.0014 | [0.04776, 0.05075, 0.05638, 0.05609, 0.04961] | [0.00489, 0.00218, 0.00509, 0.00311, 0.0021] |
| occupancy_dice | 8.333 | 0.78494 ± 0.019 | 0.84986 ± 0.074 | [0.777, 0.7678, 0.8168, 0.7879, 0.7752] | [0.7791, 0.7962, 0.8136, 0.933, 0.9274] |
| scale_log_ratio | 8.333 | -0.4357 ± 0.0052 | -0.00144 ± 0.0097 | [-0.4351, -0.4402, -0.4319, -0.4417, -0.4296] | [0.0146, -0.0095, -0.009, -0.0013, -0.002] |
| neighborhood_mmd | 25.000 | 0.138718 ± 0.006 | 0.002022 ± 0.00022 | [0.1372, 0.13838, 0.13665, 0.14878, 0.13258] | [0.00217, 0.0019, 0.00221, 0.00214, 0.00169] |

- Floor model re-scored with its own seed's anchors → headline [50.0, 50.0, 54.1667, 50.0, 50.0]; ceiling half → [100.0, 100.0, 100.0, 100.0, 100.0].
- Re-scored with the **mean** anchors over seeds (single-draw board noise): floor [50.149, 49.492, 51.369, 49.099, 50.401] (mean 50.102), ceiling [94.914, 96.009, 96.516, 99.862, 99.979] (mean 97.456).

H2 seed 2 floor = 54.167, not 50.0: occupancy_dice floor 0.8168 > ceiling 0.8136 (copy_last beat the half-vs-half ceiling), so the published clip maps the floor to skill 1.0 on that metric (+25/3 · 0.5 = 4.167). This is the official map's behaviour, not a bug; the published val anchors show the same near-degenerate dice gap (embryo val_interp 0.7047 vs 0.7661).

## 3. Smoke tests, timings, memory

| file | sha256[:12] | board | headline (own-seed anchors) mean ± sd | per seed | mean-anchor headline | per-metric skill (mean) | wall 5 seeds | per seed |
|---|---|---|---|---|---|---|---|---|
| final_v14/best_T1_E10.5.h5ad | 0746105bf375 | R0-3330bf34 | 69.006 ± 2.246 | [69.58, 67.79, 67.39, 72.71, 67.57] | 68.949 ± 1.207 | de_score 87.4, de_direction 95.0, mmd_u 59.3, variogram 28.2 | 13.0 s | [2.7, 2.6, 2.6, 2.5, 2.5] |
| out_v14/S1_tfix.h5ad | c1e40b255cd3 | R0-3330bf34 | 66.429 ± 2.241 | [65.88, 66.72, 64.57, 70.14, 64.84] | 66.353 ± 1.268 | de_score 87.3, de_direction 92.9, mmd_u 53.6, variogram 26.6 | 12.8 s | [2.6, 2.5, 2.6, 2.6, 2.5] |
| submissions_t2/HX1.h5ad | a51f98976a50 | H2-42952669 | 96.833 ± 1.697 | [97.58, 97.67, 97.56, 93.8, 97.55] | 96.397 ± 1.601 | de_score 100.0, de_direction 100.0, mmd_u 100.0, variogram 99.9, d2_shape 99.8, occupancy_dice 91.0, scale_log_ratio 71.2, neighborhood_mmd 100.0 | 5.5 s | [1.1, 1.1, 1.1, 1.1, 1.1] |
| submissions_t2/HX2.h5ad | c1e0aaa20201 | H2-42952669 | 93.866 ± 1.689 | [94.86, 94.85, 94.06, 90.9, 94.66] | 93.436 ± 1.682 | de_score 96.3, de_direction 97.7, mmd_u 94.4, variogram 96.4, d2_shape 99.8, occupancy_dice 91.0, scale_log_ratio 71.2, neighborhood_mmd 95.9 | 5.6 s | [1.1, 1.1, 1.2, 1.1, 1.1] |
| submissions_t2/HI1.h5ad | 2948e023d5ee | H2-42952669 | 50.210 ± 2.236 | [53.66, 50.87, 47.85, 49.86, 48.81] | 49.870 ± 0.770 | de_score 45.6, de_direction 49.5, mmd_u 47.6, variogram 48.1, d2_shape 51.2, occupancy_dice 56.8, scale_log_ratio 69.8, neighborhood_mmd 46.2 | 5.5 s | [1.1, 1.1, 1.1, 1.1, 1.1] |

Raw metric means (sd) for the two T1 files on R0: best_T1 de_score 0.69576 (0.03692), de_direction 0.63244 (0.00686), mmd_u 0.0218 (0.00108), variogram 0.00236 (0.00011), pb_rel_err 0.1172, variance_ratio 1.349, library_size_ratio 1.0; S1_tfix de_score 0.69376 (0.03107), de_direction 0.61604 (0.00809), mmd_u 0.02592 (0.00125), variogram 0.00253 (0.00012). These are E10.5 predictions scored against an E9.5 truth with an E8.5 reference — **smoke test only**, not comparable to the board (R1 = 57.6485 on T1:val). HX1/HX2 are E9.5-derived heart files scored against an E9.5 truth (≈ ceiling by construction); HI1 (E8.5 interpolation) lands at the floor (50.2 ± 2.2).

- Timing (18 cores, `sc` env): T1 anchors 4.4–5.0 s per seed (24.0 s for 5, including two 0.6 GB stage loads); T1 prediction 11.6 s for 5 seeds with stages cached in-process (4.6 s first seed incl. 126 MB file load + densify, 1.7–1.8 s thereafter); T2 anchors 2.1 s per seed (4.2 s first, 8.4 s total); T2 prediction 1.1 s per seed (5.5 s for 5). Exactness run incl. veckit's own full panel + probe: T1 8.7 s, T2 3.3 s.
- Memory (ru_maxrss): 6.3 GB after R0 seed-0 anchors; 7.6 GB for the T1 verify run; 8.3 GB after R0+H2 anchors; 9.1 GB after scoring the T1 files (both stages resident as CSR + dense 5000×32285 prediction). Nothing approaches the 48 GB budget.

## 4. Published-anchor check for R1

No raw-scale metric value exists in any log: `logs_v14/board_R1_detail.json`, `board_t1_records.json`, `harness_v14/board_probe_log.json`, `logs_t2*/`, `logs_t3*/` carry per-metric **skills** (0–100) and headlines only (a scan of every `"mmd_u": <value>` across `logs*` found no value < 1). Skill-map inversion is prohibited by PRELOCK_CONTEXT, so the published-anchor → skill mapping for R1's raw metrics **could not be verified on R1 itself**. What was verified instead: (i) the weights reproduce R1's published headline 57.6485 from its published per-metric skills exactly; (ii) `skills_and_headline` with the published T1:val anchors maps floor→50.0, ceiling→100.0, beyond→100.0, missing→0.0 (§1); (iii) `published_anchors` is wired into `score_file` (output key `headline_published`) and attached to the B2_T1val / H1_valextrap registry entries, so the moment the opt-in E10.5 targets land in `AR/data_p3/` the check runs with no code change.

## 5. Format gate (`harness_v15/validate_submission.py`)

- Contract: `live (https://virtualembryo.ai/challenge/panels/index.json) == index_2026-10-28.json`. The live GET returns 200 with the `requests` default client; `urllib`'s default client gets Cloudflare error 1010 (403). No header spoofing was used. The live JSON is byte-identical in content to `AR/docs_p3/index_2026-10-28.json` (also saved as `index_live_2026-10-28.json`). Only GETs were issued.
- Gene lists are resolved by `genes_sha256` = first 16 hex of sha256('\n'.join(genes)) (verified on all five val lists) among `AR/docs/*.genes.txt` and `AR/docs_p3/*.genes.txt`. During this run another track placed the four test lists in `AR/docs_p3/` (22:01): `T2__embryo__test_interp.genes.txt` has sha 68d63317ac18edac and **497 genes = the 498-gene val list minus `AI646519`, same order**. The 'panel file missing' path was exercised in-memory with `PANEL_DIRS=[docs]` → status BLOCKED with reason `panel file missing: no *.genes.txt on disk with sha 68d63317ac18edac`.
- Checks: cells in [min,max] (FAIL); var_names == list in order, allow_reorder=False (FAIL); X 2-D, finite, non-negative (FAIL), dtype≠float32 (WARN); T1 expm1 row-sum median within 5 % of 1e4 (WARN); obsm['spatial_3D'] shape (n, ≥3) finite for coords boards (FAIL); obs_required present (FAIL).
- Sweep over `AR/submissions*`, `AR/out_v14`, `AR/uploads_ready` (61 files): **61/61 PASS** against their val board (no WARNs; every T1 file has expm1 row-sum median 10000.0). Against the matching **test** contracts: **56/61 PASS**; the 5 FAILs are the embryo files (EI1.h5ad, EI2.h5ad, EI3.h5ad, EI4.h5ad, T2_embryo_interp_E7.5.h5ad) — 498 genes vs. the 497-gene `T2:embryo:test_interp` panel. Any T2 embryo test submission must drop `AI646519`. Full tables: `AR/prelock_v15/format_gate_v15.md` / `.json`.

### Gate table — val boards

| file | board | status | cells (range) | genes | X | rowsum med | coords | reasons |
|---|---|---|---|---|---|---|---|---|
| submissions/R1_01.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.129 | 10000.0 | - | - |
| submissions/R1_02.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.186 | 10000.0 | - | - |
| submissions/R1_03.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.123 | 10000.0 | - | - |
| submissions/R1_04.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.161 | 10000.0 | - | - |
| submissions/R1_05.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.105 | 10000.0 | - | - |
| submissions/R1_06.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.178 | 10000.0 | - | - |
| submissions/R1_07.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.129 | 10000.0 | - | - |
| submissions/R1_08.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.124 | 10000.0 | - | - |
| submissions_t2/EI1.h5ad | T2:embryo:val_interp | PASS | 1330 [583, 5000] | match (498 genes, sha f8a2aaa79bf32cfb, T2__embryo__val_interp.genes.txt) | csr_matrix float32 finite=True min=3.84 | 10000.0 | spatial_3D(1330, 3) | - |
| submissions_t2/EI2.h5ad | T2:embryo:val_interp | PASS | 3167 [583, 5000] | match (498 genes, sha f8a2aaa79bf32cfb, T2__embryo__val_interp.genes.txt) | csr_matrix float32 finite=True min=2.19 | 10000.0 | spatial_3D(3167, 3) | - |
| submissions_t2/HI1.h5ad | T2:heart:val_interp | PASS | 2483 [1000, 17616] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.39 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t2/HI2.h5ad | T2:heart:val_interp | PASS | 5000 [1000, 17616] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.05 | 10000.0 | spatial_3D(5000, 3) | - |
| submissions_t2/HI3.h5ad | T2:heart:val_interp | PASS | 2483 [1000, 17616] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.39 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t2/HX1.h5ad | T2:heart:val_extrap | PASS | 5374 [1000, 25179] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.78 | 10000.0 | spatial_3D(5374, 3) | - |
| submissions_t2/HX2.h5ad | T2:heart:val_extrap | PASS | 5374 [1000, 25179] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.11 | 10000.0 | spatial_3D(5374, 3) | - |
| submissions_t2/HX3.h5ad | T2:heart:val_extrap | PASS | 5374 [1000, 25179] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.11 | 10000.0 | spatial_3D(5374, 3) | - |
| submissions_t2v2/EI3.h5ad | T2:embryo:val_interp | PASS | 1330 [583, 5000] | match (498 genes, sha f8a2aaa79bf32cfb, T2__embryo__val_interp.genes.txt) | csr_matrix float32 finite=True min=3.84 | 10000.0 | spatial_3D(1330, 3) | - |
| submissions_t2v2/EI4.h5ad | T2:embryo:val_interp | PASS | 1330 [583, 5000] | match (498 genes, sha f8a2aaa79bf32cfb, T2__embryo__val_interp.genes.txt) | csr_matrix float32 finite=True min=3.95 | 10000.0 | spatial_3D(1330, 3) | - |
| submissions_t2v2/HI4.h5ad | T2:heart:val_interp | PASS | 5000 [1000, 17616] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.05 | 10000.0 | spatial_3D(5000, 3) | - |
| submissions_t2v2/HI5.h5ad | T2:heart:val_interp | PASS | 5000 [1000, 17616] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.05 | 10000.0 | spatial_3D(5000, 3) | - |
| submissions_t2v2/HI6.h5ad | T2:heart:val_interp | PASS | 5000 [1000, 17616] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.31 | 10000.0 | spatial_3D(5000, 3) | - |
| submissions_t2v2/HX4.h5ad | T2:heart:val_extrap | PASS | 5374 [1000, 25179] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.11 | 10000.0 | spatial_3D(5374, 3) | - |
| submissions_t2v2/HX5.h5ad | T2:heart:val_extrap | PASS | 5374 [1000, 25179] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.11 | 10000.0 | spatial_3D(5374, 3) | - |
| submissions_t2v2/HX6.h5ad | T2:heart:val_extrap | PASS | 5374 [1000, 25179] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=1.9 | 10000.0 | spatial_3D(5374, 3) | - |
| submissions_t3/G1.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.65 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3/G2.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.65 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3/G3.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.65 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3/G4.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.65 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3/G5.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.65 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3/G6.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.65 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3/G7.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.6 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3/G8.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.68 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G10.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.33 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G11.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=1.43 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G12.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=1.98 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G13.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.06 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G14.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G15.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.05 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G16.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.6 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G9.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.05 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_v3/R1_01.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.199 | 10000.0 | - | - |
| submissions_v3/R1_02.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.204 | 10000.0 | - | - |
| submissions_v3/R1_03.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.205 | 10000.0 | - | - |
| submissions_v3/R1_04.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.204 | 10000.0 | - | - |
| submissions_v3/R1_05.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.234 | 10000.0 | - | - |
| submissions_v3/R1_06.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.199 | 10000.0 | - | - |
| submissions_v3/R1_07.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.163 | 10000.0 | - | - |
| submissions_v3/R1_08.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.243 | 10000.0 | - | - |
| out_v14/S1_tfix.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.106 | 10000.0 | - | - |
| out_v14/S2_tilt_nofix.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.163 | 10000.0 | - | - |
| out_v14/S2_tilt_tfix.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.106 | 10000.0 | - | - |
| out_v14/S3_lam15_nofix.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.162 | 10000.0 | - | - |
| out_v14/S3_lam15_tfix.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.106 | 10000.0 | - | - |
| out_v14/S4_kappa05_nofix.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.201 | 10000.0 | - | - |
| out_v14/S4_kappa05_tfix.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.106 | 10000.0 | - | - |
| uploads_ready/T1_hedge_E10.5.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.127 | 10000.0 | - | - |
| uploads_ready/T1_primary_E10.5.h5ad | T1:val | PASS | 5000 [1000, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.0716 | 10000.0 | - | - |
| uploads_ready/T2_embryo_interp_E7.5.h5ad | T2:embryo:val_interp | PASS | 1330 [583, 5000] | match (498 genes, sha f8a2aaa79bf32cfb, T2__embryo__val_interp.genes.txt) | csr_matrix float32 finite=True min=3.84 | 10000.0 | spatial_3D(1330, 3) | - |
| uploads_ready/T2_heart_extrap_E10.5.h5ad | T2:heart:val_extrap | PASS | 5374 [1000, 25179] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.11 | 10000.0 | spatial_3D(5374, 3) | - |
| uploads_ready/T2_heart_interp_E8.5.h5ad | T2:heart:val_interp | PASS | 5000 [1000, 17616] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.05 | 10000.0 | spatial_3D(5000, 3) | - |
| uploads_ready/T3_gata4_E8.75.h5ad | T3:gata4 | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.65 | 10000.0 | spatial_3D(2483, 3) | - |

[gate] wrote /Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/prelock_v15/format_gate_v15.json

### Gate table — test-board contracts

| file | board | status | cells (range) | genes | X | rowsum med | coords | reasons |
|---|---|---|---|---|---|---|---|---|
| submissions/R1_01.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.129 | 10000.0 | - | - |
| submissions/R1_02.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.186 | 10000.0 | - | - |
| submissions/R1_03.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.123 | 10000.0 | - | - |
| submissions/R1_04.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.161 | 10000.0 | - | - |
| submissions/R1_05.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.105 | 10000.0 | - | - |
| submissions/R1_06.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.178 | 10000.0 | - | - |
| submissions/R1_07.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.129 | 10000.0 | - | - |
| submissions/R1_08.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.124 | 10000.0 | - | - |
| submissions_t2/EI1.h5ad | T2:embryo:test_interp | FAIL | 1330 [1000, 5000] | mismatch (file 498 genes vs panel 497) | csr_matrix float32 finite=True min=3.84 | 10000.0 | spatial_3D(1330, 3) | genes: mismatch (file 498 genes vs panel 497) |
| submissions_t2/EI2.h5ad | T2:embryo:test_interp | FAIL | 3167 [1000, 5000] | mismatch (file 498 genes vs panel 497) | csr_matrix float32 finite=True min=2.19 | 10000.0 | spatial_3D(3167, 3) | genes: mismatch (file 498 genes vs panel 497) |
| submissions_t2/HI1.h5ad | T2:heart:test_extrap | PASS | 2483 [1000, 34641] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.39 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t2/HI2.h5ad | T2:heart:test_extrap | PASS | 5000 [1000, 34641] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.05 | 10000.0 | spatial_3D(5000, 3) | - |
| submissions_t2/HI3.h5ad | T2:heart:test_extrap | PASS | 2483 [1000, 34641] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.39 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t2/HX1.h5ad | T2:heart:test_extrap | PASS | 5374 [1000, 34641] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.78 | 10000.0 | spatial_3D(5374, 3) | - |
| submissions_t2/HX2.h5ad | T2:heart:test_extrap | PASS | 5374 [1000, 34641] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.11 | 10000.0 | spatial_3D(5374, 3) | - |
| submissions_t2/HX3.h5ad | T2:heart:test_extrap | PASS | 5374 [1000, 34641] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.11 | 10000.0 | spatial_3D(5374, 3) | - |
| submissions_t2v2/EI3.h5ad | T2:embryo:test_interp | FAIL | 1330 [1000, 5000] | mismatch (file 498 genes vs panel 497) | csr_matrix float32 finite=True min=3.84 | 10000.0 | spatial_3D(1330, 3) | genes: mismatch (file 498 genes vs panel 497) |
| submissions_t2v2/EI4.h5ad | T2:embryo:test_interp | FAIL | 1330 [1000, 5000] | mismatch (file 498 genes vs panel 497) | csr_matrix float32 finite=True min=3.95 | 10000.0 | spatial_3D(1330, 3) | genes: mismatch (file 498 genes vs panel 497) |
| submissions_t2v2/HI4.h5ad | T2:heart:test_extrap | PASS | 5000 [1000, 34641] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.05 | 10000.0 | spatial_3D(5000, 3) | - |
| submissions_t2v2/HI5.h5ad | T2:heart:test_extrap | PASS | 5000 [1000, 34641] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.05 | 10000.0 | spatial_3D(5000, 3) | - |
| submissions_t2v2/HI6.h5ad | T2:heart:test_extrap | PASS | 5000 [1000, 34641] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.31 | 10000.0 | spatial_3D(5000, 3) | - |
| submissions_t2v2/HX4.h5ad | T2:heart:test_extrap | PASS | 5374 [1000, 34641] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.11 | 10000.0 | spatial_3D(5374, 3) | - |
| submissions_t2v2/HX5.h5ad | T2:heart:test_extrap | PASS | 5374 [1000, 34641] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.11 | 10000.0 | spatial_3D(5374, 3) | - |
| submissions_t2v2/HX6.h5ad | T2:heart:test_extrap | PASS | 5374 [1000, 34641] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=1.9 | 10000.0 | spatial_3D(5374, 3) | - |
| submissions_t3/G1.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.65 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3/G2.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.65 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3/G3.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.65 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3/G4.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.65 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3/G5.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.65 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3/G6.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.65 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3/G7.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.6 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3/G8.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.68 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G10.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.33 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G11.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=1.43 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G12.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=1.98 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G13.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.06 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G14.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G15.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.05 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G16.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.6 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_t3r2/G9.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.05 | 10000.0 | spatial_3D(2483, 3) | - |
| submissions_v3/R1_01.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.199 | 10000.0 | - | - |
| submissions_v3/R1_02.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.204 | 10000.0 | - | - |
| submissions_v3/R1_03.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.205 | 10000.0 | - | - |
| submissions_v3/R1_04.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.204 | 10000.0 | - | - |
| submissions_v3/R1_05.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.234 | 10000.0 | - | - |
| submissions_v3/R1_06.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.199 | 10000.0 | - | - |
| submissions_v3/R1_07.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.163 | 10000.0 | - | - |
| submissions_v3/R1_08.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.243 | 10000.0 | - | - |
| out_v14/S1_tfix.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.106 | 10000.0 | - | - |
| out_v14/S2_tilt_nofix.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.163 | 10000.0 | - | - |
| out_v14/S2_tilt_tfix.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.106 | 10000.0 | - | - |
| out_v14/S3_lam15_nofix.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.162 | 10000.0 | - | - |
| out_v14/S3_lam15_tfix.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.106 | 10000.0 | - | - |
| out_v14/S4_kappa05_nofix.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.201 | 10000.0 | - | - |
| out_v14/S4_kappa05_tfix.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.106 | 10000.0 | - | - |
| uploads_ready/T1_hedge_E10.5.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.127 | 10000.0 | - | - |
| uploads_ready/T1_primary_E10.5.h5ad | T1:test | PASS | 5000 [638, 5118] | match (32285 genes, sha 807549e15be01989, T1__val.genes.txt) | csr_matrix float32 finite=True min=0.0716 | 10000.0 | - | - |
| uploads_ready/T2_embryo_interp_E7.5.h5ad | T2:embryo:test_interp | FAIL | 1330 [1000, 5000] | mismatch (file 498 genes vs panel 497) | csr_matrix float32 finite=True min=3.84 | 10000.0 | spatial_3D(1330, 3) | genes: mismatch (file 498 genes vs panel 497) |
| uploads_ready/T2_heart_extrap_E10.5.h5ad | T2:heart:test_extrap | PASS | 5374 [1000, 34641] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.11 | 10000.0 | spatial_3D(5374, 3) | - |
| uploads_ready/T2_heart_interp_E8.5.h5ad | T2:heart:test_extrap | PASS | 5000 [1000, 34641] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.05 | 10000.0 | spatial_3D(5000, 3) | - |
| uploads_ready/T3_gata4_E8.75.h5ad | T3:bcatenin | PASS | 2483 [1000, 7449] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.65 | 10000.0 | spatial_3D(2483, 3) | - |

## 6. Not done / caveats

- **T3 replica not exercised.** K2 (WT E9.5 → Mab21l2 KO) is registered in `boards_v15.json` but anchors were not computed and T3 exactness vs. veckit was not run (time-boxed to the two required replicas). The T3 KO file's X is dense with `var_names` not yet checked against the 500-gene panel.
- **E0 (T2 embryo) replica** registered, not run.
- **Three T2 board records (HI1, HI3, EI1) are not reproduced by any fixed within-group weight scheme** (residuals −1.28/−2.12/−0.79 headline points), while HX1–3, HI2, EI2 and all eight T3 records reproduce to 4 dp. Hypotheses not testable from disk: per-metric skills in `state.json` captured from a different scoring pass than the headline, or a board-side term not in the published metric list. Flagged for the Gate-0 (local-vs-board) track.
- **Published-anchor mapping on R1 raw values**: impossible without raw values (none logged) and without inversion (prohibited). Verified structurally (§4).
- **Which truth half is scored** (first vs. second of `split_half`) and the **exact RNG stream of the official subsampler** are unknowable; the emulation reproduces the published counts and spreads over 5 seeds. Mean-anchor headline noise on a floor/ceiling submission is ±0.8–0.9 (floor) and ±1.3–2.3 (ceiling) sd.
- `full_panel=False` by default: composition_JSD (frozen-probe LR) and morans_I_agreement are computed only with `--full-panel` (both are constraint metrics; the probe took ~4 s on 853×32285). All headline metrics are always computed.
- Nothing under harness_v14/out_v14/final_v14/submissions*/logs* was modified; no POST was issued; no raw/ or held-out file was read; AR/data_p3 is empty.

## 7. Files written

- `AR/harness_v15/scorer.py`, `validate_submission.py`, `validate_scorer.py`, `test_scorer_units.py`, `boards_v15.json`, `veckit_pin/` (+ `PIN.json`)
- `AR/prelock_v15/scorer_REPORT.md` (this), `scorer_validation_v15.json`, `scorer_unit_checks_v15.json`, `format_gate_v15.json`, `format_gate_v15.md`
- `AR/docs_p3/index_live_2026-10-28.json`
- `AR/cache_v15/anchors/*.json`, `cache_v15/scores/*.json`, `cache_v15/boards/*_de.npz`
