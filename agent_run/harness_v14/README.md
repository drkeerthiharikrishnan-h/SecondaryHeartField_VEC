# Virtual Embryo Challenge T1, Agent Team (Track 2), prompt v9 run bundle (2026-10-02)

**Mode: no-credential path (prompt v9 Section 0).** `VEC_BOARD` was absent at start. No board loop ran, and nothing was sent to virtualembryo.ai. Sections 2-5 (governance, acquisition, learning, validation) ran in full. Round A (4 uploads + 1 skipped control) is built and pre-registered in `board_probe_log.json` for a future agent run with the credential.

## Final files
| file | recipe | rule |
|---|---|---|
| submission_E10.5.h5ad (sha 2fe7f16f…) | D1_seed2: 56.46 file fccf00fb + K4 κ 0.63, seed 12 (board 57.31) | no v9 file was scored; proxies decide nothing for E10.5 (decision_log V05) |
| submission_E12.5.h5ad (sha 1d3c191a…) | LS-WOT λ 1, a 2.19; priors β 0.4 + Feng E14.5 endpoint 0.24; **M1** φ 0.69 (Feng+Wang consensus); **M3** ρ 0.02 × 3 emergent states; κ 0.8 | prompt v9 Section 7 (decision_log V06) |

## Round A (pre-registered, not submitted)
A2 = M1 φ 0.2 (all); A3 = M1 φ 0.1; A4 = M1 φ 0.2 (CM only); A5 = M3 ρ 0.02. BASE is skipped because R1 is already scored. Files: `A*_submission_E10.5.h5ad`; hashes and update rules are in `board_probe_log.json` rounds[3].

## One-command reproduction
`bash reproduce_v9.sh` from the unzipped harness. It needs conda env `sc` (python 3.11, numpy 2.4, scipy 1.17, pandas 2.3, anndata 0.12, scanpy 1.11, scikit-learn 1.9) and the input paths in `paths.json`. The steps are: governance registration → harmonised Wang subset → cross-platform check → M2/M3/M4 proxies → round A → E12.5 (+ sensitivity) → validation, provenance, scripted review.

## Contents
- **Code:** `late.py` (M1 harmonised lfc + consensus, M3 seeding, emission with the dQ_late term), `late_data.py`, `roundA.py`, `e12_v9.py` (knobs `--phi --rho --comp_frac --kappa`), `m2_proxy.py`, `m3_proxy.py`, `m4_proxy.py`, `xplat_check.py`, `build_wang_subset.py`, `provenance_v9.py`, `review_reproduce_v9.py`, `board_client.py`; plus the v6-v8 harness.
- **Governance:** `governance/` (manifest, allow/deny lists, `gov_v9.py`, `preflight.py`), `rules_matrix.csv`, `DATA_SOURCES.md`.
- **Logs:** `decision_log.md` (V00-V06), `methods_report.md`, `reviewer_findings.md`, `state_table.csv`, `format_validation.json`.
- **Bundles:** `trajectory.zip`, `prompts.zip`, `harness.zip`.

Challenge data: credit **Dr Qingquan Zhang and Dr Neil Chi (UCSD)**; matrices are not redistributed. External data:
- Feng et al. 2022 (GSE193346)
- Wang et al. 2026 Cardiovasc Res 10.1093/cvr/cvaf264 (GSE294340)
- Imaz-Rosshandler et al. 2024 Development 10.1242/dev.201867
- Chen et al. 2022 Cell 10.1016/j.cell.2022.04.003 (MOSTA; downloaded, not read)
