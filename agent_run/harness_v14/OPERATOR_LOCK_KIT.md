# Operator lock kit, prompt v11 (Virtual Embryo Challenge, Agent Team track)

Rules v2026-08-26, s9: before the configuration lock, everything is permitted. After it, nobody may read intermediate
results and steer, change the configuration, or choose among the run's intermediate outputs. A person may launch many
locked runs and submit whichever completed run they judge best.

## A. Send these questions to the organisers before locking (virtual.embryo.moonshot@gmail.com)
The Rules invite questions ("an answer given in advance is not a finding of misconduct"). Copy each written answer into
`run_config_v11.yaml -> organiser_answers` before the lock.

- **Q1 (level knob).**
  - During development we computed raw DE values from returned skill scores and compared scores across submissions. From this we inferred that abundant genes rise at E10.5, and we built a "housekeeping level" knob from that inference.
  - We understand this to fall under the s10 prohibition, so we have withdrawn those files and that reasoning. No file built from the inference was uploaded <OPERATOR: confirm, or list any that were>.
  - (a) Please confirm in writing that this development-phase analysis does not taint a later, separately locked run whose configuration excludes it.
  - (b) May such a run include a generic library-composition hyperparameter (symmetric grid, chosen by ordinary trial-and-score), or must it be excluded entirely?
  - Default until answered: excluded. Do not lock a FINAL run before (a) is answered.
- **Q2 (final phase, Task 1).** After the validation answers are released, may the Task 1 E10.5 answers be used as training input for the E12.5 test prediction? Likewise, may the Task 2 heart E10.5 answers be used for Task 2 E12.5?
- **Q3 (Feng 2022).** Feng et al. 2022 (GSE193346) labels a sample "E14" in its own metadata; CELLxGENE annotates it as Theiler stage 22. Is this sample permitted for Task 1 as >E13.5? Default until answered: excluded (Wang E14.5 used alone).
- **Q4 (cross-task, Task 2).** Is the Task 1 E8.5 scRNA release barred from Task 2, because heart E8.5 is a Task 2 held-out stage? We assume yes.
- **Q5 (free-text fields).** Can the framework and model strings be recorded once on the team or account profile? Or may the operator complete these fields on each submission without it counting as editing the entry?
- **Q6 (cross-task, final phase).** In the final phase, may each task's released validation answers be used for the other tasks, within each task's own windows? For example, Task 1 E10.5 scRNA for the Task 2 heart E12.5 test.
- **Q7 (qualitative literature).** Are qualitative, sign-level developmental facts from the literature permitted? Two examples:
  - "the epicardium spreads over the heart after E9.5" (Task 1 composition prior);
  - "Gata4-null embryos show cardia bifida and ventral foregut defects" (Task 3 composition prior).
  
  Defaults until answered: Task 1 sign-level priors used and disclosed; Task 3 knockout-phenotype priors excluded.

## B. Pre-lock checklist (manual-upload mode: no board login is needed)
1. Settings -> Domain Allowlist: add virtualembryo.ai, used only to read the public Tasks/Data/Evaluation pages.
2. Edit the four `# <-- EDIT` lines in run_config_v11.yaml:
   - evidence budget, two lines;
   - framework and model strings (or leave them empty and type them on the site).
   
   In FINAL mode, also record the released validation answers under `final_val_answers` and the organiser answers. Optionally, enter earlier runs' package scores under `dev_board_scores`.
3. Open a NEW conversation in THIS project, so the data artifacts resolve.
   - ATTACH the three files: virtual_embryo_prompt_v11.md, run_config_v11.yaml and harness_v4.zip. Do not paste the prompt text, because a pasted copy will not match the checksum.
   - Send exactly this one line: `Run the attached virtual_embryo_prompt_v11.md as a locked run, using the attached run_config_v11.yaml and harness_v4.zip.`
4. Approve only the permission requests the config lists (OpenAlex, virtualembryo.ai); they come at the start.
5. From then on, type nothing:
   - if the session stops before `logs/RUN_COMPLETE`, send exactly `RESUME <run_id>` (no other text);
   - do not read its intermediate output or comment on it.
6. After `RUN_COMPLETE`, open `final/UPLOAD_LIST.md` and, for each row in order:
   - run the site's free format check on the prediction file;
   - upload the prediction file to the listed board, unchanged;
   - attach the evidence: trajectory.tar.xz (required), prompts.zip and harness.zip;
   - fill in the form fields from FORM.txt.
   
   Do not skip, reorder or substitute packages; the run has made the choices. P2: at most 8 per task per UTC day. P3: PRIMARY then HEDGE.
7. The scores you then see may shape the NEXT run's prompt or config (pre-lock development). They must never be fed back into the run that produced them.

## C. What changed relative to the development session
- That session was pre-lock development; this is permitted.
- Files built from the score-inversion analysis (round C Hb, Hc, Hd; `diag_level.py`) are withdrawn. They are not in harness_v4. Do not upload them.
- Board scores from that session are given to the locked run only as recipe-level selection facts (Section 1 of the prompt), never as inferred target properties.
