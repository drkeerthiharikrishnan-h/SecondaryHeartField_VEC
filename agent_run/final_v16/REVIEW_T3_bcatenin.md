VERDICT: PASS

# Fresh-context review — T3:bcatenin, candidate K-A (shot 1), run v16_P3_runA

- Candidate: `agent_run/out_v16/T3_bcatenin/T3_pan_m1.h5ad`
- sha256 observed: `dccc104018c2e3cdc76f0f0668c35e1bbde062db7b342a93c476abc84f20c003` (matches builds_v16.jsonl and preregistration.jsonl)
- Construction: `lanes.t3_delta.build_candidates(wt=data_t2/E8.75.h5ad, ko=[data_p3/E8.75_gata4_ko_1.h5ad, data_p3/E8.75_gata4_ko_2.h5ad], n_cells=7000, seed=0)[T3_pan_m1]`
- Review performed 2026-10-29 (UTC) by a fresh-context reviewer with read-only access; no network calls, no secrets read, no files modified other than this report.

| Check | Result | Evidence |
|---|---|---|
| 1. R1 — no score-derived quantity in generator | PASS | harness_v16/lanes/t3_delta.py (79 lines) imports only numpy/scipy/anndata; grep -i 'score/headline/skill/board_scores/calibration/leaderboard/board_client/requests' hits only the docstring line 12 ('nothing here reads board scores'). lanes/__init__.py is a one-line docstring. build_driver_v16.py T3 block (lines 22-29) only calls build_candidates on the three data paths and records sha256; no board call or score file is read in the build path. Build reproduced bit-exactly from the three input files alone (see check 7). |
| 2. R2 — inputs are manifest files, eligible stages/genotypes | PASS | Inputs data_t2/E8.75.h5ad (sha 149ab6df…), data_p3/E8.75_gata4_ko_1.h5ad (3805715d…), data_p3/E8.75_gata4_ko_2.h5ad (1760657d…) are all listed in INPUT_MANIFEST_v16.json and their on-disk sha256+bytes match. KO files: obs genotype={'gata4'}, condition={'KO'}, time={'8.75'}, slide M164, embryos M164-KO1/KO2; WT is the E8.75 (≤E10.5) 500-gene reference. No file named *catenin*/*ctnnb* exists under agent_run; data_p3/data_t2/data_t3 contain only manifest files; no E12.5/E7.75 truth or external data is touched by the T3 build path. |
| 3. R3 — sha256 matches this run's build; obs/uns carry only build params | PASS | sha256(out_v16/T3_bcatenin/T3_pan_m1.h5ad) = dccc104018c2e3cdc76f0f0668c35e1bbde062db7b342a93c476abc84f20c003 (= expected; 10,539,088 bytes; mtime 2026-10-29T03:29:02Z = builds_v16.jsonl utc). h5 groups: obs=['_index','celltype'], uns=['t3_build'] = {m:1.0, sparse_thr:0.0, n_cells:7000, seed:0, lineage_resolved:False}, obsm=['spatial_3D'], var=['_index'] only; layers/obsp/varm/varp empty. obs_names are WT cell barcodes (e.g. 'E8.75_20830008'); celltype is the WT label. No scores, no free text. |
| 4. R6 — payload identity fields equal config | PASS | run_config_v16.yaml → board_identity: {model:'', architecture:'', agent_framework:'', agent_model:''} (harness_v16 and prompts_v16 copies identical by diff). board_client.submit(path, task, identity, …) builds data = {task, model, architecture, agent_framework, agent_model} via identity.get(k,'') — fields are passed verbatim, empty strings allowed. No other identity field is added. |
| 5. R8 — pre-registration exists with UTC timestamp; no submit_official yet | PASS | preregistration.jsonl line 1: utc 2026-10-29T04:02:33.645784+00:00, board T3:bcatenin, id K-A, role 'shot 1', sha256 dccc1040…, expected_board_range '62-68 … ~47 if not', falsifier '< 54 (wt_identity)'. board_calls.jsonl has 4 entries (phase, me, quota, overall at 03:20Z); grep -i submit → 0 hits; no submit_official or format_only POST logged. |
| 6. Gate — format gate PASS, independently re-checked vs live contract | PASS | gate JSON status PASS (n_cells 7000, range [1000,7449], genes match sha a9a553108e19acb6, X finite min 0.000174, coords spatial_3D(7000,3)). Re-check vs docs_p3/index_2026-10-29T032020Z.json['T3:bcatenin']: min_cells 1000 ≤ n_obs 7000 ≤ max_cells 7449; var_names == T3__bcatenin.genes.txt in order (500 genes), sha16('\n'.join(genes)) = a9a553108e19acb6 = contract genes_sha256; X csr float32, all finite, min 1.7e-4 > 0, max 10.38; needs_coords True → obsm['spatial_3D'] shape (7000,3) float32, finite. |
| 7. Sanity — plausible prediction; construction string matches code | PASS | Shape 7000×500, csr float32 log1p-CP10K-like (median expm1 row sum 11066.9), coords range x[-235,228] y[-339,232] z[-240,236] = verbatim WT E8.75 coordinates at rng(seed 0) subsample indices. In-memory re-run of lanes.t3_delta.build_candidates logic (extract_response ×2 → mean_components → apply_delta(pan_tissue, m=1.0, n_cells=7000, seed=0)) reproduces the candidate exactly: X max /diff/ = 0.0, obs_names/celltype/coords/uns identical. Pan-tissue delta: 500 genes non-zero, mean /delta/ 0.195, max 2.42. |

## Concerns / notes

No blocking concerns. Notes for the record:
- The gate JSON labels the matched gene list 'T2__heart__val_extrap.genes.txt'; validate_submission.py resolves the panel by sha16 and that file happens to be the first on-disk list with the T3 board's sha (a9a553108e19acb6). T3__bcatenin.genes.txt has identical content (manifest sha bf40079b… for both); var_names verified against T3__bcatenin.genes.txt directly here.
- board_calls.jsonl contains an 'overall' (public leaderboard) read at 03:20:19Z, before the 03:29Z build. The build driver and lane take no input from it, and the bit-exact reproduction from the three data files alone shows no score-derived quantity entered the file. Not an R1 violation.
- The lane docstring cites pre-lock measurements of component value on the local T3:gata4 scorer replica (prelock_v15). This is candidate design on a local replica, not inversion of board scores; the candidate set is pre-registered as required.
- No POST driver that calls board_client.submit() exists yet in harness_v16/ or logs_v16/; R6 is verified at the submit() signature and config level. The caller must pass config['board_identity'] unchanged.
- The candidate's sha256 equals the pre-lock build (matches_prelock true); the file mtime (03:29:02Z) confirms it was rebuilt in this run, not copied.
- obs_names are WT cell barcodes inherited from data_t2/E8.75.h5ad — provenance identifiers, not team-identifying text.

## Observed metadata

- obs columns: `['celltype']` (+ `_index` = WT cell barcodes)
- uns keys: `['t3_build']` → `{'m': 1.0, 'sparse_thr': 0.0, 'n_cells': 7000, 'seed': 0, 'lineage_resolved': False}`
- obsm keys: `['spatial_3D']` (7000, 3) float32
- var columns: none (var_names = 500-gene T3 panel)
