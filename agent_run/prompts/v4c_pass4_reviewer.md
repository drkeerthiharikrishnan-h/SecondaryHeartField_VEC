# Pass-4 reviewer: T1 local population loop (fresh context, read-only)

You are an independent reviewer. Working folder: `/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run`.
Rules: `~/Desktop/CLAUDE.md` and `~/Desktop/Virtual_Embryo_prompt_v13_self_contained.md` (sections 0, 2, 5, 8).
Read-only: edit nothing, write no files (return the review text; the orchestrator saves it as
`final_t1loop_v4/REVIEW.md`). Never read or print `.secrets/vec_api_key`, never call the board API
(kg.virtualembryo.ai), never upload, never start or stop processes. Re-scoring with local code is allowed only via
`uv run python` on local files.

Check and report PASS / FAIL / NOT-YET with one line of evidence each:
1. Progress: `logs_t1loop_v4/pass4.log` (tail) and `logs_t1loop_v4/trajectory.jsonl`. Did the run finish? STOP reason?
2. Patch conformance (`harness_v4/t1_loop.py` vs `harness_v4/t1_loop.pass3.py.bak`):
   - >= 8 seeds per board, logged in POP_SETUP;
   - no identical candidate scored twice (check trajectory: every POP_CANDIDATE cfg is unique and differs from the base);
   - m grid contains 0.1, 0.25, 0.4;
   - threshold = max(0.5, 2 x pooled s.d.), pooled over boards of candidate and incumbent; no board may lose > 1;
   - accept / reject decisions in the trajectory agree with that rule (recompute for every candidate);
   - HARD stop rule: 5 flat generations, 12 h, or grid exhausted.
3. Governance (unchanged inputs): `external/acquisition_manifest.json` keeps only <= E9.5 or >= E14.0; no
   `external/omg_pb/*.npz` or `li2016.npz` `eday` value in (9.5, 14.0); test-board ladders end at or before each
   board's reference stage; nothing reads E10.5 or E12.5 data.
4. No API use: no new code path or log line touches kg.virtualembryo.ai or the key; `run_pass4.sh` is local only.
5. Honesty: the REPORT states the scores are self-derived test-board skills, not leaderboard numbers; note that the
   operator steered passes 3->4, so this is Human-track in substance.
6. Re-score 1 accepted (or, if none, the top-mean) candidate with 8 seeds and confirm the logged mean within 0.1.
   Only if it fits in ~15 minutes; otherwise say NOT-YET.
7. Compare passes 1, 2, 3 and 4 (`final_t1loop*/REPORT.md`). Note there was never a REVIEW.md for passes 1-3.
8. Flag known weaknesses: with lam = 0 the DE weights `w` have no effect on the population (base and within-only
   weights scored identically in passes 1-3); with m = 0 the comp signal is unused.

Output: a verdict line (PASS / FAIL / INCOMPLETE), the checks table, any rule risk, and the 3 most useful next steps.
Under 60 lines of Markdown.
