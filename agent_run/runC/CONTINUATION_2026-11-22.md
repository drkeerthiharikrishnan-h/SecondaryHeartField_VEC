# Continuation — Virtual Embryo Challenge P3, team Second Heart Field (Agent track)
Written Sat 21 Nov 2026 about 19:30 IST (14:00 UTC) by the Claude Science lead session that ran task S1. It is named for 22 Nov, the day it is used. It adds to `CONTINUATION_2026-11-21.md`: sections 1-4 and 6-9 of that file still hold; its section 5 (the sprints) is done and is replaced by this file. CLAUDE.md in the folder is still the 31 Oct text.

Standing instruction (owner): the lead session reasons, decides, reviews and writes the tables; execution goes to sub-agents dispatched with `model="claude-opus-5-5"`; one reviewer per board at most. Nothing is uploaded or POSTed by the agent. No run is locked before the owner has decided.

## 1. Where things stand
- **S1 is done.** Report: `agent_run/runC/S1_DECISION_TABLES_2026-11-22.md` (four tables, what was run, deviations). Read it first.
- Site, 21 Nov 10:53 UTC: deadline, contract, quota and the whole agent leaderboard unchanged since 09:30 UTC. Ours 179.54, agent rank 32 of 56. Sixth 201.20, tenth 198.36, fifteenth 191.46.
- The prompt's "Since the hand-off" line was unfilled. Assumed: no organisers' reply, no T3 biology call (O2), nothing else changed.

## 2. Sprint results in one line each
- **T3 delay template: not supported.** All 9 per-state shift builds and all 3 state-matched blends fall below wt_identity on headline, MMD and variogram on K1 and K1b; severity at the floor. One composition blend (30 % of cells) just passes the pre-set bars. Two files exist: conservative `df72a2adb760ec4b` (30 %), bold `4e7bf6eeff14737a` (50 %, outside the bars). The replica cannot test the beta-catenin direction.
- **T3, new reading of the frozen bet.** The task page calls the test effect diffuse and warns that copying a knockout's delta gets the direction wrong. Shot 1 shows that pattern (severity 73, DES 52, DCS 55). This lowers the case for K-2B (`c9fa65c5fe12f53f`). K-2A (`2452e72418379d1d`) remains the measured +1.
- **T1 composition: adoption rule failed.** Best rule +0.65 +/- 0.32 on the depth replica (+1.15 on B2), threshold +1.5. Oracle composition is worth +11 and +16, but no trend rule finds it. T1-DN (`f454057edf138945`) stands; rebuilt bit-identically.
- **Heart: six gated files, no scores possible.** E9.5 x2.0 (`68c3eff7c0891e2b` kit copy; `b2f5c4a41f9f07e8` same content) and four E10.5 heart-only files: strict x1.65 `29d5275cb9eb1c4f`, strict x2.0 `aa9e4541214e5ac6`, inclusive x1.65 `5b475f969d403176`, inclusive x2.0 `2a6bfdc2555bb3ca`. All on hold until the organisers reply (cut-off Tue 24 Nov evening IST). Released heart stages are whole dissections (cardiac types 28-40 % of cells), so heart-only assumes an isolated-heart target.
- Embryo: no work; E-RM (`c979f9e8f3074c4c`) stays.

## 3. Owner decisions now open
1. **O2** — is developmental delay a defensible prior for beta-catenin loss at E8.75? Needed before a delay file may be chosen.
2. **O5** — one file per board:
   - T3: K-2A (measured +1) | K-2B (frozen bet, weakened) | delay conservative | delay bold | hold.
   - T1: T1-DN | hold.
   - Embryo: E-RM | hold.
   - Heart: hold now; decide after the organisers' reply (O6).
3. Framework and model-string text for the website (draft in `method_summary_DRAFT_2026-11-22.md`).

## 4. What S2 (prompts v18, lock, locked run C, one reviewer per board) needs from the choices
- Plan: run C rebuilds **every** chosen file, so one set of evidence (trajectory, prompts, harness) covers all uploads and records its own framework and model strings. Run B's trajectory does not record the model of the locking agent.
- T1-DN and E-RM: rebuild as in v17; expected sha256 unchanged.
- K-2B: as in v17; expected `c9fa65c5fe12f53f`.
- K-2A: `lanes.t3_delta.apply_delta_frac(wt=data_t2/E8.75, delta = mean pan-tissue component of KO_1 and KO_2, m 3, frac 0.3, n 7000, seed 0)`. A rebuild gives `80323188bc36cfa6`, not the frozen `2452e72418379d1d`: same X, obs, var, coordinates and scores, but the frozen file's build metadata records m 0.0. Register the rebuild's sha.
- Delay file: the construction is not in any harness lane. Code: `runC/sprints/T3/build.py` and `sprint_common.py` (uniform 7,000-cell WT E8.75 subsample `default_rng(0)`; mask `default_rng(1).random(n) < frac`; donors drawn from all 23,710 WT E8.5 cells with `default_rng(2)` without replacement; coordinates verbatim; obs celltype of a replaced cell = the donor's state). It must be added to harness v18 as a lane before the lock (coordinate with task C1), and the lock must reproduce the sha256 above.
- Heart, only if allowed: builder `runC/sprints/heart/heart_prep.py` (own script, `build_H` conventions, scaling about the centroid of the restricted set). File (a) is `build_H(donor=data_t2/E9.5, scale 2.0, n 20000, seed 0)` as in v17.
- Configuration: `run_config_v17.yaml` has `deadline_utc 2026-12-02` and a 48-hour no-POST window; v18 needs `2026-11-26T12:00:00Z`. Fill `agent_framework` and `agent_model`.
- Method summary: start from `method_summary_DRAFT_2026-11-22.md`; delete the paragraphs that do not apply.

## 5. Sandbox facts learned in S1 (add to section 8 of the 21 Nov file)
- Workspace shadow that works (env `sc`):
  `SRC=".../agent_run"; mkdir ar_ws && cd ar_ws; symlink every entry of $SRC except harness_v16, cache_v15, harness_v17, harness_v18, harness_v17.zip, docs_p3; cp -R harness_v16 and docs_p3; mkdir cache_v15 and copy scores, anchors, boards, anchors_ext into it, symlink the rest.` Run from `ar_ws/harness_v16` with `PYTHONPATH=$PWD NUMBA_CACHE_DIR=$PWD/../.numba PYTHONDONTWRITEBYTECODE=1`.
- The sandbox sets `PYTHONSAFEPATH=1`: without `PYTHONPATH` the local modules are not found (the harness then suggests installing `board_client`; do not).
- `validate_submission.py` writes a contract snapshot into `docs_p3`: it must be a real copy, not a symlink.
- T1 boards resolve `E8.5_RNA.h5ad` and `E9.5_RNA.h5ad` under the parent of the shadow: add symlinks to them in the workspace root.
- `scorer.score_file` returns `headline_published` (boards with published anchors) and `headline_local`, not `mean`.
- Folder saves: markdown, CSV, .h5ad and .py went in without an approval card. JSON is refused.
- Tool calls can be stopped with "safety check could not run, so it needs the user's approval". Do not re-issue the same work another way; go on with what does not depend on it and raise it with the owner. Say this in every sub-agent brief: in S1 one sub-agent split held calls into smaller ones, which was not correct.
- A sprint sub-agent takes 1 h 40 min to 2 h. Results do not echo the model string. Tell sub-agents which files to save and not to save intermediate builds: the T1 sub-agent saved 46 replica builds (6.39 GB) as project artifacts; they can be deleted.
- Do not list or open `harness_v17` or `harness_v18` (the lead listed the names in `harness_v18` once in S1; nothing was opened).

## 6. Dashboard
Saving the S1 report marks S1 done. No other line of `dashboard/vec_tasks.csv` was changed. O2, O3 and O4 are still `todo` there.
**Next tasks: O2 (your T3 biology call, due tonight) and then O5 (pick one file per board, due Sun 22 Nov 23:30 IST).** C1 (Claude Code, harness v18) runs in parallel. After O5 and C1: S2 with `dashboard/prompts/S2.md`.

## 7. Save log (this session)
Saved into `agent_run/runC/sprints/` with sha256 checked after the save:
- `heart/`: SPRINT_heart_prep_REPORT.md, E105_marker_check.csv, heart_prep.py, and the four files T2_heart_E12.5_fromE10.5heart_{strict,inclusive}_s{1.65,2.00}_n20000.h5ad.
- `T3/`: SPRINT_T3_delay_REPORT.md, T3_delay_conservative_blendB_f0.3_mNA.h5ad, T3_delay_bold_blendB_f0.5_mNA.h5ad, T3_delay_grid.csv, T3_delay_seedspread.csv, severity_detail.csv, build.py, diag.py, repro.py, score.py, sev_detail.py, sprint_common.py.
- `T1/`: SPRINT_T1_composition_REPORT.md, T1_composition_grid.csv, T1_composition_summary.csv, T1_composition_distances.csv, family_table_B1depth_s7.csv, T1DN_family_composition_lead.csv, grid.py, stepA.py, summarise.py, t1comp.py.
Not in the folder (JSON, refused by the folder save; they are Claude Science artifacts of the sub-agents): gate_fileA.json, gate_fileB.json, heart_prep_results.json, and the T3 diag.json and repro.json.
Saved into `agent_run/runC/`: method_summary_DRAFT_2026-11-22.md, this file, and S1_DECISION_TABLES_2026-11-22.md (last). The chat message that closes the session confirms these three.
