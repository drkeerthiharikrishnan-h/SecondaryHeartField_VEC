# Harness — Virtual Embryo Challenge T1, Agent Team v6

Code the agent wrote and ran for this entry. Conda env `sc` (python 3.11, numpy 2.4.6, scipy 1.17.1, pandas 2.3.3, anndata 0.12.19,
scanpy 1.11.5, scikit-learn 1.9.0). Scorer: veckit commit 46d41e63f42a9aab815db20b742feeccd249cb17 (subset in veckit_src/).

| file | role |
|---|---|
| model.py | v6 four-knob generator CLI (K1 composition, K2 lambda, K3 alpha / --k3_depth, K4 kappa); runs governance/preflight.py first |
| derive_from_5646.py | applies K4 (and optional gene-mean shift) to the exact board-scored 56.46 file; builds D1/D4/D5/D6/D7 |
| t1v6.py | generator core: joint state partition, quantile displacement, emission, depth transform, pseudobulk correction |
| data6.py | loading, exact UMI-count recovery, proxy-board definitions |
| scorer6.py | cached veckit-exact de_score / de_direction / mmd_u / variogram + skill maps |
| run_boards.py, aggregate6.py | extrapolation proxy boards and aggregation |
| validate_submission6.py | file-contract gate (official veckit loader, allow_reorder=False, + assertions) |
| review_reproduce.py | reviewer re-derivation of randomly drawn logged scores |
| model_5646.py, vemodel.py | the 56.46 LS-WOT generator (reproduced bit-for-bit) |
| governance/ | preflight gate + manifest + allow/denylists |
| paths.json | local input paths (challenge data are not redistributed) |
| reproduce.sh | one-command rebuild |

D1 = `python derive_from_5646.py --kappa 0.63 --k3 none --seed 11 --out out/D1` (SHA-256 c2b4aef6…).


## v8 continuation (round 2, 2026-10-01)
| file | role |
|---|---|
| round2.py | builds TA, TB, TB15, TBc, LTB/LTB<ntop> from the D1_seed2 cells / 56.46 file; trend-preserving K3 pseudobulk targets |
| scan_k3.py | feasibility scan of absolute vs trend-preserving pseudobulk targets (out/round2/k3_scan.csv) |
| out/round2/round2_report.json | per-candidate F2, target error, forward slope, top-1% delta, sha256 |
Rebuild: `python round2.py --out out/round2` then `python round2.py --out out/round2 --only_ltb 1 --ntop 6000`.
A one-off diagnostic (diag_f2.py) was run inline and is preserved verbatim in trajectory.zip.
Provenance: round 2 was designed after a HUMAN-RELAYED board score for D1_seed2 (decision_log D06).


## v4 (prompt v11, lock-ready, 2026-10-04)
- REMOVED: diag_level.py and roundC.py. These contain a skill-map inversion and score-differencing analysis and the files built from it, which are prohibited by Rules s10. They are preserved only in the development-session harness v3 for transparency.
- board_client.py: all boards, phases P1-P3 (VEC_PHASE), per-task daily and per-board P3 limits, evidence-gated uploads, file input chosen per board, operator-only free-text fields. There is no inverse skill map.
- evidence.py: live trajectory log plus per-submission evidence bundles under the 200 MB/file and team caps.
- INPUT_MANIFEST_v11.json (full version ids and sha256), run_config_v11.yaml (operator template), governance/task_data_rules_v11.csv, OPERATOR_LOCK_KIT.md.

### v11.1 manual-upload mode
board_client.py is retained but NOT used; the run never contacts the scoring service. Packages are written to final/upload/ and listed in final/UPLOAD_LIST.md for the operator.
