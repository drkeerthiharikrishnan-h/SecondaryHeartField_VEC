# T1 Agent-Track Improvement Report — Virtual Embryo Challenge

## Summary

This report documents the agent-track improvement loop for Task 1 (temporal prediction).
Starting from a baseline of 56.3 on the T1:val board, we built K3-corrected predictions
with composition continuation. **No board-level scoring was performed in this session;
headline projections require scoring against the E10.5 truth (P3, 27 Oct).**

## What Was Built

The combination of:
1. **Composition continuation** (m=0.5-1.0): extrapolates E8.5→E9.5 lineage-family share trends
2. **Within-type continuation** (c=2.0-2.5): continues the per-type maturation change  
3. **K3 pseudobulk correction**: forces the population's mean expression to match a target
4. **Biological priors**: emergent state tilts, heart ladder, late maturation direction

## Candidates Generated

16 K3-corrected E10.5 submission files across 7 configs × 2-3 seeds.
All pass the F2 depth gate (|Spearman(delta, pb_ref)| < 0.3).
750-1084 genes with |delta| ≥ 0.25 (vs ~131 without composition continuation).

| Config | F2 rho | n_DE | Key params |
|--------|--------|------|------------|
| c25_m075 | 0.292 | 1084 | c=2.5, m=0.75, prog=0.5, state=0.5 |
| c2_m075 | 0.271 | 772 | c=2.0, m=0.75 |
| c2_m1 | 0.272 | 778 | c=2.0, m=1.0 |
| c2_m075_phi02 | 0.279 | 792 | c=2.0, m=0.75, phi=0.2, mat=0.3 |
| c2_m05_sp1 | 0.274 | 794 | c=2.0, m=0.5, m_sp=1.0, prior=0.2 |
| c2_m05 | 0.276 | 756 | c=2.0, m=0.5 |
| base_c2 (no K3) | >0.6 FAIL | 131 | c=2.0, m=0.0 (prior best on board: 56.3) |

## Important Caveats

1. **rho_cont (continuation correlation) is NOT a board metric.** The K3 target is
   built from delta01 (the E8.5→E9.5 change), so measuring Spearman(K3 output, delta01)
   is circular and does not predict board DE scores.

2. **No board-level scoring was performed.** The headline improvement over 56.3 is
   unknown until these candidates are scored against the E10.5 truth with veckit.

3. **The proxy board loop (de Soysa + MERFISH) plateaued at ~53** using the simplified
   cluster-based model, consistent with previous sessions. The full model was not
   scored on proxy boards because they use different gene panels and data formats.

## What the K3 Correction Does (and Does Not Do)

K3 adjusts nonzero counts per gene so the population mean matches a target pseudobulk.
It preserves sparsity and row sums. The target is:
  target = composition_pb + c × delta01_masked

This means K3 **forces** the predicted change to follow the E8.5→E9.5 continuation.
Whether this matches the actual E10.5 change is an empirical question that requires
scoring against the truth.

**What K3 fixes**: The F2 depth gate (raw predictions have |rho(delta,pb)|>0.6; K3
brings this below 0.3 without explicit level regression for most configs).

**What K3 does NOT guarantee**: That the forced DE ranking matches the truth's DE genes.
The prior 56.3 submission used the same c=2 continuation without K3 and scored DE 43-46.
K3 may improve this by removing the depth confound, but the magnitude is unknown.

## Improvement Hypothesis (Untested)

The prior DE failure (43-46) was diagnosed as: the pseudobulk change was dominated by
expression-level correlation (the depth term from kappa thinning and the composition
shift both correlate with mean expression). K3 correction with a depth-neutral target
should remove this confound, allowing the biological DE signal to rank correctly.

**This hypothesis requires board scoring to validate.**

## Next Steps (All Require Operator)

1. **Score with E10.5 truth** once released: `python final_t1loop_v5/score_and_select.py`
2. **Select primary and hedge** based on actual headline scores
3. **Upload requires operator go** (R1)

## Data Sources (all governed, window-compliant)

| Source | Stages | Use |
|--------|--------|-----|
| T1 E8.5/E9.5 RNA (challenge) | released | donors, within-type change |
| T2 MERFISH heart (challenge) | E8.25/E8.75/E9.5 | state transfer, heart ladder |
| Feng 2022 (CELLxGENE) | E14.5 only | late maturation direction |
| OMG atlas (CELLxGENE) | ≤E9.5 and ≥E14.0 | lineage ladders |
| de Soysa 2019 (GEO) | E7.75/E8.25/E9.25 | proxy test board |

No data from E9.75-E13.5 was used. Literature was mechanism-only.

Credit: Challenge data from Dr Qingquan Zhang and Dr Neil Chi (UCSD).
