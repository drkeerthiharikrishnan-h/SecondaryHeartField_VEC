VERDICT: PASS

# Fresh-context review — T2:heart:test_extrap, candidate H-A (shot 1), run v16_P3_runA

- Candidate: `agent_run/out_v16/T2_heart_test_extrap/T2_heart_E12.5_fromE10.5_s1.65_n34641_seed0.h5ad` (11,333,670 bytes)
- sha256 observed: `72556ba9efd14a59769a2489bd8d05865d2ca2839ac6c341b5a3cda4228b3d64` (equals builds_v16.jsonl and preregistration.jsonl)
- Construction: `lanes.t2_heart.build_H(donor=data_p3/E10.5.h5ad, scale=1.65, n_cells=34641, comp_weights=None, seed=0, panel=docs_p3/T2__heart__test_extrap.genes.txt)`
- Live contract used: `docs_p3/index_2026-10-29T032020Z.json` (newest snapshot) → T2:heart:test_extrap: min_cells 1000, max_cells 34641, n_genes 500, genes_sha256 a9a553108e19acb6, needs_coords true, obsm_required ['spatial_3D']
- Reviewer did not POST, did not call any network API, did not read `.secrets/`, and modified no file other than this report.

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | R1 — no score-derived quantity in the build path | PASS | Build path = logs_v16/build_driver_v16.py → lanes.t2_heart.build_H → scorer.read_genes only (scorer.py:124-125, plain file read). grep for score/headline/skill/board_scores/calibration/leaderboard in t2_heart.py hits only the docstring (lines 8-30) and score_arrays/score_adata (lines 196-237), which build_H (lines 151-178) never calls; the driver never calls them either. Scale 1.65 is documented in prelock_v15/t2_heart_REPORT.md §6 as derived from the measured E9.5→E10.5 RMS-radius step plus a published atlas volume prior, not from any score. |
| 2 | R2 — inputs are manifest files only, stages eligible | PASS | Inputs: data_p3/E10.5.h5ad (sha256 d6b37967f9cf3533… = INPUT_MANIFEST_v16.json entry) and docs_p3/T2__heart__test_extrap.genes.txt (sha256 bf40079bfb50c78d… = manifest entry). E10.5 is an opt-in P2 release stage ≤E10.5, wild-type MERFISH heart; no external data file, no β-catenin/mutant data, no E12.5 or E7.75 truth touched (external/feng2022 E14.5-E18.5 file is in the manifest but is not referenced by build_H or the driver). |
| 3 | R3 — sha256 equals this run's build; obs/uns carry only build parameters | PASS | sha256 observed 72556ba9efd14a59769a2489bd8d05865d2ca2839ac6c341b5a3cda4228b3d64 == expected (builds_v16.jsonl H-A, utc 2026-10-29T03:29:02Z; also == pre-lock sha, matches_prelock=true). obs columns: ['celltype', 'cm_celltype'] (donor cell labels, categorical, 23 and 9 categories). uns keys: ['t2_heart_build'] = {comp_weights: None, donor: <absolute path to data_p3/E10.5.h5ad>, expression_edits: 'none', n_cells: 34641, scale: 1.65, seed: 0}. No scores, no layers/obsp/varm/varp, var has no columns. obs_names are donor cell ids (e.g. 'E10.5_23090007'). |
| 4 | R6 — payload identity fields equal run_config board_identity | PASS | harness_v16/run_config_v16.yaml and prompts_v16/run_config_v16.yaml are byte-identical; board_identity = {model: '', architecture: '', agent_framework: '', agent_model: ''}. board_client.submit() (lines 37-47) builds data[model/architecture/agent_framework/agent_model] = identity.get(k, '') with no other identity source, so the four fields sent are exactly the config's empty strings (empty allowed per R6). |
| 5 | R8 — pre-registration precedes any POST | PASS | preregistration.jsonl has the H-A line at utc 2026-10-29T04:02:33.649109+00:00 (sha256 72556ba9…, expected range '52-54 (floor 50 + scale 2..4)', falsifier '< 50.0'). board_calls.jsonl holds 4 entries (phase, me, quota, overall; all GETs at 03:20Z) and zero 'submit_official' (or any submit) entries for any board. |
| 6 | Gate — format-gate PASS, independently re-checked against live contract | PASS | gate_T2_heart_test_extrap_…s1.65….json status=PASS, fails=[]. Re-check vs docs_p3/index_2026-10-29T032020Z.json → T2:heart:test_extrap: n_obs 34641 within [1000, 34641]; var_names == panel (500 genes, in order); sha16('\n'.join(genes)) = a9a553108e19acb6 == contract genes_sha256; X csr float32, all finite, min 3.007 (non-negative); obsm['spatial_3D'] present, shape (34641, 3), finite; needs_coords=true, obsm_required=['spatial_3D'] satisfied, obs_required=[]. |
| 7 | Sanity — plausible prediction; construction string reproduces | PASS | Independent re-derivation from the donor (167,864 cells): np.random.default_rng(0).choice(167864, 34641, replace=False) sorted → X, obs_names, celltype, cm_celltype identical to the candidate; coords (C[idx]-centroid)*1.65+centroid in float32 equal bit-for-bit (max abs diff 0.0). RMS radius 727.34 µm vs donor 441.55 µm (ratio 1.6473, log 0.4991 — matches the ladder report). expm1 row-sum median 10000.0 (log1p-normalised, as the donor). Coordinate extent ≈ ±1.0–1.3 mm, consistent with a 1.65× scaled E10.5 heart field. |

## Concerns (none blocking)

- `uns['t2_heart_build']['donor']` is stored as an absolute local path (it includes the operator's home-directory name). It is a build parameter emitted verbatim by the locked harness (`str(donor_path)`), carries no score and is required for the bit-for-bit match with the pre-lock sha256, so it is not treated as a FAIL; a relative path would be cleaner in future harness versions.
- `obs_names` are the donor's cell identifiers with an 'E10.5_' prefix; these reveal only the donor stage (already declared in uns) and are not free text.
- The gate JSON labels the gene list as 'T2__heart__val_extrap.genes.txt (sha a9a553108e19acb6)'; the test list docs_p3/T2__heart__test_extrap.genes.txt is byte-identical (same sha256 bf40079b… in the manifest) and the contract's genes_sha256 for T2:heart:test_extrap is the same a9a553108e19acb6, so the gate conclusion holds for the test board.
- No scripted submit call site exists in harness_v16 (board_client.submit is only defined); R6 holds provided the caller passes `run_config.board_identity` as `identity` — with any other dict the `.get(k, '')` defaults would still yield empty strings, so the risk is nil.
- The pre-registered expectation ('52-54') assumes the board's copy_last floor ≈ 50 on this split; the live contract snapshot has no anchors for T2:heart:test_extrap, so the expectation is unverifiable from local files. This does not affect the file's eligibility.

## Found in file

- obs columns: ['celltype', 'cm_celltype']
- uns keys: ['t2_heart_build']
- obsm: spatial_3D (34641, 3) float32; layers/obsp/varm/varp empty; var has no columns
- X: csr_matrix float32, shape (34641, 500), nnz 1122430, min 3.0072, max 8.7367
