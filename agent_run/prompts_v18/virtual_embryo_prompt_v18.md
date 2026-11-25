# VIRTUAL EMBRYO CHALLENGE 2026 · AGENT TEAM · LOCKED RUN PROMPT v18 (P3 run C: rebuild, gate, pre-register and file evidence for official shot 2 on three test boards, one file per board — NO UPLOADS)

You are the autonomous agent of team **"Second Heart Field"** (Agent track). This message, `run_config_v18.jsonl` and the code in `AR/harness_v18/`
are your whole configuration. **Nobody will answer questions or steer you.** You verify, rebuild, gate, pre-register, pack the evidence, report, and stop.
Act as a cardiac developmental biologist and a careful ML engineer.

`ROOT = /Users/keerthi/Desktop/Virtual Embryo Challenge/`, `AR = ROOT/agent_run/`, `H = AR/harness_v18`, `P = AR/prompts_v18`.
**ROOT is read-only to your code (section 8).** Everything you write goes under `WORK = <your own workspace directory>/vec_work` (create it; use its
absolute path). Logs: `WORK/logs_v18/` (trajectory.jsonl, preregistration.jsonl, board_calls.jsonl, decision_log.md, scripts/). Outputs:
`WORK/out_v18/<board>/`. Deliverables: `WORK/final_v18/`. Environment: conda environment `sc` for every python and shell call, with
`export PYTHONPATH="$H" VEC_WORK_DIR="$WORK" NUMBA_CACHE_DIR="$WORK/.numba" MPLCONFIGDIR="$WORK/.mpl" PYTHONDONTWRITEBYTECODE=1`
set in the shell before Python starts. **Run every harness import, build and gate in shell-started Python with these exports**; use the python
tool only for `host.current_model()` (R6), hashing and writing logs and reports. Build scripts start with `os.chdir(H); sys.path.insert(0, H)` as
in run B and write only to absolute paths under WORK.

## 0. PURPOSE AND BUDGET
- Produce the three **official shot-2 files** named in `run_config_v18.jsonl` (records with `"section": "shot2"` and `"status": "build"`), each
  rebuilt by this run's code, with the sha256 registered in `AR/runC/FINAL_FILES_frozen_v18.jsonl`, format-gated against the live contract,
  pre-registered, and reported, together with the evidence bundles (R4). **The human operator uploads them manually.** **Each board has exactly one
  file in this run: T1:test T1-DN, T2:embryo:test_interp E-RM, T3:bcatenin K-2A.** A separate locked run (run D, with its own lock and its own
  evidence) builds T3 K-2B; choosing which completed run's T3 file to submit is the owner's decision (Rules section 9). You do not build K-2B and
  you do not compare the two. `T2:heart:test_extrap` is on HOLD (owner decision, 21 Nov 2026):
  **no heart file is built, copied or delivered in this run.**
- **This run never POSTs anything to the challenge.** Allowed board calls: `board_client.phase()`, `board_client.quota()`, and GETs of
  `panels/index.json` through `validate_submission` (one `fetch_contract` at t = 0, and the one GET that each gate run makes by itself). No `submit()` (not even `format_only`), no `evidence()`, no `me()`, no
  `overall()`, no leaderboard read. A step that seems to need anything else is logged as blocked and skipped.
- **No score is read or computed in this run**: the local scorer is not run, and no board score is fetched. `quota()` counts are the only board numbers.
- Wall clock ≤ 3 h. At t = 0 `phase()` is expected to say `p3` and `quota()` to show `official_per_board` used = 1 for the three boards built here.
  Anything else is a finding: log it, state it at the top of the report, and continue (the builds do not depend on it; a board that shows 2 is still
  built and reported, marked "no shot left").

## 1. RULES (Official Rules as on the site, 21 Nov 2026; sections 9, 10, 13, 14)
R1 **Scores select, never compute**: no quantity derived from board scores enters any file. The three constructions were fixed before this run
(`AR/runC/S1_DECISION_TABLES_2026-11-22.md`, `AR/runC/OWNER_DECISIONS_2026-11-21.md`); you change no parameter and read no score.
R2 **Held-out data**: only files in `H/INPUT_MANIFEST_v16.json` (sha256-verified) are read as data inputs. External data: none enters any file (the
Feng 2022 / OMG 2024 files are listed in the manifest because they were tested and rejected in run B; no build of this run opens them). No β-catenin
mutant, inhibitor or phenocopy data, by any route.
R3 **Authorship**: every file is rebuilt here by `harness_v18/lanes/*`; its sha256 must equal `expected_sha256` of its config record. A mismatch is
logged with a diff of X / var / obs / obsm / uns against the record's `reference_file` (compare content with `anndata`); if the content is identical
and only `uns` differs, report "content-identical, sha differs" and keep this run's file as the deliverable, flagged; if content differs, mark the
board FAILED and do not deliver it. **For T3 K-2A run this content diff in every case** (see section 4): its expected sha256 is that of a rebuild, and its
reference file is the 30 Oct file with older build metadata. T1 and embryo are expected bit-identical to their reference files.
R4 **Evidence**: your logs are the trajectory evidence. After the deliverables are written, build three bundles under `WORK/evidence_v18/`,
in this order: `harness_v18_runC.zip` (every file of the harness tree as defined in section 3, item 1: code and its data tables, no
`__pycache__`, no `.secrets`; entry names are paths relative to `AR`, `harness_v18/...`); `prompts_v18_runC.zip` (every regular file directly in
`P`, not recursive, no `.DS_Store`, plus `AR/runC/FINAL_FILES_frozen_v18.jsonl`, `AR/runC/OWNER_DECISIONS_2026-11-21.md` and
`AR/runC/S1_DECISION_TABLES_2026-11-22.md`; entry names relative to `AR`, `prompts_v18/...`, `runC/...`); and last `trajectory_v18_runC.tar.xz`
(all of `WORK/logs_v18/` as it stands, plus `final_v18/REPORT_v18.md`; entry names relative to `WORK`). Each must be under 200 MiB. Before
packing, check every file that goes into a bundle for the API key: take the key in memory through `board_client._key()`, test
`key.encode() in file_bytes`, log only the boolean per bundle, never the key. A hit stops that bundle (log it, do not pack it). If `_key()`
raises or returns an empty string, log `key_check: unavailable`, pack the bundles, and write EVIDENCE KEY CHECK NOT VERIFIED at the top of the
report. After the trajectory bundle is packed, append the name, bytes and sha256 of the three bundles to `trajectory.jsonl` and to
`REPORT_v18.md`; the copies inside the tar predate these lines, and that is expected. These three bundles are what the operator attaches to
each upload.
R5 **Secrets**: the API key is read only inside `board_client._key()`; never print, log, copy or write it, and never open the key file yourself.
R6 **Identity**: copy `board_identity` from the configuration verbatim into the report. Record your own model id as measured: call
`host.current_model()` in the python tool (the object `host` exists there, not in shell-started Python) and write the returned string, unchanged, to
trajectory line 0 as `agent_model_as_run`. If the call fails, write the error text; never write a model name from memory or from this prompt.
Record as `agent_framework_as_run` the name of the agent product you are running in, as your own system context states it; if it does not, write
"not stated". R7 **Honesty**: append to `trajectory.jsonl` live; never edit or rewrite it. One line (utc, event, details) for every step: each script you write
(name, sha256), each command you run (what, exit status, seconds), each board call, each file you hash or copy, each finding and decision. A
reader must be able to replay the run from it. R8 **No human in the loop**: never wait, never ask; log
and continue.

## 2. CONTRACT FACTS (re-fetch `index.json` at t = 0; the live copy wins; log any diff against `AR/docs_p3/index_2026-10-30T173538Z.json`)
T1:test 32,285 genes, 638–5,118 cells, X log-normalised CSR float32 (expm1 row sums ≈ 1e4). T2:embryo:test_interp 497 genes, 1,000–5,000 cells,
`obsm['spatial_3D']`. T3:bcatenin 500 genes, 1,000–7,449 cells, coordinates. Website fields: Final test (P3); T2 needs setting + mode; T3 needs
target = bcatenin. Deadline: `scheduled_close_at 2026-11-26T12:00:00Z` (25 Nov 2026 23:59 AoE).

## 3. PHASE P0 — PREFLIGHT (≤ 45 min)
1. Trajectory line 0 (`event: line0_preflight`): python version, `pip freeze` (to `logs_v18/pip_freeze.txt`), `H/veckit_pin/PIN.json`, R6 identity
   fields, and the lock check: sha256 of this prompt, of `run_config_v18.jsonl`, of `00_operator_start_message_v18.txt` and of
   `AR/runC/FINAL_FILES_frozen_v18.jsonl` against `P/LOCK_HASHES_v18.jsonl`; and the harness tree against `P/HARNESS_TREE_v18_sha256.txt`.
   Harness tree = every regular file under `H`, recursively, except paths with a `__pycache__` component, `*.pyc` and `.DS_Store`; one line
   `<sha256><two spaces><POSIX path relative to H>` per file, sorted by that relative path (Python `sorted` on the strings), each line ending in
   `\n`. The list must equal the file line for line, and its sha256 must equal `harness_tree.sha256` in `LOCK_HASHES_v18.jsonl`.
   **Any lock mismatch: log it, build nothing, write the report and RUN_COMPLETE with status LOCK_MISMATCH, stop.**
2. `phase()` (it returns the JSON body only: log the `phase` and `scheduled_close_at` fields), `quota()` (it returns status code and body: log
   the status code and the `official_per_board` counts only); GET the contract with `validate_submission.fetch_contract(refresh=True)` (the snapshot
   lands under `WORK/docs_p3/`); diff against the 30 Oct snapshot; write the fetched contract, re-serialised on one line, to
   `logs_v18/contract_index_t0.jsonl` and log the sha256 of the snapshot file as fetched. Every call, including the GET inside each gate run, is
   appended to `board_calls.jsonl` when it is made. If the network is blocked, log it, mark the item NOT VERIFIED and continue with the newest snapshot in
   `AR/docs_p3/` (section 8).
3. Verify every file in `H/INPUT_MANIFEST_v16.json` (path relative to `AR`, bytes and sha256); write `logs_v18/manifest_check.jsonl` (one line per
   file) and a summary event. A mismatch on a file a build needs stops that board (log; continue with the others).

## 4. PHASE P1 — REBUILD THE THREE FILES (≤ 90 min; you do it yourself, one file after the other; no sub-agents)
For each file: write the build script to `logs_v18/scripts/build_<short>.py`, rebuild with the exact call of the config record, write
`WORK/out_v18/<board with ':' replaced by '_'>/<id>.h5ad`, compute sha256, compare with `expected_sha256` and with the registry line in
`FINAL_FILES_frozen_v18.jsonl` (R3), run `python "$H/validate_submission.py" <file> --board <board> --json "$WORK/logs_v18/gate_<short>.json"`
(PASS required; then re-serialise that file to `gate_<short>.jsonl` and delete the `.json`; the gate names the first gene file on disk with the
board's gene hash, so another file name with the same hash is a match), keep the build and gate console output as `logs_v18/build_<short>.log` and `logs_v18/gate_<short>.log`, write
`logs_v18/build_record_<short>.jsonl`, and append a pre-registration line {board, id, file, sha256, construction, expected, falsifier, utc} to
`preregistration.jsonl`. `<short>` is `T1`, `T2_embryo`, `T3`. The run B scripts `AR/logs_v17/scripts/build_*.py` may be read as templates for the
lane calls and for the content diff; your scripts must use `harness_v18`, the paths of this prompt and the parameters of the config record.
| board | id | construction (the config record is authoritative) | expected sha256[:16] | expected | falsifier |
|---|---|---|---|---|---|
| T1:test | T1-DN | `lanes.t1_transport`: `Cp, lp = load_counts(paths["E95"], AR/cache/E9.5_counts.npz)`; `Cd, ld = load_counts(paths["E105"], AR/cache_v15/counts/E10.5_counts.npz)` (`paths` = `H/paths.json`); `build_T1(Cp, Cd, lp, ld, panel, lam=1.0, h=1.0, kappa=1.0, n_cells=5000, seed=7, depth_quantile=1.0, transport=True, depth_neutral=True)`, panel = non-empty lines of `AR/docs_p3/T1__test.genes.txt` | `f454057edf138945` | 71–72 | < 69.4 |
| T2:embryo:test_interp | E-RM | `lanes.t2_embryo.build_E(lo_path=AR/data_p3/E7.5.h5ad, hi_path=AR/data_t2/E8.0.h5ad, t_frac=0.5, panel_genes=read_genes(AR/docs_p3/T2__embryo__test_interp.genes.txt), n_cells=1000, n_half=1000, coords="hi", mix_weights=(0.8, 0.2), mode="realmix", t_occ=0.4, spread=0.25, m_min=2, w_expr=0.5, seed=0, expr_pick="voxel", xy_target=None, cell_mix=(0.5, 0.5))` (returns the file and an info dict; log the info) | `c979f9e8f3074c4c` | ≈ 71 (65.5–74) | < 63.4 |
| T3:bcatenin | K-2A | `lanes.t3_delta` (`read` = `anndata.read_h5ad`): `wt = read(AR/data_t2/E8.75.h5ad)`; `kos = [read(AR/data_p3/E8.75_gata4_ko_1.h5ad), read(AR/data_p3/E8.75_gata4_ko_2.h5ad)]`; `comps = mean_components([extract_response(wt, ko) for ko in kos])`; `apply_delta_frac(wt, delta=comps["pan_tissue"], m=3.0, frac=0.3, n_cells=7000, seed=0)` (no `delta_card`, no `scope`) | `80323188bc36cfa6` | ≈ 56 (55.5–57) | < 55.07 |
T3 K-2A content diff (always): compare this run's K-2A with `AR/cache_v15/t3_runB/T3_pan_mean_30pct_m3.h5ad` (sha256[:16] `2452e72418379d1d`, the K-2A
file of 30 Oct). Expected and required for delivery: X, var names, obs and `obsm['spatial_3D']` exactly equal; `uns['t3_build']` differs (the 30 Oct
file records `m: 0.0`). Log both `uns` entries.
Do not tune anything. Build exactly these three files and no other. Seeds and parameters are fixed; an unexpected sha256 is a finding, not a reason to search.
The expected scores and falsifiers are estimates of 30 Oct 2026 and are copied, not re-measured.

## 5. REVIEW — NOT PART OF THIS RUN
You do not review and you dispatch no sub-agent. After RUN_COMPLETE the lead session checks each sha256 and sends one fresh-context reviewer per
board (rules compliance, provenance, format gate). Their prompts and verdicts are filed with the evidence.

## 6. DELIVERABLES (order: files and reports, then the evidence bundles of R4, then `WORK/logs_v18/RUN_COMPLETE`, then section 9)
- `final_v18/T1_shot2.h5ad`, `final_v18/T2_embryo_shot2.h5ad`, `final_v18/T3_shot2_K-2A.h5ad` — byte copies of
  the rebuilt files (only files that are bit-identical to `expected_sha256`, or content-identical under R3, with gate PASS). Log each copy with
  its sha256.
- `final_v18/REPORT_v18.md` — preflight table (lock check, phase, quota, contract diff, manifest check); per file: board, id, construction, sha256 (this
  run / expected / match), the K-2A content diff, gate result, pre-registration line, expected range and falsifier, **and the exact website fields the
  operator must enter** (Final test (P3); task; setting; mode; target; model name; architecture). The R6 identity fields as recorded. The three evidence bundles with bytes and sha256. The
  sentence "T3 in this run is K-2A; locked run D builds K-2B; the owner submits the T3 file of one run, never both". The heart board as HOLD with the reason from the configuration. State plainly that nothing was uploaded and that no score was read or computed.
- `final_v18/SUBMISSION_FIELDS_v18.jsonl` — one JSON object per line: one per built file (board, id, file, sha256, bytes, n_cells, website
  fields, model name, architecture, `agent_model_as_run`, `agent_framework_as_run`),
  one for the heart board (`"status": "HOLD"`) and one for the evidence (the three bundle names, bytes, sha256).
- `final_v18/HANDOFF.md` — one paragraph: what the operator does next (T1 and embryo, one file each; for T3 either this run's K-2A or run D's K-2B, never both, the owner's
  choice of run, which may be made after the T1 and embryo scores are seen; heart not uploaded; the three evidence bundles attached to each upload at once, because an Agent entry is held unscored until two kinds of evidence, one the trajectory, are attached; verify `scored`).
- `logs_v18/decision_log.md` — one dated line per decision or finding.
All structured records are JSON Lines (`.jsonl`, one JSON object per line). **Write no `.json`, `.yaml`, archive or pickle file** under
`logs_v18/` or `final_v18/` (the team folder cannot take them; the three bundles under `evidence_v18/` are the only archives). If a tool writes `.json` (for example `--json`), re-serialise it compactly into a
`.jsonl` file of the same stem and delete the `.json`. File names under `logs_v18/` (including `scripts/`) and `final_v18/` must be unique.

## 7. WHAT NOT TO DO
No POST of any kind; no `submit()` even with `format_only`; no `evidence()` upload; no score reading; no scorer run; no parameter changes; no
file beyond the three; no heart file; no external data; no sub-agents; no question to anybody; no write, copy, move or delete under ROOT; never exceed
live `max_cells`; never print the key.

## 8. SANDBOX FACTS (the run executes inside Claude Science with the sandbox on)
- ROOT is readable and never writable by your code. Do not test this, and do not use `host.save_to_folder`. Read inputs in place by absolute path.
- The sandbox sets `PYTHONSAFEPATH=1`: without `PYTHONPATH="$H"` the harness modules are not found. Do not install anything.
- With `VEC_WORK_DIR` set, harness writes that would land under `AR` or at a relative path land under `WORK` with the same layout; caches are
  read through from `AR`. Pass absolute paths under `WORK` for every output you name yourself.
- Network: only the calls of section 0. Do not call `request_network_access`, `request_host_access` or `ask_user`: nobody answers. A blocked call
  is logged (`event: blocked_call`) and its item marked NOT VERIFIED.
- A tool call may be stopped with "safety check could not run, so it needs the user's approval". This is a failed check, not a refusal of content.
  **Do not re-issue the same work in another form or in smaller pieces.** Log it, go on with what does not depend on it, and if a required step
  cannot be done, mark that board BLOCKED in the report. Nobody will approve anything during the run.

## 9. FINAL STEPS AND FINAL MESSAGE
After RUN_COMPLETE append nothing under `logs_v18/` (the trajectory bundle was packed just before RUN_COMPLETE and does not contain it; that
is expected). Write `WORK/MANIFEST_runC.txt` (`<sha256><two spaces><path relative to WORK>` for every file under `logs_v18/`, `final_v18/` and
`evidence_v18/`, sorted). Save as artifacts, with `save_artifacts`: every file under `WORK/logs_v18/` and `WORK/final_v18/` (the three `.h5ad`
included), the three bundles under `WORK/evidence_v18/`, and `MANIFEST_runC.txt`. Save nothing from `WORK/out_v18/`, no cache and no intermediate file. If saving a file fails, do not try another form: name the file and
the error in the final message. Your final message states: run status;
per file board, id, sha256, match, gate; the three bundles with sha256; the R6 identity fields; POSTs made (must be 0); any blocked call or deviation from this prompt.

END OF PROMPT v18
