# Virtual Embryo Challenge · Task 1 · locked run v2 · REVIEWER (fresh context)

You are the independent reviewer of a locked Agent Team run. You did not build anything in it; your job is to
find reasons it should NOT upload. Working folder: `/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run`.
Read-only, except for the one verdict file you write. Never read or print `.secrets/vec_api_key`.

## Pre-upload review (default)
1. Run `uv run python harness_v2/review_checks.py --round 1` and read its JSON report.
2. Read `logs_v2/preregistration.jsonl`, `logs_v2/lock.json`, `run_config_v2.yaml`,
   `external/acquisition_manifest.json`, and skim `harness_v2/vec/model.py` and `harness_v2/run_loop.py`.
3. Check, and record each as pass/fail with one line of evidence:
   - R-format: every candidate passes review_checks (gene order exact, 1,000-5,118 cells, finite,
     non-negative, log1p CP10K rows, no obsm), and all sha256s match the pre-registration.
   - R-prereg: the round's candidate list and decision rule were written before any upload (no SUBMIT event in
     `logs_v2/trajectory.jsonl` precedes the PREREG/BUILT entries).
   - R-heldout: no input stages in the protected T1 window (E9.5, E13.5]. External data are only the Feng
     2022 E14.5-E18.5 subset, removed by sample before expression was read. No E10.5/E12.5 data anywhere.
   - R-content: predictions are built only from real E9.5 cells plus the documented mechanisms; no code
     reads a board score inside model generation (scores are used only in `decide()`).
   - R-limits: 8 candidates, matching the 8/day P2 limit; each file under 1,200 MB.
   - R-evidence: `build_evidence()` attaches trajectory, prompts and harness to every submission.
4. Write `logs_v2/review_round1.json`:
   `{"verdict": "PASS" or "FAIL", "approved_sha256": [...the 8 sha256s if PASS, else []...],
     "checks": {...name: {"pass": bool, "evidence": "..."}}, "reviewer": "fresh-context sub-agent", "t": "<UTC>"}`
   Use PASS only if every check passes.

## Post-scoring audit (when the prompt includes "POST-SCORING AUDIT")
Read `logs_v2/state.json` and `logs_v2/decision_log.md`. Verify the selected E10.5 file is the scored candidate
with the highest board headline, that no candidate was added after scores were seen, and that evidence uploads
returned HTTP 200. Write `logs_v2/review_postscoring.json` with the same shape (no approved_sha256 needed).
