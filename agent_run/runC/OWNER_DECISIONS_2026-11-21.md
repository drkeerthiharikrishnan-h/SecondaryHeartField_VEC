# Owner decisions — Virtual Embryo Challenge P3, team Second Heart Field (Agent track)
Recorded Sat 21 Nov 2026 20:58 IST by a Claude Science session, from the owner's answers in chat. It adds to `CONTINUATION_2026-11-22.md` (section 3 "Owner decisions now open" is now answered) and feeds task S2.

**How the choices were made.** For O2 and for the T3, T1 and embryo picks the owner answered "use your best judgment". The session then took the recommendations of `S1_DECISION_TABLES_2026-11-22.md`. The other answers are the owner's own. The method summary sentence "The human captain chose which completed file to submit on each board" must be worded to match this before it is submitted (for example: the captain accepted the agent's recommendation on each board).

## Decisions

| Task | Decision | Made by | Detail |
|---|---|---|---|
| O2 | **No.** Developmental delay is not taken as the prior for beta-catenin loss at E8.75. | session, on the owner's delegation | Every delay build scored below the wild-type floor on the Gata4 stand-in (S1). The stand-in cannot test the beta-catenin direction, so this excludes a bet that was never tested directly. No delay file is eligible. |
| O5, T3 | **K-2A** | session, on the owner's delegation | Frozen file `2452e72418379d1d`; a rebuild gives `80323188bc36cfa6` (same X, obs, var, coordinates and scores; build metadata differs). Run C registers the rebuild's sha256. Measured: about +1 out-of-sample over the shot-1 recipe. Expected live about 56 (30 Oct estimate, not re-measured). |
| O5, T1 | **T1-DN** | session, on the owner's delegation | `f454057edf138945`, rebuilt bit-identically on 21 Nov. Expected live 71-72 (30 Oct estimate); live now 68.56. |
| O5, embryo | **E-RM** | session, on the owner's delegation | `c979f9e8f3074c4c`. Expected live about 71 (65.5-74, 30 Oct estimate); live now 63.42. |
| O5, heart | **Hold** until the organisers reply | owner | If they allow an E10.5 heart-only file (question 2): **strict, x 1.65**, `29d5275cb9eb1c4f`. No local score exists for any heart file. |
| O6 | **No reply yet** (21 Nov 20:58 IST) | owner | Cut-off Tue 24 Nov 20:00 IST. No reply or a no: heart keeps the first submission (live 48.43). |
| Website: model name | `SHF-donor-transport-v18` on all entries | owner | |
| Website: framework text | As drafted in `method_summary_DRAFT_2026-11-22.md` | owner | S2 checks it against what run C actually uses. The model-string field is copied from run C's trajectory; it is not guessed. |
| C2 | Claude Code on this Mac builds the upload kit | owner | After S2. |
| Stray builds | Keep the 46 intermediate replica builds (6.39 GB, Claude Science artifacts) | owner | Revisit after the upload. |
| O3 | Save the updated CLAUDE.md text in a new subfolder; keep a Claude Science continuity skill | owner | See the tracker line O3 for where the copy is. The two live `CLAUDE.md` copies (folder root and `agent_run/`) are still the 31 Oct text. |

## What this means for S2 (prompts v18, lock, locked run C)
- Run C rebuilds K-2A, T1-DN and E-RM. Heart is not built unless the organisers' written yes arrives before the lock; then strict x 1.65 with `runC/sprints/heart/heart_prep.py`.
- K-2A construction (from `CONTINUATION_2026-11-22.md` section 4): `lanes.t3_delta.apply_delta_frac(wt=data_t2/E8.75, delta = mean pan-tissue component of KO_1 and KO_2, m 3, frac 0.3, n 7000, seed 0)`. Expected sha256 `80323188bc36cfa6`.
- No delay lane is needed in harness v18.
- Method summary: keep the **[IF T3 = K-2A]** paragraph and the "not adopted" delay line; delete the K-2B and delay paragraphs; heart paragraphs follow O6.
- Run configuration v18: deadline `2026-11-26T12:00:00Z`; fill `agent_framework` and `agent_model` from what actually ran.
- Still open from the C1 report: the kit builder points at `final_v17`; harness v18 has no lock hash.

## Not done by this session
Nothing was built, scored, locked, uploaded or POSTed. The challenge site was not re-read; the standings quoted in the hand-off are from 21 Nov 10:53 UTC.
