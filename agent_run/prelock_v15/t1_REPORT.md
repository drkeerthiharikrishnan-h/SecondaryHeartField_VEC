# T1 lane report — donor transport for E12.5 (harness_v15, 29 Oct 2026)

Code: `harness_v15/lanes/t1_transport.py` (wraps the v6 LS-WOT generator `harness_v14/t1v6.py`, extended family map for the E10.5 label vocabulary,
depth-matching by donor selection). Scorer: `harness_v15/scorer.py`. Boards: B1 = ref E8.5 / donors E9.5 / target E10.5 (structural replica of the
test board; local anchors), B2 = exact T1:val (published anchors), R0 = ref E8.5 → target E9.5 (same depth). All numbers 5-seed means.
Candidates: `prelock_v15/t1_candidates/` (all PASS the T1:test gate: 5,000 cells ∈ [638, 5118], 32,285 genes in order, float32 CSR, expm1 row sums 1e4).
Module rebuild of `T1_lswot_l1_h1_k1` is bit-identical to the kernel build: True.

## 1. Gate 0 on this board
R1 (board 57.65) on B2 = 57.29 ± 0.75 (47.7 / 59.5 / 57.4 / 66.5 vs board 47.5 / 59.4 / 57.4 / 68.6). B1: copy_last E8.5 = 48.6 ± 0.5.

## 2. What transfers in the 2-stage geometry (B1; headline, DES / DCS / MMD / CSS skill)
| candidate (E9.5 donors → E10.5, ref E8.5) | B1 |
|---|---|
| E9.5 cells verbatim, 5,000 (= analog of the floor-safe test shot) | 58.7 ± 0.7 (51 / 68 / 60 / 55) |
| + LS-WOT transport λ 1, h 1, κ 1 | 62.4 ± 0.7 (57 / 68 / 66 / 57) |
| + κ 0.8 | 64.8 ± 0.8 |
| **+ κ 0.63 (= R1 recipe; R1 file itself scores 66.77)** | **66.8 ± 0.8 (58 / 69 / 68 / 73)** |
| + κ 0.5 (S4 file) | 67.2 ± 0.6 |
| λ 1.5 (S3 file) | 66.7 ± 0.6 |
| K3 forced-continuation file (T1_primary) | 58.7 ± 0.6 (no gain) |
| E9.5 donors, depth-matched by selection (shallow-stratified, median UMI 6,970), no thinning | 65.3 ± 0.8 (56 / 71 / 64 / 73) |
| E9.5 deepest donors (wrong direction) | 43.6 ± 0.4 |
Reading: within-type continuation is worth +3.7 over donors-verbatim; depth matching another +4.4 (thinning) or +6.6 (selection, which also lifts DES/MMD).
Same-depth replica R0: thinning when not needed costs −2.4 (κ 0.8) / −7.0 (κ 0.63).

## 3. Depth is the decisive unknown for E12.5
| stage | cells | median UMI | mean UMI | total UMI |
|---|---|---|---|---|
| E8.5 | 16,787 | 10,857 | 12,224 | 205 M |
| E9.5 | 17,057 | 11,080 | 12,699 | 217 M |
| E10.5 | 24,979 | 6,723 | 8,053 | 201 M |
| E12.5 (contract: truth half 638 → 10 % = 1,276) | ≈ 12,760 | ? | ? | if ≈ 205 M: ≈ 16,000 |
The per-library total is nearly constant, and E12.5 has about half the cells of E10.5, so E12.5 may be ~2× *deeper* than E10.5 rather than shallower.
κ < 1 then costs (R0) and only donor selection toward deep cells helps. This cannot be validated locally; it is read off shot 1's CSS skill.

## 4. E12.5 candidates (Fit(E9.5 → E10.5), all format-gated; diagnostics vs the E9.5 reference)
| file | construction | n DE (|Δ| ≥ 0.25) | ρ(Δ, level) | ρ(step beyond E10.5, measured E9.5→E10.5 step) | composition L1 vs E10.5 | CM share |
|---|---|---|---|---|---|---|
| T1_0_E10.5_verbatim_k1 | 5,000 E10.5 cells, native depth | 484 | −0.42 | +0.11 (sampling only) | 0.035 | 0.130 |
| T1_0_E10.5_verbatim_k08 | same, κ 0.8 | 594 | −0.52 | +0.33 (thinning adds a level-correlated step) | 0.035 | 0.130 |
| **T1_lswot_l1_h1_k1** | transport λ 1, h 1, native depth | 1,092 | −0.38 | +0.52 | 0.069 | 0.126 |
| T1_lswot_l1_h1_k08 | transport, κ 0.8 | 1,218 | −0.43 | +0.52 | 0.069 | 0.126 |
| T1_lswot_l1_h1_deepdonors | transport, donor pool = deepest 60 % per celltype (median UMI 9,553) | 633 | −0.16 | +0.17 | 0.104 | 0.112 |
| T1_0_E10.5_deepdonors_verbatim | deepest-60 % donors, no transport | 274 | −0.20 | −0.34 | 0.047 | 0.146 |
| T1_lswot_l15_h2_k1 | transport λ 1.5, h 2 (stretch) | 1,935 | −0.40 | +0.49 | 0.099 | 0.122 |
(The measured E9.5→E10.5 change itself: 462 DE genes, ρ(Δ, level) −0.41 — the level correlation is real depth-driven biology on this board, not an artifact.)

## 5. Recommended two-shot policy (pre-registered)
- **Shot 1: `T1_lswot_l1_h1_k1`** — transport validated on B1 (+3.7 over verbatim), native E10.5 depth (no depth bet). Expected ≈ 69 + 3–4 if the
  continuation holds; downside bounded by the transport's own B1 margin.
- **Shot 2 decided by shot 1's CSS skill** (attribution only): CSS ≥ 70 → depth matched → `T1_lswot_l15_h2_k1` (more horizon); CSS < 60 →
  E12.5 is deeper → `T1_lswot_l1_h1_deepdonors` (or deepest-40 % pool); 60–70 → hold.
- Never κ < 0.8 on this board without evidence (R0: −7.0 if wrong).

## 6. Not done
- External ≥ E14.0 late anchors (Feng 2022 / OMG) were not integrated: the within-platform continuation already carries the validated gain, and the
  platform correction for Drop-seq/sci-RNA anchors could not be validated on B1 in the time available. Left as a shot-2 option for a later run.
- h = 2 / λ 1.5 cannot be validated on any released triple (all are equally spaced); stretch only.

## 7. Addendum (29 Oct, after shot 1 = 68.56): depth-neutral transport
Depth-structured replica (ref E8.5, donors E9.5 thinned ×0.607 to E10.5 depth, target E10.5; local anchors, 5 seeds): verbatim thinned donors 64.2 ± 0.8;
naive transport λ 1 63.3 ± 0.6 (CSS 72 → 64, MMD +2: the board's shot-1 signature); **depth-neutral transport λ 1 66.8 ± 0.7** (DES +4.8, MMD +3.6, CSS +1.6);
λ 0.5 66.4. Implemented as `build_T1(..., depth_neutral=True)`: the previous stage is thinned to the donor's median UMI before `Fit`. E12.5 candidate
`out_v16/T1_test/T1_lswot_l1_h1_k1_depthneutral.h5ad` (sha f454057edf138945, depth ratio 0.607) passes the T1:test gate.
