# HANDOFF — run B (locked v17), P3 shot 2 · team Second Heart Field · nothing was uploaded by this run

Upload manually from the website (Final test (P3)), in the order **T3 → heart → embryo → T1**, one file per board, using the fields in `SUBMISSION_FIELDS.json`
(model `SHF-donor-transport-v17`; architecture `Real-cell donor transport with lineage-family composition and within-state change`; T2 needs setting + mode, T3 needs target = bcatenin). Files that passed review are the byte copies
`final_v17/T3_shot2.h5ad` (K-2B, 7,000 cells), `final_v17/T2_embryo_shot2.h5ad` (E-RM, 1,000 cells) and `final_v17/T1_shot2.h5ad` (T1-DN, 5,000 cells); check each sha256 against
`SUBMISSION_FIELDS.json` before uploading. The heart file H-2A (`out_v17/T2_heart_test_extrap/H-2A.h5ad`, sha `68c3eff7c0891e2b…`, bit-identical to the frozen target, gate WARN = the
known contract/scorer cap note, 20,000 cells inside both limits) was **not** copied to `final_v17/` because the fresh-context reviewer returned FAIL on R1 after three rounds
(see `REVIEW_T2_heart.md` — the agent's assessment is that the objection concerns score-based *selection*, which rule R1 permits; the decision is yours). Within 10 minutes of each upload attach the
three evidence bundles from `evidence_v17/` (trajectory, prompts, harness; each < 200 MB), then poll the submission until it shows `scored` (a `rejected` record spends no quota). Each board has
exactly one official shot left (quota used 1/2 everywhere at t = 0); do not POST within 48 h of the 2 Dec 23:59 UTC deadline. Log every upload to `logs_v17/operator_submission_log.jsonl`.
