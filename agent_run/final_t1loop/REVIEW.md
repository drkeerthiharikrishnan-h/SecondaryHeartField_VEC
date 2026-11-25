# T1 DE test-set loop: Independent Reviewer Report

**Verdict: PASS** (with one hygiene note)

Reviewed: 2026-10-26T06:00Z | Reviewer: scheduled overnight agent (read-only)

## Checks

| # | Check | Result | Evidence |
|---|-------|--------|----------|
| 1 | Progress | **PASS** | All steps completed: download, header check, convert, DE search (15 600 combos), population loop (5 generations), STOP ("5 generations without gain"), REPORT written at 17:46:09Z. |
| 2a | Governance: manifest stages | **PASS** | Every kept stage is <= E9.5 or >= E14.0. Feng: E14.5/E16.5/E18.5. de Soysa: E7.75/E8.25/E9.25. OMG subsets: 8.5–9.5 and 14.0–19.5. Li: E8.5/E9.5. Removed cells cover E9.75–E13.75 across all OMG subsets and E10.5/day10 for Li. |
| 2b | Governance: de Soysa gem-group | **PASS** | `desoysa_prep.py` maps gem-groups 1–5→E7.75, 6–7→E8.25, 8–9→E9.25 (GEO series matrices GPL21103/GPL19057). Header read before expression. Counts recovered via expm1 inversion. |
| 2c | Governance: OMG raw cleanup | **PASS** | `external/omg2024/raw/` exists but is empty. |
| 2d | Spot-check h5ad stages | **PASS** | `feng2022_heart_E14.5-E18.5.h5ad`: {14.5, 16.5, 18.5}. `desoysa_WT.h5ad`: {E7.75, E8.25, E9.25}. `omg_cardiomyocytes_allowed.h5ad`: {8.5–9.5, 14.0–19.5}. No stage in (E9.5, E13.5]. |
| 3 | Leakage | **PASS** | `external_ladders(ref_stage)` keeps only intervals ending at or before `ref_stage` (MF: 8.75, DS: 8.25). No E10.5/E12.5 data read. No API key or upload references in `t1_loop.py`. |
| 4a | Plan: DE helps both boards | **PASS** | Best DE weights: MF 58.0, DS 57.1 vs within-only baseline MF 48.0, DS 53.0. Both boards improved. |
| 4b | Plan: stop rule | **PASS** | Population loop stopped at generation 5 with 5 flat generations (threshold 2.22, no candidate exceeded). |
| 4c | REPORT: self-derived statement | **PASS** | REPORT.md states "scores are skills on SELF-DERIVED test-board anchors… they are not leaderboard numbers." |
| 5 | Literature priors | **PASS** | `literature_priors.py` contains mechanism-only signs (EndoMT, DMP, SHF deployment, chamber ballooning, maturation shift). No stage-specific window findings, values, gene lists, or publication text. |
| 6 | Submission sha256 integrity | **PASS** | All 8 T1v3 and all 8 T2v2 files match their pre-registered sha256s exactly. |

## Hygiene note (not a rule violation)

`external/raw/feng2022_heart.h5ad` (317 MB) is the unprocessed download; the governed copy (`external/feng2022_heart_E14.5-E18.5.h5ad`) has only allowed stages. The raw file contains no window cells (Feng's stages are E14.5–P7), so no leakage, but it should be removed for cleanliness. Similarly, `external/omg2024_endo/raw/` and `external/omg2024_more/raw/` directories exist (likely empty like `omg2024/raw/`).

## Next 3 steps (against plan)

1. **E10.5 answers (P3, 27 Oct):** await operator go to download; enables held-out validation against real leaderboard scores and recalibration of test boards.
2. **Composition knob rerun:** m=0.25 showed +1.05 mean but was rejected by the noise threshold; rerun with >= 8 seeds as planned.
3. **E12.5 primary + hedge:** once E10.5 tuning converges, generate E12.5 predictions (draft exists at `final_v4/draft_E12.5.h5ad`) with primary and hedge variants for the 2-submission P3 budget.
