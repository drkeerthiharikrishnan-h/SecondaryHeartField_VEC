# T2 embryo lane — bracket scaffold and the occupancy_dice investigation (harness_v15, 28 Oct 2026)

Code: `AR/harness_v15/lanes/t2_embryo.py` (`build_E(lo_path, hi_path, t_frac, panel_genes, n_cells, ...)`, CLI `python -m lanes.t2_embryo build ...`).
Tables beside this report: `AR/prelock_v15/t2_embryo/` (`t2_embryo_results.json`, `variant_scores_E1_E2.csv`, `dice_sweep_E1.csv`,
`hedge_cost_E75primary_on_E1.csv`, `recipe_seed_tocc_sensitivity_E1.csv`, `E1_scores_EI1_EI2.json`, `E7.75/build_info.json`, `E7.75/format_gate.json`).
Scorer: `AR/harness_v15/scorer.py` (pinned veckit 0.1.1, 5 seeds, 10 % stage subsample, truth split in half). Boards added to
`harness_v15/boards_v15.json`: `E1_valinterp` (E7.25 → E7.5, published T2:embryo:val_interp anchors) and `E2_embryo` (E6.75 → E7.25, local anchors).
Every number below was produced by code run in this session. "pub" = skill against the published val_interp anchors; "local" = skill against the
replica's own per-seed anchors.

## Deviations / scope
* `E7.5.h5ad` carries 500 genes; the scorer demands the exact 498-gene val panel, so the E1 target is a panel-subset copy
  `AR/cache_v15/stages/E7.5_valpanel498.h5ad` (drops Casp4, Pnliprp1; 11,665 cells → 10 % = 1,166 → truth half 583, matching the contract's `truth_cells`).
* No E7.75 data exists on disk, so nothing about E7.75 is measured directly; all test-board statements are inferences from E1/E2 and are labelled as such.
* Expression mixing was explored only at w ∈ {0, 1/3, 0.5}; the bracket shape mixture at weights {0, 0.1, 0.2, 1/3, 0.5}; voxel threshold t_occ ∈ {0.2…0.7}. No optimisation of expression beyond nearest-state mixing was attempted (the brief is the occupancy term).
* The live T2:embryo:test board's floor/ceiling anchors are not published; the "narrow-gap" reading of the live board in §6 is a hypothesis, not a measurement.

## 1. What the three shape metrics do (veckit `common/shape_metrics.py`, pinned)
* **Subsample first.** `occupancy_dice` and `sliced_wasserstein` call `_match_n(A, B, seed)`: both clouds are cut to `n = min(n_pred, n_truth_half)` by `rng.choice(..., replace=False)` with `default_rng(seed)`. On the board the truth half is 583 cells (val) so a 5,000-cell submission is scored on a random 583-cell subset; a 583-cell submission is used in full. `d2_distance` and `scale_log_ratio` do **not** subsample.
* **Canonicalise each cloud independently** (`_canonicalise`): subtract the centroid, rotate onto the cloud's own PCA axes (SVD right-vectors), divide by the RMS radius √(mean ‖x‖²). Axis signs are undetermined, so the metrics minimise/maximise over the four sign combinations with det = +1 (`_PROPER_FLIPS`); 90° axis swaps are *not* searched.
* **`occupancy_dice`**: after canonicalisation, voxelise both clouds on the *same* fixed 16³ grid spanning [−3, 3] RMS radii (voxel edge 0.375 RMS radii; coordinates clipped into the grid), build the set of occupied voxels, and return the Dice coefficient `2|A∩B| / (|A|+|B|)` maximised over the four flips. It also returns edge / median-NN-spacing of the truth: **3.7–4.0 here**, i.e. far below the ~10 the authors say is needed before the number measures tissue rather than sampling density.
* **`d2_distance`**: 200,000 random point pairs per cloud, pairwise distances divided by the cloud's RMS radius, 1-D Wasserstein distance between the two distance distributions. Alignment-free, scale-free, no subsampling.
* **`scale_log_ratio`**: `log(RMS_pred / RMS_truth)` on raw micron coordinates; skill is taken on |value| (two-sided).

## 2. Replica check against the board (published anchors)
E1 local anchors (5-seed mean) vs published: occupancy_dice floor 0.7123 / ceiling **0.8001** vs published 0.7047 / **0.7661**; d2_shape 0.0522/0.0040 vs 0.0531/0.0027; scale −0.3124/−0.0028 vs −0.3063/0.0053; neighborhood_mmd 0.1914/0.0115 vs 0.2110/0.0113; de 0/0.8448 vs 0/0.8413; mmd_u 0.0814/0.0033 vs 0.0857/0.0031. Half-vs-half Dice per seed: 0.7843, 0.8182, 0.8271, 0.7918, 0.7789 (sd 0.021) — the published 0.7661 is one draw from this distribution.

| file (board-scored on val_interp) | board headline | replica (pub) | board dice skill | replica dice skill |
|---|---|---|---|---|
| EI1 (E7.25 cells, 1330, rms 192.1) | 54.42 | 56.0 | 54.24 | 57.7 |
| EI2 (E8.0 cells, 3167, rms 192.1) | 58.96 | 59.8 | 29.94 | 32.5 |

Raw Dice on E1 (5 seeds): copy_last E7.25 subsample 0.712 (pub skill 54.2), E7.25 full cloud 0.718 (57.6), E8.0 cloud 0.616 (29.5), E6.75 0.642, **E7.5 itself (other cells, random 583) 0.765 (87.9)**. The oracle does not reach 100 reliably: the ceiling is a sampling-noise ceiling.

## 3. Where the noise comes from
A 583-cell truth half in canonical units spans only ≈ ±1.2 RMS radii, i.e. 6–7 voxels across the 16-voxel grid. It occupies 143–159 voxels, **26–44 of them by a single cell**; the full 11,665-cell E7.5 occupies 202. Two random halves disagree on those singleton boundary voxels, which is the whole floor–ceiling gap (0.70 → 0.77). Expected Dice of a *deterministic* voxel set S against a random half is `2 Σ_{v∈S} q_v / (|S| + Σ q_v)` with `q_v = 1 − (1 − p_v)^583`; it is maximised by S = {q_v > Dice/2 ≈ 0.4} and would be ≈ 0.905 if the frames coincided. In practice the truth half's own PCA frame and RMS jitter, so the attainable value is lower (§4b).

## 4. Experiments (Dice-only loops use the exact scorer BoardSeeds; full-metric runs use `scorer.score_file`)
**(a) Count, threshold, duplication (E1, `dice_sweep_E1.csv`).** Real-cell consolidation (keep voxels with q > t, allocate cells ∝ density, duplicate where needed):
E7.25 cells, n = 583 (= truth half, deterministic pred side): t = none 0.756 (pub 86.5), t = 0.4 0.733, t = 0.6 0.725; n = 1000: 0.724–0.741; n = 5000: 0.714–0.731.
E8.0 cells: 0.61–0.71 whatever the setting. Oracle E7.5 cells, n = 583: 0.79–0.82 (pub 100), n = 5000: 0.76–0.80.
→ **cell count = truth-half count is worth +0.02–0.03 Dice** (all submitted cells are then used and the pred-side occupancy is deterministic). Trimming sparse voxels does not help when the shape is wrong.

**(b) Pred-side upper bound with the right shape.** Voxel-centre placement of the frequency-selected set (truth-half emulation with 200 simulated halves, each in its own frame): E7.5 primary on E1, n = 583, t_occ 0.4: **Dice 0.835 (min 0.818), ≥ the local per-seed ceiling in 5/5 seeds**; t 0.3: 0.796; t 0.5: 0.806. E7.25 primary on E2 (665 cells): **0.903 vs local ceiling 0.872 (100 local)**. So the construction beats half-vs-half whenever the shape matches.

**(c) Why the bracket shape does not match — it is the imaging stack, not development.**

| stage | cells | z sections × spacing | xy range (µm) | sd_z / sd_xy | canonical axis sd |
|---|---|---|---|---|---|
| E6.75 | 7,093 | 37 × 10 µm | 197 × 218 | 2.04 | 0.823 / 0.426 / 0.377 |
| E7.25 | 13,295 | 40 × 10 µm | 264 × 345 | 1.44 | 0.715 / 0.589 / 0.377 |
| E7.5 | 11,665 | 34 × 14 µm | 464 × 408 | 1.21 | 0.652 / 0.540 / 0.532 |
| E8.0 | 31,671 | 30 × 15 µm | 843 × 757 | 0.57 | 0.694 / 0.619 / 0.368 |

Cross-stage Dice (consolidated 583 vs random 583): E7.25→E7.5 0.739, E8.0→E7.5 0.651, E6.75→E7.25 **0.806**, E7.5→E7.25 0.745, E6.75→E7.5 0.669. E6.75 (0.5 day away, same 10 µm protocol) predicts E7.25 better than E7.5 (0.25 day away). Rescaling z to the bracket-interpolated or even the *oracle* sd_z/sd_xy ratio does not fix E1 (E7.25 oracle-ratio: 0.73–0.74 vs as-is 0.756): E7.5 is nearly isotropic in all three canonical axes, unlike either bracket. The target's aspect is not predictable from the brackets.

**(d) Bracket occupancy mixture (hedge).** Because a voxel pays off whenever P(occupied) > ≈0.4, a weighted union of both brackets' truth-half occupancy beats either bracket alone when the shape is uncertain: E1 (pub) E7.25 alone 0.744 (75.2) → 67:33 with E8.0 **0.750 (81.7)**, 80:20 0.747 (78.0), 50:50 0.738 (71.2); E2 (local) E6.75 alone 0.805 (58.9) → 80:20 with E7.5 **0.835 (72.1)**, 50:50 0.818 (64.0). The oracle hedge E7.25+E7.5 50:50 on E1 reaches 0.801.

**(e) Cost of hedging when the primary shape is right** (`hedge_cost_E75primary_on_E1.csv`; E7.5 primary + E8.0 secondary judged on E7.5 halves = the exact analogue of the E7.75 build if E7.75 is imaged like E7.5): w_E8.0 = 0: 0.835 (5/5 seeds ≥ local ceiling); 0.1: 0.823–0.833 (4–5/5); **0.2: 0.832 (5/5)**; 1/3: 0.812 (4/5); 0.5: 0.777 (1/5). Submitting 1000 cells when the truth half is 583: −0.02 to −0.03 Dice (3–4/5 seeds).

**(f) All eight metrics, E1, published anchors (583 cells, E7.25 primary, w_expr = 1/3 unless stated; headline = T2 weights 12.5/12.5/15/10/8.33×3/25):**

| variant | dice raw / skill | d2 raw / skill | scale | nmmd raw / skill | de | dir | mmd_u | vario | headline |
|---|---|---|---|---|---|---|---|---|---|
| A plain real cells | 0.7251 / 61.0 | 0.0581 / 47.6 | 88.5 | 0.2139 / 49.7 | 50.7 | 65.4 | 46.5 | 60.9 | 56.43 |
| B centre t0.4 spread.25 (nearest expr) | 0.7436 / 75.2 | 0.0521 / 50.5 | 88.5 | 0.2212 / 48.8 | 51.4 | 61.6 | 45.1 | 60.3 | 56.97 |
| C centre spread 0 | 0.7436 / 75.2 | 0.0579 / 47.7 | 88.5 | 0.1650 / 56.5 | 50.6 | 60.9 | 46.3 | 61.3 | 58.77 |
| D real cells in kept voxels | 0.7393 / 70.9 | 0.0487 / 52.3 | 88.5 | 0.2087 / 50.3 | 55.1 | 66.4 | 48.0 | 62.9 | 58.89 |
| M centre, voxel-random expr | 0.7436 / 75.2 | 0.0521 / 50.5 | 88.5 | 0.2216 / 48.7 | 52.3 | 64.3 | 47.0 | 61.1 | 57.77 |
| **O centre, mix 80:20, voxel expr** | **0.7470 / 78.0** | 0.0530 / 50.1 | 88.5 | 0.2260 / 48.2 | 53.4 | 64.5 | 47.5 | 61.8 | **58.15** |
| Q centre, mix 67:33, voxel expr | 0.7501 / 81.7 | 0.0516 / 50.8 | 88.5 | 0.2260 / 48.2 | 52.3 | 63.7 | 46.6 | 61.0 | 58.07 |
| G n = 1000 (n_half 583) | 0.7303 / 63.9 | 0.0518 / 50.7 | 88.5 | 0.2059 / 50.7 | 51.4 | 60.5 | 45.0 | 60.1 | 56.33 |
| I n = 5000 | 0.7274 / 62.9 | 0.0537 / 49.7 | 88.5 | 0.1709 / 55.6 | 50.6 | 61.4 | 44.3 | 59.5 | 57.26 |
| J E8.0 primary | 0.6659 / 38.3 | 0.0574 / 48.0 | 88.5 | 0.1853 / 53.5 | 57.1 | 64.4 | 50.2 | 40.1 | 54.68 |
| K as B, w_expr 0 | 0.7436 / 75.2 | 0.0521 / 50.5 | 88.5 | 0.2183 / 49.1 | 43.9 | 49.7 | 49.1 | 50.8 | 54.29 |
| L as B, w_expr 0.5 | 0.7436 / 75.2 | 0.0521 / 50.5 | 88.5 | 0.2205 / 48.9 | 51.5 | 63.3 | 45.0 | 60.8 | 57.26 |

d2_shape sits at the floor (≈0.052 vs floor 0.053) for every E7.25-shaped variant, including the plain one — the same shape-mismatch problem, and the voxel-centre placement does not worsen it. scale_log_ratio −0.044 (log-interpolated RMS 192.1 vs E7.5 200.1). Expression mixing (w = 1/3–0.5) is worth ≈ +8 on de_score/de_direction over w = 0.

**E2 (local anchors, 665 cells, t_frac 2/3, E6.75 lo / E7.5 hi):** plain lo 49.53 (dice 0.8024/57.8), centre lo 48.24 (0.8050/58.9), **centre lo mix 80:20 50.26 (0.8349/72.1, d2 0.0444/60.2)**, lo mix 50:50 49.27 (0.8183/64.0, d2 0.0152/85.8), hi primary 47–49 (dice 0.748–0.779). scale +0.134 (59.1): E6.75→E7.5 growth is not log-linear in time (E7.25 RMS 147 vs interpolated 170) — not predictable from the brackets either.

**(g) Sensitivity of the recipe (E1, 80:20, centre, 5 build seeds):** t_occ 0.3: Dice 0.7388 ± 0.0025 (pub 71.4 ± 2.2); **0.4: 0.7478 ± 0.0024 (78.8 ± 1.9)**; 0.5: 0.7518 ± 0.0031 (81.9 ± 3.2). Build-seed noise is negligible.

## 5. Answer to the brief's question
What moves occupancy_dice from 10–50 to ~100 is **not** the bracket weight, the size factor (Dice is scale-free), the expression mixing (irrelevant to Dice) or the cell count alone. It is (i) a prediction whose occupancy on the canonical 16³ grid is deterministic and restricted to voxels a truth half hits with probability > ≈0.4, with **exactly the truth-half number of cells** (so `_match_n` uses all of them), and (ii) **the right imaging aspect ratio**. With (ii) satisfied, (i) beats the half-vs-half ceiling in 5/5 seeds on E1 and E2 (0.835 vs 0.800; 0.903 vs 0.872). Without (ii), the best achievable on E1 is ≈0.75 (pub 78–82) because E7.5 was sectioned differently from both E7.25 and E8.0; the bracket mixture is the only lever that helps there (+6 to +13 skill) and it costs nothing if the primary shape turns out right (w ≤ 0.2).

## 6. Reading of the live test board (hypothesis, not measured)
On the live E7.75 board three entries score 100 and all others 2–16. A copy_last floor (E7.5 subsample) scored against an E7.75 half that is imaged like E7.5 would sit close to the half-vs-half ceiling, giving a tiny |floor − ceiling|; then any Dice ≥ ceiling scores 100 and anything a few hundredths below the floor scores < 20 — exactly the observed bimodality, with E7.5-coordinate submissions landing on either side by sampling luck. If so, the pure/80:20 E7.5-shape builds below are the right shot and the deterministic-occupancy construction turns a coin flip into a ≥ 4/5-seed win; if E7.75 was instead sectioned like E8.0, no construction available here reaches the ceiling and the 67:33 hedge limits the damage. We cannot distinguish the two cases without E7.75 data.

## 7. E7.75 builds (E7.5 + E8.0, t_frac 0.5, 497-gene test panel, 1000 cells = min_cells, assumed truth half 1000, m_min 2, RMS 255.7 = log-mid of 200.1 and 326.6)
Files under `AR/prelock_v15/t2_embryo/E7.75/`, all **PASS** the format gate against `T2:embryo:test_interp` (snapshot contract; 1000 ∈ [1000, 5000], 497 genes sha 68d63317ac18edac, dense float32, spatial_3D (1000, 3)):
* `T2_embryo_E7.75_primary_n1000_mix80_20.h5ad` — recommended: E7.5 primary, 20 % E8.0 occupancy, t_occ 0.4, spread 0.25, voxel-random expression, w_expr 0.5 — the `build_E` default (`w_expr=None` → `t_frac` = 0.5 for `coords='lo'`), recorded as `w_expr: 0.5` in `E7.75/build_info.json` (|S| = 189 voxels, 981 distinct expression sources).
* `T2_embryo_E7.75_hedge_n1000_mix67_33.h5ad` — stronger shape hedge (|S| = 183).
* `T2_embryo_E7.75_pure_n1000_E7.5shape.h5ad` — no hedge (|S| = 181).
* `T2_embryo_E7.75_baseline_plain_n1000.h5ad` — 1000 real E7.5 cells, resized, mixed expression (EI1-style control).
Bracket-to-bracket flip-aligned Dice E7.5 vs E8.0 = 0.732 (the two brackets disagree about as much as E7.25 vs E7.5 did on E1).

## 8. Not done, and why
* No E7.75 ground truth → no direct measurement of any E7.75 number; the truth-half count for the test (assumed 1000 from `min_cells`) is unknown. If it is smaller, our 1000 cells are randomly subsampled by `_match_n` and the measured cost is 0.02–0.03 Dice (§4e).
* No shape model beyond the per-voxel occupancy mixture (no OT morphing between brackets): with 583–665 cells on 0.375-RMS voxels the mixture already captures what a morph could, and the dominant uncertainty (sectioning aspect) is not a morphable quantity.
* d2_shape and scale_log_ratio were measured but not optimised: both are shape/size facts of the target not inferable from the brackets on E1/E2 (d2 at floor for every E7.25-shaped build; scale miss −0.044 on E1, +0.134 on E2).
* The tool shell runs Python with `sys.flags.safe_path = True` (cwd not on `sys.path`), so `python -m scorer` / `python -m lanes.t2_embryo` need `PYTHONPATH=.` from `harness_v15/`; with that the lane CLI reproduces the kernel build exactly (|S| = 189, 981 expression sources). All scoring in this report went through the imported module (`scorer.score_file`, same code path).
* Expression/local metrics (de, mmd_u, variogram, neighborhood_mmd) remain near the floor on both replicas with nearest-state mixing; they are outside this step's brief.
