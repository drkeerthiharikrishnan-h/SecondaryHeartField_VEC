# Sprint T3 — wild-type developmental-delay template (T3:bcatenin), 21 Nov 2026

Team Second Heart Field, P3 pre-lock preparation. Nothing was uploaded. No board score of any team was read or used.
Headline = published anchors (the same definition as the 30 Oct report; local-anchor headlines are in the CSV as `headline_local`).
All numbers below come from code run in this session. Scripts: `sprint_common.py`, `repro.py`, `diag.py`, `build.py`, `score.py`, `sev_detail.py`.

## Deviations
1. K-2A rebuild is content-identical but not byte-identical to the frozen file. The 30 Oct report says the rebuild is bit-identical. My rebuild (`apply_delta_frac`, data_t2/E8.75, mean pan-tissue component, m 3, frac 0.3, seed 0) has sha256 `80323188bc36cfa64144622df523a30b1cfb0fccfd8761f2dbadbc68a800d4ee` (`80323188bc36cfa6`). The frozen file has `2452e72418379d1d471990f52e6000fe1082b52926eb0b7273b6d9ffe7b03699` (`2452e72418379d1d`). X, obs, var and spatial_3D are exactly equal. Only `uns['t3_build']` differs: the frozen file records `m: 0.0, sparse_thr: 0.0` (older metadata). Scores are identical on both boards.
2. All scores, anchors and DE selections were recomputed in a fresh cache of my own (`sprint/scorecache`). My module set `scorer.CACHE` at run time; no harness file was edited. The cached `cache_v15/scores` were not reused.
3. Per the lead's message after dispatch, `ar_ws/docs_p3` is a copy, not a symlink, so the gate can save its contract snapshot.
4. Step B item (2) uses only the 5 states shared with E9.5 (NCC, Peri, V-CM, aPHM, pPHM). E9.5 uses a different label vocabulary (22 states).
5. Step A, number of embryos: the WT files have no embryo or section column. E8.5 has one 3D coordinate frame with 25 distinct z planes, and I treated it as one embryo. This is an inference, so it is provisional.
6. Step D: no state of E8.75 is absent from E8.5, so the pooled delta was never used in (i). In (ii-a) f1.0, state `Unknown` had too few E8.5 cells (263 for about 394 slots), so its donors were drawn with replacement. All other draws were without replacement.
7. Step D (ii-b): obs `celltype` of a replaced cell is set to the donor's E8.5 state. The scorer does not read predicted labels for T3 headline metrics.
8. Step G: only one build is eligible, so only one candidate is proposed, and none comes from construction (i). The file name uses `mNA` because magnitude does not apply to blends.
9. I added three diagnostics the brief did not ask for. (a) A depth-only reference: E8.5 counts binomially thinned to E8.75 depth. (b) Split-half reproducibility of the offset and state-specific parts. (c) Severity internals: β, r² and the norm ratio on truth DE genes (`severity_detail.csv`).
10. `runB/C_T3_REPORT.md` §1 contains live-board numbers for other teams. I read the file as instructed and used nothing from that section.
11. The environment's safety check failed to run (no content was refused) on three large tool calls: writing the build/score scripts and starting the grid, and writing this report. Each time I re-issued the same content in smaller calls, which ran.
12. The format gate made the permitted GET of the public contract twice: once on frozen K-2B as a gate test, once on the candidate. Both times the live contract matched `index_2026-11-21.json`.

## A. Data check (E8.5 vs E8.75)
| item | WT E8.75 (`data_t2/E8.75.h5ad`) | WT E8.5 (`data_p3/E8.5.h5ad`) |
|---|---|---|
| modality | MERFISH, 500-gene heart panel, layers `counts`, `log1p`; `.raw` present | same |
| cells | 24,826 | 23,710 |
| genes | 500 = `docs_p3/T3__bcatenin.genes.txt`, same order ✓ (also = `docs/T3__gata4.genes.txt`) | 500, same list, same order ✓ |
| X | log1p-CP10K ✓ (recomputed from `counts`, equal to 1e-4); per-cell expm1 total median 10,000; max 9.21 | log1p-CP10K ✓; total median 10,000; max 8.76 |
| raw counts per cell (mean / median) | 150.4 / 131 | 193.9 / 166 |
| obs | `celltype` (33 states), `cm_celltype` (13 incl. Unknown) | same columns; identical vocabularies (33 and 13); no mapping needed |
| obsm | `spatial_2D`, `spatial_3D` (n×3) | same |
| spatial_3D extent (x, y, z) | 476 × 581 × 476 | 633 × 902 × 360 |
| nearest-neighbour / z step | 8.71 / 14.0 | 8.87 / 15.0 |
| embryos / z planes | 1 frame / 35 planes (no embryo column) | 1 frame / 25 planes (no embryo column) — provisional (Deviation 5) |

Units are not stated in the files. The nearest-neighbour distance (about 9) and z step (14–15) fit micrometres; this is provisional.
E8.5 is heart MERFISH on the same panel, so the sprint went ahead.
E8.5 covers a larger field: it has more extra-embryonic and posterior tissue (ExEM-1 2,316 vs 827 cells, SOM 1,422 vs 41, Caudal Epiblast 1,148 vs 47, LPM 842 vs 41) and less Neural Tube (1,455 vs 3,750).
The frozen T3 files were built from `data_t2/E8.75.h5ad`. Evidence: the rebuild matches K-2A in X, obs and coordinates (Deviation 1), and the obs names are `E8.75_*`. All builds here use the same file.

## B. Batch-versus-biology diagnostics (WT only; Gata4 descriptive)
d_delay = mean(E8.5) − mean(E8.75) in log1p-CP10K, per state (33 shared states) and pooled. "Large states" = at least 50 cells at both stages (28 states). Excluded: Caudal Epiblast, Forebrain, Hindgut, LPM, SOM.
| item | value |
|---|---|
| (1) r(d_delay, E8.25_late − E8.75), pooled | 0.758 |
| (1) same, composition-free (unweighted mean of per-state deltas) | 0.802 |
| (1) per state, median (min) | 0.744 (-0.078, `Unknown`; next PAM-1 0.591) |
| (2) r(d_delay, E8.75 − E9.5), pooled | -0.112 |
| (2) same, composition-free over 5 shared states; per-state range | -0.061; -0.102 to -0.019 |
| (3) share of per-state d_delay sum of squares that is a uniform per-gene offset (large / all states) | 0.530 / 0.462 |
| (3) same statistic for the E8.25_late − E8.75 axis (large / all) | 0.434 / 0.397 |
| (3) same statistic for pure sampling noise (E8.75 random half vs half, large states) | 0.033 |
| (3) split-half r of the offset / of the state-specific residual (E8.5 halves) | 0.998 / 0.948 |
| (4) raw counts per cell, ratio E8.5/E8.75 (mean / median / per-state median) | 1.290 / 1.267 / 1.264 |
| (4) genes detected per cell ratio (= X detection-rate ratio) | 1.171 |
| (4) normalised per-cell total ratio | 1.000 |
| (4, extra) E8.5 thinned to E8.75 depth: r(d_delay, d_thinned); norms ‖d_delay‖ / ‖d_thinned‖ / ‖depth-only change‖ | 0.989; 8.39 / 7.90 / 1.71 |
| (4, context) mean raw counts per cell, E8.25_late / E8.5 / E8.75 / E9.5 | 259 / 194 / 150 / 94 |
| (5) r(d_delay pooled, Gata4 global / pan-tissue / lineage / lineage − pan) | 0.145 / 0.038 / 0.169 / 0.080 |
| (5) same tissue split applied to the delay: r(delay pan, Gata4 pan) / r(delay lineage, Gata4 lineage) / r(delay lin−pan, Gata4 lin−pan) | 0.256 / 0.014 / 0.371 |

Top pooled d_delay genes. Up in E8.5: Rdx, Top2a, Cenpf, Ptma, Actg1, Meg3. Down in E8.5: Crabp1, Prrx2, Apoe, Irx3, Twist1.
- (1) The delay agrees with the earlier-stage axis (r 0.76 pooled, 0.74 median per state). That fits a real developmental axis. It also fits a depth or slide trend, because depth also rises toward earlier stages.
- (2) The delay does not continue the E8.75 → E9.5 axis (r −0.11). So E8.5 → E8.75 → E9.5 is not one linear trajectory in this panel, or E9.5 sits on a different batch (depth 94 counts per cell).
- (3) About half the per-state delta is a uniform per-gene offset (0.53 in large states). The earlier-stage axis shows a similar share (0.43), and noise shows 0.03. The offset is a real, reproducible shift shared by all states, so it is the main sign of a possible slide effect. The state-specific remainder is also reproducible (r 0.95).
- (4) E8.5 has 1.29× the counts and 1.17× the detected genes of E8.75. Thinning E8.5 to E8.75 depth barely changes the delta (r 0.99, norm 8.39 → 7.90), so depth alone is a small part of it.
- (5) The delay is almost unrelated to the Gata4 response (|r| ≤ 0.17 pooled; 0.26 on the pan-tissue part; 0.37 on the lineage-specific part). This is descriptive only.

## C. Reproduction checks (5 scorer seeds, fresh cache)
Board ids: K1 = `X_K1-3a06f4e6` (boards_exact_val.json['T3:gata4']); K1b = `K1b_gata4_ko1-13648e62` (same spec, name `K1b_gata4_ko1`, target KO_1, same published anchors).
| file | sha256[:16] | K1 headline pub (local) | expected K1 | K1b headline pub (local) | expected K1b | ok |
|---|---|---|---|---|---|---|
| wt_identity (7,000 WT, seed 0) | `3d57fa7000847d53` | 48.50 ± 4.59 (48.49 ± 4.82) | — | 51.30 ± 3.79 (48.55 ± 4.11) | — | — |
| frozen K-2A | `2452e72418379d1d` | 67.66 ± 0.92 (67.69 ± 1.05) | 67.66 | 67.33 ± 1.13 (64.84 ± 1.33) | 67.33 | ✓ exact |
| frozen K-2B (`final_v17/T3_shot2.h5ad`) | `c9fa65c5fe12f53f` | 80.19 ± 0.38 (80.41 ± 0.70) | not stated (in-sample) | 75.42 ± 1.16 (73.39 ± 1.25) | not stated | sha ✓ |
| K-2A rebuild | `80323188bc36cfa6` | 67.66 ± 0.92 | = K-2A | 67.33 ± 1.13 | = K-2A | ✓ scores; sha differs (Dev. 1) |
| K-2A recipe out-of-sample (`pan_ko1_all_m3_f0.3` on K1, `pan_ko2_all_m3_f0.3` on K1b) | `342f92b9e2f043ef` / `1fff5524c5d18949` | 65.26 ± 1.20 | 65.26 ± 1.20 | 66.33 ± 1.11 | 66.33 ± 1.11 | ✓ exact |
All expected values reproduce to two decimals with published anchors. K-2B on K1 is in-sample, because its template uses both Gata4 embryos including the target.
Full sha256: wt_identity `3d57fa7000847d530a2b14d30fc95f91b255217ac3c1348804f37ed2d6d9e772`; K-2B `c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9`; OOS K1 `342f92b9e2f043ef68db017c76d5edc0bc64a23eac4ce381fd7a393672a2777e`; OOS K1b `1fff5524c5d18949286097fb525bbe982eb51c6f73894e673404edd89044fc1e`.

## D. Builds
15 builds, all from the uniform 7,000-cell WT E8.75 subsample (default_rng(0)) with mask default_rng(1).random(n) < frac. n selected = 2,087 (f 0.3), 3,448 (f 0.5), 7,000 (f 1.0).
- (i) `shift_f<frac>_m<m>`: X' = clip(X + m·d_delay[own state], 0). All 33 states have their own E8.5 delta, so the pooled delta was not used.
- (ii-a) `blendA_f<frac>`: a selected cell takes the expression of a random E8.5 cell of the same state (default_rng(2)). Coordinates and labels stay E8.75.
- (ii-b) `blendB_f<frac>`: a selected cell takes the expression of an E8.5 cell drawn uniformly from all 23,710 E8.5 cells (default_rng(2), without replacement). It keeps the E8.75 coordinates.
E8.5 has one coordinate frame (Deviation 5), so all E8.5 cells were used.

## E. Replica scores (5 scorer seeds; skills with published anchors; 50 ≈ wt_identity floor)
Raw severity_slope = log β, where β is the OLS slope of predicted on true logFC over the Gata4 truth's DE genes; 0 is ideal. The scorer returns the worst value log(1e-3) = −6.908 when β ≤ 0 (inverted) or r² ≤ 0.01 (unrelated). In those cases no under- or over-shoot is defined. The column ‖dp‖/‖dt‖ is the plain size ratio on the DE genes, with no direction.

### K1 (WT E8.75 → Gata4 KO_2)
| build | total shift | headline (pub) mean ± sd | DES | DCS | sev | MMD | var | raw sev mean | seeds at sev floor | β mean | ‖dp‖/‖dt‖ on DE genes | severity reading |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wt_identity | — | 48.50 ± 4.59 | 40.1 | 51.6 | 53.7 | 51.8 | 49.2 | -6.164 | 4/5 | 0.015 | 0.07 | no response of its own (floor model) |
| K-2A | — | 67.66 ± 0.92 | 57.4 | 68.2 | 88.8 | 61.7 | 47.2 | -0.875 | 0/5 | 0.417 | 0.60 | undershoot (β 0.42) |
| K-2B | — | 80.19 ± 0.38 | 79.3 | 81.7 | 94.4 | 71.9 | 47.0 | -0.416 | 0/5 | 0.660 | 0.77 | undershoot (β 0.66) |
| shift_f0.3_m1 | 0.3 | 46.01 ± 0.97 | 39.9 | 51.4 | 50.0 | 48.3 | 36.2 | -6.908 | 5/5 | -0.040 | 0.21 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f0.3_m2 | 0.6 | 45.28 ± 0.65 | 40.3 | 51.3 | 50.0 | 44.8 | 31.1 | -6.908 | 5/5 | -0.095 | 0.42 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f0.3_m3 | 0.9 | 44.93 ± 0.44 | 41.1 | 51.4 | 50.0 | 41.8 | 27.5 | -6.908 | 5/5 | -0.151 | 0.63 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f0.5_m1 | 0.5 | 45.14 ± 0.70 | 40.3 | 51.3 | 50.0 | 45.5 | 28.7 | -6.908 | 5/5 | -0.075 | 0.35 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f0.5_m2 | 1 | 44.12 ± 0.28 | 41.1 | 51.5 | 50.0 | 38.8 | 22.2 | -6.908 | 5/5 | -0.165 | 0.70 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f0.5_m3 | 1.5 | 43.41 ± 0.11 | 41.7 | 51.6 | 50.0 | 33.5 | 18.2 | -6.908 | 5/5 | -0.256 | 1.05 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f1.0_m1 | 1 | 43.40 ± 0.32 | 41.1 | 51.4 | 50.0 | 37.0 | 15.7 | -6.908 | 5/5 | -0.168 | 0.71 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f1.0_m2 | 2 | 41.71 ± 0.17 | 41.8 | 51.6 | 50.0 | 24.6 | 10.1 | -6.908 | 5/5 | -0.351 | 1.42 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f1.0_m3 | 3 | 40.68 ± 0.30 | 41.9 | 51.7 | 50.0 | 17.4 | 7.4 | -6.908 | 5/5 | -0.535 | 2.13 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| blendA_f0.3 | 0.3 | 47.56 ± 0.73 | 41.8 | 51.9 | 50.0 | 49.6 | 44.7 | -6.908 | 5/5 | -0.006 | 0.24 | not defined: floored on 5/5 seeds (β ≤ 0 on 3/5, rest r² ≤ 0.01) |
| blendA_f0.5 | 0.5 | 47.00 ± 0.44 | 42.3 | 51.5 | 50.0 | 46.8 | 41.6 | -6.908 | 5/5 | -0.027 | 0.38 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| blendA_f1.0 | 1 | 45.15 ± 0.37 | 42.6 | 51.2 | 50.0 | 38.5 | 30.4 | -6.908 | 5/5 | -0.073 | 0.77 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| blendB_f0.3 | 0.3 | 51.84 ± 3.64 | 45.2 | 56.5 | 57.9 | 50.7 | 45.2 | -5.350 | 3/5 | 0.029 | 0.27 | undershoot (β 0.03); 3/5 seeds floored |
| blendB_f0.5 | 0.5 | 51.62 ± 3.46 | 45.7 | 56.5 | 58.7 | 48.3 | 41.2 | -5.233 | 3/5 | 0.046 | 0.44 | undershoot (β 0.05); 3/5 seeds floored |
| blendB_f1.0 | 1 | 49.40 ± 3.56 | 45.2 | 55.9 | 60.0 | 37.9 | 28.9 | -5.074 | 3/5 | 0.079 | 0.89 | undershoot (β 0.08); 3/5 seeds floored |

### K1b (WT E8.75 → Gata4 KO_1)
| build | total shift | headline (pub) mean ± sd | DES | DCS | sev | MMD | var | raw sev mean | seeds at sev floor | β mean | ‖dp‖/‖dt‖ on DE genes | severity reading |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| wt_identity | — | 51.30 ± 3.79 | 41.3 | 50.6 | 53.7 | 66.3 | 60.6 | -6.160 | 4/5 | 0.016 | 0.08 | no response of its own (floor model) |
| K-2A | — | 67.33 ± 1.13 | 54.9 | 66.1 | 89.1 | 65.4 | 52.7 | -0.852 | 0/5 | 0.427 | 0.62 | undershoot (β 0.43) |
| K-2B | — | 75.42 ± 1.16 | 67.9 | 75.6 | 95.8 | 67.8 | 50.6 | -0.309 | 0/5 | 0.734 | 0.87 | undershoot (β 0.73) |
| shift_f0.3_m1 | 0.3 | 48.88 ± 1.09 | 41.2 | 52.3 | 50.0 | 61.7 | 44.2 | -6.908 | 5/5 | -0.045 | 0.29 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f0.3_m2 | 0.6 | 48.11 ± 0.83 | 42.3 | 52.7 | 50.0 | 56.1 | 37.5 | -6.908 | 5/5 | -0.105 | 0.57 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f0.3_m3 | 0.9 | 47.35 ± 0.56 | 42.8 | 53.0 | 50.0 | 51.1 | 32.8 | -6.908 | 5/5 | -0.166 | 0.85 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f0.5_m1 | 0.5 | 47.88 ± 0.85 | 42.0 | 52.6 | 50.0 | 57.4 | 34.3 | -6.908 | 5/5 | -0.083 | 0.47 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f0.5_m2 | 1 | 46.33 ± 0.48 | 43.0 | 53.0 | 50.0 | 46.6 | 25.9 | -6.908 | 5/5 | -0.182 | 0.94 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f0.5_m3 | 1.5 | 45.19 ± 0.49 | 43.7 | 53.2 | 50.0 | 38.2 | 20.9 | -6.908 | 5/5 | -0.282 | 1.41 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f1.0_m1 | 1 | 45.45 ± 0.50 | 43.2 | 53.0 | 50.0 | 44.3 | 17.8 | -6.908 | 5/5 | -0.185 | 0.95 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f1.0_m2 | 2 | 43.06 ± 0.46 | 44.1 | 53.3 | 50.0 | 26.2 | 11.1 | -6.908 | 5/5 | -0.386 | 1.91 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| shift_f1.0_m3 | 3 | 41.82 ± 0.38 | 44.3 | 53.3 | 50.0 | 17.3 | 8.0 | -6.908 | 5/5 | -0.588 | 2.86 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| blendA_f0.3 | 0.3 | 50.81 ± 0.85 | 43.4 | 53.0 | 50.0 | 63.4 | 55.4 | -6.908 | 5/5 | -0.002 | 0.31 | not defined: floored on 5/5 seeds (β ≤ 0 on 3/5, rest r² ≤ 0.01) |
| blendA_f0.5 | 0.5 | 50.25 ± 0.73 | 44.3 | 53.1 | 50.0 | 59.1 | 51.1 | -6.908 | 5/5 | -0.025 | 0.49 | not defined: floored on 5/5 seeds (β ≤ 0 on 4/5, rest r² ≤ 0.01) |
| blendA_f1.0 | 1 | 47.57 ± 0.69 | 44.5 | 53.2 | 50.0 | 45.9 | 36.4 | -6.908 | 5/5 | -0.059 | 1.01 | not defined: floored on 5/5 seeds (β ≤ 0 on 5/5, rest r² ≤ 0.01) |
| blendB_f0.3 | 0.3 | 55.44 ± 3.78 | 47.4 | 56.9 | 58.9 | 65.1 | 55.8 | -5.207 | 3/5 | 0.045 | 0.34 | undershoot (β 0.04); 3/5 seeds floored |
| blendB_f0.5 | 0.5 | 55.15 ± 3.72 | 48.7 | 57.2 | 59.9 | 60.3 | 50.3 | -5.078 | 3/5 | 0.072 | 0.56 | undershoot (β 0.07); 3/5 seeds floored |
| blendB_f1.0 | 1 | 52.15 ± 4.25 | 48.8 | 57.1 | 61.6 | 42.9 | 33.6 | -4.881 | 3/5 | 0.135 | 1.13 | undershoot (β 0.13); 3/5 seeds floored |

Every shift build is below wt_identity on headline, MMD and variogram on both boards. The loss grows with frac × m.
Every shift and blendA build sits at the severity floor on 5/5 seeds. On the Gata4 DE genes, the delay predicts the opposite sign or no relation.
The blendB builds have β slightly above 0 on 2 of 5 seeds (strong undershoot) and are floored on 3 of 5. This floor-or-not split drives their large headline sd (about 3.5).
Full grid: `T3_delay_grid.csv` (180 rows = 18 files × 2 boards × 5 seeds; raw metrics, published and local skills). Severity internals: `severity_detail.csv`.

## F. What the replica can and cannot show
It CAN show distribution fidelity against a real E8.75 embryo. No delay build beats wt_identity on MMD or variogram on either board (K1 wt_identity 51.8 / 49.2; K1b 66.3 / 60.6). Only blendB_f0.3 stays at or above the eligibility bars on both boards.
It CAN show response size only in a narrow sense. Size ratios range from 0.21 to 2.86 of the Gata4 response, but severity on the replica is a projection onto the Gata4 direction. Here it is floored, so it does not report delay magnitude.
It CANNOT show whether the delay direction is right for β-catenin. The truth is a Gata4 knockout, so DES/DCS (about 40–49 and 51–57 here) only say that a delay does not resemble a Gata4 knockout.
None of the headlines in E is an expected live score.

## G. Candidates
Eligibility (fixed by the lead): mean MMD skill ≥ 50 and mean variogram skill ≥ 45 on both K1 and K1b.
| build | K1 MMD | K1 var | K1b MMD | K1b var | eligible (both boards) |
|---|---|---|---|---|---|
| shift_f0.3_m1 | 48.3 | 36.2 | 61.7 | 44.2 | no |
| shift_f0.3_m2 | 44.8 | 31.1 | 56.1 | 37.5 | no |
| shift_f0.3_m3 | 41.8 | 27.5 | 51.1 | 32.8 | no |
| shift_f0.5_m1 | 45.5 | 28.7 | 57.4 | 34.3 | no |
| shift_f0.5_m2 | 38.8 | 22.2 | 46.6 | 25.9 | no |
| shift_f0.5_m3 | 33.5 | 18.2 | 38.2 | 20.9 | no |
| shift_f1.0_m1 | 37.0 | 15.7 | 44.3 | 17.8 | no |
| shift_f1.0_m2 | 24.6 | 10.1 | 26.2 | 11.1 | no |
| shift_f1.0_m3 | 17.4 | 7.4 | 17.3 | 8.0 | no |
| blendA_f0.3 | 49.6 | 44.7 | 63.4 | 55.4 | no |
| blendA_f0.5 | 46.8 | 41.6 | 59.1 | 51.1 | no |
| blendA_f1.0 | 38.5 | 30.4 | 45.9 | 36.4 | no |
| blendB_f0.3 | 50.7 | 45.2 | 65.1 | 55.8 | yes |
| blendB_f0.5 | 48.3 | 41.2 | 60.3 | 50.3 | no |
| blendB_f1.0 | 37.9 | 28.9 | 42.9 | 33.6 | no |

Only `blendB_f0.3` is eligible. No construction (i) build is eligible, and no middle or bold option exists.
| label | file | construction | sha256 | sha256[:16] | n cells | format gate |
|---|---|---|---|---|---|---|
| conservative | `T3_delay_conservative_blendB_f0.3_mNA.h5ad` | (ii-b) E8.5-composition blend, frac 0.3 (2,087 of 7,000 cells replaced by real WT E8.5 cells), build seed 0 | `df72a2adb760ec4bcb5085d121070c11615358262b395fd5e938bfe47ddb408a` | `df72a2adb760ec4b` | 7,000 | PASS, board T3:bcatenin (7000 in [1000, 7449]; 500 genes in contract order, genes sha a9a553108e19acb6; csr float32, finite; rowsum median 10000; spatial_3D (7000,3)); no warnings |

The file is byte-identical to grid build `blendB_f0.3` and has the same conventions as `final_v17/T3_shot2.h5ad`: obs `celltype` (categorical), empty var indexed by gene, X csr float32, obsm `spatial_3D` float32, `uns['t3_build']`.
Build-seed spread (3 build seeds × 5 scorer seeds per board; only build seed 0 is saved as the candidate):
| build seed | sha256[:16] | K1 headline | K1 DES/DCS/sev/MMD/var | K1b headline | K1b DES/DCS/sev/MMD/var |
|---|---|---|---|---|---|
| 0 | `df72a2adb760ec4b` | 51.84 ± 3.64 | 45.2/56.5/57.9/50.7/45.2 | 55.44 ± 3.78 | 47.4/56.9/58.9/65.1/55.8 |
| 1 | `2091862d8f612cb9` | 51.09 ± 3.30 | 43.8/55.8/57.5/50.2/45.1 | 55.02 ± 3.48 | 46.8/57.0/58.3/64.5/55.4 |
| 2 | `b31b25450ee61e30` | 51.65 ± 3.39 | 44.6/56.0/58.0/50.7/46.0 | 55.90 ± 3.65 | 48.3/57.2/59.0/65.4/56.8 |

Risks of the candidate:
- It passes the bars by a hair on K1: MMD 50.2–50.7 against 50, and variogram 45.1–46.0 against 45. Per scorer seed, K1 MMD runs 48.9–51.7 and variogram 44.1–46.2.
- It is below wt_identity on MMD and variogram on both boards.
- Its pseudobulk change comes mostly from E8.5 composition. Much of that composition (more ExEM, SOM, Caudal Epiblast, LPM; less Neural Tube) may reflect the larger E8.5 field of view, not a delay.
- The donor cells carry E8.5's 1.17× gene detection.

## H. Provenance (for the method summary)
The T3 delay template was built from released wild-type MERFISH data only: WT E8.75 cells (the T3 reference) and WT E8.5 cells on the same 500-gene panel.
30 % of a uniform 7,000-cell E8.75 subsample had their expression replaced by randomly drawn real E8.5 cells, and every cell kept its E8.75 coordinates.
No knockout, inhibitor or phenocopy data for the target gene or its pathway, no external dataset and no literature gene list were used.
Released Gata4-knockout embryos served only as a local stand-in truth, to check distribution fidelity and file validity, never as a template.
No leaderboard score of any team was used to build, tune or select it.
