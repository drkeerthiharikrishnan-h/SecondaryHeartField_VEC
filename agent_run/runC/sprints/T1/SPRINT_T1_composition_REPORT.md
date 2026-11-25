# Sprint T1 — lineage-composition extrapolation on top of T1-DN (21 Nov 2026)

Team Second Heart Field, P3, Agent track. Preparation only. Nothing was uploaded. No test file is proposed.
Every number below comes from code run in this session (env `sc`, workspace copy of `AR/harness_v16`).

## Deviations
1. **Composition is compared, and the oracle is imposed, at lineage-family level, not at cell-type level.** The released label vocabularies differ between stages. 10 of 21 E9.5 types (48.1 % of E9.5 cells) do not occur at E8.5 by name. 10 of 22 E10.5 types (46.8 % of E10.5 cells) do not occur at E9.5 by name (Epicardium, Endocardium-1/2, EndoMT Endocardium, Early VIC, OFT-CM, RV-CM, LV-CM, Macrophage, Gut Endoderm). Emitted cells carry E9.5 donor labels. So the only vocabulary shared with the E10.5 truth is `lanes.t1_transport.FAMILY` (16 families). All TV distances and "top-5 errors" are family-level.
2. **The oracle needs a within-family split.** True E10.5 family shares were imposed. Each family's share was split across E9.5 types in proportion to the T1-DN analogue's own expected (lswot) type shares.
3. **V1 matches types across stages by label name**, as the brief specifies. Because of deviation 1, part of V1's "trend" is annotation drift. For example, E8.5 "Endothelium" becomes E9.5 "Endocardium"/"BEC", which V1 treats as new and growing. V2 (family level) has no such artefact.
4. **Pseudo-count c = 0.005** (share units), added to the previous-stage and donor shares in V1/V2: share ∝ p_d · ((p_d + c)/(p_p + c))^g. It was fixed before any scoring and not tuned.
5. **How a per-type target share enters, given that `emit` is unchanged.** `Fit.emit` samples per joint state, not per type. My code (`sprint/t1comp.py::emit_targeted`) does three things:
   1. It reweights the lswot state share by the per-state type mix.
   2. It calls the unchanged `fit.emit` for 3 × 5,000 cells.
   3. It selects exactly the target count per type, without replacement, weighted to restore the within-type state distribution.

   Transport, depth-neutral fit and per-cell emission are untouched. A null control, V0null, runs the same mechanism at the analogue's own composition. It costs −0.06 ± 0.13 (depth replica) and +0.11 ± 0.18 (B2), so the mechanism is neutral. The oversampling factor was 3 in every build; no type ran short.
6. **B2 Fit was computed once and reused for build seeds 8 and 9.** On B2 the donor (E9.5, median 11,080 UMI) is deeper than prev (E8.5, 10,857); depth_ratio = 1.0205. So `depth_neutral=True` does no thinning. `Fit` uses seed 0, so it does not depend on the build seed. Only the emit seed changes, which is exactly what `build_T1(seed=s)` does. On the depth replica, prev is thinned with rng(seed+2000), so a separate Fit was built per build seed.
7. **Environment fixes (workspace only).**
   - `ar_ws/docs_p3` is a copy (lead's addendum).
   - The scorer resolves `$ROOT` to the parent of `ar_ws`. So I added read-only symlinks `E8.5_RNA.h5ad` and `E9.5_RNA.h5ad` in the workspace root, pointing to the project-root files.
   - Before every scoring call, the workspace copy of the cached raw scores for that file's sha was deleted, so every score in this report was recomputed.
   - The workspace `cache_v15/anchors` was set aside and the anchors were recomputed. The recomputed X_T1val anchors equal the copied ones (5/5 seeds).
   - The B1 anchor-file comparison was **not run**: the tool safety check for that one command could not run. B1 headlines reproduce the recorded values to 3 decimals (A2).
   - Truth-side DE gene caches (`cache_v15/boards`) were reused from the copied cache.
8. **Step D was not run** because no variant passes. No format gate was run. No network call was made. No package was installed. No sub-agent was used.

## A. Reproduction checks (all pass)
| check | expected | got | ok |
|---|---|---|---|
| A1 T1-DN test rebuild, `build_T1(E9.5, E10.5, lam 1, h 1, kappa 1, depth_neutral, 5,000, seed 7)`, panel T1__test | sha256 f454057edf138945 | f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd (= AR/final_v17/T1_shot2.h5ad) | ✓ bit-identical |
| A1b my mirror (`t1comp.build_fit` + `emit_baseline`) | = build_T1 | same sha f454057edf138945 | ✓ |
| A2 depth replica thinning (E9.5 × 6723/11080, rng 607) | median ≈ 6,718 | 6,718 | ✓ |
| A2 depth-neutral λ1 h1, my rebuild | 66.69 ± 0.58 | 66.689 ± 0.582 (DES 58.66 / DCS 69.34 / MMD 66.56 / VAR 73.62); X/obs/var/uns identical to D2_dn_l1_h1.h5ad (sha abc6dab000436408) | ✓ |
| A2 verbatim thinned donors, my rebuild | 64.17 ± 0.76 | 64.169 ± 0.765 (53.84 / 69.53 / 62.98 / 72.17); identical to D2_verbatim_thinned.h5ad (sha a14ace7e87e08ac7) | ✓ |
| A3 B2 T1-DN analogue (prev E8.5, donor E9.5, depth_neutral) | recorded 52.86 ± 0.51 (A1_A2 report, "no anchor = build_T1"; depth_neutral is a no-op on B2) | 52.864 ± 0.512 (48.12 / 57.58 / 55.29 / 49.26); X/obs/var identical to A2_B2_noanchor_a0.00_l1_k1.h5ad, uns differs (depth flags only); sha df5772b29fae5c38 | ✓ |

Full sha256: depth-neutral D2 abc6dab000436408c1fa9d02a769c7e068e8ae3b27608b7ed168af6908f13ce7; verbatim thinned a14ace7e87e08ac71f2688ec62c31bbe02998b950879bf6cfad292426211ea3f; my B2 analogue df5772b29fae5c3893b3cfccea7a27fa8052e08c17ea01e8211979dfe6bac68e; existing B2 no-anchor ac48f2294d1c4c4d1e74be6760fc6844a2d933d9677a5b807a10de360254fc4b.

## B. Ceiling: oracle E10.5 composition (local validation only)
Grid: 3 build seeds (7, 8, 9) × 5 scorer seeds = 15 pairs per board. Deltas are paired against the T1-DN analogue (BASE) built from the same Fit and the same seeds. sd is taken over the 15 pairs.
Depth replica = board B1 (local anchors). B2 = boards_exact_val['T1:val'] (published anchors).

| board | BASE mean (3 builds) | ORACLE | Δ headline | Δ DES | Δ DCS | Δ MMD | Δ VAR | Δ per build seed |
|---|---|---|---|---|---|---|---|---|
| depth replica | 66.47 | 77.50 | **+11.02 ± 1.00** (min +9.82) | +10.93 | +7.59 | +15.39 | +8.88 | +11.30 / +10.82 / +10.94 |
| B2 | 52.80 | 68.68 | **+15.88 ± 0.58** (min +15.23) | +11.87 | +11.92 | +20.86 | +18.36 | +15.83 / +15.89 / +15.92 |

The ceiling is far above +1.5, so step C was run in full.
BASE per build seed: depth replica 66.689 / 66.505 / 66.231; B2 52.864 / 52.813 / 52.731.

### Composition distance from the true E10.5 composition (family level, no scorer)
TV = ½ Σ|p − q| over the 16 families. Rows marked "same" do not depend on the board.

| composition | TV, depth replica | TV, B2 | five largest family errors (share − truth), depth replica, seed 7 |
|---|---|---|---|
| prev E8.5 (reference) | 0.383 | same | BLOOD −0.150; ENDOTHELIAL −0.149; ENDODERM +0.132; PARAXIAL +0.056; EPICARDIAL −0.055 |
| donor E9.5 | 0.364 | same | BLOOD −0.153; ENDOTHELIAL −0.109; ENDODERM +0.109; CM_INFLOW +0.090; EPICARDIAL −0.069 |
| lswot compose share (T1-DN analogue) | 0.353 | 0.355 | BLOOD −0.159; ENDODERM +0.142; ENDOTHELIAL −0.102; CM_INFLOW +0.089; CM_OFT_RV +0.050 |
| V1 g 0.5 | 0.299 | 0.299 | BLOOD −0.161; ENDODERM +0.120; CM_VENT +0.080; CM_INFLOW +0.051; EPICARDIAL −0.045 |
| V1 g 1.0 | 0.360 | 0.360 | BLOOD −0.164; ENDODERM +0.138; CM_VENT +0.105; ECTODERM −0.050; CM_OFT_RV −0.047 |
| V2 g 0.5 | 0.388 | 0.388 | BLOOD −0.155; CM_INFLOW +0.102; ENDOTHELIAL −0.097; ENDODERM +0.089; EPICARDIAL −0.080 |
| V2 g 1.0 | 0.427 | 0.427 | BLOOD −0.157; CM_VENT +0.117; CM_INFLOW +0.110; EPICARDIAL −0.089; ENDOTHELIAL −0.088 |
| V3 | 0.308 | 0.314 | BLOOD −0.162; ENDODERM +0.140; CM_VENT +0.062; CM_INFLOW +0.050; ECTODERM −0.040 |
| ORACLE (realised) | 0.000 | 0.000 | all < 0.001 |

Realised file compositions match their targets: the largest type-level TV between target and realised file is 0.00064.

Family shares, % (depth replica, build seed 7; `family_table_B1depth_s7.csv`):

| family | E8.5 | E9.5 | lswot | V1 g.5 | V1 g1 | V2 g.5 | V2 g1 | V3 | TRUE E10.5 |
|---|---|---|---|---|---|---|---|---|---|
| ENDOTHELIAL | 6.8 | 10.7 | 11.5 | 18.9 | 25.6 | 12.0 | 12.9 | 19.2 | 21.7 |
| BLOOD | 1.6 | 1.2 | 0.6 | 0.5 | 0.1 | 1.0 | 0.8 | 0.3 | 16.6 |
| SHF_POST | 13.1 | 13.5 | 13.9 | 13.9 | 15.2 | 12.4 | 10.9 | 13.6 | 12.8 |
| EPICARDIAL | 6.7 | 5.2 | 7.6 | 7.6 | 8.3 | 4.2 | 3.2 | 8.9 | 12.1 |
| MESENCHYME | 5.1 | 5.2 | 5.8 | 7.6 | 8.2 | 4.6 | 4.0 | 7.7 | 7.0 |
| CM_OFT_RV | 9.6 | 10.7 | 12.0 | 5.7 | 2.3 | 10.2 | 9.3 | 5.9 | 7.0 |
| ECTODERM | 8.5 | 4.6 | 3.6 | 2.1 | 0.9 | 3.1 | 2.1 | 1.9 | 5.9 |
| SHF_ANT | 4.9 | 7.5 | 4.3 | 4.1 | 1.7 | 8.2 | 8.6 | 3.0 | 5.0 |
| CM_VENT | 2.0 | 6.7 | 5.0 | 11.1 | 13.6 | 10.2 | 14.8 | 9.3 | 3.1 |
| CM_INFLOW | 7.5 | 11.5 | 11.4 | 7.5 | 4.0 | 12.7 | 13.5 | 7.5 | 2.5 |
| PERICARDIUM | 4.4 | 5.3 | 3.2 | 2.5 | 0.9 | 5.1 | 4.8 | 1.9 | 2.5 |
| NEURAL_CREST | 1.7 | 3.9 | 4.8 | 4.7 | 4.2 | 5.0 | 6.1 | 5.1 | 1.5 |
| CM_AVC | 3.6 | 1.9 | 1.0 | 0.6 | 0.2 | 1.3 | 0.9 | 0.5 | 1.3 |
| ENDODERM | 14.3 | 12.1 | 15.3 | 13.2 | 14.9 | 10.0 | 8.0 | 15.1 | 1.1 |

Reading:
- The largest error in every non-oracle composition is BLOOD: 1.2 % at E9.5 against 16.6 % at E10.5 (Blood plus Macrophage). The E8.5 → E9.5 trend for BLOOD points down (1.6 → 1.2 %), so no two-stage rule can foresee the rise.
- The second-largest error is ENDODERM (12.1 % → 1.1 %); the E8.5 → E9.5 trend is only mildly down.
- V1's TV gain comes mainly from ENDOTHELIAL: Endocardium and BEC are "new" by name, which is deviation 3.

## C. Variants: paired deltas vs the T1-DN analogue (15 pairs each)
| variant | board | headline | Δ headline ± sd | min Δ | Δ DES | Δ DCS | Δ MMD | Δ VAR | Δ per build seed 7/8/9 | rule |
|---|---|---|---|---|---|---|---|---|---|---|
| V0null (mechanism control) | depth | 66.42 | −0.06 ± 0.13 | −0.29 | −0.03 | −0.08 | −0.01 | −0.13 | +0.02/−0.14/−0.05 | – |
| V0null | B2 | 52.91 | +0.11 ± 0.18 | −0.28 | −0.09 | +0.14 | +0.31 | +0.02 | +0.08/+0.14/+0.10 | – |
| V1 g 0.5 | depth | 67.13 | **+0.65 ± 0.32** | +0.17 | +0.28 | +0.62 | +1.19 | +0.35 | +0.45/+0.93/+0.58 | fail (< 1.5) |
| V1 g 0.5 | B2 | 53.96 | +1.15 ± 0.38 | +0.61 | +1.19 | +1.49 | +1.49 | +0.19 | +0.94/+1.23/+1.29 | (< 1.5) |
| V1 g 1.0 | depth | 66.03 | −0.45 ± 0.62 | −1.69 | −0.55 | −0.30 | −0.03 | −1.13 | −0.21/−0.07/−1.05 | fail |
| V1 g 1.0 | B2 | 53.12 | +0.32 ± 0.59 | −0.58 | +0.44 | +0.96 | +0.82 | −1.41 | +0.14/+0.15/+0.66 | fail |
| V2 g 0.5 | depth | 65.93 | −0.55 ± 0.42 | −1.17 | −0.33 | −0.19 | −0.44 | −1.44 | −0.80/−0.02/−0.83 | fail |
| V2 g 0.5 | B2 | 52.52 | −0.28 ± 0.39 | −0.90 | −0.73 | +0.18 | −0.09 | −0.58 | −0.68/−0.05/−0.12 | fail |
| V2 g 1.0 | depth | 64.75 | −1.72 ± 0.41 | −2.62 | −1.62 | −0.82 | −1.56 | −3.23 | −1.59/−1.46/−2.11 | fail |
| V2 g 1.0 | B2 | 51.38 | −1.42 ± 0.46 | −2.16 | −1.15 | −0.35 | −1.51 | −2.98 | −1.47/−1.67/−1.12 | fail |
| V3 (√(lswot · V1 g1)) | depth | 66.89 | +0.41 ± 0.23 | −0.05 | +0.08 | +0.43 | +0.81 | +0.21 | +0.55/+0.43/+0.26 | fail |
| V3 | B2 | 53.74 | +0.94 ± 0.34 | +0.39 | +1.23 | +1.29 | +1.28 | −0.37 | +1.05/+0.87/+0.90 | (< 1.5) |

The adoption rule is evaluated on the depth replica, with B2 as the second line of evidence. **No variant passes.**
- The best variant, V1 g 0.5, reaches +0.65 on the depth replica. That is 0.85 short of +1.5, and its B2 delta is also below +1.5 (+1.15).
- The headline gain tracks the family-level TV reduction. V1 g 0.5 (TV 0.299) and V3 (0.30–0.31) gain; V1 g 1.0 (0.360) and V2 (0.388 / 0.427) lose.
- V2 is the only rule free of the label-name artefact, and it loses on both boards.
- The oracle shows that composition is worth about +11 on this replica. Almost all of that gain is in families whose E9.5 → E10.5 change reverses the E8.5 → E9.5 trend (BLOOD, CM_INFLOW) or far exceeds it (ENDODERM).

### Three-stage version for the test board (described only; not built, not scored)
- **Inputs.** For T1:test (prev E9.5, donor E10.5, target E12.5) three RNA stages exist. Use family shares P85, P95, P105 with the same pseudo-count c.
- **Slopes.** d1 = log((P95 + c)/(P85 + c)) and d2 = log((P105 + c)/(P95 + c)).
- **Damped slope.** s = d2 + ρ·(d2 − d1), with ρ ∈ [0, 1), e.g. ρ = 0.5.
- **Family shares.** share_E12.5(f) ∝ P105(f) · exp(g · a · s), where a = t1v6.a_glob(h = 2, damp 0.7) = 1.7 for the two-day horizon.
- **Within-family split.** Split each family's share across types by the E10.5 donor proportions. Types that appear at E10.5 (Epicardium, Endocardium-1/2, OFT-CM, LV-CM, Macrophage, …) then grow with their family.
- **Untestable terms.** The curvature term ρ·(d2 − d1) is NOT testable on any replica: an E10.5 target has only two earlier RNA stages. The two-day extrapolation factor a = 1.7 is not testable either: every released triple is one day apart.
- **Caution.** d2 for BLOOD is log(16.6/1.2) ≈ +2.6, so this rule would push BLOOD to a very large share at E12.5 with no local check.

## D. Test-board file
Not built. The rule fails, so T1-DN (f454057edf138945) stands and no test file is proposed.

## E. Verdict
The adoption rule fails. The best variant, V1 log-ratio continuation at g 0.5, gains +0.65 ± 0.32 headline on the depth replica (+1.15 ± 0.38 on B2), short of the +1.5 required. Family-level continuation (V2) loses 0.3–1.7 on both boards. The oracle composition is worth +11.0 (depth replica) and +15.9 (B2), but a trend fitted on E8.5 → E9.5 points the wrong way for BLOOD and CM_INFLOW and is far too weak for ENDODERM (14.3 → 12.1 % against a true 1.1 %), the families that dominate that gain. The replicas test a one-day horizon with a two-stage trend. They cannot tell whether a three-stage, curvature-damped trend helps over the two-day E10.5 → E12.5 gap, or whether the E9.5 → E10.5 BLOOD surge continues, levels off or reverses.

## Files
- `T1_composition_grid.csv`: 240 rows (8 builds × 2 boards × 3 build seeds × 5 scorer seeds); per-metric skills and paired deltas vs BASE.
- `T1_composition_summary.csv`: paired summary per variant × board.
- `T1_composition_distances.csv`: family TV, top-5 errors, family and type shares for every composition, board and build seed.
- `family_table_B1depth_s7.csv`.
- Scripts: `t1comp.py` (module), `stepA.py` (A checks), `grid.py` (B/C grid; run as `grid.py B BASE,ORACLE,V0null` and `grid.py C V1g05,V1g10,V2g05,V2g10,V3`), `summarise.py`.
- Run from `ar_ws/harness_v16` with `PYTHONPATH=$PWD NUMBA_CACHE_DIR=$PWD/../.numba PYTHONDONTWRITEBYTECODE=1`.
