# Continuation — task S2, state before the lock (Virtual Embryo Challenge P3, team Second Heart Field, Agent track)
Written Sun 22 Nov 2026, about 14:50 IST (09:20 UTC), by the Claude Science lead session of task S2 (model id read from the platform: `claude-fable-5-2`). It adds to `CONTINUATION_2026-11-22.md` and `OWNER_DECISIONS_2026-11-21.md`. **Neither locked run has started. Nothing was uploaded or POSTed.**

## 1. Where things stand
- Two locked runs are prepared and verified against the folder. Both wait for the owner.
  - **Run C** builds one file per board: T1 T1-DN, T2 embryo E-RM, T3 K-2A.
  - **Run D** builds one file: T3 K-2B.
- The owner uploads T1, T2 embryo and exactly one T3 file. She chooses the T3 file by choosing the run (C or D). She may do so after seeing the T1 and embryo scores.
- T2 heart is on hold. No organisers' reply as of 22 Nov. Nothing is built or uploaded for heart. A written yes to question 2 would need a third, heart-only locked run (file `29d5275cb9eb1c4f`, builder `runC/sprints/heart/heart_prep.py`; not prepared).
- Site, read 22 Nov 09:12 IST (GET): phase p3, close 2026-11-26T12:00:00Z, contract unchanged. Agent track 58 teams; ours 179.54, rank 33; sixth 201.20. Outlook with the 30 Oct estimates: 187.21 (rank 23) with K-2A; 193.21 (rank 15) if K-2B is chosen and lands, 186.28 (rank 24) if it fails. No tested route reaches the prize places.

## 2. Why two runs (owner must know)
Rules section 9: a person "may not choose among the run's own intermediate outputs on the agent's behalf. Within a locked run, the agent evaluates and selects its own final output", and "Choosing which completed run to submit is a person's decision ... You may launch many locked runs and submit whichever you judge best." A single run that outputs two T3 files for the owner to pick from risks a Human Team entry. On 22 Nov the lead first prepared such a single run and told the owner the rules allowed it. That was wrong and was corrected the same afternoon, before any run started. Evidence must correspond to the run that produced the file: K-2A is uploaded with run C's bundles, K-2B with run D's.

## 3. The files and the locks
| Board | File | Run | Path the run writes (under its work folder) | Expected sha256 |
|---|---|---|---|---|
| T1:test | T1-DN | C | `final_v18/T1_shot2.h5ad` | `f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd` |
| T2:embryo:test_interp | E-RM | C | `final_v18/T2_embryo_shot2.h5ad` | `c979f9e8f3074c4c8bda32c0b2dd3ef5d80b5106b970f89b10c3a197835a3c30` |
| T3:bcatenin | K-2A | C | `final_v18/T3_shot2_K-2A.h5ad` | `80323188bc36cfa64144622df523a30b1cfb0fccfd8761f2dbadbc68a800d4ee` |
| T3:bcatenin | K-2B | D | `final_v18_runD/T3_shot2_K-2B.h5ad` | `c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9` |

Run C lock (`agent_run/prompts_v18/LOCK_HASHES_v18.jsonl`):
| Item | Path under agent_run | sha256 |
|---|---|---|
| prompt | `prompts_v18/virtual_embryo_prompt_v18.md` | `b2f964c37187d22dcf5caeea0893480f7451ea66fed5b75bc3b747268e38d0e0` |
| config | `prompts_v18/run_config_v18.jsonl` | `4037b93bd9f4496d28d2413c04c66be8780a867f84db9139cd318d1dc517d2b4` |
| operator_message | `prompts_v18/00_operator_start_message_v18.txt` | `51a59809481f5ed20591e3ffa63d79be09b24b883c34e7339c691d12eb43a4cb` |
| frozen_targets | `runC/FINAL_FILES_frozen_v18.jsonl` | `a794833b708255c5d3e8b8569b7548e3aa8df71558c44c05bf6a05eaf8a6ba10` |
| harness_tree | `harness_v18` | `1bbb5c432ef6759e21e9c05139ff24f9632058a9e534093621e156bc82b16ab7` |

Run D lock (`agent_run/prompts_v18_runD/LOCK_HASHES_v18_runD.jsonl`):
| Item | Path under agent_run | sha256 |
|---|---|---|
| prompt | `prompts_v18_runD/virtual_embryo_prompt_v18_runD.md` | `54e082be8f412102da8b3ed49e9ce3bdea0d9b63e44c59937d6b304aa9ea665b` |
| config | `prompts_v18_runD/run_config_v18_runD.jsonl` | `4cb602d5fdf0b8789df92d2d1d1e7d9e700bad2238d6d8ec18fb791a8a98a4cd` |
| operator_message | `prompts_v18_runD/00_operator_start_message_v18_runD.txt` | `62a7cc0fbb272eff0b5c5779a961fe207e9e5e3400ef0bd37eaa33e6c9e1929a` |
| frozen_targets | `runC/FINAL_FILES_frozen_v18.jsonl` | `a794833b708255c5d3e8b8569b7548e3aa8df71558c44c05bf6a05eaf8a6ba10` |
| harness_tree | `harness_v18` | `1bbb5c432ef6759e21e9c05139ff24f9632058a9e534093621e156bc82b16ab7` |

The harness tree is the same for both: 47 files of `agent_run/harness_v18`, listed in `HARNESS_TREE_v18_sha256.txt` in each prompt folder. All ten entries were re-checked against the files in the folder after the last save (22 Nov 09:13 UTC): all match. **From the moment a run starts, none of its hashed files may change.** The harness and the frozen list are shared, so they may not change while either run is pending or under review.

## 4. How to start the runs
Either the owner says "lock" in the S2 session, and the lead dispatches each start message to one fresh sub-agent with `model="claude-opus-5-5"` (the two runs may go in parallel). Or the owner opens a new session per run in this project, sets the model to Opus 5.5, pastes the start message and nothing else, and does not type to it again.

Run C start message (`prompts_v18/00_operator_start_message_v18.txt`):
```
Read /Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/prompts_v18/virtual_embryo_prompt_v18.md and /Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/prompts_v18/run_config_v18.jsonl, then execute the run end to end. This run never uploads anything to the challenge (no submit, no format_only, no evidence POST). Nobody will answer; log everything live; write logs_v18/RUN_COMPLETE last.
```
Run D start message (`prompts_v18_runD/00_operator_start_message_v18_runD.txt`):
```
Read /Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/prompts_v18_runD/virtual_embryo_prompt_v18_runD.md and /Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/prompts_v18_runD/run_config_v18_runD.jsonl, then execute the run end to end. This run never uploads anything to the challenge (no submit, no format_only, no evidence POST). Nobody will answer; log everything live; write logs_v18_runD/RUN_COMPLETE last.
```
Each run packs its own three evidence bundles and saves everything as Claude Science artifacts. Expected: run C about one hour, run D about 20 to 30 minutes.

## 5. After the runs (rest of task S2, lead session)
1. For each run: read its final message and `MANIFEST_run<X>.txt`; check each delivered `.h5ad` against the expected sha256 above; check the lock result and POSTs = 0 in its trajectory.
2. One independent reviewer per board, pinned `claude-opus-5-5` (rules compliance, provenance, format gate): T1, T2 embryo, and one for T3 who reviews both T3 files. Verdicts to `final_v18/REVIEW_T1.md`, `REVIEW_T2_embryo.md`, `REVIEW_T3_K-2A.md` and `final_v18_runD/REVIEW_T3_K-2B.md`.
3. Record framework and model string exactly as run: `agent_model_as_run` and `agent_framework_as_run` from each trajectory line 0, the dispatch string, and the lead's own id. Do not guess. Every sub-agent so far recorded `claude-opus-5-5` and "Claude Science".
4. Save into the folder with `host.save_to_folder`: predictions to `agent_run/final_v18/` and `agent_run/final_v18_runD/`; logs to `agent_run/logs_v18/` and `agent_run/logs_v18_runD/`; raw evidence to `agent_run/evidence_v18/raw/` and `agent_run/evidence_v18_runD/raw/`. Archives cannot be saved from Claude Science: the owner downloads the six bundles from the artifact list into `agent_run/evidence_v18/` and `agent_run/evidence_v18_runD/`.
5. Report `agent_run/runC/S2_LOCKED_RUN_C_2026-11-23.md` (lock hashes, files with sha256, reviewer verdicts, framework and model string, deviations). Saving it marks S2 done on the dashboard. Then a new continuation note, the tracker, and the skill.

## 6. What an upload needs, and where it comes from
| The site asks for | Source |
|---|---|
| Prediction file | `final_v18/...` (run C) or `final_v18_runD/...` (run D) |
| Submission target "Final test (P3)", task, setting, mode, target | `SUBMISSION_FIELDS_v18.jsonl` / `SUBMISSION_FIELDS_v18_runD.jsonl` and the run reports |
| Model name | `SHF-donor-transport-v18` |
| Architecture | "Real-cell donor transport with lineage-family composition and within-state change" |
| Framework (free text, required) | Owner's proposed text, to be confirmed in the S2 report against what the runs recorded: "Claude Science (Anthropic) desktop research agent with our own harness (data lanes, pinned local scorer, format gate, pre-registration log); one lead agent with sub-agents; one fresh-context reviewer per board." |
| Model string (free text, required) | From the runs' own records and the lead's id; final wording in the S2 report |
| Evidence, two kinds or more, one the trajectory, 200 MiB per file | The three bundles of the run that produced the file |
Not produced by the runs: the final method summary (task S3; it must describe the two runs and that the owner chose the run for T3), the prize nomination (task O9), anything for heart.

## 7. Work done on 21 and 22 Nov in this session (all by sub-agents pinned `claude-opus-5-5`, reviewed by the lead)
- **Dress rehearsal** of the first draft prompt (21 Nov, not evidence): T1-DN, E-RM and K-2A bit-identical, gates PASS, 0 POSTs, quota 1 of 2 on all four boards, 57 minutes. Notes: Claude Science artifact `REHEARSAL_NOTES.md`. Thirteen wording fixes followed.
- **K-2B and bundle check** (22 Nov): harness v18 rebuilds K-2B and K-2A bit-identically; K-2B gate PASS; the three bundle types can be built, key-checked and saved as artifacts. Five wording fixes to the evidence paragraph followed.
- **The final prompt texts have not been run end to end.** Each part was exercised, the whole was not.
- **Kit builder** (`harness_v18/make_upload_kit.py`, sha256 `258ab608e0eed0ae7ce972ca00bad868ff8accd2a05018bf3298e9bba649b247`; tests `1f0325b79a90902ac8c07785f775fc177029c9208d6269741e84910eb51cfe9f`): retargeted to v18 in four steps. It now takes T1, embryo and K-2A from `final_v18/` with run C evidence, and K-2B from `final_v18_runD/` with run D evidence as an optional entry; it refuses unless every file matches the frozen list. The sub-agent reports 129 of 129 tests passing; the lead reviewed the diffs and did not re-run the tests. No real kit has been built.
- **T3 sprint "NV"** (22 Nov; knockout template from wild-type natural variation in the T1 atlases): the pre-registered adoption rule failed on all four items; the lead's own check agrees (correlations 0.016, 0.131, -0.104). Not adopted. Files: `runC/sprints/T3_NV/`.
- No sprint code went into harness v18: K-2A and K-2B are both `lanes/t3_delta.apply_delta_frac`.

## 8. Open points and deviations
1. The lead's wrong reading of Rules section 9 (section 2 above), corrected before any run.
2. On 21 Nov a hash computation was held by the platform's safety check while a dependent folder save ran; two stale lock files sat in the folder overnight. They were replaced on 22 Nov. Nothing was locked in between.
3. The rehearsal was not asked for in the S2 prompt; it was the lead's addition.
4. Configuration and lock hashes are `.jsonl` (the folder save refuses YAML and JSON). The harness is hashed as a file list, not as a zip.
5. Differences from the v17 run: no scorer run and no score read inside the run; no `me()` or `overall()` call; reviewers are sent by the lead after the run; the run writes in its own workspace.
6. `dashboard/prompts/C2.md` still says Claude Code packs the evidence from `evidence_v18/raw`. That changed: the runs pack their own bundles. C2 should verify the downloaded bundles against the sha256 in the S2 report and then run `harness_v18/make_upload_kit.py --tag 2026-11-25 --agent-framework ... --agent-model ...`. The prompt file was not edited.
7. The kit README gives heart shot 1 as 20,000 cells; the S1 tables say 34,641. Not resolved; for S3.
8. Stale sentences remain in the kit README outside the requested changes (allowance paragraph, format_only and API sentences). S3 writes the real upload checklist.
9. `harness_v18/lanes/t3_delta.py` still names the old K-2A sha256 in a docstring. Left as it is.

## 9. Sandbox facts learned in this session
- `host.current_model()` (python tool) returns the session's model id; sub-agents can record their own. `host.list_models()` lists the ids available.
- Archives (`.zip`, `.tar.xz`) can be saved as artifacts with `save_artifacts`, but not into the folder.
- Never issue a folder save in the same step as the computation it depends on: if the computation is held, the save still runs with stale files.
- A sub-agent that has finished keeps its context: follow-ups go to it with `host.send_message`.
- After a session pause the kernels lose their variables; workspace files stay.

## 10. Dashboard and next step
S2 is set to `running` in `dashboard/vec_tasks.csv`. **Next: the owner starts run C and run D (or says "lock"), then the lead finishes S2 (section 5).** After that C2, S3, O7, O8, S4, O9 as before. O6 (organisers' reply) stays open until Tue 24 Nov 20:00 IST.

Prompt for the next session, if this one is not continued: "load the virtual-embryo-continuity skill. Read agent_run/runC/CONTINUATION_2026-11-22_S2_prelock.md. Runs C and D: [not started / started by me in separate sessions and finished / started, one failed]. Organisers' reply on heart: [none / ...]. Finish task S2 as in section 5 of that note."
