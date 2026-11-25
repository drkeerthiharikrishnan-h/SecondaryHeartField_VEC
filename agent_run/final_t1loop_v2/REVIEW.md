# Independent reviewer report — T1 DE test-set loop (after-downloads pass)

**Verdict: PASS**

Reviewer: automated scheduled task (fresh context, read-only). Date: 2026-10-26.

| # | Check | Result | Evidence |
|---|-------|--------|----------|
| 1 | Progress | PASS | after.log ends `after-downloads done 2026-10-25T18:14:13Z`; trajectory shows DE_SEARCH → POP_BASE → 5 POP_GENERATION → STOP ("5 generations without gain") → REPORT_WRITTEN. Pass 1 (overnight.log) also completed identically at 17:46:09Z. Pass 3 (composition m knob) also completed. |
| 2 | Governance | PASS | Manifest records removed cells at E9.75–E13.75 for all 6 OMG subsets and Li 2016. de Soysa: E7.75/E8.25/E9.25 WT only via gem-group mapping. Feng: E14.5/E16.5/E18.5 only. `external/omg2024/raw/` is empty. All npz eday values outside (9.5, 14.0) confirmed by script. h5ad spot-check: no window stages present. |
| 3 | Leakage | PASS | `external_ladders(ref_stage)` keeps only intervals ending ≤ ref_stage. MF board (ref 8.75) gets 16 ladders; DS board (ref 8.25) gets 0. No E10.5 or E12.5 data read anywhere in the loop. |
| 4 | Plan conformance | PASS | DE weights improve BOTH boards (MF 48→58, DS 53→57.1). Population loop stopped at 5 flat generations (threshold 2.22). Reports state "self-derived test-board anchors … not leaderboard numbers." |
| 5 | Literature priors | PASS | `literature_priors.py` contains only mechanism-level signs on states present at ≤E9.5 (EndoMT, DMP, SHF depletion, etc.) and myocyte maturation gene programmes. No stage-specific findings, no values, no publication text. |
| 6 | Upload safety | PASS | All 8 submissions_v3 and 8 submissions_t2v2 file SHA256 hashes match their preregistration.jsonl entries exactly. |
| 7 | npz/Li governance | PASS | All npz eday values outside (9.5, 14.0). Raw OMG files deleted. Li 2016 kept only e8.5/e9.5; removed e10.5 and day-10 samples. |
| 8 | Pass 1 vs Pass 2 | NO CHANGE | Identical scores: MF 53.78±0.29, DS 54.02±1.11, mean 53.9. Pass 2 added 16 external ladders (OMG + Li) for the MF board, but the best config uses clock=0.0, so the external clock signal had zero weight. External ladders were available but did not improve the population loop. These are test-board scores; comparison to the ~71.5 leaderboard bar requires the E10.5 answers (P3). |
| 9 | Pass 3 (composition m) | NO CHANGE | Pass 3 added knob `m` (composition-continuation); m stayed at 0.0 in the best config. Same governed inputs, same scores as passes 1 and 2. |

**Rule risks:** None identified. No API calls, no uploads, no window-stage data leakage.

**Next 3 steps against the plan:**
1. Obtain E10.5 answers when P3 opens (operator go required) to evaluate against the real leaderboard and calibrate test-board-to-leaderboard transfer.
2. Investigate why the clock signal (external ladders) gets zero weight — the ladders may need a different aggregation or the boards may not be sensitive to temporal direction at this resolution.
3. Re-run the composition knob m with finer grid and ≥8 seeds (the CLAUDE.md notes m=0.25 was +1.05 mean but rejected by the noise threshold; a wider seed set may resolve it).
