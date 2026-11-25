# T3 lane report — knockout templates on real WT cells (harness_v15, 29 Oct 2026)

Code: `harness_v15/lanes/t3_delta.py` (extract_response, mean_components, apply_delta, build_candidates). Scorer: `harness_v15/scorer.py`
(pinned veckit, 5 seeds, 10 % subsample, truth half). Board K1 = exact T3:gata4 (WT E8.75 → `E8.75_gata4_ko_2`, published anchors;
Gate 0 bias +1.1). K1b = WT E8.75 → `E8.75_gata4_ko_1` (published anchors as proxy). Candidate files: `prelock_v15/t3_candidates/` (all PASS the
T3:bcatenin gate: 7,000 cells ∈ [1000, 7449], 500 genes sha a9a553108e19acb6, float32, spatial_3D). Every number below was produced in this session.

## 1. Scorer facts that shape the lane (pinned `common/core_metrics.py`)
- de_score / de_direction / severity_slope read only the pseudobulk delta vs WT; the truth DE set is {|Δ| ≥ 0.25} (BH inert at this size).
- severity_slope = log(OLS slope of pred Δ on true Δ over the truth's DE genes); floor = log(1e-3) = −6.9. A response of roughly the right size
  (slope within ×2) scores ≈ 90 skill on a 25 % metric. β ≤ 0 or r² ≤ 0.01 → the same floor as wt_identity (no extra penalty).
- MMD (12 %) and variogram (8 %) read cells; dense per-gene shifts cost variogram (50 → 32–37), lineage-resolved shifts gain MMD (50 → 60).

## 2. Do the two released knockouts share a response? No.
| pair | Spearman ρ of pseudobulk Δ | same-sign DE overlap | cross-sign |
|---|---|---|---|
| Gata4 KO_1 vs KO_2 (same slide M164, E8.75) | **+0.818** | up 7, down 59 | — |
| Gata4 KO_2 vs Mab21l2 (slide M125, E9.5, other WT) | **−0.140** | up 3, down 14 | 28 |
DE counts: Gata4 KO_2 14 up / 89 down; KO_1 9 / 68; Mab21l2 64 / 26. A "generic knockout delta" across the two KOs does not exist in this panel.

## 3. The Gata4 response has a large Gata4-independent, pan-embryo component
Split by Cre activity (cardiac/pharyngeal lineages vs neural tube, foregut, ectoderm, paraxial mesoderm, where Mesp1-Cre is inactive):
| | KO_2 | KO_1 |
|---|---|---|
| genes with \|Δ\| ≥ 0.25: lineage / non-lineage | 106 / 118 | 103 / 98 |
| ρ(global Δ, non-lineage Δ) | 0.667 | 0.634 |
| ρ(global Δ, lineage Δ) | 0.771 | 0.685 |
Non-lineage component replicates across embryos at **ρ = 0.911** (lineage 0.889). Gata4 itself: lineage Δ −0.77, non-lineage −0.04 (as expected).
Reading: ~2/3 of what the board calls "the Gata4 response" is a KO-slide/embryo-level difference from the single WT E8.75 reference. The β-catenin
board uses the same WT reference and the same stage; if its embryos share the batch structure, this component transfers regardless of gene.

## 4. Exact-board results (headline, published anchors; per-metric skill DES / DCS / sev / MMD / var)
| candidate (template → applied to WT E8.75) | K1 (→ KO_2) | K1b (→ KO_1) |
|---|---|---|
| wt_identity (K0), 7,000 cells | 48.5 ± 4.6 (40/52/54/52/51) | 51.3 ± 3.8 |
| other-embryo full Δ, all cells, m 1 | 70.2 ± 2.2 (68/71/86/60/44) | — |
| other-embryo lineage-split Δ, m 1.5 | **74.2 ± 1.3** (72/77/93/63/34) | **71.7 ± 1.3** |
| **other-embryo pan-tissue Δ only, all cells, m 1** | **64.6 ± 1.1** (55/66/89/59/32) | **65.0 ± 0.9** |
| pan-tissue, m 1.5 | 65.7 ± 0.9 | — |
| pan-tissue, sparse \|Δ\| ≥ 0.10 / 0.15 | 64.2 / 63.5 | — |
| Mab21l2 Δ (wrong template, control) | 41.8 ± 0.3 (37/50/50/36/16) | — |
Upside of the Gata4-independent component: +14 to +16 over wt_identity in both directions. Downside of a wrong template: −6.5.
Cell cap 7,449: a 7,000-cell uniform subsample changes nothing (48.3 → 48.5 for K0).

## 5. β-catenin candidates (pre-registered set for the locked run; files in `t3_candidates/`)
| file | construction | expected if batch shared | if not |
|---|---|---|---|
| T3_K0_wt_identity | WT E8.75, 7,000 cells verbatim | ≈ 54 (board wt_identity) | ≈ 54 |
| **T3_pan_m1** (shot-1 candidate) | mean pan-tissue component of KO_1 and KO_2, all cells, m 1 | ≈ 64–68 | ≈ 47 |
| T3_pan_m1_card05 | pan + 0.5 × (lineage − pan) in Cre lineages | higher if β-catenin's cardiac phenotype resembles Gata4's | lower |
| T3_split_m15_gata4like | full Gata4-like lineage-split template | upper bound only if phenotypes coincide | lower |
Evidence from the live board (28 Oct): generic-delta entries at 62–67 vs wt_identity 54.3 — consistent with the pan-tissue component transferring.
Recommended policy: shot 1 = T3_pan_m1; shot 2 = T3_pan_m1_card05 only if shot 1 lands ≥ 58 (confirms the shared component), else hold.

## 6. Not done / caveats
- Ctnnb1, Lef1, Tcf7/7l1/7l2, Axin2, Lgr5, Nkd1, Sp5, Notum, Wnt11, Msx1 are not in the 500-gene panel; a Wnt-target co-variation direction cannot be
  built. Panel Wnt-adjacent genes (Dkk1, Msx2, Wnt2, Wnt5a, Rspo3) show no consistent signal across the two KOs.
- Whether the β-catenin embryos share slide/batch with M164 is unknown (KO obs: perturb_batch 1/2, slide M164; Mab21l2: batch 0, slide M125).
- No external β-catenin mutant or phenocopy data was sought (prohibited). Literature-derived β-catenin cKO gene lists were not used (measured data on the held-out genotype by another route).
- Composition is untouched (WT subsample); the KO embryos have fewer cardiac cells (40 % / 31 % vs WT 47 %), which MMD may reward — not exploited (Gate: earlier composition edits cost 2–3).
