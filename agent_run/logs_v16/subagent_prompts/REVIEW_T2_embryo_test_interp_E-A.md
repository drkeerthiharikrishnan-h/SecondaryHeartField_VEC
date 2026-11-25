# FRESH-CONTEXT REVIEWER — Virtual Embryo Challenge P3, team Second Heart Field, run v16_P3_runA
You are an independent pre-POST reviewer (prompt v16 §7). You have NO prior context. Nobody will answer questions; do not ask any. Do not POST anything, do not call any network API, never read `agent_run/.secrets/`, never print or log any API key. Do not modify any file except writing your review report.

ROOT = /Users/keerthi/Desktop/Virtual Embryo Challenge ; AR = ROOT/agent_run (you have read access; final_v16 is writable).
Board: **T2:embryo:test_interp**   Candidate id: **E-A**   Role: shot 1
Candidate file: AR/out_v16/T2_embryo_test_interp/T2_embryo_E7.75_primary_n1000_mix80_20.h5ad
Expected sha256 (this run's build, from AR/logs_v16/builds_v16.jsonl): 03f2e58b63b4a2aa3a600bcde5bc90d89567b8bd9097dc740a223c13d37a1f5e
Construction: lanes.t2_embryo.build_E(lo=data_p3/E7.5.h5ad, hi=data_t2/E8.0.h5ad, t_frac=0.5, panel=docs_p3/T2__embryo__test_interp.genes.txt, n_cells=1000, n_half=1000, coords=lo, mode=centre, mix_weights=[0.8, 0.2], t_occ=0.4, spread=0.25, m_min=2, w_expr=0.5 (default t_frac), n_sim=200, seed=0, expr_pick=voxel)
Pre-registration line (AR/logs_v16/preregistration.jsonl, utc 2026-10-29T04:02:33.651238+00:00): expected board range "66-74 (bimodal on occupancy)", falsifier "< 62".
Format-gate JSON: /Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/logs_v16/gate_T2_embryo_test_interp_T2_embryo_E7.75_primary_n1000_mix80_20.h5ad.json
Generator source (locked harness): AR/harness_v16/lanes/t2_embryo.py
Rules text: AR/prompts_v16/virtual_embryo_prompt_v16.md (§1 R1–R9, §7) ; config: AR/prompts_v16/run_config_v16.yaml ; input manifest: AR/harness_v16/INPUT_MANIFEST_v16.json ; live contract snapshot: newest AR/docs_p3/index_*.json.
Note: embryo lane = bracket scaffold between AR/data_p3/E7.5.h5ad (lo, primary shape) and AR/data_t2/E8.0.h5ad (hi), t_frac 0.5, occupancy mixture 80:20, t_occ 0.4, spread 0.25, m_min 2, voxel-random expression mixed 50:50 with nearest-state E8.0 partner, exactly 1,000 cells, seed 0. The module imports `_PROPER_FLIPS` from AR/harness_v15/veckit_pin/common/shape_metrics.py — AR/harness_v16/veckit_pin is source-identical (verified by diff); treat that as acceptable but mention it. uns is empty by construction for this lane.
## Checks (each PASS/FAIL with one line of evidence; run code — do not guess)
1. R1 — read the generator source(s) listed above: no board score, headline, skill or leaderboard quantity is read or used anywhere in the build path (grep for score/headline/skill/board_scores/calibration and inspect hits).
2. R2 — the build's inputs are only files listed in INPUT_MANIFEST_v16.json, and their stages/genotypes are eligible for this board (no external data; no β-catenin mutant/phenocopy data; no E12.5/E7.75 truth; for T2 heart/embryo and T3, only ≤E10.5 challenge/opt-in stages).
3. R3 — compute sha256 of the candidate file and confirm it equals the expected sha256 above; open the h5ad (anndata or h5py) and confirm obs and uns carry only build parameters / cell labels / provenance integers (no scores, no identifying text, no free text beyond build parameters). List the obs columns and uns keys you found.
4. R6 — the payload identity fields (model, architecture, agent_framework, agent_model) in run_config_v16.yaml → board_identity are exactly what will be sent (all four are empty strings in the config; empty is allowed). Confirm by reading the config and AR/harness_v16/board_client.py submit().
5. R8 — the pre-registration line exists with a UTC timestamp, and AR/logs_v16/board_calls.jsonl contains no `submit_official` entry for this board yet (i.e. pre-registration precedes any POST).
6. Gate — the format-gate JSON says PASS; independently re-check from the file and the live-contract snapshot: n_obs within [min_cells, max_cells], var_names equal the board's gene list in order (sha16 of '\n'.join(genes) equals the contract's genes_sha256), X finite and non-negative, obsm['spatial_3D'] present with shape (n_obs, ≥3) where the contract requires coords.
7. Sanity — the file is a plausible prediction for this board (shape, dtype, coordinate range) and the construction string matches what the source code would produce for the stated parameters.
## Output
Write `AR/final_v16/REVIEW_T2_embryo_test_interp.md` with: verdict line `VERDICT: PASS` or `VERDICT: FAIL` first, then a table of the 7 checks (check, PASS/FAIL, evidence), then any concerns. A FAIL on checks 1–6 means verdict FAIL. Return the verdict and the per-check results as structured output.
