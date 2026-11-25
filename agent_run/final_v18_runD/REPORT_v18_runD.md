# REPORT v18, RUN D — locked run `v18_P3_runD_lock` (T3:bcatenin K-2B only; no uploads)

Written 2026-11-22T15:52:24Z by the run itself. Team "Second Heart Field", Agent track.

## 0. Status and findings

- **Run status: COMPLETE.** One file built: T3:bcatenin K-2B. It is bit-identical to its registered sha256 and passes the format gate against the live contract.
- **Nothing was uploaded.** The run made 0 POST calls: no `submit()`, no `format_only`, no `evidence()`. The only board calls were GETs: `phase()`, `quota()`, one `fetch_contract` at t = 0 and the one contract GET inside the gate run.
- **No score was read or computed.** The local scorer was not run. No board score, leaderboard, `me()` or `overall()` was fetched. The `quota()` counts are the only board numbers in this run.
- Findings against the expectations of prompt section 0: **none**. `phase()` says `p3`. `quota()` shows T3:bcatenin used 1 of 2, so one official shot is left on that board.
- Blocked calls: 0. Lock mismatches: 0. Manifest mismatches: 0.
- T3 in this run is K-2B; locked run C builds K-2A; the owner submits the T3 file of one run, never both.
- T2:heart:test_extrap is on **HOLD**. No heart file was built, copied or delivered. Reason, from the configuration: "Owner decision of 21 Nov 2026: heart is on hold; shot 1 (48.43) stands. No heart file is built in run C. Only with the organisers' written yes to question 2 would a separate locked run build the E10.5 heart-only file (strict, x 1.65); its sha256 from the S1 sprint is 29d5275cb9eb1c4fd16ef2a8b648d828662d141f1b0e11e1079cead763d8c1fc."

## 1. Preflight

| check | result | detail |
|---|---|---|
| lock: prompt | MATCH | `prompts_v18_runD/virtual_embryo_prompt_v18_runD.md` sha256 `54e082be8f412102da8b3ed49e9ce3bdea0d9b63e44c59937d6b304aa9ea665b` |
| lock: run configuration | MATCH | `prompts_v18_runD/run_config_v18_runD.jsonl` sha256 `4cb602d5fdf0b8789df92d2d1d1e7d9e700bad2238d6d8ec18fb791a8a98a4cd` |
| lock: operator start message | MATCH | `prompts_v18_runD/00_operator_start_message_v18_runD.txt` sha256 `62a7cc0fbb272eff0b5c5779a961fe207e9e5e3400ef0bd37eaa33e6c9e1929a` |
| lock: frozen targets | MATCH | `runC/FINAL_FILES_frozen_v18.jsonl` sha256 `a794833b708255c5d3e8b8569b7548e3aa8df71558c44c05bf6a05eaf8a6ba10` |
| lock: harness tree | MATCH | 47 files; list equal to `HARNESS_TREE_v18_sha256.txt` line for line; sha256 of the list `1bbb5c432ef6759e21e9c05139ff24f9632058a9e534093621e156bc82b16ab7` |
| phase | `p3` (expected p3) | `scheduled_close_at` 2026-11-26T12:00:00Z |
| quota | HTTP 200 | official_per_board used/limit: T1:test 1/2; T2:heart:test_extrap 1/2; T2:embryo:test_interp 1/2; T3:bcatenin 1/2 |
| contract at t = 0 | live, fetched | snapshot `WORK/docs_p3/index_2026-11-22.json`, 7283 bytes, sha256 `b03b6dea5f74e159a37c1261b330d56e5f8ee199f6014247c5b4c5402c01f0d9`; one-line copy in `logs_v18_runD/contract_index_t0.jsonl` |
| contract diff | 0 differences | compared with `docs_p3/index_2026-10-30T173538Z.json` (sha256 `b03b6dea5f74e159a37c1261b330d56e5f8ee199f6014247c5b4c5402c01f0d9`); the two files have the same sha256. T3:bcatenin: 500 genes, 1000–7449 cells, gene hash `a9a553108e19acb6`, obsm required ['spatial_3D'] |
| input manifest | 35 of 35 OK | `harness_v18/INPUT_MANIFEST_v16.json`, bytes and sha256 per file in `logs_v18_runD/manifest_check.jsonl`; the four files this run needs are OK |

The manifest check hashed 5.35 GB in about 2 s. That was faster than expected, so five files were hashed again with `shasum` and `openssl`. The hashes were the same.

## 2. The file

| field | value |
|---|---|
| board | T3:bcatenin |
| id | K-2B |
| deliverable | `final_v18_runD/T3_shot2_K-2B.h5ad` (byte copy of `out_v18_runD/T3_bcatenin/K-2B.h5ad`) |
| bytes | 6810232 |
| cells x genes | 7000 x 500 |
| sha256, this run | `c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9` |
| sha256, expected (config record) | `c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9` |
| sha256, registry (`runC/FINAL_FILES_frozen_v18.jsonl`) | `c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9` |
| match | **yes, bit-identical** (R3). No content diff was needed; the reference file was not opened. |
| gate | **PASS** against the live contract: cells 7000 in [1000, 7449]; genes match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt); X csr_matrix float32 finite=True min=0.000521; coords spatial_3D(7000, 3); fails []; warns [] |
| expected (estimate of 30 Oct 2026, copied, not re-measured) | about 62 if the Gata4 cardiac direction transfers to beta-catenin; otherwise shot 1 (55.07) stands (estimate of 30 Oct 2026, not re-measured) |
| falsifier | < 55.07 (shot 1 then stands) |
| build metadata in the file (`uns["t3_build"]`) | `{"m": 3.0, "frac": 0.5, "n_cells": 7000, "seed": 0, "scope": "all", "n_shifted": 3448, "lineage_resolved": true}` |
| library versions | {"python": "3.11.16", "anndata": "0.12.19", "numpy": "2.4.6", "scipy": "1.17.1", "h5py": "3.16.0"} |

**Construction** (the config record is authoritative): `lanes/t3_delta (read = anndata.read_h5ad): wt = read(data_t2/E8.75.h5ad); kos = [read(data_p3/E8.75_gata4_ko_1.h5ad), read(data_p3/E8.75_gata4_ko_2.h5ad)]; comps = mean_components([extract_response(wt, ko) for ko in kos]); apply_delta_frac(wt, delta=comps['pan_tissue'], m=3.0, frac=0.5, n_cells=7000, seed=0, delta_card=comps['lineage'])` (no `scope`).

In words. The file is a uniform subsample of 7000 real wild-type E8.75 cells; their coordinates are kept verbatim. A random half of the cells (3448) is shifted in log-expression by 3 times the mean response of the two Gata4 knockout embryos. Cells outside the Cre lineages take the pan-tissue component. Cardiac and pharyngeal-mesoderm lineage cells take the lineage component. The other half of the cells is unchanged. Inputs: `data_t2/E8.75.h5ad`, `data_p3/E8.75_gata4_ko_1.h5ad`, `data_p3/E8.75_gata4_ko_2.h5ad`, all verified against the manifest. No β-catenin data, no external data and no board score enters the file. No parameter was changed.

The gate matched the gene list by its hash. It names `T2__heart__val_extrap.genes.txt`, the first file on disk with that hash; it is the same list as `T3__bcatenin.genes.txt` (same sha256 in the manifest).

**Pre-registration line** (`logs_v18_runD/preregistration.jsonl`):

```
{"board": "T3:bcatenin", "id": "K-2B", "file": "final_v18_runD/T3_shot2_K-2B.h5ad", "sha256": "c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9", "construction": "harness_v18/lanes/t3_delta: wt = read(AR/data_t2/E8.75.h5ad); kos = [read(AR/data_p3/E8.75_gata4_ko_1.h5ad), read(AR/data_p3/E8.75_gata4_ko_2.h5ad)]; comps = mean_components([extract_response(wt, ko) for ko in kos]); apply_delta_frac(wt, delta=comps['pan_tissue'], m=3.0, frac=0.5, n_cells=7000, seed=0, delta_card=comps['lineage']) (no scope). In words: a uniform subsample of 7000 real wild-type E8.75 cells with their coordinates verbatim; a random half of them (3448 cells) is shifted in log-expression by 3 x the mean response of the two Gata4 knockout embryos, the pan-tissue component in cells outside the Cre lineages and the lineage component in cardiac and pharyngeal-mesoderm lineage cells; the other half stays unchanged. No beta-catenin data, no external data, no board score enters the file.", "expected": "about 62 if the Gata4 cardiac direction transfers to beta-catenin; otherwise shot 1 (55.07) stands (estimate of 30 Oct 2026, not re-measured)", "falsifier": "< 55.07 (shot 1 then stands)", "utc": "2026-11-22T15:51:00Z", "n_cells": 7000, "gate": "PASS", "estimate_note": "expected and falsifier are estimates of 30 Oct 2026, copied from the configuration, not re-measured in this run", "run_id": "v18_P3_runD_lock"}
```

**Website fields the operator enters for this file**

| field | value |
|---|---|
| Submission target | Final test (P3) |
| Task | T3 |
| Setting | none (leave empty; T3 has no setting) |
| Mode | none (leave empty; T3 has no mode) |
| Target | bcatenin |
| Model name | SHF-donor-transport-v18 |
| Architecture | Real-cell donor transport with lineage-family composition and within-state change |
| File | `T3_shot2_K-2B.h5ad`, sha256 `c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9` |

Upload note from the configuration: "T3 file of locked run D. Locked run C builds T3 K-2A. The owner submits the T3 file of one run, never both."

## 3. Identity (R6)

`board_identity` from the configuration, verbatim:

```
{"section": "board_identity", "model": "SHF-donor-transport-v18", "architecture": "Real-cell donor transport with lineage-family composition and within-state change", "agent_framework": "Claude Science (Anthropic) desktop research agent with our own harness (data lanes, pinned local scorer, format gate, pre-registration log); one lead agent with sub-agents; one fresh-context reviewer per board.", "agent_framework_note": "Text proposed by the owner (runC/method_summary_DRAFT_2026-11-22.md). The lead session checks it against what run C used.", "agent_model": "", "agent_model_note": "Not set before the run. The run records its own model id as measured (prompt R6, agent_model_as_run); the lead session records the dispatch string and its own model id."}
```

- `agent_model_as_run`: `claude-fable-5-2` (returned by `host.current_model()` in the python tool; written unchanged to trajectory line 0).
- `agent_framework_as_run`: `Claude Science` (the product name in the agent's own system context).
- Sub-agents used in this run: none. Reviewers: none (review is not part of this run).

## 4. Heart board

T2:heart:test_extrap: **HOLD** (owner decision, 21 Nov 2026). Nothing built, nothing copied, nothing delivered. The first submission stands.

## 5. Deviations from the prompt and notes

1. Line 0 of the trajectory was written after two shell commands (create the WORK folders and `pip freeze`; list the harness tree). Line 0 needs their output. Both commands are logged in the lines after line 0.
2. `gate_T3_K2B.jsonl` is not a pure re-serialisation of the gate's JSON. The `file` field was shortened to a path relative to WORK, and two fields were added (`contract_source`, `gate_utc`). The unchanged gate table is in `gate_T3_K2B.log`. The gate's `.json` was deleted as the prompt says.
3. Two console logs beyond the names in the prompt are kept under `logs_v18_runD/`: `preflight_board_console.log` and `manifest_check_console.log`. The console of the gate driver script went to `WORK/gate_driver_console.txt`; it repeats `gate_T3_K2B.log` and is not saved.
4. Five manifest files were hashed a second time with `shasum` and `openssl` (see section 1). They were hashed only, not opened as data.
5. The build script writes the lane call out in code, as the run B template does. It does not evaluate the `build` string of the config record. It checks the record's id, board and output path, and stores the `build` string in `build_record_T3_K2B.jsonl`.
6. At the start of the session the agent loaded the project's continuity skill (`virtual-embryo-continuity`) before it read the prompt. The skill holds project state and the owner's rules. No parameter, path or decision of this run was taken from it.
7. The contract diff is a field-by-field comparison of the parsed JSON. The fetched file and the 30 Oct snapshot also have the same sha256.
8. The evidence line of `SUBMISSION_FIELDS_v18_runD.jsonl` was appended after the bundles were packed, because it carries their sha256.

No tool call was held or refused. No question was asked. Nothing was written, copied, moved or deleted under ROOT.

## 6. Files of this run

- `final_v18_runD/T3_shot2_K-2B.h5ad`, `final_v18_runD/REPORT_v18_runD.md`, `final_v18_runD/SUBMISSION_FIELDS_v18_runD.jsonl`, `final_v18_runD/HANDOFF_runD.md`.
- `logs_v18_runD/`: `trajectory.jsonl`, `preregistration.jsonl`, `board_calls.jsonl`, `decision_log.md`, `pip_freeze.txt`, `contract_index_t0.jsonl`, `manifest_check.jsonl`, `build_T3_K2B.log`, `build_record_T3_K2B.jsonl`, `gate_T3_K2B.log`, `gate_T3_K2B.jsonl`, the two console logs, `scripts/` (`preflight_board.py`, `manifest_check.py`, `build_T3_K2B.py`, `gate_T3_K2B.py`, `pack_evidence.py`), and `RUN_COMPLETE` (written last).
- `evidence_v18_runD/`: the three bundles of section 7.


## 7. Evidence bundles (R4), under `evidence_v18_runD/`

These three bundles are what the operator attaches to the upload of this run's file. This section was appended after the trajectory bundle was packed; the copy of this report inside the tar ends before it.

| bundle | kind | bytes | sha256 | entries | API key found in its files | under 200 MiB |
|---|---|---|---|---|---|---|
| `trajectory_v18_runD.tar.xz` | trajectory | 22208 | `9df50470dade3c1e0ac06dc532fe4354441472041e9243221f03d5ea62efb2f0` | 19 | no | True |
| `prompts_v18_runD.zip` | prompts | 27417 | `6ce3ab9ce5dad9828137e37ba015af07e4fae3583108782f50aef34acf493b7f` | 8 | no | True |
| `harness_v18_runD.zip` | harness | 163171 | `c423a931421a160d8663920967c6a920b27d6a45f46f9a7e4d6201ce67fc9a07` | 47 | no | True |

Key check: `available`. The key was taken in memory through `board_client._key()`; only the booleans above were logged.

## 8. After packing

- The three bundles were opened and checked after packing. The 47 entries of the harness zip have the sha256 values of the locked tree list. The 8 entries of the prompts zip equal the files on disk and the lock hashes. The trajectory tar has 19 entries; its `trajectory.jsonl` (40 lines) is a prefix of the current one.
- Lines appended to `trajectory.jsonl` and `decision_log.md` after the tar was packed (bundle records, this check, the closing lines) are not in the tar. `RUN_COMPLETE` is not in the tar. Both are expected by the prompt.
- Wall clock: start 2026-11-22T15:41:22Z (first command), about 15.4 min to this line; the limit was 90 min.
- POST calls made by this run: **0**. Board GET calls: 4 (`phase`, `quota`, contract at t = 0, contract inside the gate), all in `logs_v18_runD/board_calls.jsonl`.
