# A3/A4/A5 — depth-neutral transport: donor pool and λ/h sensitivity on the depth replica (29 Oct 2026)

Replica (rebuilt this session; the 29 Oct morning thinning RNG was not recoverable, so documented anew): ref E8.5 (median 10,857 UMI), donors = all 17,057
E9.5 cells binomially thinned with `t1v6.depth_transform(C, kappa=6723/11080=0.6068, rng=default_rng(607))` → median 6,718 (E10.5: 6,723), target E10.5.
Board B1 (local anchors, cached, 5 scorer seeds). Builds: `lanes/t1_transport.build_T1` unchanged, 5,000 cells, build seed 7, κ 1.
Files `cache_v15/lanes_t1_runB/D2_*.h5ad`; scores `A3_A4_B1depth_scores.json`. Skills are per-metric (local anchors).

| build | B1 headline | DES | DCS | MMD | CSS | note |
|---|---|---|---|---|---|---|
| verbatim thinned donors | 64.17 ± 0.76 | 53.8 | 69.5 | 63.0 | 72.2 | recorded 64.2 ✓ |
| naive transport λ 1 h 1 | 63.53 ± 0.62 | 55.2 | 69.2 | 65.3 | 64.2 | recorded 63.3 ✓ (CSS −8 = shot-1 signature) |
| **depth-neutral λ 1 h 1 (= T1-DN recipe)** | **66.69 ± 0.58** | 58.7 | 69.3 | 66.6 | 73.6 | recorded 66.8 ✓ |
| A3: depth-neutral λ 1 h 1 + deepest-60 % donor pool | 59.05 ± 0.51 | 53.7 | 64.5 | 60.2 | 57.2 | −7.6: every metric down, CSS −16 |
| A3 control: verbatim thinned, deepest-60 % pool | 58.30 ± 0.53 | 47.4 | 66.0 | 57.8 | 63.1 | −5.9 |
| A4: depth-neutral λ 0.5 h 1 | 66.56 ± 0.63 | 58.6 | 70.1 | 65.1 | 74.3 | paired Δ −0.13 |
| A4: depth-neutral λ 1.5 h 1 | 66.27 ± 0.55 | 58.4 | 68.7 | 67.2 | 71.7 | paired Δ −0.42 |
| A4: depth-neutral λ 0.5 h 2 | 67.12 ± 0.64 | 59.3 | 69.6 | 66.6 | 74.5 | paired Δ +0.43 ± 0.27 (one build seed) |
| A4: depth-neutral λ 1 h 2 | 66.16 ± 0.50 | 58.4 | 68.3 | 67.5 | 71.1 | paired Δ −0.53 |
| A4: depth-neutral λ 1.5 h 2 | 63.80 ± 0.40 | 58.4 | 67.8 | 63.9 | 65.4 | −2.9: over-continuation costs MMD/CSS |

## Reading
- **A3 — do not combine.** Selecting deep donors when the donor depth already matches the target costs 6–8 points (CSS and MMD collapse), repeating the
  B1 "deepest donors 43.6" finding in the depth-neutral setting. A deep pool on the test board is only justified if E12.5 is actually deeper than
  E10.5; that cannot be measured locally, shot 1's CSS (63.9) sits in the pre-registered hold band, and the rules forbid inverting skills to raw
  metrics. The full donor pool stays.
- **A4 — flat plateau.** λ ∈ {0.5, 1} × h ∈ {1, 2} all lie within 66.2–67.1 (paired Δ between −0.53 and +0.43 vs the default). Only the strongest stretch (λ 1.5 h 2)
  is penalised (−2.9). λ 0.5 h 2 is +0.43 over the default on one build seed — below any adoption threshold and it is the untestable h = 2 stretch
  (all released triples are equally spaced); not adopted. The gain of depth-neutral transport (+2.5 over verbatim, +3.2 over naive) is robust to λ/h.

## A5 — T1 shot-2 recommendation (pending the user's decision in F3)
Nothing in A1–A4 beats the frozen file. **T1-DN** `out_v16/T1_test/T1_lswot_l1_h1_k1_depthneutral.h5ad`, sha256[:16] `f454057edf138945` (re-verified),
`build_T1(prev=E9.5, donor=E10.5, lam 1, h 1, kappa 1, depth_neutral=True)`, expected 71–72 (69.4 verbatim + the replica's +2.5; falsifier < 69.4).
Alternative T1-0 (E10.5 verbatim) `fef91458e1c2d701` ≈ 69.4. Closed options: external anchor (A2, −0.4…−1.9), deep pool (A3, −7.6), λ/h (A4, flat).
