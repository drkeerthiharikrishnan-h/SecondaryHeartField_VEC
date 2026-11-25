# Sprint 3 — T3 β-catenin (C1–C2), 30 Oct 2026

Code: `harness_v16/lanes/t3_delta.py` + `apply_delta_frac(wt, delta, m, frac, seed, scope, delta_card)`: uniform WT subsample (seed 0), then a random
fraction of cells (`default_rng(seed+1).random(n) < frac`) shifted by m × delta. **Reproduces the frozen K-2A bit-identically** (`2452e72418379d1d`).
Boards: K1 = exact T3:gata4 (WT E8.75 → Gata4 KO_2, published anchors), K1b = WT E8.75 → KO_1 (same anchors). Out-of-sample = the template comes from the
OTHER Gata4 embryo. Files `cache_v15/t3_runB/sprint3/`; tables `sprint3_grid.csv`, `sprint3_split_grid.csv`. 5 scorer seeds.

## 1. Live T3 board (public, 30 Oct 17:03 UTC, 44 entries)
Ours 55.07 (rank 25): DES 52 · DCS 55 · sev 73 · MMD 37 · var 39. Leaders: YuXiaoqing 72.8 (64/70/97/61/59), SynthSystem 68.3 (62/70/86/50/56),
dzchen 67.0 (65/68/89/41/45). wt_identity ≈ 54.3. The leaders' edge is **direction** (DES +10–13, DCS +13–16), not distribution — our pan-tissue-only
template barely transferred (+0.8 over wt_identity).

## 2. C1 — fraction × magnitude × scope grid, pan-tissue template, OUT-OF-SAMPLE (headline; DES / DCS / sev / MMD / var)
| recipe | K1 (template KO_1 → truth KO_2) | K1b (template KO_2 → truth KO_1) | mean gain vs shot-1 recipe |
|---|---|---|---|
| shot-1 recipe: all cells, m 1 | 64.59 ± 1.09 (55/66/89/59/**31**) | 64.99 ± 0.90 (55/65/93/55/**33**) | — |
| **K-2A recipe: 30 % × 3** | 65.26 ± 1.20 (54/66/87/61/46) | 66.33 ± 1.11 (55/64/90/61/51) | **+1.0** (var 46–51 ✓) |
| 20 % × 4 | 64.69 (var 49) | 66.06 (var 56) | +0.6 |
| 50 % × 2 | 65.52 (var 40) | 65.97 (var 44) | +1.0 (var < 45 ✗) |
| 50 % × 3 | 66.50 (var 37) | 65.06 (var 37) | +1.0 (var < 45 ✗) |
| Cre-lineage cells only, 30 % × 3 / 50 % × 2 | 61.18 / 61.64 | 64.92 / 65.48 | −1.7 / −1.2 |
| non-Cre cells only, 30 % × 3 / 50 % × 2 | 63.58 / 63.87 | 65.26 / 65.44 | −0.4 / −0.1 |
In-sample (mean template of both embryos): K-2A 67.66 / 67.33 — the +2–3 over out-of-sample is the target embryo's own component; not transferable.
**C2 rule (adopt if ≥ +1.5 with var ≥ 45): K-2A fails (+1.0).** Lineage restriction never helps. Expected live gain of K-2A ≈ +1 (var 39 → ~50, MMD +2): 55.1 → ≈ 56.

## 3. The bolder option — Gata4 lineage-split template with the fractional mechanism (out-of-sample across Gata4 embryos)
| recipe (pan everywhere, Gata4 cardiac component in Cre lineages) | K1 | K1b |
|---|---|---|
| dense split, m 1.5 (prelock K-B analogue) | 74.24 ± 1.25 (72/77/93/63/33) | 71.65 ± 1.27 (66/72/98/55/36) |
| **split 50 % × 3** | **75.71 ± 1.26** (72/77/93/69/44) | **73.16 ± 1.13** (66/72/97/62/49) |
| split 30 % × 3 | 73.00 (69/75/87/66/50) | 72.61 (63/70/90/73/59) |
| half-strength cardiac component, 30 % × 3 | 69.84 | 69.85 |
The fractional mechanism adds +1.5 to the lineage-split template as well. Caveat that cannot be removed locally: these numbers are Gata4 → Gata4. Whether
β-catenin's cardiac phenotype shares direction with Gata4's in this 500-gene panel is unknown (no β-catenin data may be used); both act in Mesp1-lineage
cardiac progenitors, which is the only prior. If the shared direction is partial (ρ ≈ 0.4–0.5), DES/DCS would land near the leaders' 62–70.

## 4. Decision table (shot 1 = 55.07 stands whatever happens: the board keeps the better shot, so the second shot has no score downside — only the option value of the shot)
| candidate | sha256[:16] | construction | live expectation | range |
|---|---|---|---|---|
| hold | — | — | 55.1 | — |
| K-2A pan mean, 30 % × 3 | `2452e72418379d1d` | pseudobulk unchanged, variogram/MMD recovered | ≈ 56 (+1, near-certain) | 55.5 – 57 |
| **K-2B pan + Gata4 cardiac component, 50 % × 3** | `c9fa65c5fe12f53f` | direction bet | ≈ 62 if the cardiac direction transfers (p ≈ 0.4) else ≈ 53–56 (shot 1 stands) | 55.1 – 66 |
| K-2C same, 30 % × 3 | `b2be86eecee44531` | same bet, more variogram | 1 below K-2B if it transfers | |
All three pass the T3:bcatenin gate (7,000 cells, 500 genes, spatial_3D). By the pre-registered rule the answer is **hold / K-2A**; by expected value with a
free downside, **K-2B** is the higher-value use of the last shot (EV ≈ 55.1 + 0.4 × 7 ≈ 58 vs 56). Your call — this is the one board where a bet is cheap.
