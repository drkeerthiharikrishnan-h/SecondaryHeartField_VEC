## Pass-4 review: T1 local population loop (read-only)

Fresh-context, read-only reviewer (brief: prompts/v4c_pass4_reviewer.md). Saved verbatim by the orchestrator.

**Verdict: PASS, with caveats.** The run finished cleanly and conforms to the pass-4 patch. My recomputation of every accept/reject decision matches the trajectory, the governance checks hold, there is no API use, and the accepted best reproduces exactly. The REPORT is missing the Human-track note, and the accepted lam=1.0 sits on the edge of its grid.

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | Progress | PASS | 19:44:36 to 20:03:33Z (19 min). `STOP: 5 generations without gain` after gen 9. REPORT_WRITTEN logged. Harness sha256 6af80ef2... is the same now as at run start. |
| 2a | >= 8 seeds | PASS | POP_SETUP `seeds [0..7]`, plus `assert len(seeds) >= 8`. |
| 2b | No duplicates | PASS | 25 POP_CANDIDATE configs, 0 duplicates, none equal to base. The `seen` cache keys on sorted JSON. |
| 2c | m grid | PASS | `[0, 0.1, 0.25, 0.4, 0.5, 1.0, 1.5]` |
| 2d | Threshold rule | PASS | `max(0.5, 2*sqrt(mean(sd^2)))` over both boards of candidate and incumbent (sd ddof=1). Accept also needs every board >= incumbent - 1. |
| 2e | Decisions agree | PASS | All 25 recomputed. Accepted: gen 2 lam 0.25 (gain +1.65 > th 1.36) and gen 4 lam 1.0 (+1.40 > 1.22, DS -0.45). Every logged `flat` and best matches. |
| 2f | Hard stop | PASS | 12 h check, "grid exhausted" branch and flat>=5 are all in code. Fired: flat=5. |
| 3 | Governance | PASS | Every manifest `kept_*` stage is <= E9.5 or >= E14.0. No `omg_pb/*.npz` or li2016 eday in (9.5, 14.0); li2016 is {8.5, 9.5}. Ladders filtered to end <= ref (8.75 MF, 8.25 DS; DS gets 0 external ladders). No E10.5/E12.5 reads. |
| 4 | No API use | PASS | No `virtualembryo`, `.secrets` or key reference in harness_v4/*.py, run_pass4.sh or logs. No HTTP imports. run_pass4.sh is local and reuses pass-3 de_search.json (byte-identical). |
| 5 | Honesty | PARTIAL | REPORT says "SELF-DERIVED test-board anchors... not leaderboard numbers". It **does not** say the operator steered passes 3 to 4, so this is Human-track in substance. That line must be added. |
| 6 | Re-score | PASS | lam=1.0, c=1, m=0, seeds 0-7: MF 58.43 ± 0.47 and DS 55.71 ± 0.59, an exact match. Fresh seeds 8-15: MF 58.47, DS 55.81, mean 57.14 (logged 57.07). |
| 7 | Passes 1-4 | INFO | Passes 1, 2 and 3 all report the base config (c=1, lam=0) at MF 53.78 / DS 54.02 with 3 seeds. Pass 4 has 8 seeds: base 54.02, then best 57.07 (+3.05; MF +4.5, DS +1.6). Passes 1-3 never had a REVIEW.md. |
| 8 | Known weaknesses | CONFIRMED | Base and within-only weights both score exactly 54.02 at lam=0 (MF 53.93 / DS 54.11), so the DE weights only act through lam. Accepted best has m=0, so comp is unused in the population. |

**lam on the grid edge, and the m trade-off.**
- **lam=1.0 is the top of the lam grid** (`[0, .1, .25, .5, 1.0]`). It was reached from incumbent 0.25 only because the search radius widened after one flat generation. lam=0.5 had been rejected in gen 3 (+1.06 < 1.29).
- **lam=1.0 is not clearly better than lam=0.5.** In the log the gap is +0.34; on fresh seeds 8-15 it is 57.14 vs 56.66 (+0.48). Both gaps are below the acceptance threshold (about 1.2).
- **The two boards disagree.** MF keeps rising with lam (0.5: 56.35, 1.0: 58.47). DS peaks near lam=0.5 (56.97, then 55.81 at 1.0). So the "best" is on the boundary for MF and past the optimum for DS. The real optimum could be lam > 1 for MF, and nothing above 1.0 was tested.
- **m > 0 at lam=1 helps MF but hurts DS badly.** MF goes 58.4, 58.8, 59.3, 60.6, 60.6, 59.8 for m = 0, 0.1, 0.25, 0.4, 0.5, 1.0. DS goes 55.7, 55.5, 51.6, 45.6, 41.1, 32.4.
  - At lam=1 the comp reweighting interacts strongly with the delta shift on DS. That suggests the m/comp signal is board-specific or mis-scaled for whole-transcriptome DS, not just noise.
  - At lam=0, m=0.25 showed the same pattern only mildly (MF +2.0, DS -0.7).
  - m=1.5 was never scored.

**Rule risks**
- No data-window or API breach found.
- Main risk is attribution: the REPORT presents this as an autonomous loop, but the operator changed the search rules between passes 3 and 4. Label it Human-track, or at least as operator-steered.
- Test-board overfitting: there are only 2 boards, both cardiac, and 27 configs were tried. The +3 gain is in-sample model selection.
- Minor: the t1_loop.py docstring still says `harness_v3`. The REPORT omits the rejected candidates and the edge caveat.

**Next steps**
1. Add an honesty line to `final_t1loop_v4/REPORT.md`: operator-steered (Human-track in substance), self-derived skills, and "lam=1.0 is the grid maximum; lam=0.5 is within noise".
2. Extend lam to `[0.5, 0.75, 1.0, 1.5, 2.0]` with per-board reporting. Choose by worst-board skill, or prefer lam=0.5 unless lam>=1 clears the threshold against lam=0.5 directly (not against an older incumbent).
3. Before using m > 0, understand why m hurts DS. Test m scaled by gene-panel size or per-board, or drop m/comp from T1 populations. Also add a third board, or a held-out seed or board split, so selection is not judged on the same 2 boards.

Re-score scratch output: /private/tmp/claude-501/vec_rescore/out.txt (reviewer used `uv --offline --frozen`; wrote nothing under agent_run).
