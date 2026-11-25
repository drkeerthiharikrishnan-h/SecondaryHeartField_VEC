# Pre-lock context for harness_v15 builders (28 Oct 2026, P3)

ROOT = /Users/keerthi/Desktop/Virtual Embryo Challenge/   AR = ROOT/agent_run/
Conda env: `sc` (python 3.11, numpy, scipy, pandas, anndata, scanpy, scikit-learn). Set NUMBA_CACHE_DIR=$AR/.numba.
Machine: 18 cores, 48 GB RAM. Whole-transcriptome T1 files are ~0.6 GB each on disk; load one stage at a time where possible.

## Hard rules for every builder (pre-lock development; human may read results, but these never change)
- NEVER POST anything to kg.virtualembryo.ai or virtualembryo.ai. GET of public pages/JSON is fine. The API key in AR/.secrets is not to be read, printed or used by you.
- NEVER read files under any `raw/` directory in AR/external/. Governed external files only: AR/external/feng2022_heart_E14.5-E18.5.h5ad (use E14.5 samples only), AR/external/omg2024/omg_cardiomyocytes_allowed.h5ad (stages <= E9.5 or >= E14.0 only; the official rule allows anything after E13.5, >= E14.0 is this team's conservative margin), AR/external/desoysa2019/desoysa_WT.h5ad (<= E9.25). Check obs stage columns and drop anything in (E9.5, E13.5] before reading expression.
- Held-out data does not exist for you: no E10.5/E12.5 (T1), no E7.5/E7.75, heart E8.5/E10.5/E12.5 (T2), no Gata4/beta-catenin KO (T3) — until the operator places the official opt-in files in AR/data_p3/ (currently empty).
- Do not modify anything under AR/harness_v14/, AR/out_v14/, AR/final_v14/, AR/submissions*/, AR/logs*/ — read only. Write only under AR/harness_v15/, AR/calibration/, AR/prelock_v15/, AR/docs_p3/, AR/cache_v15/.
- No skill-map inversion, score differencing, or regression of board scores on features anywhere in code.

## Data on disk
- T1 train: ROOT/E8.5_RNA.h5ad, ROOT/E9.5_RNA.h5ad (Multiome RNA, 32,285 genes; released order = AR/docs/T1__val.genes.txt, sha 807549e15be01989, identical for T1:test). Cached counts: AR/cache/E8.5_counts.npz, E9.5_counts.npz, *_meta.csv, *_recovery.json (exact UMI recovery; see harness_v14/data6.py).
- T2 (MERFISH, 500-gene panel): AR/data_t2/E6.75.h5ad, E7.25.h5ad, E8.0.h5ad (embryo); E8.25_late.h5ad, E8.75.h5ad, E9.5.h5ad (heart). Coordinates in obsm['spatial_3D'].
- T3: AR/data_t3/E9.5_mab21l2_ko.h5ad (KO) with matched WT = AR/data_t2/E9.5.h5ad; WT E8.75 (= T2 E8.75) is the reference for the Gata4 and beta-catenin boards.
- Composition of released stages: AR/docs/t1_composition.json. Gene panels: AR/docs/*.genes.txt (val boards). Board contract snapshot with the four test boards: AR/docs_p3/index_2026-10-28.json (live: https://virtualembryo.ai/challenge/panels/index.json).
- Previously board-scored files: AR/submissions/R1_01..08 (Oct 25, 51.2-56.3), AR/submissions_v3/R1_01..08 (Sept-Oct round), AR/out_v14/S1_tfix (56.1952), S2_tilt_nofix (57.3612), S3/S4 (never scored), AR/final_v14/best_T1_E10.5.h5ad (= R1, 57.6485, sha 0746105b...), AR/uploads_ready/T1_primary (48.985), T1_hedge (50.4391), T2_* and T3_* files; AR/submissions_t2*, submissions_t3* (G1-G16, HX/HI/EI). Board records: AR/logs_v14/board_t1_records.json (42 T1 rows: filename, bytes, headline), AR/logs_v14/board_R1_detail.json (per-metric), AR/logs_t2*/state.json, AR/logs_t3*/state.json.

## Scorer facts (official; veckit subset vendored at AR/harness_v14/veckit_src — treat as the pinned reference)
- skill = d_floor / (d_floor + d), d = |metric - ceiling|, floor model scores 50, ceiling 100 (clipped). Headline = group-weighted mean x 100.
- T1 weights: de_score 25, de_direction 25, mmd_u 30, variogram 20. Published T1:val anchors (floor/ceiling): de_score 0/0.8464, de_direction 0/0.7901, mmd_u 0.08359/0.00406, variogram 0.005219/0.000158.
- T2 groups (25 each): expression (de_score, de_direction), distribution (mmd_u, variogram), shape (d2_shape, occupancy_dice, scale_log_ratio), local (neighborhood_mmd). T3 groups: recovery 30 (de_score), direction 25 (de_direction), magnitude 25 (severity_slope), distribution 20 (mmd_u, variogram). Confirm within-group weights from veckit_src and log them.
- The official scorer subsamples every stage to 10 % and splits the truth in half (one half scored against, the other half is the ceiling: half-vs-half). Floor = copy_last (T1/T2) or wt_identity (T3) scored against the truth half. Emulate with >= 5 seeds.
- Published val anchors for T2 and T3 boards are in AR/docs/index.json (T2:embryo:val_interp, T2:heart:val_extrap, T2:heart:val_interp, T3:gata4).

## Board facts (verified 28 Oct)
- T1:test = E12.5, reference stage E9.5 (contract: max_cells 5118 = 3 x 1706 = 3 x E9.5's 10 % subsample; min_cells 638 = truth half). Floor-safe T1 shot = E10.5 cells verbatim (board shows ~69 for such entries; copy_last E9.5 = 50).
- T2:heart:test_extrap E12.5: 500 genes, 1000-34641 cells. T2:embryo:test_interp E7.75: 497 genes (new panel, sha 68d63317ac18edac; genes.txt must be downloaded by the operator), 1000-5000 cells. T3:bcatenin: 500 genes, 1000-7449 cells.
- Replica boards to build (name = reference | donors/inputs | target): T1 R0 = E8.5 | E8.5+E9.5 inputs | E9.5 (released-only smoke test); B1 = E8.5 | E9.5 donors | E10.5 (after opt-in); B2 = E9.5 | E9.5 + >=E14.0 | E10.5 (= exact T1:val); B3 = E8.5 | bracket E8.5+E10.5 | E9.5. T2 heart H2 = E8.75 | E8.25..E8.75 | E9.5; H1 = E9.5 | E8.25..E9.5 | E10.5 (exact val_extrap). T2 embryo E0 = E6.75 | E6.75+E8.0 | E7.25; E1 = E7.25 | E7.25+E8.0 | E7.5 (exact val_interp); E2 = E6.75 | E6.75+E7.5 | E7.25. T3 K1 = WT E8.75 | WT + Mab21l2 template | Gata4 KO (exact T3:gata4); K2 = WT E9.5 | WT + Gata4 template | Mab21l2 KO.

## Deliverable conventions
- Code under AR/harness_v15/<module>.py with a `python -m` or CLI entry and a docstring stating inputs/outputs. Reports as Markdown under AR/prelock_v15/<track>_REPORT.md with every number produced by code you ran. JSON tables beside them.
- Every report states what was NOT done and why.
