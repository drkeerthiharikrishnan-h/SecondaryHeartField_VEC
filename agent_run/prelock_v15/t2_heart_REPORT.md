# T2 heart lane report — base H-0 and growth-scale ladder (harness_v15, 28 Oct 2026, P3 pre-lock)

Code: `AR/harness_v15/lanes/t2_heart.py` (this lane) scoring through the calibrated scorer service `AR/harness_v15/scorer.py`
(pinned veckit 0.1.1 `46d41e63…`; every raw metric is the pinned function). Tables: `AR/prelock_v15/t2_heart_sizes.json`,
`AR/prelock_v15/t2_heart_scores.json` (per seed raw + skills + all composition weights). Every number below was produced by code run in this session.
Numbers are labelled **local own-seed anchors** (floor = copy_last of the emulated reference subsample, ceiling = truth half-vs-half, per seed;
the primary scale), and for H1 additionally **published anchors** (the T2:heart:val_extrap anchors from `AR/docs/index.json`). 5 seeds (0–4) everywhere.
"paired Δ" = per-seed difference to the verbatim base (same truth half and reference subsample per seed), mean ± sd over seeds.

Data used: `AR/data_t2/E8.25_late.h5ad`, `E8.75.h5ad`, `E9.5.h5ad` and the official opt-in `AR/data_p3/E8.5.h5ad`, `E10.5.h5ad` (heart MERFISH, 500 genes,
`obsm['spatial_3D']`, `obs['celltype']`). No raw/, no external files, no E12.5. Panel = `AR/docs/T2__heart__val_extrap.genes.txt`, sha a9a553108e19acb6, identical
to `AR/docs_p3/T2__heart__test_extrap.genes.txt` (the format gate resolves both to the same list).

## Headline findings

1. **Base H-0 (reference verbatim) sits at the floor on the exact val_extrap geometry**: H1 (E9.5 → E10.5, 25,179 cells) = **50.23 ± 0.54** (local) / **49.85 ± 0.53** (published anchors);
   H2 (E8.75 → E9.5, 8,061 cells) = 51.32 ± 2.10 (local). The emulated H1 anchors reproduce the published anchors closely (table in §3), so the local and published headlines agree to < 0.4.
2. **Isotropic coordinate scaling is free and worth up to +4.2 headline**: it moves only `scale_log_ratio` (d2_shape is RMS-normalised, occupancy_dice canonicalises by RMS,
   neighborhood_mmd uses spatial kNN, variogram/mmd_u have no coordinates) — all seven other skills are identical to 0.1 across every scale variant. Perfect scale (oracle) = +4.16 ± 0.05 on H1, +4.15 ± 0.03 on H2.
   Any log-scale in (0, 2·true) beats the floor; ±10 % around a factor costs/gains ≈ 1.5 headline per 10 % (H1: 1.096 → +0.85, 1.218 → +2.40, 1.339 → +3.76; truth 1.318).
3. **The 5-stage "growth law" is not a law**: log-RMS is non-monotonic (E8.25_late 354 µm, E8.5 255, E8.75 217, E9.5 335, E10.5 442 µm; the early block is a wider cardiac-region field).
   The 5-stage fit (0.197/day, rmse 0.19) gets H1 to +2.40 only because it contains the target; honest fits (stages ≤ reference) give 1.047 (+0.39) or, from the last step, 1.785 (−0.23, overshoot) on H1,
   and 0.479 (−1.93) on H2. The only clean monotonic steps are E8.75→E9.5 (+0.435) and E9.5→E10.5 (+0.276 log).
4. **Composition continuation (mechanism d) is not floor-safe**: the oracle (target composition, drop reference-only labels) *loses* 2.91 ± 0.53 on H1 and 4.20 ± 2.51 on H2;
   a clipped, non-dropping oracle gains +4.50 ± 0.80 on H1 — but two of three random permutations of the same multipliers gain +2.61/+3.22 and one loses −2.85, the only honest ladder rule
   available on H1 loses −1.53 ± 0.33, and the honest H2 ladder gives +0.54 ± 1.12 (lam 1) / −0.30 ± 2.19 (lam 0.5) while costing 11–16 skill points of occupancy_dice.
   The sign of a reweighting is not predictable from the stage ladder. **Recommendation: `comp_weights=None` for the E12.5 shot.**
5. **E12.5 shot = E10.5 cells verbatim, 34,641 cells, coordinates ×1.65** (log 0.50) — see §6 for the derivation; the smoke build passes the format gate.

## 1. Per-stage heart size ladder (full stages, centred coordinates)

| stage | t | n_cells | RMS radius | median radius | r95 | extent 2.5–97.5 % (x/y/z) | log RMS | log n |
|---|---|---|---|---|---|---|---|---|
| E8.25 | 8.25 | 58716 | 354.1 | 316.9 | 530.1 | 821/901/525 | 5.87 | 10.98 |
| E8.5 | 8.5 | 23710 | 255.2 | 228.2 | 404.6 | 416/736/360 | 5.542 | 10.074 |
| E8.75 | 8.75 | 24826 | 216.9 | 210.9 | 301.3 | 362/467/462 | 5.379 | 10.12 |
| E9.5 | 9.5 | 53742 | 335.0 | 308.7 | 516.0 | 534/905/570 | 5.814 | 10.892 |
| E10.5 | 10.5 | 167864 | 441.5 | 403.5 | 688.8 | 868/1140/735 | 6.09 | 12.031 |

RMS radius = scale_log_ratio's own statistic (pinned `shape_metrics.scale_log_ratio`). Direct log-RMS steps: E8.25→E8.5 **−0.3275**, E8.5→E8.75 **−0.1628**, E8.75→E9.5 **+0.4347**, E9.5→E10.5 **+0.2763**.
Cross-check against published floors: the copy_last floor of `scale_log_ratio` is −(true step): val_extrap published −0.268 vs −0.2763 here; val_interp (E8.25 → E8.5) published +0.3284 vs +0.3275 here. The 10 % subsample preserves RMS.

Isotropic growth-law fits log(RMS) = a + b·t (`fit_growth`):

| fit | stages | slope log-RMS /day | rmse | H1 factor (Δ1.0 d) | H2 factor (Δ0.75 d) | E12.5 factor (Δ2.0 d) |
|---|---|---|---|---|---|---|
| all5 | E8.25, E8.5, E8.75, E9.5, E10.5 | 0.1969 | 0.1925 | 1.218 | 1.159 | 1.483 |
| le_E9.5 | E8.25, E8.5, E8.75, E9.5 | 0.0459 | 0.1989 | 1.047 | 1.035 | 1.096 |
| le_E8.75 | E8.25, E8.5, E8.75 | -0.9806 | 0.0388 | 0.375 | 0.479 | 0.141 |
| E8.5-E10.5 | E8.5, E8.75, E9.5, E10.5 | 0.3276 | 0.0907 | 1.388 | 1.279 | 1.926 |
| E8.75-E10.5 | E8.75, E9.5, E10.5 | 0.3992 | 0.0611 | 1.491 | 1.349 | 2.222 |
| E9.5-E10.5 | E9.5, E10.5 | 0.2763 | 0.0 | 1.318 | 1.23 | 1.738 |
| E8.75-E9.5 | E8.75, E9.5 | 0.5796 | 0.0 | 1.785 | 1.545 | 3.187 |

log n_cells slopes (for reference): all 5 stages +0.686/day (rmse 0.44); E8.5–E10.5 +1.012/day (rmse 0.087); E9.5→E10.5 +1.139/day. Cell number grows ≈ 4× faster in log than RMS radius over E9.5→E10.5, i.e. the field densifies (RMS slope 0.276 < n^(1/3) slope 0.38).

## 2. Replica boards

| replica | reference (ref_cells emulated) | target (truth half / ceiling half) | cap used | board id | anchors |
|---|---|---|---|---|---|
| H1 | E9.5 (5,374) | E10.5 (8,393 / 8,393) — exact T2:heart:val_extrap geometry (published truth_cells 8393, ref_cells 5374, max 25179 = 3 × 8393) | 25,179 | `H1_valextrap-8d3713f2` | local + published |
| H2 | E8.75 (2,483) | E9.5 (2,687 / 2,687) | 8,061 (= 3 × 2687) | `H2-42952669` | local only |

The registry entry `H1_valextrap` in `boards_v15.json` points at `data_p3/heart_E10.5.h5ad`; the opt-in file is `data_p3/E10.5.h5ad`, so the lane passes an explicit spec (`t2_heart.h1_spec()`) with the corrected target path. The registry was not edited (owned by the scorer track).

## 3. H1 emulated anchors vs published T2:heart:val_extrap anchors

| metric | emulated floor (mean ± sd, 5 seeds) | published floor | emulated ceiling | published ceiling |
|---|---|---|---|---|
| de_score | 0 ± 0 | 0.0 | 0.94872 ± 0.01 | 0.942 |
| de_direction | 0 ± 0 | 0.0 | 0.99078 ± 0.001 | 0.9915 |
| mmd_u | 0.02586 ± 0.0008 | 0.02455 | 5e-05 ± 0.0001 | 0.00011 |
| variogram | 0.030167 ± 0.002 | 0.031712 | 0.000667 ± 0.0001 | 0.000696 |
| d2_shape | 0.009524 ± 0.0007 | 0.00933 | 0.002442 ± 0.0006 | 0.00342 |
| occupancy_dice | 0.77854 ± 0.01 | 0.7747 | 0.9097 ± 0.06 | 0.9465 |
| scale_log_ratio | -0.2722 ± 0.0008 | -0.268 | 0.00382 ± 0.004 | 0.0074 |
| neighborhood_mmd | 0.06988 ± 0.004 | 0.07184 | 0.000362 ± 0.0001 | 0.0004 |

Wall: 13.4 s for 5 seeds of anchors (first seed 3.6 s incl. E10.5 load); 5–7 s per 5-seed variant.

## 4. H1 (E9.5 → E10.5) — eight T2 metrics, raw mean ± sd / **skill (local)** (published-anchor skill in parentheses)

| variant | scale | n | headline (local own-seed) | headline (published anchors) | de_score | de_direction | mmd_u | variogram | d2_shape | occupancy_dice | scale_log_ratio | neighborhood_mmd |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| a_verbatim_s1.00 | 1.000 | 25179 | 50.23 ± 0.54 | 49.85 ± 0.59 | -0.1263 ± 0.03 / **46.9** (46.9) | 0.05612 ± 0.01 / **51.5** (51.5) | 0.02645 ± 0.002 / **49.5** (48.2) | 0.03159 ± 0.001 / **48.8** (50.1) | 0.01027 ± 0.0004 / **47.5** (46.3) | 0.7969 ± 0.01 / **57.9** (53.5) | -0.2739 ± 0.002 / **49.8** (49.4) | 0.06772 ± 0.003 / **50.8** (51.5) |
| a_verbatim_n5374 | 1.000 | 5374 | 49.70 ± 0.34 | 49.69 ± 0.55 | -0.1372 ± 0.08 / **46.7** (46.7) | 0.03204 ± 0.02 / **50.8** (50.8) | 0.02556 ± 0.001 / **50.3** (49.0) | 0.03043 ± 0.001 / **49.8** (51.1) | 0.00948 ± 0.0006 / **50.3** (49.5) | 0.7742 ± 0.009 / **50.3** (50.0) | -0.2738 ± 0.002 / **49.8** (49.4) | 0.0704 ± 0.004 / **49.8** (50.5) |
| b_fit5 | 1.218 | 25179 | 52.63 ± 0.50 | 52.31 ± 0.59 | -0.1263 ± 0.03 / **46.9** (46.9) | 0.05612 ± 0.01 / **51.5** (51.5) | 0.02645 ± 0.002 / **49.5** (48.2) | 0.03159 ± 0.001 / **48.8** (50.1) | 0.01027 ± 0.0004 / **47.5** (46.3) | 0.7969 ± 0.01 / **57.9** (53.5) | -0.07702 ± 0.002 / **78.6** (78.9) | 0.06772 ± 0.003 / **50.8** (51.5) |
| c_fit5_x0.9 | 1.096 | 25179 | 51.08 ± 0.53 | 50.72 ± 0.59 | -0.1263 ± 0.03 / **46.9** (46.9) | 0.05612 ± 0.01 / **51.5** (51.5) | 0.02645 ± 0.002 / **49.5** (48.2) | 0.03159 ± 0.001 / **48.8** (50.1) | 0.01027 ± 0.0004 / **47.5** (46.3) | 0.7969 ± 0.01 / **57.9** (53.5) | -0.1824 ± 0.002 / **60.1** (59.8) | 0.06772 ± 0.003 / **50.8** (51.5) |
| c_fit5_x1.1 | 1.339 | 25179 | 53.99 ± 0.55 | 53.73 ± 0.59 | -0.1263 ± 0.03 / **46.9** (46.9) | 0.05612 ± 0.01 / **51.5** (51.5) | 0.02645 ± 0.002 / **49.5** (48.2) | 0.03159 ± 0.001 / **48.8** (50.1) | 0.01027 ± 0.0004 / **47.5** (46.3) | 0.7969 ± 0.01 / **57.9** (53.5) | 0.01828 ± 0.002 / **94.9** (96.0) | 0.06772 ± 0.003 / **50.8** (51.5) |
| b_honest_fit_le9.5 | 1.047 | 25179 | 50.62 ± 0.53 | 50.25 ± 0.59 | -0.1263 ± 0.03 / **46.9** (46.9) | 0.05612 ± 0.01 / **51.5** (51.5) | 0.02645 ± 0.002 / **49.5** (48.2) | 0.03159 ± 0.001 / **48.8** (50.1) | 0.01027 ± 0.0004 / **47.5** (46.3) | 0.7969 ± 0.01 / **57.9** (53.5) | -0.228 ± 0.002 / **54.5** (54.2) | 0.06772 ± 0.003 / **50.8** (51.5) |
| b_honest_laststep | 1.785 | 25179 | 50.00 ± 0.56 | 49.62 ± 0.59 | -0.1263 ± 0.03 / **46.9** (46.9) | 0.05612 ± 0.01 / **51.5** (51.5) | 0.02645 ± 0.002 / **49.5** (48.2) | 0.03159 ± 0.001 / **48.8** (50.1) | 0.01027 ± 0.0004 / **47.5** (46.3) | 0.7969 ± 0.01 / **57.9** (53.5) | 0.3057 ± 0.002 / **47.1** (46.6) | 0.06772 ± 0.003 / **50.8** (51.5) |
| b_oracle_direct | 1.318 | 25179 | 54.39 ± 0.54 | 54.07 ± 0.59 | -0.1263 ± 0.03 / **46.9** (46.9) | 0.05612 ± 0.01 / **51.5** (51.5) | 0.02645 ± 0.002 / **49.5** (48.2) | 0.03159 ± 0.001 / **48.8** (50.1) | 0.01027 ± 0.0004 / **47.5** (46.3) | 0.7969 ± 0.01 / **57.9** (53.5) | 0.00232 ± 0.002 / **99.8** (100.0) | 0.06772 ± 0.003 / **50.8** (51.5) |
| d_comp_oracle | 1.000 | 25179 | 47.32 ± 0.25 | 47.28 ± 0.43 | -0.09356 ± 0.05 / **47.7** (47.7) | 0.03874 ± 0.04 / **51.0** (51.0) | 0.0304 ± 0.001 / **46.0** (44.7) | 0.03315 ± 0.001 / **47.6** (48.9) | 0.01287 ± 0.0003 / **40.5** (38.5) | 0.7757 ± 0.01 / **49.7** (50.2) | -0.2509 ± 0.002 / **52.1** (51.7) | 0.08217 ± 0.002 / **45.9** (46.6) |
| d_comp_oracle_mild | 1.000 | 25179 | 54.74 ± 0.45 | 54.56 ± 0.74 | 0.1651 ± 0.04 / **54.8** (54.8) | 0.2619 ± 0.03 / **57.6** (57.6) | 0.01957 ± 0.002 / **57.0** (55.7) | 0.02664 ± 0.0006 / **53.2** (54.5) | 0.01011 ± 0.0005 / **48.2** (47.0) | 0.7867 ± 0.01 / **53.9** (51.9) | -0.2791 ± 0.002 / **49.4** (49.0) | 0.05324 ± 0.004 / **56.8** (57.5) |
| d_comp_partial_ladder_honest | 1.000 | 25179 | 48.70 ± 0.53 | 48.42 ± 0.41 | -0.1567 ± 0.02 / **46.2** (46.2) | -0.01646 ± 0.03 / **49.6** (49.6) | 0.02938 ± 0.002 / **46.8** (45.5) | 0.03277 ± 0.001 / **47.9** (49.2) | 0.01136 ± 0.0005 / **44.3** (42.7) | 0.7894 ± 0.01 / **55.2** (52.3) | -0.2645 ± 0.002 / **50.7** (50.3) | 0.07089 ± 0.003 / **49.6** (50.4) |
| d_comp_flatten_control | 1.000 | 25179 | 51.90 ± 0.30 | 51.65 ± 0.90 | 0.05394 ± 0.04 / **51.5** (51.5) | 0.158 ± 0.02 / **54.3** (54.3) | 0.02372 ± 0.002 / **52.2** (50.9) | 0.02939 ± 0.001 / **50.7** (52.0) | 0.01089 ± 0.0009 / **45.7** (44.3) | 0.797 ± 0.007 / **56.2** (53.5) | -0.2902 ± 0.002 / **48.4** (48.0) | 0.06192 ± 0.003 / **53.0** (53.8) |

Headline summary with paired deltas:

| variant | scale | n | headline | sd | published | paired_delta | paired_sd |
|---|---|---|---|---|---|---|---|
| a_verbatim_s1.00 | 1.0 | 25179 | 50.23 | 0.54 | 49.85 | 0.0 | 0.0 |
| a_verbatim_n5374 | 1.0 | 5374 | 49.7 | 0.34 | 49.69 | -0.53 | 0.59 |
| b_fit5 | 1.218 | 25179 | 52.63 | 0.5 | 52.31 | 2.4 | 0.07 |
| c_fit5_x0.9 | 1.096 | 25179 | 51.08 | 0.53 | 50.72 | 0.85 | 0.02 |
| c_fit5_x1.1 | 1.339 | 25179 | 53.99 | 0.55 | 53.73 | 3.76 | 0.09 |
| b_honest_fit_le9.5 | 1.047 | 25179 | 50.62 | 0.53 | 50.25 | 0.39 | 0.01 |
| b_honest_laststep | 1.785 | 25179 | 50.0 | 0.56 | 49.62 | -0.23 | 0.04 |
| b_oracle_direct | 1.318 | 25179 | 54.39 | 0.54 | 54.07 | 4.16 | 0.05 |
| d_comp_oracle | 1.0 | 25179 | 47.32 | 0.25 | 47.28 | -2.91 | 0.53 |
| bd_fit5+comp_oracle | 1.218 | 25179 | 50.01 | 0.31 | 50.04 | -0.22 | 0.61 |
| d_comp_oracle_mild | 1.0 | 25179 | 54.74 | 0.45 | 54.56 | 4.5 | 0.8 |
| d_comp_oracle_mild_lam0.5 | 1.0 | 25179 | 53.35 | 0.43 | 53.21 | 3.12 | 0.66 |
| d_comp_shuffle0 | 1.0 | 25179 | 52.84 | 0.57 | 52.76 | 2.61 | 0.85 |
| d_comp_shuffle1 | 1.0 | 25179 | 53.45 | 0.34 | 53.29 | 3.22 | 0.66 |
| d_comp_shuffle2 | 1.0 | 25179 | 47.38 | 0.21 | 47.29 | -2.85 | 0.68 |
| d_comp_partial_ladder_honest | 1.0 | 25179 | 48.7 | 0.53 | 48.42 | -1.53 | 0.33 |
| d_comp_flatten_control | 1.0 | 25179 | 51.9 | 0.3 | 51.65 | 1.67 | 0.59 |
| d_comp_flatten_control_e0.25 | 1.0 | 25179 | 51.67 | 0.29 | 51.42 | 1.43 | 0.56 |

Variant key: `a_verbatim_*` = reference cells verbatim (uniform subsample, seed 0) at the cap (25,179) or at ref_cells (5,374); `b_fit5` = ×exp(0.1969·1.0) = 1.218 (5-stage fit, contains the target);
`c_*` = ±10 % around it; `b_honest_fit_le9.5` = 4-stage fit on stages ≤ E9.5 (1.047); `b_honest_laststep` = E8.75→E9.5 slope 0.5796/day → 1.785; `b_oracle_direct` = measured E9.5→E10.5 step (1.318, upper bound);
`d_comp_oracle` = weights q_E10.5(ct)/p_E9.5(ct) on the 16 shared labels, 6 reference-only labels (Foregut, Lateral-PAM, Proepi, ST, aPHM, pPHM = 23 % of E9.5) dropped, clip 4; `d_comp_oracle_mild` = same, clipped to [0.5, 2], nothing dropped;
`d_comp_shuffle0-2` = the mild multipliers randomly permuted over labels (controls); `d_comp_partial_ladder_honest` = E8.75→E9.5 trend on the 5 literally shared labels (V-CM 1.39, Peri 2.0, NCC 0.53, pPHM 0.90, aPHM 0.61), others 1;
`d_comp_flatten_control` = weights ∝ p_ref^−0.5 (e0.25: ^−0.25), clipped [0.5, 2] — no target information.

Reading: the verbatim base's `de_score` is −0.126 raw (skill 46.9), not the floor's 0: a different subsample of the same stage has pseudobulk noise above the pinned "predicted no change" guard
(std(Δpred) < 1 % of std(Δtruth)), so its gene ranking is scored against the expression-magnitude null and lands slightly below it. This costs ≈ 0.4 headline relative to an exact floor and cannot be
removed by cell selection (the board's reference subsample is unknown); it is why H-0 reads 49.85 rather than 50 on published anchors. Cell count: 25,179 vs 5,374 is −0.53 ± 0.59 for the smaller file (dice 50.3 vs 57.9) — use the cap.

## 5. H2 (E8.75 → E9.5) — eight T2 metrics, raw mean ± sd / **skill (local)**

| variant | scale | n | headline (local own-seed) | de_score | de_direction | mmd_u | variogram | d2_shape | occupancy_dice | scale_log_ratio | neighborhood_mmd |
|---|---|---|---|---|---|---|---|---|---|---|---|
| a_verbatim_s1.00 | 1.000 | 8061 | 51.32 ± 2.10 | -0.1462 ± 0.1 / **46.5** | 0.1043 ± 0.08 / **52.9** | 0.0578 ± 0.002 / **50.8** | 0.0576 ± 0.003 / **50.2** | 0.05108 ± 0.003 / **50.5** | 0.7887 ± 0.01 / **55.8** | -0.4348 ± 0.004 / **50.1** | 0.1237 ± 0.005 / **52.9** |
| b_fit5 | 1.159 | 8061 | 52.19 ± 2.10 | -0.1462 ± 0.1 / **46.5** | 0.1043 ± 0.08 / **52.9** | 0.0578 ± 0.002 / **50.8** | 0.0576 ± 0.003 / **50.2** | 0.05108 ± 0.003 / **50.5** | 0.7887 ± 0.01 / **55.8** | -0.2871 ± 0.004 / **60.5** | 0.1237 ± 0.005 / **52.9** |
| c_fit5_x0.9 | 1.043 | 8061 | 51.54 ± 2.10 | -0.1462 ± 0.1 / **46.5** | 0.1043 ± 0.08 / **52.9** | 0.0578 ± 0.002 / **50.8** | 0.0576 ± 0.003 / **50.2** | 0.05108 ± 0.003 / **50.5** | 0.7887 ± 0.01 / **55.8** | -0.3924 ± 0.004 / **52.7** | 0.1237 ± 0.005 / **52.9** |
| c_fit5_x1.1 | 1.275 | 8061 | 52.98 ± 2.11 | -0.1462 ± 0.1 / **46.5** | 0.1043 ± 0.08 / **52.9** | 0.0578 ± 0.002 / **50.8** | 0.0576 ± 0.003 / **50.2** | 0.05108 ± 0.003 / **50.5** | 0.7887 ± 0.01 / **55.8** | -0.1918 ± 0.004 / **69.9** | 0.1237 ± 0.005 / **52.9** |
| b_honest_fit_le8.75 | 0.479 | 8061 | 49.40 ± 2.09 | -0.1462 ± 0.1 / **46.5** | 0.1043 ± 0.08 / **52.9** | 0.0578 ± 0.002 / **50.8** | 0.0576 ± 0.003 / **50.2** | 0.05108 ± 0.003 / **50.5** | 0.7887 ± 0.01 / **55.8** | -1.17 ± 0.004 / **26.9** | 0.1237 ± 0.005 / **52.9** |
| b_oracle_direct | 1.545 | 8061 | 55.48 ± 2.08 | -0.1462 ± 0.1 / **46.5** | 0.1043 ± 0.08 / **52.9** | 0.0578 ± 0.002 / **50.8** | 0.0576 ± 0.003 / **50.2** | 0.05108 ± 0.003 / **50.5** | 0.7887 ± 0.01 / **55.8** | -8e-05 ± 0.004 / **99.9** | 0.1237 ± 0.005 / **52.9** |
| d_comp_ladder_lam1.0 | 1.000 | 8061 | 51.86 ± 1.39 | 0.02104 ± 0.07 / **50.6** | 0.2144 ± 0.03 / **56.2** | 0.05021 ± 0.002 / **54.3** | 0.05303 ± 0.002 / **52.3** | 0.04857 ± 0.002 / **51.9** | 0.7658 ± 0.01 / **39.7** | -0.474 ± 0.004 / **47.9** | 0.1184 ± 0.005 / **54.0** |
| d_comp_ladder_lam0.5 | 1.000 | 8061 | 51.03 ± 2.59 | -0.07644 ± 0.09 / **48.1** | 0.1479 ± 0.05 / **54.1** | 0.05582 ± 0.002 / **51.7** | 0.05662 ± 0.003 / **50.7** | 0.05098 ± 0.001 / **50.5** | 0.782 ± 0.01 / **45.2** | -0.4559 ± 0.004 / **48.9** | 0.1207 ± 0.006 / **53.5** |
| d_comp_ladder_lam1.0_mild | 1.000 | 8061 | 52.68 ± 3.04 | 0.05552 ± 0.07 / **51.6** | 0.2456 ± 0.04 / **57.2** | 0.0499 ± 0.0006 / **54.5** | 0.05246 ± 0.002 / **52.6** | 0.05031 ± 0.002 / **50.9** | 0.7749 ± 0.02 / **43.4** | -0.4538 ± 0.004 / **49.0** | 0.1147 ± 0.005 / **54.8** |
| d_comp_oracle | 1.000 | 6814 | 47.13 ± 1.64 | -0.08446 ± 0.07 / **47.8** | 0.189 ± 0.02 / **55.4** | 0.06481 ± 0.0009 / **47.9** | 0.07118 ± 0.003 / **44.9** | 0.05173 ± 0.001 / **50.2** | 0.7121 ± 0.01 / **22.9** | -0.4196 ± 0.004 / **51.0** | 0.1452 ± 0.007 / **48.8** |
| d_comp_flatten_control | 1.000 | 8061 | 51.90 ± 1.83 | -0.03024 ± 0.1 / **49.4** | 0.1654 ± 0.08 / **54.7** | 0.05603 ± 0.003 / **51.6** | 0.05519 ± 0.002 / **51.3** | 0.05239 ± 0.002 / **49.8** | 0.7928 ± 0.01 / **53.4** | -0.4351 ± 0.004 / **50.0** | 0.1234 ± 0.005 / **53.0** |

| variant | scale | n | headline | sd | paired_delta | paired_sd |
|---|---|---|---|---|---|---|
| a_verbatim_s1.00 | 1.0 | 8061 | 51.32 | 2.1 | 0.0 | 0.0 |
| b_fit5 | 1.159 | 8061 | 52.19 | 2.1 | 0.87 | 0.02 |
| c_fit5_x0.9 | 1.043 | 8061 | 51.54 | 2.1 | 0.22 | 0.0 |
| c_fit5_x1.1 | 1.275 | 8061 | 52.98 | 2.11 | 1.65 | 0.05 |
| b_honest_fit_le8.75 | 0.479 | 8061 | 49.4 | 2.09 | -1.93 | 0.02 |
| b_oracle_direct | 1.545 | 8061 | 55.48 | 2.08 | 4.15 | 0.03 |
| d_comp_ladder_lam1.0 | 1.0 | 8061 | 51.86 | 1.39 | 0.54 | 1.12 |
| d_comp_ladder_lam0.5 | 1.0 | 8061 | 51.03 | 2.59 | -0.3 | 2.19 |
| d_comp_oracle | 1.0 | 6814 | 47.13 | 1.64 | -4.2 | 2.51 |
| bd_fit5+comp_ladder_lam0.5 | 1.159 | 8061 | 51.85 | 2.58 | 0.53 | 2.17 |
| d_comp_ladder_lam1.0_mild | 1.0 | 8061 | 52.68 | 3.04 | 1.35 | 2.51 |
| d_comp_flatten_control | 1.0 | 8061 | 51.9 | 1.83 | 0.58 | 1.86 |

`d_comp_ladder_lam*` = honest composition continuation: per-label log-proportion trend over E8.25_late/E8.5/E8.75 (shared 33-label vocabulary), extrapolated 0.75 d to E9.5, damped by lam, weights q/p_ref clipped [0.25, 4]
(largest: IFT-CM 3.82, Lateral FG 3.26, Unknown 3.20; smallest 0.25 for Allantois, Caudal Epiblast, D-FG, EXE-Endoderm, ExEM-1/2); `_mild` = clipped [0.5, 2]; `d_comp_oracle` keeps only the 5 labels shared with E9.5 (V-CM, NCC, aPHM, pPHM, Peri; 6,814 cells available) — a vocabulary artefact, not a clean upper bound.
H2's seed-to-seed sd (≈ 2.1) is four times H1's because its truth half is 2,687 cells.

## 6. E12.5 shot: scale factor and build

Candidate factors for E10.5 → E12.5 (Δt = 2.0 d): 5-stage fit 1.483; E8.5–E10.5 fit 1.926; E8.75–E10.5 fit 2.222; last measured step (0.2763/day) 1.738.
Independent prior — the quantitative 3D atlas "Growth of the developing mouse heart: An interactive qualitative and quantitative 3D atlas" (ScienceDirect PII S0012160612002473, retrieved by web search in this session; its morphometry table lists volumes 0.0826 mm³ at E10.5 and 0.2941 / 0.4573 mm³ for two E12.5 hearts, cell counts 34,998 → 135,053 / 162,372; author/journal not verified here; the numeric values were read from a web-search result whose body is not archived in readable form, so they are NOT verified against the source and should be treated as unverified): linear factor = volume^(1/3) = **1.527–1.769**
(cell-count ratio 3.9–4.6×, consistent with this ladder's E9.5→E10.5 cell-number slope). The MERFISH last step (1.738) and the all-5 fit (1.483) bracket the same window.
**Chosen: s = 1.65 (log 0.50)** — the arithmetic midpoint of the atlas bracket [1.527, 1.769] (1.648); the geometric midpoint of the wider window [1.48, 1.77] is 1.62 and the measured last MERFISH step gives 1.74, so 1.65 sits between them. If the truth is anywhere in that window the residual is ≤ 0.11 in log, versus a floor residual of ≈ 0.4–0.57 for copy_last; the metric is
only `scale_log_ratio` (8.33 %), so the downside of a wrong factor inside (1, true²) is bounded and no other metric moves. This is the one quantity in this lane that could not be validated by an honest replica
rule (see §7); it rests on the measured E9.5→E10.5 step plus the atlas prior.

Smoke build (`build_H(AR/data_p3/E10.5.h5ad, scale=1.65, n_cells=34641, comp_weights=None, seed=0)`): 34,641 × 500, csr float32, nnz fraction 0.065, expm1 row-sum median 10000.0,
RMS radius 727.34 µm vs donor 441.55 (log ratio 0.4991), 11.3 MB → `AR/cache_v15/t2_heart/T2_heart_E12.5_fromE10.5_s1.65_n34641_seed0.h5ad`, sha256 `72556ba9efd14a59769a2489bd8d05865d2ca2839ac6c341b5a3cda4228b3d64`.
Format gate (`validate_submission.py --board T2:heart:test_extrap`): **PASS** (cells 34641 in [1000, 34641], 500 genes sha a9a553108e19acb6 in order, X finite non-negative, spatial_3D (34641, 3)) — contract source
= snapshot `index_live_2026-10-28.json` (the live GET failed from this sandbox; no POST was attempted). The locked run should rebuild with `python -m lanes.t2_heart build --donor AR/data_p3/E10.5.h5ad --scale 1.65 --n-cells 34641 --out …`.

`build_H` contract: donor X verbatim (no expression edits anywhere in the module), panel order checked against `T2__heart__val_extrap.genes.txt`, uniform or weight-proportional sampling without replacement,
coordinates centred on the full-donor centroid, multiplied by `scale`, re-translated; `uns['t2_heart_build']` records donor, scale, n_cells, seed, weights. Identical code produced every H1/H2 variant above.

## 7. Not done, and why

- `t2_heart_scores.json` does not contain the e0.25 flatten-control weights (only e0.5 flatten weights are dumped); the e0.25 variant's headline (51.67) is reported but its weight vector was not persisted.

- **Honest composition ladder on H1**: impossible — E8.75 uses the early 33-label vocabulary, E9.5/E10.5 the late one (only 5 labels literally shared); the 5-label partial ladder was run (−1.53 ± 0.33). The oracle/mild/shuffle set is a diagnostic of the mechanism's ceiling and variance, not a usable rule.
- **Honest validation of the E12.5 scale rule**: no replica has a clean one-step-ahead monotonic ladder (H1's honest rules give 1.047 / 1.785 because the E8.75→E9.5 step is anomalous; H2's gives 0.479). The factor is justified in §6 by the measured E9.5→E10.5 step and the atlas prior, not by a replica.
- **Within-type expression lambda (plan-step option)**: not run. This step is defined with no expression edits, `build_H` has none, and the composition results show that stage-to-stage changes within the label vocabulary are not reliably transferable across the vocabulary break, so a within-type delta direction could not be validated on H1 either.
- **Label-agnostic flattening** (weights ∝ p_ref^−0.5, clipped [0.5, 2]) gave +1.67 ± 0.59 (H1) / +1.43 ± 0.56 (e0.25) / +0.58 ± 1.86 (H2): small, positive on both, but label-granularity-dependent and unvalidated for a 2-day gap — reported, not recommended for the lock.
- Full-panel diagnostics (`composition_JSD`, `morans_I_agreement`) were not computed (not headline metrics). Live contract fetch failed in this sandbox; the snapshot was used. No file was written outside `AR/harness_v15/`, `AR/prelock_v15/`, `AR/cache_v15/`.
