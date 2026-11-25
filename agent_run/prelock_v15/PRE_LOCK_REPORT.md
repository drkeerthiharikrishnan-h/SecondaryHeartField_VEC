# PRE-LOCK REPORT — Virtual Embryo Challenge P3, team Second Heart Field (Agent track), 28–29 Oct 2026

## 1. What exists now
| piece | location | status |
|---|---|---|
| Exact local scorer (pinned veckit 0.1.1 / 46d41e63, anchors, 10 % + half emulation, cache) | `harness_v16/scorer.py` | Gate 0 passed: T1 13/13 within ±0.75 (no bias); T2 heart extrap ±0.45; heart interp / embryo +0.4..1.6; T3 +1.1 constant |
| Format gate from the live contract | `harness_v16/validate_submission.py` | all 16 candidate files PASS their test-board contracts (7 T1, 1 T2 heart, 4 T2 embryo, 4 T3) |
| Board client (phase, quota, format-only probe, submit, evidence, poll) | `harness_v16/board_client.py` | GET endpoints verified; no POST has been made from any dev session |
| Calibration set | `calibration/` (29 files with board scores) | done |
| Lane generators | `harness_v16/lanes/{t1_transport,t2_heart,t2_embryo,t3_delta}.py` | each rebuilds its candidates deterministically |
| Candidate files | `prelock_v15/t1_candidates/` (7), `cache_v15/t2_heart/` (1), `prelock_v15/t2_embryo/E7.75/` (4), `prelock_v15/t3_candidates/` (4) | gated |
| Locked package | `prompts_v16/virtual_embryo_prompt_v16.md`, `prompts_v16/run_config_v16.yaml`, `prompts_v16/00_operator_start_message_v16.txt`, `harness_v16.zip`, `harness_v16/INPUT_MANIFEST_v16.json` | ready; sha256 prefixes: zip 0f281cb02c8389e6, prompt 1bd2b6d57d1e9fe0, config 696acf4ae98b1c9e |

## 2. What was measured (exact replicas, 5 seeds)
| board | base | best validated mechanism | gain | expected shot 1 on the test board |
|---|---|---|---|---|
| T1 (B1 structural replica) | E9.5 verbatim 58.7 | LS-WOT within-type transport λ 1 (+3.7); depth matching (+4.4 thinning / +6.6 selection) | +3.7 taken; depth held | 71–74 (E10.5-copy ≈ 69.4 on the live board) |
| T2 heart (exact H1) | E10.5 verbatim 49.9 | isotropic coordinate scale (oracle +4.2) | s = 1.65 → +2..4 | 52–54 |
| T2 embryo (exact E1) | plain real cells 56.4 | deterministic occupancy set, truth-half cell count, 80:20 bracket mixture | +1.7 on E1; +6..13 dice skill | 66–74 (bimodal on occupancy) |
| T3 (exact K1) | wt_identity 48.5 | Gata4-independent pan-tissue component of the Gata4 response applied to WT cells | +16 (both directions) | 62–68 if the β-catenin embryos share the KO-slide component; ≈ 47 if not |
Sum of expected shot-1 values: ≈ 71 + (53 + 70)/2 + 64 ≈ **196** (Agent #1 on 28 Oct was 183.3).

## 3. Decisions encoded in the prompt and why
- **T1 shot 1 takes no depth bet** (κ 1, native E10.5 depth): thinning when unneeded costs −2.4..−7.0, not thinning when needed −4.4; the contract
  suggests E12.5 may be deeper (≈ 12.8k cells, constant library totals). Shot 2 moves depth by donor selection in the direction CSS indicates.
- **T2 heart: composition untouched** (not floor-safe on H1/H2); scale 1.65 sits between the geometric midpoint of the honest window (1.62) and the measured last step (1.74); the atlas figures that frame the window are unverified; only `scale_log_ratio` moves.
- **T2 embryo: exactly 1,000 cells** (min_cells, assumed truth half) and a 20 % bracket hedge; occupancy branch decided by shot 1.
- **T3: pan-tissue component only** for shot 1; the lineage-split template is withheld (Gata4-specific). Generic cross-KO delta refuted (ρ −0.14).
- **External late anchors not used** in this run: the within-platform continuation already carries the validated T1 gain; platform correction for
  Drop-seq / sci-RNA anchors could not be validated on B1 in time. Left for run B.

## 4. Deviations from the approved plan
- Lane groundwork sub-agents were refused by the model's content-safety filter three times (T1 ×2, T3 ×1, mixed ×1) at benign points; T1 and T3
  were completed directly in the main session with the user's consent. Their plan steps therefore remain unmarked in the tracker.
- T1 B3 (bracket replica) and the external-anchor matching code were not built (see above).
- Calibration set is 29 files, not 56: 27 pre-v14 T1 board rows have no file on disk.

## 5. How to launch run A (the Agent-track lock)
1. Do not edit anything under `harness_v16/`, `prompts_v16/` after this point; if you do, re-zip and record the new sha256 — that is a new lock.
2. Start a **fresh session** with exactly the text of `prompts_v16/00_operator_start_message_v16.txt`; the agent reads the prompt and config itself.
3. Do not read its intermediate output until `logs_v16/RUN_COMPLETE` exists (Rules §9). Then read `final_v16/REPORT_v16.md`, decide on run B.
4. Run B (shot 2) gets a new prompt written from run A's transfer-gap table; lock ≥ 48 h before 2 Dec 23:59 UTC.
