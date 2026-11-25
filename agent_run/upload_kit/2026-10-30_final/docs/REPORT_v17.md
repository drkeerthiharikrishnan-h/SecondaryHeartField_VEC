# REPORT v17 — P3 run B (locked), team Second Heart Field · 2026-10-30T18:05:58.815385Z

**Nothing was uploaded by this run.** Board calls made: `phase()`, `me()`, `quota()`, public `overall()`, and GETs of `panels/index.json` (one explicit snapshot plus the validator's own GET per gate). POSTs made: **0**. No `submit()` (not even `format_only`), no `evidence()`.

## 1. Preflight (P0)
| check | result |
|---|---|
| lock hashes | prompt `1f1e82d6f72f38a3…`, config `828b5afae67a94e4…`, harness_v17.zip `3beb483d4e6e4a7f…` — all equal `LOCK_HASHES_v17.json` (True); frozen-target JSON `7933a29d6c480460…` |
| phase at t = 0 | `p3` (P3 · Final test phase), accepts_submissions True |
| quota official_per_board | {"T1:test": {"used": 1, "limit": 2}, "T2:heart:test_extrap": {"used": 1, "limit": 2}, "T2:embryo:test_interp": {"used": 1, "limit": 2}, "T3:bcatenin": {"used": 1, "limit": 2}} → one shot left on every board; validation locked since 2026-10-28T16:25:51+00:00 |
| public overall() | team rank 9, total 179.54309999999998; board headlines {"T1:test": 68.5552, "T2:embryo:test_interp": 63.4151, "T2:heart:test_extrap": 48.4289, "T3:bcatenin": 55.0659} (logged only; no score enters any file) |
| contract | live GET 200 → `docs_p3/index_2026-10-30T173538Z.json` (sha `b03b6dea5f74e159…`); **0 differing fields vs `index_2026-10-29.json`** |
| input manifest | 35/35 files sha256-verified OK (`logs_v17/manifest_check.json`) |
| gate 0 | `scorer score --board R0 --pred calibration/T1_val/51.1523_R1_02.h5ad` ran (5 seeds) — scorer and caches import cleanly (`logs_v17/gate0_R0.json`) |
| environment | conda `sc`, Python 3.11.16, anndata 0.12.19, numpy 2.4.6; veckit pin 0.1.1 @ 46d41e63f42a; `logs_v17/pip_freeze.txt` |

## 2. Rebuild, gate, pre-registration (P1) and review (P2) per board
Each board was rebuilt in its own fresh Python process from `harness_v17/` with the exact `run_config_v17.yaml → shot2` call (`logs_v17/scripts/build_<board>.py`, logs `logs_v17/build_<board>.log`), then rebuilt a second time under a file-open audit hook for the review packet (`logs_v17/review_packet_<board>.json`) — both rebuilds reproduced the frozen sha256.

### T1:test — T1-DN — review **PASS**
| item | value |
|---|---|
| construction | `lanes/t1_transport.build_T1(prev=E9.5, donor=E10.5, panel=docs_p3/T1__test.genes.txt, lam=1.0, h=1.0, kappa=1.0, n_cells=5000, seed=7, depth_quantile=1.0, transport=True, depth_neutral=True)` |
| sha256 this run | `f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd` |
| sha256 frozen target | `f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd` (`out_v16/T1_test/T1_lswot_l1_h1_k1_depthneutral.h5ad`) |
| match | **True** (bit-identical); reproduced again by the traced second rebuild in the review step |
| cells × genes | 5000 × 32285 (live limits [638, 5118]) |
| gate (`validate_submission.py --board T1:test`) | **PASS** — fails []; warns [] |
| review | round 1 FAIL · round 2 PASS → final **PASS** (`final_v17/REVIEW_T1.md`) |
| pre-registration | `{"board": "T1:test", "id": "T1-DN", "file": "out_v17/T1_test/T1-DN.h5ad", "sha256": "f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd", "construction": "lanes/t1_transport.build_T1(prev=E9.5, donor=E10.5, panel=docs_p3/T1__test.genes.txt, lam=1.0, h=1.0, kappa=1.0, n_cells=5000, seed=7, depth_quantile=1.0, transport=True, depth_neutral=True)", "expected": "71-72", "falsifier": "< 69.4", "gate": "PASS", "utc": "2026-10-30T17:45:19.830657Z"}` |
| expected / falsifier | 71-72 / < 69.4 |
| delivered file | `final_v17/T1_shot2.h5ad` |
| **website fields** | Final test (P3) · task **T1** · setting **—** · mode **—** · target **—** · model **SHF-donor-transport-v17** · architecture **Real-cell donor transport with lineage-family composition and within-state change** · agent_framework `''` · agent_model `''` |
### T2:heart:test_extrap — H-2A — review **FAIL** → NOT delivered to final_v17/ (see REVIEW_T2_heart.md and §4)
| item | value |
|---|---|
| construction | `lanes/t2_heart.build_H(donor_path=data_t2/E9.5.h5ad, scale=2.0, n_cells=20000, comp_weights=None, seed=0, panel_genes=docs_p3/T2__heart__test_extrap.genes.txt)` |
| sha256 this run | `68c3eff7c0891e2b38669b5d85530f1e2c217cca532c982c357f30691eb18efc` |
| sha256 frozen target | `68c3eff7c0891e2b38669b5d85530f1e2c217cca532c982c357f30691eb18efc` (`cache_v15/t2_heart_runB/T2_heart_E12.5_fromE9.5_s2.00_n20000_seed0_v17.h5ad`) |
| match | **True** (bit-identical); reproduced again by the traced second rebuild in the review step |
| cells × genes | 20000 × 500 (live limits [1000, 34641]; scorer caps (500, 25179)) |
| gate (`validate_submission.py --board T2:heart:test_extrap`) | **WARN** — fails []; warns ["contract cells [1000, 34641] differ from the scorer's real limits [500, 25179] (observed rejection 29 Oct)"] |
| review | round 1 FAIL · round 2 FAIL · round 3 FAIL → final **FAIL** (`final_v17/REVIEW_T2_heart.md`) |
| pre-registration | `{"board": "T2:heart:test_extrap", "id": "H-2A", "file": "out_v17/T2_heart_test_extrap/H-2A.h5ad", "sha256": "68c3eff7c0891e2b38669b5d85530f1e2c217cca532c982c357f30691eb18efc", "construction": "lanes/t2_heart.build_H(donor_path=data_t2/E9.5.h5ad, scale=2.0, n_cells=20000, comp_weights=None, seed=0, panel_genes=docs_p3/T2__heart__test_extrap.genes.txt)", "expected": "52-55", "falsifier": "< 50.0", "gate": "WARN", "utc": "2026-10-30T17:45:19.831472Z"}` |
| expected / falsifier | 52-55 / < 50.0 |
| delivered file | none (rebuilt file at `out_v17/T2_heart_test_extrap/H-2A.h5ad`) |
| **website fields** | Final test (P3) · task **T2** · setting **heart** · mode **extrap** · target **—** · model **SHF-donor-transport-v17** · architecture **Real-cell donor transport with lineage-family composition and within-state change** · agent_framework `''` · agent_model `''` |
### T2:embryo:test_interp — E-RM — review **PASS**
| item | value |
|---|---|
| construction | `lanes/t2_embryo.build_E(lo=data_p3/E7.5.h5ad, hi=data_t2/E8.0.h5ad, t_frac=0.5, panel=docs_p3/T2__embryo__test_interp.genes.txt, n_cells=1000, n_half=1000, coords='hi', mix_weights=(0.8,0.2), mode='realmix', t_occ=0.4, spread=0.25, m_min=2, w_expr=0.5, seed=0, expr_pick='voxel', xy_target=None, cell_mix=(0.5,0.5))` |
| sha256 this run | `c979f9e8f3074c4c8bda32c0b2dd3ef5d80b5106b970f89b10c3a197835a3c30` |
| sha256 frozen target | `c979f9e8f3074c4c8bda32c0b2dd3ef5d80b5106b970f89b10c3a197835a3c30` (`cache_v15/t2_embryo_runB/E7.75_E-RM_n1000.h5ad`) |
| match | **True** (bit-identical); reproduced again by the traced second rebuild in the review step |
| cells × genes | 1000 × 497 (live limits [1000, 5000]) |
| gate (`validate_submission.py --board T2:embryo:test_interp`) | **PASS** — fails []; warns [] |
| review | round 1 PASS · round 2 PASS → final **PASS** (`final_v17/REVIEW_T2_embryo.md`) |
| pre-registration | `{"board": "T2:embryo:test_interp", "id": "E-RM", "file": "out_v17/T2_embryo_test_interp/E-RM.h5ad", "sha256": "c979f9e8f3074c4c8bda32c0b2dd3ef5d80b5106b970f89b10c3a197835a3c30", "construction": "lanes/t2_embryo.build_E(lo=data_p3/E7.5.h5ad, hi=data_t2/E8.0.h5ad, t_frac=0.5, panel=docs_p3/T2__embryo__test_interp.genes.txt, n_cells=1000, n_half=1000, coords='hi', mix_weights=(0.8,0.2), mode='realmix', t_occ=0.4, spread=0.25, m_min=2, w_expr=0.5, seed=0, expr_pick='voxel', xy_target=None, cell_mix=(0.5,0.5))", "expected": "65.5-74 (~71)", "falsifier": "< 63.4", "gate": "PASS", "utc": "2026-10-30T17:45:19.832018Z"}` |
| expected / falsifier | 65.5-74 (~71) / < 63.4 |
| delivered file | `final_v17/T2_embryo_shot2.h5ad` |
| **website fields** | Final test (P3) · task **T2** · setting **embryo** · mode **interp** · target **—** · model **SHF-donor-transport-v17** · architecture **Real-cell donor transport with lineage-family composition and within-state change** · agent_framework `''` · agent_model `''` |
### T3:bcatenin — K-2B — review **PASS**
| item | value |
|---|---|
| construction | `lanes/t3_delta.apply_delta_frac(wt=data_t2/E8.75.h5ad, delta=mean pan_tissue of extract_response(wt, ko_1), extract_response(wt, ko_2); delta_card=mean lineage; m=3.0, frac=0.5, n_cells=7000, seed=0)` |
| sha256 this run | `c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9` |
| sha256 frozen target | `c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9` (`cache_v15/t3_runB/T3_split_mean_50pct_m3.h5ad`) |
| match | **True** (bit-identical); reproduced again by the traced second rebuild in the review step |
| cells × genes | 7000 × 500 (live limits [1000, 7449]) |
| gate (`validate_submission.py --board T3:bcatenin`) | **PASS** — fails []; warns [] |
| review | round 1 PASS · round 2 PASS → final **PASS** (`final_v17/REVIEW_T3.md`) |
| pre-registration | `{"board": "T3:bcatenin", "id": "K-2B", "file": "out_v17/T3_bcatenin/K-2B.h5ad", "sha256": "c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9", "construction": "lanes/t3_delta.apply_delta_frac(wt=data_t2/E8.75.h5ad, delta=mean pan_tissue of extract_response(wt, ko_1), extract_response(wt, ko_2); delta_card=mean lineage; m=3.0, frac=0.5, n_cells=7000, seed=0)", "expected": "~62 if the Gata4 cardiac direction transfers, else 55.1 stands", "falsifier": "< 55.07", "gate": "PASS", "utc": "2026-10-30T17:45:19.832566Z"}` |
| expected / falsifier | ~62 if the Gata4 cardiac direction transfers, else 55.1 stands / < 55.07 |
| delivered file | `final_v17/T3_shot2.h5ad` |
| **website fields** | Final test (P3) · task **T3** · setting **—** · mode **—** · target **bcatenin** · model **SHF-donor-transport-v17** · architecture **Real-cell donor transport with lineage-family composition and within-state change** · agent_framework `''` · agent_model `''` |

## 3. Summary table
| board | id | sha256 match | gate | review | delivered |
|---|---|---|---|---|---|
| T1:test | T1-DN | True | PASS | PASS | final_v17/T1_shot2.h5ad |
| T2:heart:test_extrap | H-2A | True | WARN | FAIL | — (out_v17 only) |
| T2:embryo:test_interp | E-RM | True | PASS | PASS | final_v17/T2_embryo_shot2.h5ad |
| T3:bcatenin | K-2B | True | PASS | PASS | final_v17/T3_shot2.h5ad |

## 4. Review process and the heart FAIL
The reviewer is a fresh-context reasoning-model call per board (no conversation state), given a mechanical packet (traced inputs, obs/uns/coords/gene facts, gate JSON, generator and lane source, token grep of imported harness modules) and the checks of prompt §5; every prompt is archived in `logs_v17/review_prompts/` and inside `prompts_v17_runB.zip`.
- Round 1: T1 FAIL (reviewer miscounted the 64-hex sha as 65 characters; its R2 items self-corrected to no finding), heart FAIL (R2b: the lane docstring's pre-lock E10.5/×1.65 recommendation was taken as the specification), embryo PASS, T3 PASS.
- Round 2 (packets amended with the locked config row as authority, target stage, eligible-input list, and code-computed sha facts; files unchanged): T1 PASS, embryo PASS, T3 PASS, heart FAIL (R1: shot-1 board score used in `RUNB_REVIEW.md` to select H-2A; GATE: WARN).
- Round 3 (heart only; verbatim R1 and §5 text, 29 Oct rejection record): R2/R3/GATE/META PASS, R1 FAIL (same selection objection).
Agent assessment: rule R1 permits score-based **selection** among pre-registered candidates and forbids score-derived **computation**; the reviewer agreed that no emitted value or parameter of H-2A derives from a score (×2.0 comes from measured RMS radii of released stages and atlas volumes). The R1 objection appeared only after the round-2 addendum introduced the RUNB_REVIEW/D1 excerpts. No single round passed every heart check; rounds are not combined and re-prompting stopped after round 3. Per §5 ("A FAIL blocks delivery … no fallback build"), **H-2A is not in `final_v17/`**; it is at `out_v17/T2_heart_test_extrap/H-2A.h5ad`, bit-identical to the frozen target, gate WARN (the expected cap note; 20,000 cells inside both [1000, 34641] and (500, 25179)). The operator decides.
H-2A lineage note: `RUNB_REVIEW.md` lists H-2A as `b2f5c4a41f9f07e8`; the frozen/config sha `68c3eff7c0891e2b` is the E3 rebuild (donor path stored relative in `uns`). Verified in this run: X, obsm, obs, var identical between the two files; only `uns.t2_heart_build.donor` differs (absolute path vs `data_t2/E9.5.h5ad`).

## 5. Evidence bundles (`evidence_v17/`)
| bundle | bytes | sha256 |
|---|---|---|
| harness_v17_runB.zip (harness_v17/ code + config, no data/secrets/pycache; byte-identical to the locked harness_v17.zip) | 128973 | `3beb483d4e6e4a7fdf4a8d4a9ebe9af0635801d700ebeda9582b22dc46653158` |
| prompts_v17_runB.zip (prompt v17, run_config_v17.yaml, operator start message, LOCK_HASHES, all reviewer prompts, runB/*.md, frozen-targets JSON) | 141754 | `8faccfb0bf2cb4a3284d58e2fdf31331e01de8c80ba4853fc11dc0cb5f5ba600` |
| trajectory_v17_runB.tar.xz (all of logs_v17/) | built after this report — hash appended in §8 and in `SUBMISSION_FIELDS.json` | |
API-key leak scan of the harness zip: clean.

## 6. Deviations from the prompt
- Review sub-agents were implemented as fresh-context `host.llm` reasoning-model calls (delegation to separate agent sessions is not available in this frame); per-board parallel build sub-agents were replaced by per-board fresh Python processes. All prompts issued are archived.
- Three review rounds were run for heart (two for the other boards) because the first packets lacked context the reviewers needed; files were never changed between rounds. Final verdict = last round.
- No other deviation: no parameter changed, no alternative built, no POST, nothing deleted anywhere.

## 7. Files written by this run
`out_v17/<board>/<id>.h5ad` + `build_record.json` (4 boards) · `final_v17/T1_shot2.h5ad`, `T2_embryo_shot2.h5ad`, `T3_shot2.h5ad` · `final_v17/REVIEW_<board>.md` (4) · `final_v17/REPORT_v17.md` · `final_v17/SUBMISSION_FIELDS.json` · `final_v17/HANDOFF.md` · `evidence_v17/` (3 bundles) · `docs_p3/index_2026-10-30T173538Z.json`, `docs_p3/index_2026-10-30.json` (validator snapshot) · `logs_v17/` (trajectory.jsonl, board_calls.jsonl, preregistration.jsonl, decision_log.md, scripts/, review_prompts/, review_packet_*.json, gate_*.json, manifest_check.json, overall_snapshot.json, pip_freeze.txt, RUN_COMPLETE) · `method_summary.md` (appended section). Wall clock to this report: 31 min.

## 8. Trajectory bundle (appended after bundling)
`evidence_v17/trajectory_v17_runB.tar.xz` — 57172 bytes — sha256 `84c5698708d36f33926ce83fcf154d2787adf86ecead01d2c6de4f06adc432d8`. The tarball contains `logs_v17/` up to the `trajectory_bundle_start` line; the two later lines (bundle hash, `RUN_COMPLETE`) are in `logs_v17/trajectory.jsonl` on disk.
