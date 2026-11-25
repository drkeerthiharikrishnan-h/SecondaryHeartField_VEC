# A1/A2 — external E14.5 late anchor for T1 (29 Oct 2026)

Code: `harness_v16/lanes/t1_anchor.py` (governed loaders, rank-space harmonisation vendored from harness_v14/late.py, new platform-axis removal,
`emit_x` anchored emission; `alpha = 0` is bit-identical to `lanes/t1_transport.build_T1`, verified: X identical to `cache_v15/lanes_t1/lswot89_l1_k1.0.h5ad`).
Vectors + load logs: `cache_v15/anchors_ext/` (`feng_e145_load.json`, `omg_load.json`, `anchor_vectors_E95.{json,npz}`, `anchor_vectors_E105.{json,npz}`).
Builds + scores: `cache_v15/lanes_t1_runB/A2_B2_*.h5ad`, `A2_B2_scores.json`. Nothing here reads board scores. No external cell enters any file.

## A1 — governed loads (removal by sample/eday in backed mode before any expression row is read)
| source | total | kept | removed | genes → panel | median UMI |
|---|---|---|---|---|---|
| Feng 2022 heart maturation, Drop-seq (CELLxGENE 731e0ae7) | 23,343 | 8,889 (E14.5: HeartMat_E14.5_r1–r6) | 14,454 (E16.5 8,396; E18.5 6,058) | 18,258 / 22,965 | 1,736 |
| OMG 2024 cardiomyocyte cluster, sci-RNA-seq3 (CELLxGENE 57b15e23) | 18,471 | early E9.25–E9.5 8,330 ('splanchnic mesodermal cell'); late E14.0–E16.75 1,701 ('cardiac muscle cell') | 8,440 (E8.5–E9.0 and > E16.75) | 26,983 / 45,525 | 2,963 / 5,132 |
Both files are asserted empty inside (E9.5, E14.0). Rules s10: > E13.5 allowed with stage stated; team margin ≥ E14.0 respected.

Lineage maps: `LINEAGE_E95` (8 E9.5 labels → Feng E14.5 cell types) and `LINEAGE_E105` (13 E10.5 labels incl. Early VIC / EndoMT Endocardium → valve
interstitial cell, Epicardium → mesothelial cell of epicardium, Macrophage → macrophage). All lineages ≥ 30 cells on both sides; 4,474–5,327 eligible genes each.

Platform-axis removal (all comparisons start from the same challenge CM group, so every vector is in 10x units):
`a0` = lfc(challenge CM → OMG E9.25–9.5) matched-stage sci-RNA-seq3 axis; `cmO` = lfc(challenge CM → OMG late) − a0 (= OMG within-platform ladder);
`aF` = lfc(challenge CM → Feng vCM) − cmO (Drop-seq axis); lineage anchor = lfc(challenge lineage → Feng counterpart) − aF (genes without aF: 0.5 × raw).
| diagnostic (E9.5 start, CM group V-CM/OFT-RV-CM/AVC-CM, n 3,300) | value |
|---|---|
| matched-stage cross-platform rank ρ of mean profiles (challenge E9.5 CM vs OMG E9.5) | 0.590; axis sd 0.93 log units (7,776 genes) |
| ρ(Feng raw CM vector, OMG within-platform ladder) before / after a0 removal | 0.12 → 0.47 (slope 0.42; 4,233 genes) |
| sd of lineage vectors raw → axis-corrected | 0.45–0.76 → 0.53–0.72 |
Agreement with the challenge's own measured E9.5 → E10.5 within-lineage change (same estimator, released data): sign agreement on genes with |Δ| > 0.5 is
64–89 % for the myocardial lineages (V-CM 86 %, SV-CM 89 %, OFT/RV-CM 70–71 %, AVC-CM 73–76 %, IFT-CM 64–66 %), 61–75 % for endocardium / BEC / proepicardium; Spearman ρ 0.08–0.53. Axis correction helps V-CM
(0.44 → 0.49) and hurts the rest slightly; OMG-within is weaker than Feng everywhere (ρ ≤ 0.32). The direction is real but diffuse (thousands of genes).

## A2 — validation on the exact T1:val board B2 (ref E9.5 → target E10.5, published anchors; Fit(E8.5 → E9.5), λ 1, h 1, κ 1, 5,000 cells, seed 7; 5 scorer seeds)
| build | headline (published anchors) | DES / DCS / MMD / CSS skill |
|---|---|---|
| **no anchor (= build_T1)** | **52.86 ± 0.51** | 48.1 / 57.6 / 55.3 / 49.3 |
| axis-corrected α 0.20 / 0.35 / 0.50 | 52.09 / 51.53 / 51.01 | 46.9 / 57.2 / 54.7 / 48.3 at α 0.2 |
| raw rank-harmonised α 0.20 / 0.35 / 0.50 | 52.19 / 51.68 / 51.12 | |
| sparse (|lfc| ≥ 1 only, 425–724 genes per lineage) α 0.35 / 0.50 | 52.50 / 52.38 | 47.9 / 57.4 / 55.0 / 48.4 |
| sign-consensus (Feng raw = corrected = OMG sign) α 0.35 | 51.98 | |
Every variant lowers every metric; the loss grows with α. Adopt rule (≥ +1.0 over the matching no-anchor build): **fails — not adopted.**

Reading: the late anchor's per-gene displacement is dominated by cross-platform noise (sd ≈ 0.6 log units over ~5,000 genes) relative to the one-day
truth change, so it dilutes the within-platform continuation even when its sign is right on the strongly changing genes. The within-platform
continuation (T1-DN) remains the T1 shot-2 recipe. External sources stay disclosed in DATA_SOURCES.md as "tested, not used in any submitted file".
