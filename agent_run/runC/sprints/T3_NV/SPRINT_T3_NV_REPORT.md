# Sprint T3 NV: knockout templates from wild-type natural variation (22 Nov 2026)

Team Second Heart Field, Agent track. Model as run: `claude-opus-5-5`. Harness `AR/harness_v18`, used read-only in place. Fresh score cache in the workspace. Scorer seeds 0-4 for every build, the controls included. No network; nothing uploaded; no leaderboard read. Wall time 18 min.

## Verdict

**ADOPTION RULE FAILED.** All four items fail. The NV template does not beat wt_identity on any board. The real gene ranks 14 of 21 (Gata4) and 21 of 21 (Mab21l2) among its controls. The method is not adopted; the owner's fallback pick stands.

## 1. What was run

1. A: reproduction check (wt_identity, frozen K-2A); anchors and DE caches for K1, K1b, K2 in a fresh cache.
2. B: `t3_nv.py` (pure functions); templates from the exact atlas counts (E8.5, E9.5); size factors by brentq on the realised norm; builds with `lanes.t3_delta.apply_delta_frac`.
3. C: primary plus S1-S6 for Gata4 (K1, K1b) and Mab21l2 (K2); 20 controls per gene (primary construction); all scored with 5 seeds; score-free direction statistics.
4. D: the adoption rule, item by item.
5. E: the beta-catenin candidate, built twice in separate processes; gate; description; validity scores on K1/K1b.

## 2. Reproduction check (PASS)

| file | board | headline (mean ± sd, 5 seeds) | required |
|---|---|---|---|
| wt_identity | K1 | 48.50 ± 4.59 | 48.50 ± 4.59 |
| wt_identity | K1b | 51.30 ± 3.79 | 51.30 ± 3.79 |
| K-2A_frozen | K1 | 67.66 ± 0.92 | 67.66 |
| K-2A_frozen | K1b | 67.33 ± 1.13 | 67.33 |
| wt_identity | K2 | 50.56 ± 2.49 | (not specified) |

wt_identity is `apply_delta_frac` with a zero delta and frac 0, so the expression is verbatim (asserted equal to the 7,000-cell default_rng(0) subsample). The K2 wt_identity (E9.5 WT) is built the same way.

## 3. Target norms (the only knockout-derived number in a build)

Per-KO pseudobulk shift norm (all cells, 500 genes): Gata4 KO_1 5.4555, KO_2 6.8497, Mab21l2 5.6419. Targets, borrowed from the OTHER gene: Gata4 template 5.6419 (= Mab21l2 KO); Mab21l2 template 6.1526 (= mean of the two Gata4 KOs); Ctnnb1 5.8972 (mean of the two values). Controls use the target of their real gene.

## 4. Results per gene (mean of 5 scorer seeds)

S1 = one global delta; S2 = all cells, m 1; S3 = primary scale × 0.5 / × 2; S4 = bottom/top half; S5 = Gata4 from the E9.5 atlas; S6 = own-gene entry kept.

### Gata4 (K1, K1b; skills with published anchors)

| build | K1 headline ± sd | K1 DES / DCS / sev / MMD / var | K1b headline ± sd | K1b DES / DCS / sev / MMD / var | scale | realised norm |
|---|---|---|---|---|---|---|
| Gata4_primary | 44.13 ± 0.46 | 38.3 / 51.0 / 50.0 / 42.8 / 28.3 | 47.95 ± 0.42 | 43.0 / 52.6 / 50.0 / 55.6 / 34.2 | 8.2810 | 5.6419 |
| Gata4_S1_global | 44.99 ± 0.74 | 41.5 / 51.0 / 50.0 / 41.8 / 28.4 | 49.59 ± 2.85 | 45.8 / 51.7 / 54.4 / 54.8 / 34.2 | 10.9117 | 5.6419 |
| Gata4_S2_all_m1 | 43.12 ± 0.52 | 38.5 / 51.0 / 50.0 / 41.1 / 17.2 | 46.67 ± 0.51 | 43.0 / 52.7 / 50.0 / 54.2 / 19.9 | 7.2611 | 5.6419 |
| Gata4_S3_x0.5 | 45.47 ± 0.94 | 39.0 / 51.4 / 50.0 / 47.4 / 34.1 | 50.24 ± 2.61 | 43.0 / 52.7 / 53.5 / 61.8 / 41.9 | 4.1405 | 2.8409 |
| Gata4_S3_x2 | 42.68 ± 0.50 | 38.4 / 50.6 / 50.0 / 36.0 / 21.0 | 46.03 ± 0.38 | 43.3 / 52.6 / 50.0 / 45.1 / 24.7 | 16.5620 | 11.1458 |
| Gata4_S4_half | 43.69 ± 0.61 | 37.6 / 50.2 / 50.0 / 42.5 / 28.3 | 47.45 ± 0.58 | 42.4 / 51.6 / 50.0 / 54.9 / 34.2 | 9.4103 | 5.6419 |
| Gata4_S5_E9.5atlas | 46.28 ± 0.65 | 41.6 / 54.0 / 50.0 / 45.6 / 28.8 | 48.95 ± 0.31 | 45.0 / 53.1 / 50.0 / 58.1 / 33.6 | 12.1778 | 5.6419 |
| Gata4_S6_ownkept | 44.20 ± 0.44 | 38.5 / 51.0 / 50.0 / 42.9 / 28.3 | 48.02 ± 0.40 | 43.1 / 52.7 / 50.0 / 55.7 / 34.2 | 8.2704 | 5.6419 |
| wt_identity | 48.50 ± 4.59 | 40.1 / 51.6 / 53.7 / 51.8 / 49.2 | 51.30 ± 3.79 | 41.3 / 50.6 / 53.7 / 66.3 / 60.6 | - | - |
| K-2A_frozen | 67.66 ± 0.92 | 57.4 / 68.2 / 88.8 / 61.7 / 47.2 | 67.33 ± 1.13 | 54.9 / 66.1 / 89.1 / 65.4 / 52.7 | - | - |

### Mab21l2 (K2; skills with local anchors)

| build | K2 headline ± sd | K2 DES / DCS / sev / MMD / var | scale | realised norm |
|---|---|---|---|---|
| Mab21l2_primary | 46.55 ± 0.44 | 48.7 / 49.7 / 50.0 / 38.4 / 30.5 | 9.7646 | 6.1526 |
| Mab21l2_S1_global | 46.23 ± 0.39 | 48.3 / 49.4 / 50.0 / 37.7 / 29.5 | 9.7768 | 6.1526 |
| Mab21l2_S2_all_m1 | 44.63 ± 0.42 | 48.4 / 49.7 / 50.0 / 32.8 / 15.4 | 8.5307 | 6.1526 |
| Mab21l2_S3_x0.5 | 48.07 ± 0.63 | 48.6 / 49.8 / 50.0 / 44.6 / 40.1 | 4.8823 | 3.1285 |
| Mab21l2_S3_x2 | 44.70 ± 0.36 | 48.5 / 49.6 / 50.0 / 30.3 / 20.2 | 19.5292 | 11.8721 |
| Mab21l2_S4_half | 46.68 ± 0.50 | 48.5 / 50.0 / 50.0 / 38.9 / 30.7 | 10.3802 | 6.1526 |
| Mab21l2_S6_ownkept | 46.70 ± 0.45 | 49.0 / 49.8 / 50.0 / 38.4 / 30.6 | 9.7546 | 6.1526 |
| wt_identity | 50.56 ± 2.49 | 49.4 / 50.0 / 52.6 / 50.6 / 50.0 | - | - |

No variant beats wt_identity on any board. The best Gata4 variant (S3 × 0.5) is still below wt_identity on both boards. Every larger shift loses more MMD and variogram. Severity skill is 50.0 for most builds (wt_identity 52.6-53.7), so the templates carry no usable magnitude signal either.

## 5. Negative control (primary construction, 5 seeds)

Draw: default_rng(1), from atlas genes (atlas order) whose detection rate and mean log1p(CP10K) over all atlas cells are both within ± 20 % (relative) of the target's; target excluded.

- Gata4 (atlas E8.5): target detection 0.4343, mean log 0.5703; 103 candidates; drawn: Cdc20, Col4a5, Igfbp2, Adgrl3, Plcb1, 2610307P16Rik, Col4a2, Svil, Plxna2, Dlc1, Mir99ahg, Cyba, Popdc2, Klf12, Epha4, Col2a1, Foxp2, Tsix, Slit2, Hba-x.
- Mab21l2 (atlas E9.5): target detection 0.1265, mean log 0.1078; 471 candidates; drawn: Pdpn, Hoxb3, Traf3ip1, Sepsecs, Zfp267, Wrnip1, Pgpep1, Ctsf, Ttc21b, Ifitm3, Nfatc1, Tmem218, Nxpe3, Rida, Pask, Cpt1b, Wasf3, Prkcb, Prkcz, Tspyl4.

| gene | real headline | rank of real (of 21) | controls median | min | max | mean | wt_identity |
|---|---|---|---|---|---|---|---|
| Gata4 | 46.04 | 14 | 46.70 | 43.37 | 50.78 | 46.53 | 49.90 |
| Mab21l2 | 46.55 | 21 | 49.68 | 47.13 | 61.28 | 50.56 | 50.56 |

Gata4 headline = mean of K1 and K1b. Per-control rows (all boards, all skills) are in nv_controls.csv. Gata4: 1 of 20 controls score above wt_identity (49.90): Col2a1 50.78; Mab21l2: 6 of 20 controls score above wt_identity (50.56): Ttc21b 61.28, Tmem218 57.42, Zfp267 56.74, Traf3ip1 51.48, Hoxb3 51.04, Wasf3 50.92. The real template is below wt_identity for both genes.

Construction notes: every control has at least one used state. Nfatc1 (2 cardiac / 0 other) and Cpt1b (5 / 0) have no used state in the other compartment, so their other delta is 0 (spec step 5). Depth bins skipped because the low or high group was empty: 0 for every real-gene build; 3 across controls (ctl_Mab21l2_06_Pgpep1 1, ctl_Mab21l2_12_Nxpe3 1, ctl_Mab21l2_14_Pask 1).

## 6. Direction statistics (score-free)

The realised shift is the pseudobulk of the built file minus the pseudobulk of the same WT subsample. The truth is the full-file pseudobulk of the KO minus the WT reference. DE = |true| ≥ 0.25. The 'card − other' contrast is [pb(card) − pb(WT card)] − [pb(other) − pb(WT other)], computed with the compartment sets in section 9. Two comparisons were made. The literal one compares the realised all-cell shift with the KO contrast. The matched one compares the built file's own card − other contrast with the KO contrast.

| build | board | pred | truth | n DE | Pearson all | Spearman all | Pearson DE | Spearman DE | sign-correct DE |
|---|---|---|---|---|---|---|---|---|---|
| Gata4_primary | K1 | realised_shift | ko_shift | 104 | -0.085 | -0.011 | -0.046 | -0.029 | 0.462 |
| Gata4_primary | K1 | realised_shift | ko_card_minus_other | 113 | 0.076 | 0.032 | 0.102 | 0.003 | 0.487 |
| Gata4_primary | K1 | realised_card_minus_other | ko_card_minus_other | 113 | -0.070 | 0.047 | -0.119 | 0.018 | 0.549 |
| Gata4_primary | K1b | realised_shift | ko_shift | 77 | 0.038 | 0.070 | 0.164 | 0.150 | 0.481 |
| Gata4_primary | K1b | realised_shift | ko_card_minus_other | 100 | 0.018 | 0.007 | 0.044 | -0.015 | 0.470 |
| Gata4_primary | K1b | realised_card_minus_other | ko_card_minus_other | 100 | -0.051 | 0.082 | -0.140 | -0.034 | 0.510 |
| Gata4_S1_global | K1 | realised_shift | ko_shift | 104 | -0.068 | 0.050 | -0.068 | -0.010 | 0.558 |
| Gata4_S1_global | K1 | realised_shift | ko_card_minus_other | 113 | 0.077 | 0.035 | 0.086 | -0.008 | 0.460 |
| Gata4_S1_global | K1 | realised_card_minus_other | ko_card_minus_other | 113 | 0.257 | 0.321 | 0.278 | 0.378 | 0.673 |
| Gata4_S1_global | K1b | realised_shift | ko_shift | 77 | 0.068 | 0.103 | 0.165 | 0.191 | 0.558 |
| Gata4_S1_global | K1b | realised_shift | ko_card_minus_other | 100 | 0.014 | 0.029 | 0.016 | -0.029 | 0.470 |
| Gata4_S1_global | K1b | realised_card_minus_other | ko_card_minus_other | 100 | 0.173 | 0.287 | 0.184 | 0.293 | 0.620 |
| Gata4_S2_all_m1 | K1 | realised_shift | ko_shift | 104 | -0.051 | -0.011 | -0.005 | -0.015 | 0.462 |
| Gata4_S2_all_m1 | K1 | realised_shift | ko_card_minus_other | 113 | 0.090 | 0.034 | 0.122 | 0.014 | 0.487 |
| Gata4_S2_all_m1 | K1 | realised_card_minus_other | ko_card_minus_other | 113 | -0.086 | 0.046 | -0.139 | 0.022 | 0.549 |
| Gata4_S2_all_m1 | K1b | realised_shift | ko_shift | 77 | 0.082 | 0.071 | 0.229 | 0.157 | 0.481 |
| Gata4_S2_all_m1 | K1b | realised_shift | ko_card_minus_other | 100 | 0.027 | 0.008 | 0.058 | -0.005 | 0.470 |
| Gata4_S2_all_m1 | K1b | realised_card_minus_other | ko_card_minus_other | 100 | -0.059 | 0.082 | -0.143 | -0.031 | 0.510 |
| Gata4_S3_x0.5 | K1 | realised_shift | ko_shift | 104 | -0.068 | -0.011 | -0.027 | -0.019 | 0.462 |
| Gata4_S3_x0.5 | K1 | realised_shift | ko_card_minus_other | 113 | 0.081 | 0.035 | 0.109 | 0.013 | 0.487 |
| Gata4_S3_x0.5 | K1 | realised_card_minus_other | ko_card_minus_other | 113 | -0.075 | 0.047 | -0.125 | 0.022 | 0.549 |
| Gata4_S3_x0.5 | K1b | realised_shift | ko_shift | 77 | 0.060 | 0.070 | 0.193 | 0.158 | 0.481 |
| Gata4_S3_x0.5 | K1b | realised_shift | ko_card_minus_other | 100 | 0.020 | 0.009 | 0.047 | -0.006 | 0.470 |
| Gata4_S3_x0.5 | K1b | realised_card_minus_other | ko_card_minus_other | 100 | -0.052 | 0.082 | -0.137 | -0.030 | 0.510 |
| Gata4_S3_x2 | K1 | realised_shift | ko_shift | 104 | -0.114 | -0.020 | -0.072 | -0.062 | 0.442 |
| Gata4_S3_x2 | K1 | realised_shift | ko_card_minus_other | 113 | 0.080 | 0.020 | 0.110 | -0.029 | 0.460 |
| Gata4_S3_x2 | K1 | realised_card_minus_other | ko_card_minus_other | 113 | -0.081 | 0.049 | -0.138 | 0.010 | 0.549 |
| Gata4_S3_x2 | K1b | realised_shift | ko_shift | 77 | 0.006 | 0.063 | 0.135 | 0.117 | 0.468 |
| Gata4_S3_x2 | K1b | realised_shift | ko_card_minus_other | 100 | 0.021 | -0.011 | 0.055 | -0.044 | 0.440 |
| Gata4_S3_x2 | K1b | realised_card_minus_other | ko_card_minus_other | 100 | -0.061 | 0.083 | -0.158 | -0.044 | 0.510 |
| Gata4_S4_half | K1 | realised_shift | ko_shift | 104 | -0.112 | -0.055 | -0.081 | -0.080 | 0.404 |
| Gata4_S4_half | K1 | realised_shift | ko_card_minus_other | 113 | 0.079 | 0.040 | 0.105 | 0.018 | 0.504 |
| Gata4_S4_half | K1 | realised_card_minus_other | ko_card_minus_other | 113 | -0.084 | 0.031 | -0.134 | -0.004 | 0.540 |
| Gata4_S4_half | K1b | realised_shift | ko_shift | 77 | 0.002 | 0.032 | 0.090 | 0.075 | 0.429 |
| Gata4_S4_half | K1b | realised_shift | ko_card_minus_other | 100 | 0.021 | 0.015 | 0.046 | 0.001 | 0.500 |
| Gata4_S4_half | K1b | realised_card_minus_other | ko_card_minus_other | 100 | -0.061 | 0.075 | -0.152 | -0.052 | 0.520 |
| Gata4_S5_E9.5atlas | K1 | realised_shift | ko_shift | 104 | 0.085 | 0.107 | 0.132 | 0.029 | 0.538 |
| Gata4_S5_E9.5atlas | K1 | realised_shift | ko_card_minus_other | 113 | -0.079 | -0.017 | -0.108 | -0.126 | 0.478 |
| Gata4_S5_E9.5atlas | K1 | realised_card_minus_other | ko_card_minus_other | 113 | 0.040 | 0.116 | 0.028 | 0.056 | 0.540 |
| Gata4_S5_E9.5atlas | K1b | realised_shift | ko_shift | 77 | 0.109 | 0.096 | 0.285 | 0.225 | 0.519 |
| Gata4_S5_E9.5atlas | K1b | realised_shift | ko_card_minus_other | 100 | -0.084 | 0.017 | -0.111 | -0.084 | 0.500 |
| Gata4_S5_E9.5atlas | K1b | realised_card_minus_other | ko_card_minus_other | 100 | 0.046 | 0.133 | 0.019 | 0.008 | 0.560 |
| Gata4_S6_ownkept | K1 | realised_shift | ko_shift | 104 | -0.081 | -0.008 | -0.044 | -0.023 | 0.471 |
| Gata4_S6_ownkept | K1 | realised_shift | ko_card_minus_other | 113 | 0.079 | 0.036 | 0.106 | 0.014 | 0.496 |
| Gata4_S6_ownkept | K1 | realised_card_minus_other | ko_card_minus_other | 113 | -0.066 | 0.053 | -0.114 | 0.026 | 0.558 |
| Gata4_S6_ownkept | K1b | realised_shift | ko_shift | 77 | 0.043 | 0.073 | 0.169 | 0.170 | 0.494 |
| Gata4_S6_ownkept | K1b | realised_shift | ko_card_minus_other | 100 | 0.022 | 0.011 | 0.050 | -0.002 | 0.480 |
| Gata4_S6_ownkept | K1b | realised_card_minus_other | ko_card_minus_other | 100 | -0.047 | 0.087 | -0.133 | -0.020 | 0.520 |
| Mab21l2_primary | K2 | realised_shift | ko_shift | 90 | -0.082 | -0.023 | -0.188 | -0.190 | 0.467 |
| Mab21l2_primary | K2 | realised_shift | ko_card_minus_other | 106 | -0.123 | -0.063 | -0.203 | -0.250 | 0.396 |
| Mab21l2_primary | K2 | realised_card_minus_other | ko_card_minus_other | 106 | -0.077 | -0.032 | -0.124 | -0.049 | 0.472 |
| Mab21l2_S1_global | K2 | realised_shift | ko_shift | 90 | -0.088 | -0.035 | -0.199 | -0.221 | 0.400 |
| Mab21l2_S1_global | K2 | realised_shift | ko_card_minus_other | 106 | -0.126 | -0.117 | -0.203 | -0.260 | 0.358 |
| Mab21l2_S1_global | K2 | realised_card_minus_other | ko_card_minus_other | 106 | -0.055 | 0.035 | -0.080 | 0.088 | 0.491 |
| Mab21l2_S2_all_m1 | K2 | realised_shift | ko_shift | 90 | -0.086 | -0.022 | -0.190 | -0.185 | 0.467 |
| Mab21l2_S2_all_m1 | K2 | realised_shift | ko_card_minus_other | 106 | -0.114 | -0.063 | -0.181 | -0.248 | 0.396 |
| Mab21l2_S2_all_m1 | K2 | realised_card_minus_other | ko_card_minus_other | 106 | -0.086 | -0.054 | -0.137 | -0.077 | 0.425 |
| Mab21l2_S3_x0.5 | K2 | realised_shift | ko_shift | 90 | -0.086 | -0.023 | -0.191 | -0.187 | 0.467 |
| Mab21l2_S3_x0.5 | K2 | realised_shift | ko_card_minus_other | 106 | -0.113 | -0.062 | -0.182 | -0.249 | 0.396 |
| Mab21l2_S3_x0.5 | K2 | realised_card_minus_other | ko_card_minus_other | 106 | -0.078 | -0.048 | -0.126 | -0.075 | 0.443 |
| Mab21l2_S3_x2 | K2 | realised_shift | ko_shift | 90 | -0.078 | -0.021 | -0.195 | -0.180 | 0.467 |
| Mab21l2_S3_x2 | K2 | realised_shift | ko_card_minus_other | 106 | -0.154 | -0.062 | -0.267 | -0.253 | 0.396 |
| Mab21l2_S3_x2 | K2 | realised_card_minus_other | ko_card_minus_other | 106 | -0.088 | -0.041 | -0.146 | -0.082 | 0.453 |
| Mab21l2_S4_half | K2 | realised_shift | ko_shift | 90 | -0.071 | -0.010 | -0.172 | -0.172 | 0.467 |
| Mab21l2_S4_half | K2 | realised_shift | ko_card_minus_other | 106 | -0.116 | -0.048 | -0.194 | -0.236 | 0.406 |
| Mab21l2_S4_half | K2 | realised_card_minus_other | ko_card_minus_other | 106 | -0.108 | -0.041 | -0.174 | -0.061 | 0.462 |
| Mab21l2_S6_ownkept | K2 | realised_shift | ko_shift | 90 | -0.073 | -0.019 | -0.169 | -0.161 | 0.478 |
| Mab21l2_S6_ownkept | K2 | realised_shift | ko_card_minus_other | 106 | -0.121 | -0.059 | -0.198 | -0.238 | 0.406 |
| Mab21l2_S6_ownkept | K2 | realised_card_minus_other | ko_card_minus_other | 106 | -0.076 | -0.029 | -0.123 | -0.045 | 0.481 |

Controls, realised shift vs KO shift (median [min, max] over 20):
- control_of_Gata4 K1: Pearson all 0.021 [-0.242, 0.154]; Pearson DE 0.106 [-0.267, 0.354]; sign-correct DE 0.505 [0.337, 0.625].
- control_of_Gata4 K1b: Pearson all 0.003 [-0.313, 0.201]; Pearson DE 0.074 [-0.357, 0.532]; sign-correct DE 0.506 [0.299, 0.610].
- control_of_Mab21l2 K2: Pearson all 0.112 [-0.002, 0.329]; Pearson DE 0.141 [-0.109, 0.370]; sign-correct DE 0.600 [0.433, 0.689].

Reading: the primary templates carry no direction information about their own knockout. All-gene Pearson is −0.085 (Gata4 → KO_2), +0.038 (→ KO_1) and −0.082 (Mab21l2). Sign agreement on DE genes is 0.46-0.48, which is chance level. The Gata4 values lie inside the control spread. The Mab21l2 value lies BELOW all 20 controls: control median +0.112, minimum −0.002, sign-correct DE median 0.600. So arbitrary co-variation directions of matched genes align slightly better with the Mab21l2 KO than Mab21l2's own direction does. The largest correlation for any real-gene build comes from S1's own card − other contrast against the Gata4 KO contrast (Pearson 0.257 / 0.173, Spearman 0.321 / 0.287). S1 adds the same delta in both compartments, so that contrast arises only from clipping at 0 acting differently by compartment. It does not lift S1 above wt_identity.

## 7. Adoption rule, item by item

**1. Gata4 beats wt_identity on DES and DCS on K1 and K1b, headline ≥ +3 on each: FAIL**

- K1: headline 44.13 vs 48.50 (diff -4.37, need >= +3); DES 38.32 vs 40.09 (-1.77); DCS 50.96 vs 51.58 (-0.62) -> fail
- K1b: headline 47.95 vs 51.30 (diff -3.35, need >= +3); DES 42.98 vs 41.35 (+1.63); DCS 52.62 vs 50.63 (+1.99) -> fail

**2. Mab21l2 the same on K2: FAIL**

- K2: headline 46.55 vs 50.56 (diff -4.00, need >= +3); DES 48.65 vs 49.43 (-0.77); DCS 49.68 vs 50.00 (-0.33) -> fail

**3. Specificity: real gene ranks 1st or 2nd of 21 by headline: FAIL**

- Gata4: real 46.04 ranks 14 of 21; controls median 46.70, min 43.37, max 50.78, mean 46.53 (wt_identity 49.90); controls above real: 13 -> fail
- Mab21l2: real 46.55 ranks 21 of 21; controls median 49.68, min 47.13, max 61.28, mean 50.56 (wt_identity 50.56); controls above real: 20 -> fail

**4. MMD ≥ 50 and variogram ≥ 45 on every board (primary): FAIL**

- K1: MMD 42.80 (>= 50), variogram 28.28 (>= 45) -> fail
- K1b: MMD 55.58 (>= 50), variogram 34.15 (>= 45) -> fail
- K2: MMD 38.35 (>= 50), variogram 30.46 (>= 45) -> fail

**Overall: ADOPTION RULE FAILED.** The method is not adopted; the owner's fallback pick stands. The beta-catenin file below was built as the task requires, but by the rule it is not used.

## 8. Beta-catenin candidate (built; NOT to be used, the rule failed)

- File: T3_bcatenin_NV_primary.h5ad. Primary construction for Ctnnb1, atlas E8.5, applied to AR/data_t2/E8.75.h5ad, 7,000 cells, seed 0, m 3, frac 0.3, `wt_card` = `CARD_WT`.
- sha256, build 1: `10d01b56892209ab2e8c117cea55b65e790fa47da22136d1208fbe0a0138daa0`; build 2 (separate process): `10d01b56892209ab2e8c117cea55b65e790fa47da22136d1208fbe0a0138daa0`. Identical: True.
- Gate (`validate_submission.py --board T3:bcatenin --no-fetch`): **PASS**. Cells 7000 [1000, 7449]; genes match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt); X csr_matrix float32 finite=True min=3.98e-06; coords spatial_3D(7000, 3). The contract came from the snapshot on disk, `index_live_2026-10-28.json`; no fetch was made. The gate's gene line names `T2__heart__val_extrap.genes.txt`; that file has the same sha `a9a553108e19acb6` as the T3 list.
- Size factor: target norm 5.8972; scale 23.2010. Ctnnb1 is not in the 500-gene panel, so no own-gene entry exists and S6 does not apply.
- Ctnnb1 detection in the E8.5 atlas states (cells / fraction non-zero / used / compartment):

| state | cells | detection | used | compartment |
|---|---|---|---|---|
| Foregut | 2405 | 0.911 | True | other |
| pSHF | 2192 | 0.839 | True | cardiac |
| Surface Ectoderm | 1423 | 0.876 | True | other |
| OFT/RV-CM | 1176 | 0.963 | True | cardiac |
| Endothelium | 1139 | 0.927 | True | cardiac |
| JCF | 1119 | 0.868 | True | cardiac |
| IFT-CM | 949 | 0.900 | True | cardiac |
| Paraxial Mesoderm | 934 | 0.897 | True | other |
| EXEM | 863 | 0.863 | True | other |
| aSHF | 822 | 0.923 | True | cardiac |
| Neural Tube | 773 | 0.779 | True | other |
| Pericardium | 745 | 0.836 | True | cardiac |
| AVC-CM | 598 | 0.960 | True | cardiac |
| RV-CM | 442 | 0.968 | True | cardiac |
| LV-CM | 344 | 0.971 | True | cardiac |
| SV-CM | 310 | 0.903 | True | cardiac |
| NCC | 287 | 0.958 | True | other |
| Blood | 266 | 0.515 | True | other |

All 18 states are used (Ctnnb1 is broadly expressed). The zero-count rule did not fire in any bin, and no bin was skipped.

- The 15 largest positive and 15 largest negative template entries per compartment. Values are unscaled, in atlas log1p-CP10K units (low − high); multiply by the scale for the applied delta per shifted cell, before m 3.

  - card positive: Kcnq5 +0.0591, Nppb +0.0543, Thsd4 +0.0524, Nppa +0.0509, Top2a +0.0460, Pmp22 +0.0390, Ccbe1 +0.0385, Magi1 +0.0373, Slc2a1 +0.0373, Gata4 +0.0353, Erbb4 +0.0342, Tbx5 +0.0327, Diaph3 +0.0306, Ankrd1 +0.0303, Rspo3 +0.0300
  - card negative: Map1b -0.0519, Crabp1 -0.0472, Isl1 -0.0444, H19 -0.0412, Rdx -0.0407, Dach1 -0.0400, Mef2c -0.0399, Ptma -0.0372, Pdcd4 -0.0366, Tmsb4x -0.0365, Vegfc -0.0364, Apoe -0.0354, Bex3 -0.0353, Hand2 -0.0343, Rbm24 -0.0304
  - other positive: Car4 +0.1943, Dlk1 +0.1331, Robo2 +0.1148, Meg3 +0.1100, Pmp22 +0.1084, Ahnak +0.1004, Slc2a1 +0.1000, Wnt6 +0.0686, Sfrp5 +0.0685, Ccdc80 +0.0670, Podxl +0.0639, Tmem108 +0.0614, Col1a2 +0.0597, Vcan +0.0532, Reln +0.0504
  - other negative: Nrxn3 -0.1468, Slit2 -0.1299, Isl1 -0.0962, Pcdh7 -0.0889, Rdx -0.0794, Tgfb2 -0.0612, Pdcd4 -0.0572, Cadm1 -0.0519, Tnc -0.0517, Six1 -0.0501, Trps1 -0.0498, Cemip2 -0.0478, Nr2f2 -0.0471, Ebf1 -0.0456, Plcb4 -0.0456

- Correlation of the realised pseudobulk shift with reference shifts (500 genes):

| reference | Pearson | Spearman |
|---|---|---|
| gata4_pan_tissue | 0.055 | 0.082 |
| gata4_lineage | 0.171 | 0.090 |
| gata4_global | 0.183 | 0.165 |
| wt_E8.5_minus_E8.75 | 0.170 | 0.193 |

The Gata4 components are `extract_response` / `mean_components` on KO_1 and KO_2 against WT E8.75; they enter this description only. The fourth row is the pseudobulk of WT MERFISH E8.5 (AR/data_p3/E8.5.h5ad) minus WT E8.75. The file is nearly orthogonal to the Gata4 pan-tissue component (0.055) and only weakly aligned with the others.

- File-validity scores on K1 / K1b (these are Gata4 boards; **NOT evidence about beta-catenin**):

| board | headline ± sd | MMD skill | variogram skill |
|---|---|---|---|
| K1 | 48.96 ± 2.76 | 48.54 | 29.05 |
| K1b | 48.77 ± 0.76 | 59.12 | 33.34 |

The file reads and scores without error. Variogram skill is 29-33, below wt_identity's 49-61, so the shifted cells break the spatial covariance as they do for the Gata4 NV builds.

## 9. Compartment label sets (fixed by name before any score was seen)

- Atlas E8.5 cardiac: AVC-CM, Endothelium, IFT-CM, JCF, LV-CM, OFT/RV-CM, Pericardium, RV-CM, SV-CM, aSHF, pSHF. Other: every remaining label (Foregut, Surface Ectoderm, Paraxial Mesoderm, EXEM, Neural Tube, NCC, Blood).
- Atlas E9.5 cardiac: AVC-CM, BEC, Endocardium, IFT-CM, OFT/RV-CM, Pericardium, Proepicardium, SV-CM, V-CM, aPHM, aSHF, pPHM, pSHF. Other: every remaining label (Hepatocyte, ST, Foregut, NCC-derived, Surface Ectoderm, Epithelium, Blood, NCC).
- E8.75 MERFISH (WT) cardiac: `lanes.t3_delta.CARD_WT` = Endo, IFT-CM, Intra-Endoth-1, Intra-Endoth-2, JCF, LPM, PAM-1, PAM-2, PAM-3, PAM-4, Peri, V-CM, aPHM, pPHM. Other: every remaining label.
- E9.5 MERFISH (WT) cardiac: A-CM, BEC, Chamber-Endo, Cush-EndoMT-Endo, DMP, Dorsal-PAM, Great Artery Endoth, Lateral-PAM, OFT-CM, Peri, Proepi, SV-CM, V-CM, aPHM, early-VEC, pPHM. Other: every remaining label (SE, Foregut, NCC, Branch Arch, ST, Hepatocytes).
- Gata4 KO (direction statistics only): `lanes.t3_delta.CARD_KO` = Anterior Pharyngeal Mesoderm, CM, Endocardium/Intra-Embryonic Endothelium, Pericardium/Body Wall, Posterior Pharyngeal Mesoderm; other = every remaining label (including Extra-Embryonic Mesenchyme, Artificial, Haematopoetic Endothelium).
- Mab21l2 KO (direction statistics only): DPM, Endocardium, Endothelium, LPM, OFT/RV-CM, Pericardium, Proepicardium, SV-CM, vCM; other = every remaining label.
- Judgement calls: endothelium / endocardium labels (atlas Endothelium, BEC; MERFISH BEC, early-VEC, Great Artery Endoth) go to cardiac, as `CARD_WT` includes Intra-Endoth-1/2. Septum transversum (ST) and branchial arch go to other.

## 10. Files

- SPRINT_T3_NV_REPORT.md (this file); nv_grid.csv (every build × board × scorer seed, published and local skills, raw metrics); nv_controls.csv; nv_direction_stats.csv.
- t3_nv.py (lane module); nv_common.py, env.sh, run_A_repro.py, run_B_build.py, run_C_score.py, run_D_evaluate.py, run_E_bcat_build.py, run_E_bcat_describe.py, run_F_report.py.
- T3_bcatenin_NV_primary.h5ad (sha256 `10d01b56892209ab2e8c117cea55b65e790fa47da22136d1208fbe0a0138daa0`); gate_T3_bcatenin_NV.jsonl.

Run order: `source env.sh`; then run_A_repro.py; run_B_build.py main; run_B_build.py controls; run_C_score.py; run_D_evaluate.py; run_E_bcat_build.py <abs path> (twice); validate_submission.py; run_E_bcat_describe.py; run_F_report.py. Paths in env.sh point at this session's workspace.

## 11. Deviations and notes

- Depth bins: cells are sorted by total counts with a stable sort (ties by cell order) and split with np.array_split. The specification does not say how to break depth ties.
- Tie-break inside a bin: a random secondary sort key (default_rng(0), drawn once per state) instead of an additive jitter. The ordering effect is the same, and real values are never perturbed.
- A depth bin with an empty low or high group is skipped and the state delta averages the remaining bins. This happened 0 times for the real genes and Ctnnb1 and 3 times across the 40 controls. The specification does not cover the case.
- S4 (bottom/top half) keeps the zero-count rule threshold at two thirds, as written for the primary. Only the low/high fraction changes.
- S3 multiplies the primary's scale factor by 0.5 and 2 without recalibrating (realised norms 2.84 / 11.15 for Gata4 and 3.13 / 11.87 for Mab21l2, not exactly half and double, because of clipping at 0). Every other variant recalibrates its own scale to the target norm.
- Control matching uses the detection rate and the mean log1p(CP10K) over all cells of the gene's atlas (E8.5 for Gata4, E9.5 for Mab21l2). Controls take their real gene's target norm, and their own-gene entry is zeroed if they are in the panel.
- Direction statistics against the KO card − other contrast are reported two ways: literally (realised all-cell shift vs the contrast) and matched (the build's own card − other contrast vs the contrast). Controls get direction statistics too.
- Ctnnb1 is not in the 500-gene panel, so there is no own-gene entry to zero and S6 does not apply to it.
- The gate ran with --json to a workspace path so the result could be captured. gate_T3_bcatenin_NV.jsonl is that record with the file path replaced by the filename and two fields added (sha256, contract_source).
- run_B_build.py had one comment changed after it ran (clarifying that the target norms are keyed by the template gene). No code changed.
- Not delivered: intermediate builds, score caches, control files, explore.py (a read-only look at labels and shapes) and per-step logs.

Wall time: 18 min (11:13 to the report, IST, 22 Nov 2026). Controls were scored with all 5 seeds.
