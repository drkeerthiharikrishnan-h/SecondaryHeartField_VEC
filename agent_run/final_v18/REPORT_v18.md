# REPORT v18 — locked run C (v18_P3_runC_lock), team Second Heart Field, Agent track

Run status: **COMPLETE**. Run start 2026-11-22T15:40:52Z; this report written 2026-11-22T15:58:58.860676Z (UTC).

**Nothing was uploaded. No POST of any kind was made (0 POSTs; no `submit`, no `format_only`, no `evidence`). No score was read or computed: the local scorer was not run and no board score was fetched.** The only board numbers in this run are the `quota()` counts.

Findings against the expectations of the prompt: **none**. Phase, quota, contract, lock, manifest, the three sha256 and the three gates are all as expected.

T3 in this run is K-2A; locked run D builds K-2B; the owner submits the T3 file of one run, never both.

## 1. Preflight (P0)

| check | result |
|---|---|
| lock: prompt (`prompts_v18/virtual_embryo_prompt_v18.md`) | sha256 `b2f964c37187d22dcf5caeea0893480f7451ea66fed5b75bc3b747268e38d0e0` = expected: **True** |
| lock: config (`prompts_v18/run_config_v18.jsonl`) | sha256 `4037b93bd9f4496d28d2413c04c66be8780a867f84db9139cd318d1dc517d2b4` = expected: **True** |
| lock: operator_message (`prompts_v18/00_operator_start_message_v18.txt`) | sha256 `51a59809481f5ed20591e3ffa63d79be09b24b883c34e7339c691d12eb43a4cb` = expected: **True** |
| lock: frozen_targets (`runC/FINAL_FILES_frozen_v18.jsonl`) | sha256 `a794833b708255c5d3e8b8569b7548e3aa8df71558c44c05bf6a05eaf8a6ba10` = expected: **True** |
| lock: harness tree (`harness_v18`, 47 files; list equals `HARNESS_TREE_v18_sha256.txt` line for line: True) | sha256 `1bbb5c432ef6759e21e9c05139ff24f9632058a9e534093621e156bc82b16ab7` = expected: **True** |
| lock overall | **OK** (`LOCK_HASHES_v18.jsonl` sha256 `24594e2e1fdd0b3506d81d1de494dd529c144da8c3f89a9554956c308b7cc6ca`) |
| `phase()` (GET) | phase `p3`, scheduled_close_at `2026-11-26T12:00:00Z` |
| `quota()` (GET) | HTTP 200; official used/limit: T1:test 1/2; T2:heart:test_extrap 1/2; T2:embryo:test_interp 1/2; T3:bcatenin 1/2 |
| contract (GET `panels/index.json`) | live (https://virtualembryo.ai/challenge/panels/index.json) == index_2026-11-22.json; snapshot sha256 `b03b6dea5f74e159a37c1261b330d56e5f8ee199f6014247c5b4c5402c01f0d9`; equal to `docs_p3/index_2026-10-30T173538Z.json`: **True** (0 differences); one-line copy `logs_v18/contract_index_t0.jsonl` |
| input manifest (`harness_v18/INPUT_MANIFEST_v16.json`) | **35 of 35 files OK** (bytes and sha256); every input of the three builds is in the manifest and OK; `logs_v18/manifest_check.jsonl` |
| environment | python 3.11.16; `logs_v18/pip_freeze.txt` (113 lines); veckit pin commit `46d41e63f42a9aab815db20b742feeccd249cb17` version 0.1.1 (scorer not used) |
| board calls | 3 at t = 0 (phase, quota, contract) + 3 contract GETs made by the gate runs; POSTs: **0**; blocked calls: 0 |

Live contract facts for the three boards: T1:test: 32285 genes, 638–5118 cells, obsm_required []; T2:embryo:test_interp: 497 genes, 1000–5000 cells, obsm_required ['spatial_3D']; T3:bcatenin: 500 genes, 1000–7449 cells, obsm_required ['spatial_3D'].

## 2. The three files (P1)

| board | id | file | sha256 (this run) | = expected | = registry | gate | cells | bytes |
|---|---|---|---|---|---|---|---|---|
| T1:test | T1-DN | `final_v18/T1_shot2.h5ad` | `f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd` | True | True | PASS | 5000 | 121978584 |
| T2:embryo:test_interp | E-RM | `final_v18/T2_embryo_shot2.h5ad` | `c979f9e8f3074c4c8bda32c0b2dd3ef5d80b5106b970f89b10c3a197835a3c30` | True | True | PASS | 1000 | 2080816 |
| T3:bcatenin | K-2A | `final_v18/T3_shot2_K-2A.h5ad` | `80323188bc36cfa64144622df523a30b1cfb0fccfd8761f2dbadbc68a800d4ee` | True | True | PASS | 7000 | 5509752 |

### T1:test — T1-DN

- Construction (config record): `lanes/t1_transport: Cp, lp = load_counts(paths['E95'], 'cache/E9.5_counts.npz'); Cd, ld = load_counts(paths['E105'], 'cache_v15/counts/E10.5_counts.npz'); build_T1(Cp, Cd, lp, ld, panel=docs_p3/T1__test.genes.txt, lam=1.0, h=1.0, kappa=1.0, n_cells=5000, seed=7, depth_quantile=1.0, transport=True, depth_neutral=True)`
- Built by `logs_v18/scripts/build_T1.py` with `harness_v18`; output `out_v18/T1_test/T1-DN.h5ad`; build 28.5 s; 5000 cells × 32285 genes; X csr_matrix float32; obsm []; obs columns ['celltype', 'donor_index'].
- sha256 this run `f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd`; expected `f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd`; match: **True**; registry (`runC/FINAL_FILES_frozen_v18.jsonl`) match: **True**. Verdict: bit-identical to expected_sha256 and to the registry.
- Reference file `out_v16/T1_test/T1_lswot_l1_h1_k1_depthneutral.h5ad` on disk: sha256 `f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd`; equal to this run's file: **True** (bit-identical).
- Gate (`validate_submission.py --board T1:test`, live contract: True): **PASS**; cells 5000 [638, 5118]; genes match (32285 genes, sha 807549e15be01989, T1__val.genes.txt); X csr_matrix float32 finite=True min=0.14; row-sum median 10000.0; coords -; fails []; warns []. Record `logs_v18/gate_T1.jsonl`.
- Pre-registration line (`logs_v18/preregistration.jsonl`): `{"board": "T1:test", "id": "T1-DN", "file": "out_v18/T1_test/T1-DN.h5ad", "sha256": "f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd", "expected": "71-72 (estimate of 30 Oct 2026, not re-measured)", "falsifier": "< 69.4", "utc": "2026-11-22T15:52:47.243692Z"}` (the construction field is the config text above).
- Expected range: 71-72 (estimate of 30 Oct 2026, not re-measured). Falsifier: < 69.4. Both are estimates of 30 Oct 2026, copied, not re-measured.
- Official shots used on this board at t = 0: 1 of 2.
- **Website fields the operator enters:** submission target **Final test (P3)**; task **T1**; setting **(leave empty)**; mode **(leave empty)**; target **(leave empty)**; model name **SHF-donor-transport-v18**; architecture **Real-cell donor transport with lineage-family composition and within-state change**.

### T2:embryo:test_interp — E-RM

- Construction (config record): `lanes/t2_embryo.build_E(lo_path=data_p3/E7.5.h5ad, hi_path=data_t2/E8.0.h5ad, t_frac=0.5, panel_genes=read_genes(docs_p3/T2__embryo__test_interp.genes.txt), n_cells=1000, n_half=1000, coords='hi', mix_weights=(0.8, 0.2), mode='realmix', t_occ=0.4, spread=0.25, m_min=2, w_expr=0.5, seed=0, expr_pick='voxel', xy_target=None, cell_mix=(0.5, 0.5))`
- Built by `logs_v18/scripts/build_T2_embryo.py` with `harness_v18`; output `out_v18/T2_embryo_test_interp/E-RM.h5ad`; build 1.2 s; 1000 cells × 497 genes; X ndarray float32; obsm ['spatial_3D']; obs columns ['celltype'].
- sha256 this run `c979f9e8f3074c4c8bda32c0b2dd3ef5d80b5106b970f89b10c3a197835a3c30`; expected `c979f9e8f3074c4c8bda32c0b2dd3ef5d80b5106b970f89b10c3a197835a3c30`; match: **True**; registry (`runC/FINAL_FILES_frozen_v18.jsonl`) match: **True**. Verdict: bit-identical to expected_sha256 and to the registry.
- Reference file `cache_v15/t2_embryo_runB/E7.75_E-RM_n1000.h5ad` on disk: sha256 `c979f9e8f3074c4c8bda32c0b2dd3ef5d80b5106b970f89b10c3a197835a3c30`; equal to this run's file: **True** (bit-identical).
- `build_E` info: `{"cell_mix": [0.5, 0.5], "coords": "hi", "flip_dice_vs_primary": [0.7323232323232324], "hi": "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/data_t2/E8.0.h5ad", "lo": "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/data_p3/E7.5.h5ad", "mix_weights": [0.8, 0.2], "mode": "realmix", "n_cells": 1000, "n_centre_fallback": 0, "n_from_other": 477, "n_from_primary": 523, "n_half": 1000, "n_vox_S": 164, "rms_hi": 326.56171232973924, "rms_lo": 200.1391556899032, "rms_target": 255.65168762658914, "sd_xy_hi": 303.1099199946568, "sd_xy_lo": 151.95555593726831, "seed": 0, "t_frac": 0.5, "t_occ": 0.4, "w_expr": 0.5, "xy_target": null}`
- Gate (`validate_submission.py --board T2:embryo:test_interp`, live contract: True): **PASS**; cells 1000 [1000, 5000]; genes match (497 genes, sha 68d63317ac18edac, T2__embryo__test_interp.genes.txt); X dense float32 finite=True min=0; row-sum median 6049.3; coords spatial_3D(1000, 3); fails []; warns []. Record `logs_v18/gate_T2_embryo.jsonl`.
- Pre-registration line (`logs_v18/preregistration.jsonl`): `{"board": "T2:embryo:test_interp", "id": "E-RM", "file": "out_v18/T2_embryo_test_interp/E-RM.h5ad", "sha256": "c979f9e8f3074c4c8bda32c0b2dd3ef5d80b5106b970f89b10c3a197835a3c30", "expected": "about 71 (65.5-74) (estimate of 30 Oct 2026, not re-measured)", "falsifier": "< 63.4", "utc": "2026-11-22T15:53:38.164650Z"}` (the construction field is the config text above).
- Expected range: about 71 (65.5-74) (estimate of 30 Oct 2026, not re-measured). Falsifier: < 63.4. Both are estimates of 30 Oct 2026, copied, not re-measured.
- Official shots used on this board at t = 0: 1 of 2.
- **Website fields the operator enters:** submission target **Final test (P3)**; task **T2**; setting **embryo**; mode **interp**; target **(leave empty)**; model name **SHF-donor-transport-v18**; architecture **Real-cell donor transport with lineage-family composition and within-state change**.

### T3:bcatenin — K-2A

- Construction (config record): `lanes/t3_delta (read = anndata.read_h5ad): wt = read(data_t2/E8.75.h5ad); kos = [read(data_p3/E8.75_gata4_ko_1.h5ad), read(data_p3/E8.75_gata4_ko_2.h5ad)]; comps = mean_components([extract_response(wt, ko) for ko in kos]); apply_delta_frac(wt, delta=comps['pan_tissue'], m=3.0, frac=0.3, n_cells=7000, seed=0)`
- Built by `logs_v18/scripts/build_T3.py` with `harness_v18`; output `out_v18/T3_bcatenin/K-2A.h5ad`; build 0.3 s; 7000 cells × 500 genes; X csr_matrix float32; obsm ['spatial_3D']; obs columns ['celltype'].
- sha256 this run `80323188bc36cfa64144622df523a30b1cfb0fccfd8761f2dbadbc68a800d4ee`; expected `80323188bc36cfa64144622df523a30b1cfb0fccfd8761f2dbadbc68a800d4ee`; match: **True**; registry (`runC/FINAL_FILES_frozen_v18.jsonl`) match: **True**. Verdict: bit-identical to expected_sha256 and to the registry.
- K-2A content diff against `cache_v15/t3_runB/T3_pan_mean_30pct_m3.h5ad` (30 Oct file; sha256 measured `2452e72418379d1d471990f52e6000fe1082b52926eb0b7273b6d9ffe7b03699`): X equal **True**; var names equal **True**; obs equal **True**; `obsm['spatial_3D']` equal **True**; uns equal **False** (expected to differ).
  - `uns` of this run: `{"t3_build": {"frac": 0.3, "lineage_resolved": false, "m": 3.0, "n_cells": 7000, "n_shifted": 2087, "scope": "all", "seed": 0}}`
  - `uns` of the 30 Oct file: `{"t3_build": {"lineage_resolved": false, "m": 0.0, "n_cells": 7000, "seed": 0, "sparse_thr": 0.0}}`
  - Result: content-identical to the 30 Oct K-2A file; only the build metadata differs. Delivery condition met.
- Gate (`validate_submission.py --board T3:bcatenin`, live contract: True): **PASS**; cells 7000 [1000, 7449]; genes match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt); X csr_matrix float32 finite=True min=0.000521; row-sum median 10000.0; coords spatial_3D(7000, 3); fails []; warns []. Record `logs_v18/gate_T3.jsonl`.
- Pre-registration line (`logs_v18/preregistration.jsonl`): `{"board": "T3:bcatenin", "id": "K-2A", "file": "out_v18/T3_bcatenin/K-2A.h5ad", "sha256": "80323188bc36cfa64144622df523a30b1cfb0fccfd8761f2dbadbc68a800d4ee", "expected": "about 56 (55.5-57) (estimate of 30 Oct 2026, not re-measured)", "falsifier": "< 55.07 (shot 1 then stands)", "utc": "2026-11-22T15:55:26.796003Z"}` (the construction field is the config text above).
- Expected range: about 56 (55.5-57) (estimate of 30 Oct 2026, not re-measured). Falsifier: < 55.07 (shot 1 then stands). Both are estimates of 30 Oct 2026, copied, not re-measured.
- Official shots used on this board at t = 0: 1 of 2.
- **Website fields the operator enters:** submission target **Final test (P3)**; task **T3**; setting **(leave empty)**; mode **(leave empty)**; target **bcatenin**; model name **SHF-donor-transport-v18**; architecture **Real-cell donor transport with lineage-family composition and within-state change**.
- Upload note: T3 file of locked run C. Locked run D builds T3 K-2B. The owner submits the T3 file of one run, never both.

### T2:heart:test_extrap — HOLD

No heart file was built, copied or delivered in this run. Reason (configuration): Owner decision of 21 Nov 2026: heart is on hold; shot 1 (48.43) stands. No heart file is built in run C. Only with the organisers' written yes to question 2 would a separate locked run build the E10.5 heart-only file (strict, x 1.65); its sha256 from the S1 sprint is 29d5275cb9eb1c4fd16ef2a8b648d828662d141f1b0e11e1079cead763d8c1fc.

## 3. Identity (R6)

`board_identity` copied verbatim from `run_config_v18.jsonl`:

```
{
 "section": "board_identity",
 "model": "SHF-donor-transport-v18",
 "architecture": "Real-cell donor transport with lineage-family composition and within-state change",
 "agent_framework": "Claude Science (Anthropic) desktop research agent with our own harness (data lanes, pinned local scorer, format gate, pre-registration log); one lead agent with sub-agents; one fresh-context reviewer per board.",
 "agent_framework_note": "Text proposed by the owner (runC/method_summary_DRAFT_2026-11-22.md). The lead session checks it against what run C used.",
 "agent_model": "",
 "agent_model_note": "Not set before the run. The run records its own model id as measured (prompt R6, agent_model_as_run); the lead session records the dispatch string and its own model id."
}
```

- `agent_model_as_run`: `claude-fable-5-2` (returned by `host.current_model()` in the python tool; written unchanged to trajectory line 0).
- `agent_framework_as_run`: `Claude Science` (the product name as the run agent's own system context states it).
- Observation for the lead session: this run dispatched no sub-agent and did no review (prompt sections 4, 5 and 7); the `agent_framework` text above is the owner's proposed text and is not changed here.

## 4. Rules compliance in this run

- R1: no parameter changed; no score read or computed; no quantity from a board score enters any file.
- R2: data inputs opened by the builds: `E9.5_RNA.h5ad` and `data_p3/E10.5_RNA.h5ad` through their counts caches (`cache/E9.5_counts.npz`, `cache_v15/counts/E10.5_counts.npz`), `data_p3/E7.5.h5ad`, `data_t2/E8.0.h5ad`, `data_t2/E8.75.h5ad`, `data_p3/E8.75_gata4_ko_1.h5ad`, `data_p3/E8.75_gata4_ko_2.h5ad`, and three gene lists under `docs_p3/`; all are in the manifest and verified. No external data, no β-catenin mutant, inhibitor or phenocopy data. The reference files were opened only to hash them and, for T3, for the content diff of R3.
- R3: the three files were rebuilt here by `harness_v18/lanes/*`.
- R5: the API key was read only inside `board_client._key()` (by `quota()` and by the evidence key check); it was never printed, logged, copied or written.
- R7/R8: `logs_v18/trajectory.jsonl` was appended live and never edited; nobody was asked anything.
- Nothing was written under ROOT. No `request_network_access`, `request_host_access`, `ask_user` or `host.save_to_folder` call was made.

## 5. Deviations and notes

- One combined shell command (heredoc write of p0_board_calls.py plus its run) was rejected by a tool screen with 'Command is too complex to screen for env-var injection; simplify it.' Nothing in it ran. It was not the 'safety check could not run' hold of prompt section 8. The script was then written with the file tool and run by a short command.
- A wrapper logs_v18/scripts/run_step.sh was written, never executed, and deleted (the team folder refuses shell scripts); run_step.py replaced it. Steps run through run_step.py are child processes of a shell-started Python; the five exports are set in the shell command before Python starts and are inherited.
- A bytecode folder logs_v18/scripts/__pycache__ written by the python tool was deleted; it was not a log.
- Trajectory line 0 is the first line. The steps before it (reading the prompt and configuration, creating WORK, writing runlog.py and p0_lock_check.py, running the lock check) are logged in the lines after it, with their own times.
- Logging, pre-registration lines, the byte copies to final_v18, the reference-file hashes and the reports were made in the python tool (hashing and writing logs and reports), as inline cells; write_reports.py is saved as a script and executed with runpy. Every effect is a trajectory line.
- The session loaded the project's continuity skill (virtual-embryo-continuity) before the prompt was read. Its text contains the team's standing on the site as read by the lead session on 22 Nov (a total and ranks) and the 30 Oct estimates. No score was fetched or computed in this run, and nothing from the skill entered any file or decision.
- The source texts of workdir.py, validate_submission.py and the four run B template scripts were copied to WORK/_scratch/ for reading; _scratch is not a log and is not saved.
- board_calls.jsonl has two lines per gate GET (one when the gate starts, one with the result), so 9 lines stand for 6 GET calls.
- The gate names T1__val.genes.txt for T1:test and T2__heart__val_extrap.genes.txt for T3:bcatenin: the first gene file on disk with the board's gene hash, a match by the prompt's rule.
- The reference files of T1 and embryo were hashed on disk (not required by the prompt) to state bit-identity with the reference file as well as with expected_sha256.

## 6. Evidence bundles (R4)

Key availability probe before packing: `key_available` = True. The three bundles are packed after this report is written; their names, bytes, sha256 and the key-check booleans are appended below. The copy of this report inside the trajectory bundle predates those lines, and that is expected.

| bundle | kind | bytes | sha256 | entries | under 200 MiB | API key found in any file |
|---|---|---|---|---|---|---|
| `evidence_v18/trajectory_v18_runC.tar.xz` | trajectory | 34400 | `f5da7705e1bbcd8722f97b91df6a5c79e8520d75cad90173759a4592c5b6ead7` | 40 | True | False |
| `evidence_v18/prompts_v18_runC.zip` | prompts | 28747 | `6786245bb2b386e0a2007599fc6a6a3e74a5088e3149587ebc111b785b10c33d` | 8 | True | False |
| `evidence_v18/harness_v18_runC.zip` | harness | 162853 | `aa0579ed525ce8a171f36fc703d6e7be5646719451f5da26283ab456caff3607` | 47 | True | False |

Appended 2026-11-22T16:02:05.240763Z after the trajectory bundle was packed. Key check: done for the three bundles; the key was found in no file. These three bundles are what the operator attaches to each upload of a run C file. Nothing was uploaded by this run.

