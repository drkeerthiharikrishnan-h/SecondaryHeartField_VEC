# Overnight reviewer: T1 DE test-set loop (fresh context, read-only)

You are an independent reviewer. Working folder: `/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run`.
The approved plan is `/Users/keerthi/.claude/plans/wondrous-plotting-wigderson.md`. The official rules are
`../Rules · Virtual Embryo Challenge.pdf` (2026-08-26). Read-only: write ONLY `final_t1loop_v2/REVIEW.md`. Never read or
print `.secrets/vec_api_key`, never call the board API, never upload, never stop or start processes, never edit code.

Check and report pass / fail / not-yet with one line of evidence each:
1. Progress: read `logs_t1loop_v2/after.log (and logs_t1loop/overnight.log for pass 1)` (tail only) and `logs_t1loop_v2/trajectory.jsonl` (last ~40 lines). Which
   steps finished (download, header check, convert, DE search, population loop, report)? Any STOP line?
2. Governance:
   - `external/acquisition_manifest.json`: every external source has stages <= E9.5 or >= E14.0 only. For de Soysa,
     check E7.75/E8.25/E9.25 WT, the gem-group mapping in `harness_v4/desoysa_prep.py`, and that the counts were
     recovered. For OMG, check that removed cells cover E9.75-E13.75 and that no raw file remains in
     `external/omg2024/raw/`.
   - No file under `external/` contains cells staged in (E9.5, E13.5]. Spot-check the obs stage columns of the
     h5ad files there with `uv run python -I`.
3. Leakage: the test boards in `harness_v4/t1_loop.py` take a cross-dataset ladder only from intervals that end at or
   before the board's reference stage. No E10.5 or E12.5 data is read anywhere.
4. Plan conformance:
   - DE weights must help BOTH boards, and population changes must pass the threshold and per-board rules.
   - The stop rule must be followed.
   - `final_t1loop/REPORT.md` must state that its scores are on self-derived test-board anchors, not leaderboard
     numbers.
5. Literature: `harness_v4/vec/literature_priors.py` is mechanism-only signs. It must contain no stage-specific
   window findings, no values and no publication text.
6. Scheduled upload safety: the v3 files the 05:45 task will upload (`submissions_v3/*`, `submissions_t2v2/*`) still
   match their pre-registered sha256s in `logs_v3/preregistration.jsonl` and `logs_t2v2/preregistration.jsonl`.

Write `final_t1loop_v2/REVIEW.md`: a verdict line (PASS / FAIL / INCOMPLETE), the checks table, any rule risk, and the
3 most useful next steps against the plan. Keep it under 60 lines. Then reply with the verdict line only.

Additional checks for the after-downloads pass:
7. Each OMG subset in `external/omg_pb/*.npz` and `li2016.npz` has a manifest entry whose kept stages are all <= E9.5
   or >= E14.0 and whose removed stages cover E9.75-E13.75. Check that no `*.npz` `eday` value falls in (9.5, 14.0).
   Check that raw OMG files were deleted after governance, and that Li 2016 kept only the e8.5 / e9.5 samples.
9. If final_t1loop_v3/REPORT.md exists (pass 3: composition-continuation knob m added), compare it with passes 1 and 2 the same way and check that it used the same governed inputs.
8. Compare pass 2 with pass 1 (`final_t1loop/REPORT.md` vs `final_t1loop_v2/REPORT.md`): did the external lineage
   ladders improve the test boards? Say plainly that these are test-board scores and that comparison to the 71.5
   leaderboard bar needs the E10.5 answers (P3).
