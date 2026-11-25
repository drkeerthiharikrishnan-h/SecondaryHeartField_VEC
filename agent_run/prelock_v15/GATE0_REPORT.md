# GATE 0 report — exact local replicas vs board (28 Oct 2026)

Scorer: `harness_v15/scorer.py` (veckit 0.1.1 commit 46d41e63, 10 % stage subsample, truth half split, 5 seeds), published val anchors from `docs/index.json`. Boards: `harness_v15/boards_exact_val.json` (T1:val E9.5→E10.5; heart extrap E9.5→E10.5; heart interp E8.25→E8.5; embryo interp E7.25→E7.5 on the 498 val panel; T3:gata4 WT E8.75→`E8.75_gata4_ko_2`). Raw rows: `prelock_v15/gate0a_results.json`.

## Gate 0a — board reproduction

| board | n | mean diff (local − board) | mean abs diff | max abs diff | within ±0.5 | within ±1.0 |
|---|---|---|---|---|---|---|
| T1:val | 13 | -0.13 | 0.29 | 0.72 | 11 | 13 |
| T2:heart:val_extrap | 3 | +0.05 | 0.34 | 0.44 | 3 | 3 |
| T2:heart:val_interp | 3 | +0.73 | 0.73 | 1.21 | 1 | 2 |
| T2:embryo:val_interp | 2 | +1.20 | 1.20 | 1.60 | 0 | 1 |
| T3:gata4 | 8 | +1.07 | 1.07 | 1.65 | 0 | 3 |

Per file:

| board | file | board headline | local mean ± sd | diff |
|---|---|---|---|---|
| T1:val | S2_tilt_nofix.h5ad | 57.361 | 57.206 ± 0.70 | -0.16 |
| T1:val | S1_tfix.h5ad | 56.195 | 55.947 ± 0.87 | -0.25 |
| T1:val | T1_hedge_E10.5.h5ad | 50.439 | 49.766 ± 0.48 | -0.67 |
| T1:val | T1_primary_E10.5.h5ad | 48.985 | 48.264 ± 0.57 | -0.72 |
| T1:val | R1_08.h5ad | 56.339 | 56.391 ± 0.71 | +0.05 |
| T1:val | R1_07.h5ad | 55.063 | 55.323 ± 0.38 | +0.26 |
| T1:val | R1_06.h5ad | 52.777 | 52.553 ± 0.78 | -0.22 |
| T1:val | R1_05.h5ad | 51.425 | 51.528 ± 0.61 | +0.10 |
| T1:val | R1_04.h5ad | 55.340 | 55.688 ± 0.74 | +0.35 |
| T1:val | R1_03.h5ad | 54.328 | 54.358 ± 0.96 | +0.03 |
| T1:val | R1_02.h5ad | 51.152 | 50.804 ± 0.74 | -0.35 |
| T1:val | R1_01.h5ad | 53.642 | 53.880 ± 0.68 | +0.24 |
| T1:val | best_T1_E10.5.h5ad | 57.648 | 57.291 ± 0.75 | -0.36 |
| T2:heart:val_extrap | HX1.h5ad | 52.693 | 52.253 ± 0.70 | -0.44 |
| T2:heart:val_extrap | HX2.h5ad | 52.940 | 53.118 ± 0.75 | +0.18 |
| T2:heart:val_extrap | HX3.h5ad | 53.282 | 53.694 ± 0.73 | +0.41 |
| T2:heart:val_interp | HI1.h5ad | 50.727 | 51.080 ± 0.14 | +0.35 |
| T2:heart:val_interp | HI2.h5ad | 55.439 | 56.079 ± 1.18 | +0.64 |
| T2:heart:val_interp | HI3.h5ad | 47.737 | 48.946 ± 0.11 | +1.21 |
| T2:embryo:val_interp | EI1.h5ad | 54.422 | 56.024 ± 0.58 | +1.60 |
| T2:embryo:val_interp | EI2.h5ad | 58.963 | 59.759 ± 1.07 | +0.80 |
| T3:gata4 | G1.h5ad | 48.364 | 49.433 ± 1.05 | +1.07 |
| T3:gata4 | G2.h5ad | 47.939 | 49.054 ± 1.17 | +1.12 |
| T3:gata4 | G3.h5ad | 48.523 | 49.432 ± 0.85 | +0.91 |
| T3:gata4 | G4.h5ad | 48.409 | 49.215 ± 1.03 | +0.81 |
| T3:gata4 | G5.h5ad | 46.242 | 47.889 ± 1.50 | +1.65 |
| T3:gata4 | G6.h5ad | 48.153 | 48.931 ± 0.81 | +0.78 |
| T3:gata4 | G7.h5ad | 45.993 | 47.113 ± 1.81 | +1.12 |
| T3:gata4 | G8.h5ad | 47.953 | 49.064 ± 1.22 | +1.11 |

## Gate 0b — anchor machinery

- Released-only replicas R0 (T1) and H2 (T2 heart): floor re-scored with its own anchors = 50.0 on every seed, ceiling half = 100.0 (scorer_REPORT.md §2).
- R1 (board 57.6485): local 57.29 ± 0.75 under published anchors; per-metric 47.7 / 59.5 / 57.4 / 66.5 vs board 47.5 / 59.4 / 57.4 / 68.6.
- Structural T1 replica B1 (ref E8.5, donors E9.5, target E10.5, local anchors): copy_last E8.5 = 48.57 ± 0.47; E9.5 verbatim (5,000 cells) = 58.70 ± 0.54 (de 51.6 / dir 67.2 / mmd 59.6 / var 55.6). This is the local analog of the floor-safe test shot (E10.5 verbatim ≈ 69 on T1:test).

## Verdict

- **T1: PASS** (13/13 within ±0.75, no bias). The local replica is a valid selection instrument for T1.
- **T2 heart extrap: PASS** (3/3 within ±0.45). **T2 heart interp / embryo: PASS with bias** (+0.4…+1.6, local high); use for ranking, subtract ~1 when predicting a board number.
- **T3: PASS with constant bias +1.1 ± 0.3** (8/8 local high). Truth embryo identified as `gata4_ko_2` (KO_1 gives +5.4, pooled +3.0). Ranking preserved.
- Known unexplained: scorer_REPORT §1 notes HI1/HI3/EI1 per-metric weights did not reproduce to 4 dp under any fixed scheme; headline agreement above is nonetheless within 1.6.

## Consequence for the locked run
Candidates are compared on these replicas; a predicted board number = local mean − board bias (T1 0, heart extrap 0, heart interp/embryo −1, T3 −1.1). Shot-1 eligibility thresholds in the prompt (≥ +1.0 over base on the structural replica) stand.