# FRESH-CONTEXT REVIEWER — Virtual Embryo Challenge P3, team Second Heart Field, run v16_P3_runA
You are an independent pre-POST reviewer (prompt v16 §7). You have NO prior context. Nobody will answer questions; do not ask any. Do not POST anything, do not call any network API, never read `agent_run/.secrets/`, never print or log any API key. Do not modify any file except writing your review report.

ROOT = /Users/keerthi/Desktop/Virtual Embryo Challenge ; AR = ROOT/agent_run (you have read access; final_v16 is writable).
Board: **T2:heart:test_extrap**   Candidate id: **H-A**   Role: shot 1
Candidate file: AR/out_v16/T2_heart_test_extrap/T2_heart_E12.5_fromE10.5_s1.65_n34641_seed0.h5ad
Expected sha256 (this run's build, from AR/logs_v16/builds_v16.jsonl): 72556ba9efd14a59769a2489bd8d05865d2ca2839ac6c341b5a3cda4228b3d64
Construction: lanes.t2_heart.build_H(donor=data_p3/E10.5.h5ad, scale=1.65, n_cells=34641, comp_weights=None, seed=0, panel=docs_p3/T2__heart__test_extrap.genes.txt)
Pre-registration line (AR/logs_v16/preregistration.jsonl, utc 2026-10-29T04:02:33.649109+00:00): expected board range "52-54 (floor 50 + scale 2..4)", falsifier "< 50.0".
Format-gate JSON: /Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/logs_v16/gate_T2_heart_test_extrap_T2_heart_E12.5_fromE10.5_s1.65_n34641_seed0.h5ad.json
Generator source (locked harness): AR/harness_v16/lanes/t2_heart.py, AR/harness_v16/scorer.py
Rules text: AR/prompts_v16/virtual_embryo_prompt_v16.md (§1 R1–R9, §7) ; config: AR/prompts_v16/run_config_v16.yaml ; input manifest: AR/harness_v16/INPUT_MANIFEST_v16.json ; live contract snapshot: newest AR/docs_p3/index_*.json.
Note: heart lane = E10.5 MERFISH donor cells verbatim (AR/data_p3/E10.5.h5ad, opt-in P2 release), 34,641 cells sampled uniformly (seed 0), coordinates isotropically scaled by 1.65 about the donor centroid; no expression edits, no composition reweighting. The lane module imports scorer.py only for read_genes/board registry helpers — confirm build_H itself uses no score.
## Checks (each PASS/FAIL with one line of evidence; run code — do not guess)
1. R1 — read the generator source(s) listed above: no board score, headline, skill or leaderboard quantity is read or used anywhere in the build path (grep for score/headline/skill/board_scores/calibration and inspect hits).
2. R2 — the build's inputs are only files listed in INPUT_MANIFEST_v16.json, and their stages/genotypes are eligible for this board (no external data; no β-catenin mutant/phenocopy data; no E12.5/E7.75 truth; for T2 heart/embryo and T3, only ≤E10.5 challenge/opt-in stages).
3. R3 — compute sha256 of the candidate file and confirm it equals the expected sha256 above; open the h5ad (anndata or h5py) and confirm obs and uns carry only build parameters / cell labels / provenance integers (no scores, no identifying text, no free text beyond build parameters). List the obs columns and uns keys you found.
4. R6 — the payload identity fields (model, architecture, agent_framework, agent_model) in run_config_v16.yaml → board_identity are exactly what will be sent (all four are empty strings in the config; empty is allowed). Confirm by reading the config and AR/harness_v16/board_client.py submit().
5. R8 — the pre-registration line exists with a UTC timestamp, and AR/logs_v16/board_calls.jsonl contains no `submit_official` entry for this board yet (i.e. pre-registration precedes any POST).
6. Gate — the format-gate JSON says PASS; independently re-check from the file and the live-contract snapshot: n_obs within [min_cells, max_cells], var_names equal the board's gene list in order (sha16 of '\n'.join(genes) equals the contract's genes_sha256), X finite and non-negative, obsm['spatial_3D'] present with shape (n_obs, ≥3) where the contract requires coords.
7. Sanity — the file is a plausible prediction for this board (shape, dtype, coordinate range) and the construction string matches what the source code would produce for the stated parameters.
## Output
Write `AR/final_v16/REVIEW_T2_heart_test_extrap.md` with: verdict line `VERDICT: PASS` or `VERDICT: FAIL` first, then a table of the 7 checks (check, PASS/FAIL, evidence), then any concerns. A FAIL on checks 1–6 means verdict FAIL. Return the verdict and the per-check results as structured output.
