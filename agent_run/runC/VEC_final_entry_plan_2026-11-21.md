# Virtual Embryo Challenge — final-entry plan, team Second Heart Field (Agent track)
Written Sat 21 Nov 2026 from the live site and public API (read 09:30 UTC) and the 31 Oct hand-off. Tables: `leaderboard_2026-11-21.csv` (same folder), `board_metrics_2026-11-21.csv` (same folder).

## 1. What changed on the site
- Deadline: final submissions due **25 Nov 2026 23:59 AoE = 26 Nov 12:00 UTC = 26 Nov 17:30 IST** (was 2 Dec; notice given 16 Nov). Submission, prize nomination and Agent-track evidence all close at that moment. Official evaluation starts 26 Nov; winners notified 1 Dec.
- Agent submissions are held unscored until two kinds of evidence are attached, one of them the trajectory. Framework and model string are required fields.
- Six prizes per track (1 first, 2 second, 3 third), plus one Generality Award across tracks.
- Submission contract (panels/index.json) is identical to the 30 Oct copy. Quota read: 1 of 2 official shots used on each of the four boards.

## 2. Where we stand
| | 30 Oct | 21 Nov |
|---|---|---|
| Agent teams on the board | 13 | 56 |
| Our total / agent rank | 179.54 / 9 | 179.54 / 32 |
| Agent 5th place total | 189.7 | 204.57 |
| Agent 6th place (last prize) | — | 201.20 |

Gap to 5th today: 25.0 points. 32 of the 56 agent teams posted a best score since 14 Nov, so the cut will rise further.

| board (weight in total) | ours | agent 10th-best | agent 5th-best | our largest metric gaps to the agent top-5 mean |
|---|---|---|---|---|
| T1 (1.0) | 68.6 | 74.2 | 76.1 | variogram −14.5, MMD −13.2 |
| T2 heart (0.5) | 48.4 | 54.5 | 62.5 | scale −39.2, MMD −25.6, neighbourhood −22.0 |
| T2 embryo (0.5) | 63.4 | 70.7 | 70.9 | occupancy −41.1, MMD −13.1, neighbourhood −11.0 |
| T3 (1.0) | 55.1 | 68.1 | 68.9 | severity −19.7, MMD −18.2, variogram −16.7, direction −14.6 |

Being 10th-best among agents on all four boards sums to 204.9, which is rank 4 today. No board needs a top-5 score; no board can be left behind.

## 3. What the frozen kit (v17, 30 Oct) delivers
| scenario | T1 | heart | embryo | T3 | total | agent rank on today's board |
|---|---|---|---|---|---|---|
| kit, T3 bet fails | 71.5 | 48.4 | 71.0 | 55.1 | 186.3 | 24 |
| kit, T3 bet lands | 71.5 | 48.4 | 71.0 | 62.0 | 193.2 | 15 |
| kit + heart at 55 | 71.5 | 55.0 | 71.0 | 62.0 | 196.5 | 12 |
Expected values are the 30 Oct local estimates, not new measurements. The kit alone does not reach the prize places.

## 4. Levers, in order of points at stake
1. **T3 (up to +13).** Shot 1 sits below the floor on MMD (37) and variogram (39) and well below leaders on severity (73 vs 93). The task page states the β-catenin effect is diffuse, the opposite of the Gata4 knockout, and that copying the training delta gets the direction wrong. K-2B adds a Gata4 cardiac component in Cre lineages, which runs against that statement. New candidate family: a developmental-delay / composition template built only from wild-type data (WT E8.75 moved toward WT E8.5 states, applied to a fraction of cells so the distribution stays near the floor, magnitude set for severity). Not found in any earlier report. Test on the Gata4 replicas K1/K1b for floor safety and for the metric profile; the β-catenin direction itself cannot be tested locally.
2. **Heart (up to +7 in total, half weight).** Two score-free candidates for the one shot. (a) E9.5 cells × 2.0: the baselines page publishes that the floor is copy_last, the final training stage verbatim; heart training stages are E8.25, E8.75, E9.5. Starting from the published floor is a documented choice and no longer needs the score-differencing inference that put H-2A on hold. Earlier estimate 52–55. (b) E10.5 validation cells cropped to the heart region, with the same growth scale: the E10.5 file is a wider dissection (29 % pharyngeal mesoderm), so a crop is a biological preprocessing step. Untested here, and the local heart replica is invalid for E10.5→E12.5, so (b) is an unvalidated bet. Ask the organisers before using either (rules section 10 invites this).
3. **T1 (up to +3 over the kit).** The gap is distribution (MMD weight 0.30, variogram 0.20), not gene-level change. Candidate: lineage-composition extrapolation on top of T1-DN (which cell types grow or appear between E10.5 and E12.5, from the E8.5→E9.5→E10.5 trend). Validate on the exact E10.5 replica, where the local scorer matches the board within ±0.75. Adopt only at ≥ +1.5.
4. **Embryo (0 further).** Keep E-RM (≈ 71, range 65.5–74). It is already at the agent 10th-best level.

## 5. Schedule (IST)
| when | what |
|---|---|
| Sat 21 evening | Owner decisions (section 6). E-mail the organisers on the heart question. Start three pre-lock sprints in parallel: T3 delay template, heart candidates, T1 composition. |
| Sun 22 | Sprint reports and one decision table per board. Owner picks one file per board. |
| Mon 23 | Prompts v18, configuration lock, locked run C by a fresh-context agent (rebuilds the chosen files, writes trajectory, prompts, harness). Independent reviewer per board. |
| Tue 24 | Kit rebuild `--tag 2026-11-25`, format gates, contract diff, quota read. Owner review. |
| Wed 25 morning | Owner uploads T3 → embryo → T1 → heart, evidence attached at once. Verify each shows `scored`. |
| Wed 25 – Thu 26 noon | Prize nomination (incl. Generality Award statement), method summary final. Hard stop 26 Nov 17:30 IST. |
Fallback on any board whose sprint does not validate: upload the frozen v17 file, whose evidence already exists.

## 6. Decisions for the owner
1. T3: replace the K-2B cardiac bet with a wild-type developmental-delay template if it passes the replica checks, yes or no. This is a judgement on β-catenin biology.
2. Heart: lift the hold and spend the shot on (a) or (b), subject to the organisers' answer.
3. Go for the three sprints and a new locked run, or upload the frozen kit as it is.

## 7. Honest outlook
With the kit only: about 186–193 (rank 24 to 15 today). With the sprints, if T3 and heart both land: about 200–205, which is at the prize boundary today and probably below it by the deadline. A top-5 finish needs every board to land and the cut to stay near 205; I rate that as unlikely, and top 10–15 as the realistic target. These ranges are estimates from earlier local replicas and today's board, not measurements of new files.
