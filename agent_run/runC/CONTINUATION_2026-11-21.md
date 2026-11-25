# Continuation — Virtual Embryo Challenge P3, team Second Heart Field (Agent track)
Written Sat 21 Nov 2026 ~16:30 IST by the Claude Science session that re-read the site. Supersedes `runB/CONTINUATION_2026-10-29.md` and CLAUDE.md sections 2, 6 and 8 where they conflict. Everything else in CLAUDE.md (rules with the owner, paths, the frozen v17 files, findings per board) still holds.

**CLAUDE.md in the folder is still the 31 Oct text.** The agent cannot save a file of that name into the folder. An updated copy (newest-state block and the model rule in section 0) was handed to the owner as a Claude Science artifact on 21 Nov; until she copies it in, this file is the newest state.

**Standing instruction (owner, 21 Nov 2026):** Fable 5.2 is the advisor: the lead session reasons, decides, reviews sub-agent reports and writes the decision tables. Execution runs in sub-agents pinned to Opus 5.5 (`model="claude-opus-5-5"`).

## 1. Facts read from the live site on 21 Nov 2026 (09:30 UTC)
- **Deadline moved forward:** final submissions due 25 Nov 2026 23:59 AoE = 26 Nov 12:00 UTC = 26 Nov 17:30 IST (`/challenge/phase`: `scheduled_close_at 2026-11-26T12:00:00Z`). Submission, prize nomination and Agent evidence all close then. Notice was given 16 Nov. Evaluation starts 26 Nov; winners notified 1 Dec; NeurIPS 12 Dec. **The owner uploads on 25 Nov; 26 Nov is buffer only.**
- Rules (site text, sections 9, 10, 13, 14): an Agent submission is held unscored until two kinds of evidence are attached, one of them the trajectory; framework and model string are required free-text fields; six prizes per track (1 first, 2 second, 3 third); one Generality Award across tracks, judged on the method summary, following final standing among eligible entries; overall = T1 + mean(T2 heart, T2 embryo) + T3; the board keeps a team's best score per board.
- Quota (GET with the team key): `official_per_board` used 1 of 2 on T1:test, T2:heart:test_extrap, T2:embryo:test_interp, T3:bcatenin. `validation_locked: true` since 28 Oct.
- Contract `https://virtualembryo.ai/challenge/panels/index.json` is identical to `docs_p3/index_2026-10-30T173538Z.json`.
- Baselines page: the floor is `copy_last` = the final training stage verbatim (T1, T2) and `wt_identity` (T3), defined as 50. Heart training stages: E8.25, E8.75, E9.5; heart validation E8.5, E10.5; heart test E12.5.
- Perturbation task page: the hidden test gene's effect is "diffuse", the opposite of the training knockout; copying the training knockout's delta "gets the direction wrong".

## 2. Standing (agent track, 56 teams; was 13 on 30 Oct)
Ours: T1 68.56 · heart 48.43 · embryo 63.42 · T3 55.07 = **179.54, agent rank 32 of 56**. Agent 1st 217.43, 3rd 204.92, 5th 204.57, 6th (last prize) 201.20, 10th 198.36. 32 of the 56 agent teams have a best score dated 14 Nov or later, so the cut is still moving.

| board (weight) | ours | agent 10th-best | agent 5th-best | our gaps to the agent top-5 mean |
|---|---|---|---|---|
| T1 (1.0) | 68.6 | 74.2 | 76.1 | variogram -14.5, MMD -13.2, DES -6.9, DCS -6.9 |
| T2 heart (0.5) | 48.4 | 54.5 | 62.5 | scale -39.2, MMD -25.6, neighbourhood -22.0, variogram -20.2 |
| T2 embryo (0.5) | 63.4 | 70.7 | 70.9 | occupancy -41.1, MMD -13.1, neighbourhood -11.0 |
| T3 (1.0) | 55.1 | 68.1 | 68.9 | severity -19.7, MMD -18.2, variogram -16.7, direction -14.6, DES -10.9 |

10th-best on every board sums to 204.9 (rank 4 on the 21 Nov board). Headline weights fitted exactly from the board rows: T1 = 0.25 DES + 0.25 DCS + 0.30 MMD + 0.20 variogram; T3 = 0.30 DES + 0.25 DCS + 0.25 severity + 0.12 MMD + 0.08 variogram. T2 is four groups at 25 % each (site text) and is not linear in the eight metrics.

Frozen kit v17 on the 21 Nov board (30 Oct local estimates, not new measurements): T3 bet fails 186.3 (rank 24); T3 bet lands 193.2 (rank 15); plus heart at 55: 196.5 (rank 12). **The kit alone does not reach the prize places. Honest outlook given to the owner: a top-5 finish is unlikely; top 10-15 is the realistic target.**

Files (copies in this folder): `VEC_final_entry_plan_2026-11-21.md`, `leaderboard_2026-11-21.csv` (287 teams), `board_metrics_2026-11-21.csv` (per-metric skills of every entry on the four boards).

## 3. Heart: e-mail sent, shot on hold
- The owner sent the e-mail to virtual.embryo.moonshot@gmail.com on 21 Nov (her word; not seen by the agent). Question 1: may we submit released E9.5 heart cells with an isotropic growth scale derived only from released stages, given the published floor definition, with the earlier score-comparison history disclosed. Question 2: may we submit the E10.5 validation cells restricted to the heart region with the same scale.
- **Cut-off for a reply: Tue 24 Nov evening IST. No reply or a no: heart stays on hold (shot 1, 48.43, stands).**
- Caveat found by the reviewer on 21 Nov: a participant entry named `copy_last` (team Brahma, human track) scored 46.73 on the heart board (DES 36.5, DCS 51.4, MMD 49.4, variogram 49.5, d2 48.6, occupancy 44.4, scale 49.7, neighbourhood 47.9). We do not know what that file contains. It weakens the 30 Oct statement "floor 50 guaranteed" for an E9.5 copy and the 52-55 estimate for E9.5 x 2.0. Not re-estimated. Do not build anything from that row (Rules section 10).

## 4. Owner decisions: taken and open
- Taken 21 Nov: upload everything on 25 Nov; e-mail sent; work continues in a new session; lead session on Fable 5.2 for reasoning and decisions, sub-agents on Opus 5.5 (`model="claude-opus-5-5"`).
- Open 1 (T3 biology call): is developmental delay a defensible prior for beta-catenin loss at E8.75 in a heart-focused 500-gene panel? If not, which phenotype instead. Provenance to keep honest: the idea surfaced while reading public model names on the T3 board (one entry is described as an E8.5-E8.75 midpoint composition). It may be used only on the owner's independent biological judgement, built from wild-type data alone, and the method summary must say how it was arrived at.
- Open 2 (heart): which file, if the organisers allow one.
- Open 3: one file per board after the sprint tables (Sun 22 night).

## 5. Work to start now (pre-lock, interactive; none depends on the e-mail)
Each sprint is one sub-agent (Opus 5.5). Each writes only in its own workspace, saves its report and candidate files as artifacts, and states deviations. Operator tools: `harness_v16/` (never edit `harness_v17/`). Local scorer: `harness_v16/scorer.py` `score_file(path, board, seeds=(0..4))`.

**Sprint T3 (largest lever, up to +13).** Lane `harness_v16/lanes/t3_delta.py` (`apply_delta_frac`). Replica boards K1 (WT E8.75 -> Gata4 KO_2) and K1b (-> KO_1), as in `runB/C_T3_REPORT.md`. Build a wild-type developmental-delay template from permitted data only: WT E8.75 (the T3 reference) moved toward WT E8.5 (`data_p3/E8.5.h5ad`, P2 opt-in release; check that it is heart MERFISH on the same panel). Two constructions: (i) per-state pseudobulk shift (E8.5 minus E8.75) applied to a fraction of cells; (ii) composition blend, a fraction of E8.75 cells replaced by E8.5 cells. Grid: fraction 30/50/100 %, magnitude 1/2/3. Report DES/DCS/severity/MMD/variogram and headline on K1 and K1b with 5 scorer seeds, next to wt_identity, K-2A (`2452e72418379d1d`) and K-2B (`c9fa65c5fe12f53f`). What the replica can show: MMD and variogram stay at or above about 50, severity rises. What it cannot show: whether the beta-catenin direction is right (the replica truth is Gata4). No beta-catenin mutant or phenocopy data, by any route.

**Sprint T1 (up to +3 over the kit).** Lane `harness_v16/lanes/t1_transport.py`, recipe T1-DN `build_T1(prev=E9.5, donor=E10.5, lam 1, h 1, kappa 1, depth_neutral=True)` (`f454057edf138945`). Add a lineage-composition extrapolation (cell-type proportions continued along the E8.5 -> E9.5 -> E10.5 trend, new types allowed to grow). Validate on the exact val board B2 (ref E9.5 -> target E10.5, `boards_exact_val.json`) and on the depth replica of `runB/A3_A4_depth_REPORT.md`. Adoption rule: at least +1.5 headline over the T1-DN analogue on the replica, and no metric down by more than 1. Otherwise T1-DN stands. Already rejected, do not repeat: external E14.5 anchors, deep donor pool, lambda/h sweeps.

**Sprint heart (preparation only, no shot spent).** (a) E9.5 x 2.0, 20,000 cells: exists (`cache_v15/t2_heart_runB/T2_heart_E12.5_fromE9.5_s2.00_n20000_seed0.h5ad`, kit copy `68c3eff7c0891e2b`); re-run the format gate. (b) E10.5 validation cells restricted to the heart by anatomy and marker genes only, same growth scale, within the scorer cap 500-25,179 cells; format gate. No local score exists for either (the local heart replica is invalid for E10.5 -> E12.5). Nothing built from other teams' scores.

**Housekeeping (lead).** Confirm the three frozen v17 files still pass `validate_submission.py` against the live contract; confirm `evidence_v17/` holds trajectory + prompts + harness; fill framework and model-string fields; draft the final `method_summary.md` with the Generality Award statement (one real-cell donor-transport architecture across T1/T2/T3) and the honest heart note.

Embryo: no further work. Keep E-RM (`c979f9e8f3074c4c`, about 71, range 65.5-74).

## 6. Schedule (IST)
| when | what |
|---|---|
| Sat 21 evening - Sun 22 | the three sprints; reports; one decision table per board |
| Sun 22 night | owner picks one file per board |
| Mon 23 | prompts v18 (copy `prompts_v17`, update the shot-2 rows and the frozen JSON, re-zip the harness), configuration lock, locked run C by a fresh-context agent, one reviewer per board |
| Tue 24 | kit rebuild `--tag 2026-11-25`, format gates, contract diff, quota read, owner review; evening = cut-off for the organisers' reply |
| Wed 25 | owner uploads T3 -> embryo -> T1 (-> heart only if allowed), evidence attached at once; verify each shows `scored`; prize nomination and method summary the same day |
Fallback for any board whose sprint does not pass its rule: the frozen v17 file, whose evidence already exists.

## 7. How to read the live site (GET only; nothing is ever POSTed by the agent)
- `https://kg.virtualembryo.ai/challenge/phase`; `https://api.virtualembryo.ai/challenge/overall`; per board `https://api.virtualembryo.ai/challenge/leaderboard?task=T2&split=test&board=T2:heart:test_extrap` (task and split must match the board; for T1 `task=T1&split=test&board=T1:test`; T3 `task=T3&split=test&board=T3:bcatenin`). Python's urllib gets HTTP 400 on these; curl with its default settings works.
- Quota and team: `harness_v16/board_client.py` `quota()`, `me()` (key read inside Python from `.secrets/vec_api_key`; never print it).
- Site pages are server-rendered: `/challenge`, `/challenge/rules`, `/challenge/timeline`, `/challenge/prizes`, `/challenge/baselines`, `/challenge/tasks/{temporal,spatial,perturbation}`, `/challenge/faq`.

## 8. Sandbox facts for the new session
- The Virtual Embryo folder is granted rw but is read-only to code and to edit_file. Run with outputs, caches and `NUMBA_CACHE_DIR` in the workspace; if the scorer or a lane writes its cache under `agent_run/`, point that path at the workspace or run a workspace copy of `harness_v16` (not checked on 21 Nov).
- Files go into the folder only through `host.save_to_folder` (repl). Markdown, CSV and data files save; JSON, YAML, zip, tar and shell scripts are refused. The kit builder writes JSON and a zip, and the evidence bundles are archives: expect to hand those over with `save_artifacts` for the owner to download, or have the owner run `make_upload_kit.py` in her Terminal.
- Conda env `sc` (scanpy, anndata) exists; envs `vec` and `vec-agent` (the folder's `.venv`) also exist.
- A sub-agent sees only its task text: pass files as artifacts or absolute paths under the granted folder.

## 9. Prompts and task board
The task board and every prompt live in `/Users/keerthi/Desktop/Virtual Embryo Challenge/dashboard/`: `vec_tasks.csv` (15 tasks: YOU, CS = Claude Science, CC = Claude Code) and `prompts/<id>.md`. The owner runs `watch_vec.py` in her Terminal; it rebuilds `vec_dashboard.html` every 5 minutes and notifies her. A session marks its own task done by saving its report under the name in the task's `done_file` column; other lines are changed by editing a copy of the CSV and saving it back with `replaces=`. Never edit the html.
Next sessions: **S1** (Claude Science, `prompts/S1.md`) and **C1** (Claude Code on the Mac, `prompts/C1.md`) in parallel; then O5 -> S2 -> C2 -> S3 -> O7 -> O8 -> S4, O9. `NEXT_SESSION_PROMPT_2026-11-21.md` in this folder is the same text as `prompts/S1.md`.
Assumption not confirmed by the owner: Claude Code runs locally on the Mac and can read and write the challenge folder. If it cannot, C1 and C2 are marked skipped and their work goes to S2 and to the owner's Terminal.
