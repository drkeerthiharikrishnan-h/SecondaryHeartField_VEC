# Calibration set report (Gate 0 inputs) — track: Calibration set

Date 28 Oct 2026. Code: `AR/harness_v15/calibration_set.py` (run log `AR/calibration/run_log.txt`). Outputs: `AR/calibration/board_scores.json`, `AR/calibration/MANIFEST.md`, `AR/calibration/<board>/` symlink directories, `AR/calibration/file_hashes.json` (sha cache).
Every number below is printed by that script or by the check commands recorded in this report. Rules in PRELOCK_CONTEXT.md were followed: nothing was POSTed, no `raw/` or external file was opened, no held-out data was touched, nothing under `submissions*/`, `out_v14/`, `final_v14/`, `logs*/` was modified; writes went only to `AR/harness_v15/`, `AR/calibration/`, `AR/prelock_v15/`.

## 1. Headline result

- Files hashed (sha256 + byte size): **68** (4.18 GB total). Board records considered: **58** = 42 T1:val rows in `logs_v14/board_t1_records.json` + 16 scored T2/T3 candidates in `logs_t2/state.json`, `logs_t3/state.json`.
- Record x file match rows: **34** (confidence counts: exact-bytes = 2, exact-bytes+name = 13, exact-sha256 = 19).
- **Distinct calibration points (unique sha256 with a board headline): 29** — T1:val: 13, T2:embryo:val_interp: 2, T2:heart:val_extrap: 3, T2:heart:val_interp: 3, T3:gata4: 8.
- T1 board rows with **no file on disk: 27** of 42 (all T2/T3 scored candidates have their file).
- Hashed files with **no board score: 35** (built or pending, never submitted; or superseded builds).

**Against the brief's expectation (~30-40 T1, 8-16 T2, 8-16 T3):** T1 falls short at 13 distinct files, because 27 of the 42 T1 board rows are Sept 9 - Oct 3 submissions whose files do not exist anywhere under ROOT (a size scan of all 111 `*.h5ad` files under ROOT, `raw/` excluded, found no file with those byte sizes). The `submissions_v3/R1_01..08` files named in PRELOCK_CONTEXT.md as "Sept-Oct round" were in fact never submitted (`logs_v3/state.json`: all 8 `pending`, no sub_id; their sha256 appear only in `logs_v3/format_checks_all.json` / `review_v3_all.json`), so they carry no board score. T2 = 8 and T3 = 8 sit at the bottom of the expected range: round-2 builds (`submissions_t2v2`, `submissions_t3r2`, 16 files) were never submitted (`status=built`, no SUBMIT events in their trajectories).

## 2. Calibration points per board

### T1:val (13 files)

| headline | file (rel. to AR) | sha256[:12] | bytes | submission id | scored_at | per-metric skills | metric source | match |
|---|---|---|---|---|---|---|---|---|
| 57.6485 | `final_v14/best_T1_E10.5.h5ad` | 0746105bf375 | 126070752 | 69c77e4c | 2026-10-04T14:49:12+00:00 | de_score 47.4785, de_direction 59.4239, mmd_u 57.352, variogram 68.5865 | logs_v14/board_R1_detail.json | exact-sha256 |
| 57.3612 | `out_v14/S2_tilt_nofix.h5ad` | 5aa3ede510cd | 125983120 | 4bf1ac01 | 2026-10-26T16:32:41+00:00 | de_score 47.6791, de_direction 59.4328, mmd_u 56.6251, variogram 67.9785 | logs_v14/trajectory.jsonl | exact-bytes+name |
| 56.3387 | `submissions/R1_08.h5ad` | 1a98c484f180 | 142995885 | ad9d3a37 | 2026-10-25T13:08:37+00:00 | de_score 45.9351, de_direction 57.3284, mmd_u 60.7563, variogram 61.4796 | evidence_t2/transcripts (board GET reply, 25 Oct) | exact-bytes+name |
| 56.1952 | `out_v14/S1_tfix.h5ad` | c1e40b255cd3 | 126496736 | de194a61 | 2026-10-26T12:17:13+00:00 | de_score 44.6649, de_direction 59.4462, mmd_u 54.8029, variogram 68.633 | logs_v14/trajectory.jsonl | exact-bytes+name |
| 55.3396 | `submissions/R1_04.h5ad` | b57915b85638 | 127234477 | 85bd868a | 2026-10-25T13:07:00+00:00 | de_score 44.2261, de_direction 56.9688, mmd_u 56.6736, variogram 65.1939 | logs/trajectory.jsonl | exact-bytes+name |
| 55.0631 | `submissions/R1_07.h5ad` | b5d2cde126fc | 142416093 | 023738f1 | 2026-10-25T13:08:24+00:00 | de_score 45.6576, de_direction 58.4264, mmd_u 57.8148, variogram 58.4884 | evidence_t2/transcripts (board GET reply, 25 Oct) | exact-bytes+name |
| 54.3283 | `submissions/R1_03.h5ad` | 1e7c8c72e64a | 141120237 | c0cdaf91 | 2026-10-25T13:06:41+00:00 | de_score 44.9305, de_direction 56.5691, mmd_u 55.9047, variogram 60.9099 | logs/trajectory.jsonl | exact-bytes+name |
| 53.6423 | `submissions/R1_01.h5ad` | 9995a0465aaf | 144871853 | cff97d7e | 2026-10-25T13:05:20+00:00 | de_score 44.4001, de_direction 56.7356, mmd_u 55.7597, variogram 58.1524 | logs/trajectory.jsonl | exact-bytes+name |
| 52.7766 | `submissions/R1_06.h5ad` | eed2333839e0 | 146501069 | ebccbd6a | 2026-10-25T13:07:34+00:00 | de_score 44.2261, de_direction 55.7626, mmd_u 54.0029, variogram 57.8929 | evidence_t2/transcripts (board GET reply, 25 Oct) | exact-bytes+name |
| 51.4255 | `submissions/R1_05.h5ad` | 5c90210fe1cd | 162329005 | 127e0e03 | 2026-10-25T13:07:02+00:00 | de_score 44.9305, de_direction 55.6213, mmd_u 54.3609, variogram 49.8965 | logs/trajectory.jsonl | exact-bytes+name |
| 51.1523 | `submissions/R1_02.h5ad` | 00cfe7cb3e7b | 149826253 | 7f6c01f6 | 2026-10-25T13:06:04+00:00 | de_score 43.0475, de_direction 54.5348, mmd_u 53.2686, variogram 53.8805 | logs/trajectory.jsonl | exact-bytes+name |
| 50.4391 | `uploads_ready/T1_hedge_E10.5.h5ad` | 91607e179537 | 137325120 | ea227771 | 2026-10-26T11:12:59+00:00 | — | — | exact-bytes+name |
| 48.985 | `uploads_ready/T1_primary_E10.5.h5ad` | 03a9ca1318d7 | 138734144 | 631178e9 | 2026-10-26T11:09:15+00:00 | — | — | exact-bytes+name |

### T2:embryo:val_interp (2 files)

| headline | file (rel. to AR) | sha256[:12] | bytes | submission id | scored_at | per-metric skills | metric source | match |
|---|---|---|---|---|---|---|---|---|
| 58.9629 | `submissions_t2/EI2.h5ad` | 48b30fa60d41 | 1358587 | 2f340a4d | 2026-10-25T13:56:28+00:00 | de_score 55.207, de_direction 66.6401, mmd_u 61.0024, variogram 55.7994, d2_shape 48.7847, occupancy_dice 29.9366, scale_log_ratio 91.9365, neighborhood_mmd 59.121 | logs_t2/state.json | exact-sha256 |
| 54.4216 | `submissions_t2/EI1.h5ad` | b33959dfc9c5 | 315644 | 1a06a70c | 2026-10-25T13:56:27+00:00 | de_score 48.1817, de_direction 63.0232, mmd_u 51.7341, variogram 52.7687, d2_shape 50.4304, occupancy_dice 54.2403, scale_log_ratio 91.9365, neighborhood_mmd 47.5767 | logs_t2/state.json | exact-sha256 |

### T2:heart:val_extrap (3 files)

| headline | file (rel. to AR) | sha256[:12] | bytes | submission id | scored_at | per-metric skills | metric source | match |
|---|---|---|---|---|---|---|---|---|
| 53.2825 | `submissions_t2/HX3.h5ad` | 6a19547fa826 | 1909918 | 600e9287 | 2026-10-25T13:55:23+00:00 | de_score 51.1817, de_direction 50.6048, mmd_u 49.0271, variogram 53.105, d2_shape 47.2422, occupancy_dice 52.41, scale_log_ratio 81.0071, neighborhood_mmd 51.3587 | logs_t2/state.json | exact-sha256 |
| 52.9399 | `submissions_t2/HX2.h5ad` | c1e0aaa20201 | 1909918 | 8e5e168b | 2026-10-25T13:55:22+00:00 | de_score 51.1817, de_direction 50.6048, mmd_u 49.0271, variogram 53.105, d2_shape 47.2422, occupancy_dice 52.41, scale_log_ratio 76.8958, neighborhood_mmd 51.3587 | logs_t2/state.json | exact-sha256 |
| 52.6931 | `submissions_t2/HX1.h5ad` | a51f98976a50 | 2034846 | 33229bca | 2026-10-25T13:55:21+00:00 | de_score 50.0, de_direction 50.0, mmd_u 51.0976, variogram 50.7993, d2_shape 47.2422, occupancy_dice 52.41, scale_log_ratio 76.8958, neighborhood_mmd 50.9449 | logs_t2/state.json | exact-sha256 |

### T2:heart:val_interp (3 files)

| headline | file (rel. to AR) | sha256[:12] | bytes | submission id | scored_at | per-metric skills | metric source | match |
|---|---|---|---|---|---|---|---|---|
| 55.439 | `submissions_t2/HI2.h5ad` | f59a5dec1b98 | 2963560 | 6a2ccad4 | 2026-10-25T13:55:55+00:00 | de_score 53.3899, de_direction 58.6902, mmd_u 52.6553, variogram 52.2102, d2_shape 48.5881, occupancy_dice 54.3524, scale_log_ratio 82.5078, neighborhood_mmd 51.4225 | logs_t2/state.json | exact-sha256 |
| 50.7271 | `submissions_t2/HI1.h5ad` | 2948e023d5ee | 1232623 | 127514b0 | 2026-10-25T13:55:54+00:00 | de_score 62.3771, de_direction 69.5371, mmd_u 39.8353, variogram 41.2908, d2_shape 28.6343, occupancy_dice 57.4958, scale_log_ratio 82.5078, neighborhood_mmd 45.4436 | logs_t2/state.json | exact-sha256 |
| 47.7366 | `submissions_t2/HI3.h5ad` | 93080df185fe | 1225455 | 0db932d3 | 2026-10-25T13:55:56+00:00 | de_score 62.3771, de_direction 67.675, mmd_u 35.8979, variogram 35.4482, d2_shape 28.6343, occupancy_dice 57.4958, scale_log_ratio 82.5078, neighborhood_mmd 42.4631 | logs_t2/state.json | exact-sha256 |

### T3:gata4 (8 files)

| headline | file (rel. to AR) | sha256[:12] | bytes | submission id | scored_at | per-metric skills | metric source | match |
|---|---|---|---|---|---|---|---|---|
| 48.5227 | `submissions_t3/G3.h5ad` | 26db72c1186b | 1124335 | 741f811b | 2026-10-25T15:46:20+00:00 | de_score 42.1053, de_direction 49.7391, severity_slope 50.0, mmd_u 55.482, variogram 53.7309 | logs_t3/state.json | exact-sha256 |
| 48.4089 | `submissions_t3/G4.h5ad` | 26aac5b369e9 | 1183215 | 0ea90511 | 2026-10-25T15:46:21+00:00 | de_score 43.9569, de_direction 49.1287, severity_slope 50.0, mmd_u 52.7103, variogram 51.4306 | logs_t3/state.json | exact-sha256 |
| 48.3638 | `submissions_t3/G1.h5ad` | b93051e71aea | 1164271 | a75eed90 | 2026-10-25T15:46:18+00:00 | de_score 42.5544, de_direction 49.2884, severity_slope 50.0, mmd_u 54.4211, variogram 53.0606 | logs_t3/state.json | exact-sha256 |
| 48.1527 | `submissions_t3/G6.h5ad` | efa9bc67deb4 | 1140719 | 5d4cd087 | 2026-10-25T15:46:54+00:00 | de_score 43.0112, de_direction 47.193, severity_slope 50.0, mmd_u 55.1173, variogram 54.213 | logs_t3/state.json | exact-sha256 |
| 47.9529 | `submissions_t3/G8.h5ad` | 88ef30d5ce98 | 1176303 | 6e6bee1a | 2026-10-25T15:46:55+00:00 | de_score 41.2367, de_direction 50.1165, severity_slope 50.0, mmd_u 53.0166, variogram 52.3841 | logs_t3/state.json | exact-sha256 |
| 47.9388 | `submissions_t3/G2.h5ad` | 91670c1dd9d0 | 1187823 | f9d144ca | 2026-10-25T15:46:19+00:00 | de_score 42.5544, de_direction 48.9492, severity_slope 50.0, mmd_u 52.6209, variogram 51.508 | logs_t3/state.json | exact-sha256 |
| 46.2425 | `submissions_t3/G5.h5ad` | aa9ea3ad8d39 | 1189615 | 73941db0 | 2026-10-25T15:46:22+00:00 | de_score 38.4626, de_direction 47.9218, severity_slope 50.0, mmd_u 51.7086, variogram 50.2282 | logs_t3/state.json | exact-sha256 |
| 45.9931 | `submissions_t3/G7.h5ad` | 4152f3beae37 | 1214959 | 6ce88dbc | 2026-10-25T15:46:55+00:00 | de_score 38.8353, de_direction 47.7536, severity_slope 50.0, mmd_u 50.0646, variogram 48.7041 | logs_t3/state.json | exact-sha256 |

Notes on specific rows:

- `final_v14/best_T1_E10.5.h5ad` sha256 `0746105bf375f9cf12b6c3f30aa227e64eb0d7349e42a4f74546431488bf9c69` (independently confirmed with `shasum -a 256`) equals the sha in `logs_v14/board_R1_detail.json` (submission 69c77e4c, R1.h5ad, 57.6485). `out_v14/R1/R1.h5ad` is byte-identical. Board row `R3_R1_submission_E10.5.h5ad` (b2515e65, 2 Oct, 57.6485) has the same byte size and the same headline, so it is recorded as an `exact-bytes` match to the same file; it is one calibration point, not two.
- Board row `c25_m075_k3_s0_E10.5.h5ad` (33b86e02, status `awaiting_evidence`, reject_reason `None`, headline None) is sha-identical to `uploads_ready/T1_primary_E10.5.h5ad` (631178e9, 48.985) and to `final_t1loop_v5/c25_m075_k3_s0_E10.5.h5ad`; it contributes no score and is excluded from the links.
- `final_t1loop_v5/c2_m075_phi02_k3_s0_E10.5.h5ad` is sha-identical to `uploads_ready/T1_hedge_E10.5.h5ad` (50.4391); `final_t1loop_v5/c2_m075_phi02_E10.5.h5ad` has the same byte size but a different sha (948e593f…) and is unscored.
- `out_v14/verify/S1.h5ad` has the same byte size as `out_v14/S1_tfix.h5ad` but a different sha256 (0a642a67… vs c1e40b25…); the board row `S1_tfix.h5ad` is matched by bytes+name to `out_v14/S1_tfix.h5ad` only.
- `uploads_ready/T3_gata4_E8.75.h5ad` is sha-identical to `submissions_t3/G1.h5ad` (48.3638). `uploads_ready/T2_heart_extrap_E10.5.h5ad`, `T2_heart_interp_E8.5.h5ad`, `T2_embryo_interp_E7.5.h5ad` are sha-identical to the never-submitted HX4, HI4, EI3 and therefore have **no** board score (PRELOCK_CONTEXT.md lists them among scored files; that is not supported by the logs).
- Per-metric skills: available for all 8 T2, all 8 T3 (state.json), and 11 of 13 T1 points (R1 from board_R1_detail.json; R1_01..05 from logs/trajectory.jsonl; S1, S2 from logs_v14/trajectory.jsonl; R1_06..08 from the 25 Oct board GET replies preserved in `evidence_t2/transcripts/*.jsonl`). **No per-metric record exists on disk for T1_hedge (50.4391) and T1_primary (48.985)** — searched logs*, final_t1loop*/REPORT*.md, final_v14/REPORT_v14.md, method_summary.md, prompts/virtual_embryo_prompt_v14.md and the evidence transcripts; `metrics` is null for those two.
- Section 3 of `prompts/virtual_embryo_prompt_v14.md` gives rounded per-metric skills for several Sept-Oct recipes (D1_seed2, R1 at λ 1.5, LTB6000, TA/TB/TBc/TB15 ranges, the 56.46 file, C3) — these all belong to the 27 rows without a file, so they cannot be used for calibration and were not copied into board_scores.json.

## 3. Board records with no file on disk (27)

| record filename | bytes | headline | created_at | submission id |
|---|---|---|---|---|
| roundB_D3_submission_E10.5.h5ad | 125844176 | 56.9735 | 2026-10-03 | 52e08b8b |
| roundB_D2_submission_E10.5.h5ad | 126032592 | 57.2935 | 2026-10-03 | b5e0725d |
| R1_oCT 3submission_E10.5.h5ad | 126303288 | 57.3083 | 2026-10-03 | 408ab3b7 |
| R3_R15_submission_E10.5.h5ad | 125013984 | 57.4308 | 2026-10-02 | b5712c2c |
| R2_LTB6000_submission_E10.5.h5ad | 150305848 | 50.8274 | 2026-10-02 | 9a328f98 |
| R2_TBc_submission_E10.5.h5ad | 126303288 | 56.3623 | 2026-10-02 | 074c3cfc |
| R2_TB15_submission_E10.5.h5ad | 126303288 | 55.1301 | 2026-10-02 | 17672b86 |
| R2_TA_submission_E10.5.h5ad | 126303288 | 56.3239 | 2026-10-02 | 719bad76 |
| R2_TB_submission_E10.5.h5ad | 126303288 | 56.1369 | 2026-10-02 | bb900917 |
| D1_submission_E10.5.h5ad | 126311480 | 57.1925 | 2026-10-02 | 38df96f3 |
| Oct1 submission_E12.5.h5ad | 165879448 | 53.9763 | 2026-10-01 | 790ba9ea |
| Oct1 submission_E10.5.h5ad | 126311480 | 57.1925 | 2026-10-01 | 9c7a2c48 |
| D1_seed2_submission_E10.5.h5ad | 126303288 | 57.3083 | 2026-10-01 | 79f9287c |
| Opus 5.5 Sept 25_submission_E10.5.h5ad | 126861000 | 54.6288 | 2026-09-25 | c8f5c795 |
| Sep25_E10.5.h5ad | 59268094 | 46.4657 | 2026-09-25 | 59e84a0f |
| submission_E12.5-3.h5ad | 28150088 | 47.113 | 2026-09-16 | 8cebb716 |
| submission_E10.5-3.h5ad | 105782444 | 53.8596 | 2026-09-15 | 11726b38 |
| submission_E12.5-2.h5ad | 106627648 | 56.4632 | 2026-09-15 | bb807abb |
| submission_E10.5-3.h5ad | 105782444 | 53.8596 | 2026-09-15 | 6c078823 |
| submission_E10.5.h5ad | 54398769 | 47.0215 | 2026-09-10 | 64163ce2 |
| submission_E10.5.h5ad | 54398769 | 47.0215 | 2026-09-10 | 08496908 |
| submission_E10.5.h5ad | 54398769 | 47.0215 | 2026-09-10 | a6402fa4 |
| submission_E12.5.h5ad | 335987018 | 48.6502 | 2026-09-10 | 390d77a6 |
| submission_E10.5.h5ad | 334811944 | 48.3281 | 2026-09-10 | d65b01a2 |
| submission_E10.5.h5ad | 210196564 | None | 2026-09-09 | a51db256 |
| submission_E10.5-2.h5ad | 158793120 | 50.5608 | 2026-09-09 | a5d0edec |
| submission_E10.5.h5ad | 539885505 | None | 2026-09-09 | bed77426 |

All 27 predate the v14 harness (9 Sept - 3 Oct). Two of them have headline None (never scored). Nothing in the logs records their sha256, so even if a copy were found it could only be matched by byte size.

## 4. Files hashed that have no board score (35)

| file | bytes | sha256[:12] | why |
|---|---|---|---|
| `final_t1loop_v5/c2_m075_phi02_E10.5.h5ad` | 137325120 | 948e593f427a | no board record with this sha256 or byte size |
| `final_v4/draft_E12.5.h5ad` | 114130269 | 884dd773b5c3 | no board record with this sha256 or byte size |
| `out_v14/S2_tilt_tfix.h5ad` | 126409104 | cd30b6b6f0b5 | no board record with this sha256 or byte size |
| `out_v14/S3_lam15_nofix.h5ad` | 124960176 | a6b527c3319f | no board record with this sha256 or byte size |
| `out_v14/S3_lam15_tfix.h5ad` | 125435312 | 49707fb48f27 | no board record with this sha256 or byte size |
| `out_v14/S4_kappa05_nofix.h5ad` | 110550448 | 6395b51797bc | no board record with this sha256 or byte size |
| `out_v14/S4_kappa05_tfix.h5ad` | 111164848 | c153c3059e09 | no board record with this sha256 or byte size |
| `out_v14/verify/S1.h5ad` | 126496736 | 0a642a67cb22 | no board record with this sha256 or byte size |
| `submissions_t2v2/EI3.h5ad` | 323196 | 7d45f77e8e1e | logs_t2v2/state.json status=built |
| `submissions_t2v2/EI4.h5ad` | 324220 | 7e9c1cb08be2 | logs_t2v2/state.json status=built |
| `submissions_t2v2/HI4.h5ad` | 2882664 | 80217f393cd9 | logs_t2v2/state.json status=built |
| `submissions_t2v2/HI5.h5ad` | 2804328 | 0ca73479ed3f | logs_t2v2/state.json status=built |
| `submissions_t2v2/HI6.h5ad` | 2775144 | 40772a8bcd32 | logs_t2v2/state.json status=built |
| `submissions_t2v2/HX4.h5ad` | 1909918 | e01dec51fd99 | logs_t2v2/state.json status=built |
| `submissions_t2v2/HX5.h5ad` | 1875102 | 9e4521badd8d | logs_t2v2/state.json status=built |
| `submissions_t2v2/HX6.h5ad` | 2010782 | 4db3c477a892 | logs_t2v2/state.json status=built |
| `submissions_t3r2/G10.h5ad` | 1214959 | a9af28bd97e7 | logs_t3r2/state.json status=built |
| `submissions_t3r2/G11.h5ad` | 1215471 | 0cbc726ee400 | logs_t3r2/state.json status=built |
| `submissions_t3r2/G12.h5ad` | 1213679 | 5faf09045a32 | logs_t3r2/state.json status=built |
| `submissions_t3r2/G13.h5ad` | 1214959 | 6fc293ed6b53 | logs_t3r2/state.json status=built |
| `submissions_t3r2/G14.h5ad` | 1215215 | 86bda644d649 | logs_t3r2/state.json status=built |
| `submissions_t3r2/G15.h5ad` | 1215471 | ddd96816f600 | logs_t3r2/state.json status=built |
| `submissions_t3r2/G16.h5ad` | 1215727 | 550964397046 | logs_t3r2/state.json status=built |
| `submissions_t3r2/G9.h5ad` | 1215215 | 8cca1b0a1b46 | logs_t3r2/state.json status=built |
| `submissions_v3/R1_01.h5ad` | 119958765 | 70ef013eeae3 | logs_v3/state.json status=pending (never submitted) |
| `submissions_v3/R1_02.h5ad` | 120024301 | 6c21ffac5320 | logs_v3/state.json status=pending (never submitted) |
| `submissions_v3/R1_03.h5ad` | 119942381 | 164b9d6540c5 | logs_v3/state.json status=pending (never submitted) |
| `submissions_v3/R1_04.h5ad` | 116148413 | af813755b005 | logs_v3/state.json status=pending (never submitted) |
| `submissions_v3/R1_05.h5ad` | 110933853 | 18d700c61a0f | logs_v3/state.json status=pending (never submitted) |
| `submissions_v3/R1_06.h5ad` | 122070509 | 070b69c3aa7f | logs_v3/state.json status=pending (never submitted) |
| `submissions_v3/R1_07.h5ad` | 118623469 | e3f18c736c52 | logs_v3/state.json status=pending (never submitted) |
| `submissions_v3/R1_08.h5ad` | 105008365 | 4b94e42fa0cf | logs_v3/state.json status=pending (never submitted) |
| `uploads_ready/T2_embryo_interp_E7.5.h5ad` | 323196 | 7d45f77e8e1e | logs_t2v2/state.json status=built |
| `uploads_ready/T2_heart_extrap_E10.5.h5ad` | 1909918 | e01dec51fd99 | logs_t2v2/state.json status=built |
| `uploads_ready/T2_heart_interp_E8.5.h5ad` | 2882664 | 80217f393cd9 | logs_t2v2/state.json status=built |

## 5. Calibration directory

`AR/calibration/<board>/` (board key with `:` -> `_`) holds **symlinks** named `<headline 4dp>_<original filename>` -> absolute path of the matched file; one link per distinct sha256 per board, preferring `submissions*/` > `final_v14/` > `out_v14/` > `uploads_ready/` as the link target. Link counts (verified, 0 broken): T1_val 13, T2_heart_val_extrap 3, T2_heart_val_interp 3, T2_embryo_val_interp 2, T3_gata4 8. `MANIFEST.md` lists every link with its target and match confidence, plus the unmatched tables above.

`board_scores.json` schema: `scored[]` rows carry `file_path, rel, sha256, bytes, board, headline, metrics (dict|null), metrics_source, submission_id, record_filename, local_id, config (T2/T3 generator parameters from state.json), created_at, scored_at, board_sha256, match_confidence` (`exact-sha256` / `exact-bytes+name` / `exact-bytes`; no `name-only` matches occurred). `board_records_without_file[]` and `files_without_board_score[]` are the tables of sections 3 and 4.

## 6. Implications for Gate 0

- T1:val calibration has 13 points spanning headline 48.985 - 57.6485 (11 with the four per-metric skills). The three Oct-26 points (S1, S2, hedge/primary) and the eight Oct-25 R1_0x points come from two generators; the only pre-Oct-25 point is R1 itself. Calibration of the local scorer's *level* is therefore well supported, but calibration of its *spread* over very different recipes (Sept files at 46-50) is not possible from disk.
- T2 has 3 + 3 + 2 points per board, all from one 25 Oct round (headline 47.74 - 58.96); T3 has 8 points in a narrow 45.99 - 48.52 band. A local T3 scorer can be checked for level and for rank order only within 2.5 headline points.
- Byte sizes of the Sept files (28 MB - 540 MB) show they used different gene sets / cell counts; they are not recoverable.

## 7. What was NOT done and why

- No local scoring was run (out of scope for this track; Gate 0 scoring is the scorer-service track's job using these links).
- The 27 missing T1 files were not searched outside ROOT (no grant beyond the two host folders; `raw/` directories were excluded from the size scan by rule).
- No board GET was issued to fill in per-metric skills for T1_hedge / T1_primary or sha256 for the 27 missing rows; the brief restricted this track to on-disk records. A later track may GET `/challenge/submissions/{id}` for ids ea227771db02489abd3bbe889f497c57 and 631178e9d0dd4be5bea2d7b75fa10d9a if per-metric values are needed.
- Files were not copied; symlinks only (as instructed). Nothing in the 16 round-2 T2/T3 builds or the 8 `submissions_v3` files was linked, since they have no board score.
- Deviations from the brief's file list: five extra paths were hashed because a ROOT-wide size scan showed their byte size equals a board row (`out_v14/R1/R1.h5ad`, `out_v14/verify/S1.h5ad`, three `final_t1loop_v5/*` files); they added no new calibration point. No input was subsampled or capped.
