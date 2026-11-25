# Methods: Virtual Embryo Challenge T1, Agent Team, prompt v9 (external-data learning)

**Mode.** No-credential path. `VEC_BOARD` was absent at start, so no board loop ran and no request was sent to virtualembryo.ai. Sections 2-5 ran in full, and round A is built, contract-checked and pre-registered in `board_probe_log.json` (rounds[3]).

## 1 Base generator (unchanged)
LS-WOT (t1v6.Fit):
- **State space:** a joint 60-state partition of the released E8.5 + E9.5 cells.
- **Displacement:** per state, a quantile function (12 quantiles + zero fraction) at E8.5 and E9.5, with displacement dQ (rank-20 denoised; one-sided states imputed by kNN and count-shrunk).
- **Composition:** damped log-ratio extrapolation, clipped at 0.63·a, using the 56.46 per-family rates.
- **Emission:** real E9.5 donor cells transported per gene onto Mt = Q1 + λ·a·dQ by 1-D OT, then CP10K renormalisation, unbiased count rounding and K4 binomial thinning.
- The v9 BASE rebuild has X and donors bit-identical to round-3 R1 (board 57.65, human-relayed before this run).

## 2 What was learned from external data (one knob per mechanism)
**M1, lineage maturation direction.** For each released E9.5 label *l* with a lineage-true E14.5 counterpart (`late.M1_COUNTERPART`: ventricular/OFT/AVC CM → ventricular CM; SV/IFT → atrial CM + SAN; endocardium → endocardial + valve endothelial; BEC → vessel/arterial EC; proepicardium/JCF → epicardial mesothelium), the harmonised change is computed as follows:
1. Compute mean CP10K abundance μ and detection p per gene, separately in each dataset.
2. Restrict to eligible genes: p ≥ 5% in both datasets, not technical, not dissociation-IEG, not a pseudogene, and not contradicted across platforms.
3. Rank log μ within each dataset, then quantile-normalise the late profile onto the E9.5 profile: lfc_g = Q_E9.5(u_late,g) − log μ_E9.5,g. Mean 0; depth-free.
4. Shrink by w = n_eff/(n_eff + 20), with n_eff = min(n₁p₁, n_Lp_L); clip to ±3.
5. **Consensus:** average the Feng 2022 (Drop-seq) and Wang 2026 (10x) estimates where both exist. Single-source lineages are scaled ×0.5, the median cross-platform slope.
6. **Translation into each state's descriptor:** nonzero quantile q → log1p(e^lfc·expm1 q); zero fraction z → z^(e^lfc). dQ_late = transformed − Q1.

Injection (Section 5.4): Mt = Q1 + λ·a·dQ + φ·dQ_late. All randomness is shared with BASE (same donors, same draws). K4 thinning is paired, so every unchanged cell is bit-identical to BASE.

**M2, timing fraction.** On the eligible ≤E9.5 ladder (Imaz-Rosshandler 2024 subset; 5 bracket boards; LS-WOT fitted on t0/t1; the late stage is used only through dQ_late; the target stage is never seen), φ is scanned over {0, …, 1}. The response is summarised as φ = c·f, where f = (t_target − t1)/(t_late − t1). Minimax regret gives c = 1.15, so φ_E10.5 ≈ 0.23 (f = 0.2) and φ_E12.5 = 0.69 (f = 0.6).

**M3, emergent states.** For a late state with no E9.5 counterpart (cushion mesenchyme ← endocardium; EPDC-fibroblast and mural SMC/pericyte ← proepicardium):
1. Take the 15% of parent E9.5 cells that project highest onto the parent→state lfc axis.
2. Displace that pool's own quantile descriptor φ_e = 0.5 along the axis.
3. Transport real pool cells onto it.
4. Replace ρ·5,000 BASE cells of the parent label (share taken from the parent).

**M4, composition.** model.apply_endpoint: log-share interpolation of cardiac super-family totals toward the Feng E14.5 lineage-mapped shares. Fraction = 0.4·f, calibrated on the two ladder boards whose late stage comes from a different dissection; same-dissection boards favour larger values.

**M5 (spatial, MOSTA): not run.** See DATA_SOURCES.

## 3 Validation (Section 5.1: proxies confirm mechanism direction only)
| mechanism | proxy evidence | targeted metric moves? |
|---|---|---|
| M1 | 5 boards × 3 seeds; Δheadline at φ = 0.5: P1 −1.5, P2 +1.7, P3 +2.0, P4 +0.4, P5 +2.5 | DCS up on 5/5; MMD up on 4/5 (P1 −9.8) |
| depth robustness | late cells thinned to κ 0.2 keep 60-80% of the gain | – |
| M3 | P5, ρ 0.02: MMD +1.89, CSS +1.92, headline +1.33 | yes |
| M4 | same-dissection boards gain up to +5.3; cross-dissection boards lose up to −5.2 | composition-dependent |
| cross-platform | Feng vs Wang per lineage r 0.52-0.66, slope 0.39-0.63; lineage-specific part r 0.74 | consensus adopted |
Scripted reproduction of 3 randomly drawn proxy scores: all exact (`out/v9/review/review_reproduction_v9.json`).

## 4 Deliverables
- **E10.5 = D1_seed2** (board 57.31; no v9 file was scored, and proxies decide nothing for E10.5).
- **E12.5:** LS-WOT λ 1, a 2.19; priors β 0.4; Feng endpoint 0.24; M1 φ 0.69 (consensus); M3 ρ 0.02 × 3 states; κ 0.8. F2 ρ −0.004, 609 genes with |Δ| ≥ 0.25, forward slope 1.31.
- **Sensitivity:** `e12_sensitivity_v9.csv`. No 3-day proxy exists.

## 5 Limitations
- **M1 platform artefacts:** the external direction is validated against the board only through pre-registered round A, which was not submitted. Platform artefacts in the shared component are mitigated, not removed: the 10x reference covers ventricles only, and atrial lineages rely on Drop-seq alone.
- **Calibration:** φ is calibrated on a same-platform ladder over 0.25-0.5-day intervals. Extrapolating φ = c·f to 1- and 3-day horizons is an assumption.
- **M3:** M3 was checked on one proxy board, with parent assignment by profile similarity.
- **Composition map:** the v8 lineage map sends septum-transversum/EXEM ("MESENCHYME") to Feng's 0.2% chondrocytes, which shrinks that family at E12.5 (0.116 → 0.047 of cardiac). This is likely a dissection artefact; it is kept for consistency with the governed map.
- **Fixed M3 displacement:** φ_e = 0.5 (the displacement of emergent-state donors) is a fixed, untuned parameter. It was not swept in round A (reviewer finding C2).
