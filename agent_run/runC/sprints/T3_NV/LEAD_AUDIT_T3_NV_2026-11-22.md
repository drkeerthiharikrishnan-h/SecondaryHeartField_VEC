# Lead audit — T3 sprint "NV" (22 Nov 2026)
Written by the Claude Science lead session of task S2 (model id as read from the platform: claude-fable-5-2). The sprint ran in one sub-agent, which recorded its model id as claude-opus-5-5. Wall time 31 minutes.

## Verdict
**The pre-registered adoption rule FAILED on all four items. The method is not adopted.** Pre-registration: `PREREG_T3_NV_2026-11-22.md` (written before dispatch). Sub-agent report: `SPRINT_T3_NV_REPORT.md`.

| Rule item | Result (sub-agent, 5 scorer seeds) |
|---|---|
| 1. Gata4 beats wt_identity on DES, DCS and headline by +3 on K1 and K1b | FAIL. K1 headline 44.13 vs 48.50; K1b 47.95 vs 51.30 |
| 2. Mab21l2 the same on K2 | FAIL. 46.55 vs 50.56 |
| 3. Real gene ranks first or second of 21 against matched random genes | FAIL. Gata4 rank 14 of 21; Mab21l2 rank 21 of 21 |
| 4. MMD >= 50 and variogram >= 45 on every board | FAIL. Variogram 28.28, 34.15, 30.46 |
Severity is at the floor (50) on all three boards. No sensitivity variant S1-S6 beats wt_identity on any board (sub-agent report).

## Independent check by the lead (own code, not the sub-agent's module; no scorer)
Low-minus-high template per cell state with depth quintiles, pooled over states, compared with the true knockout pseudobulk shift over the 500 panel genes (target gene excluded):
| Template | Truth | Pearson, all genes | Pearson, truth DE genes | Sign-correct on DE genes |
|---|---|---|---|---|
| Gata4 (atlas E8.5, 12 states) | Gata4 KO_2 | 0.016 | -0.042 (103 genes) | 0.563 |
| Gata4 | Gata4 KO_1 | 0.131 | 0.166 (76 genes) | 0.566 |
| Mab21l2 (atlas E9.5, 8 states) | Mab21l2 KO | -0.104 | -0.173 (89 genes) | 0.404 |
The target gene's own entry is strongly negative in both templates (-1.195 and -0.958), so the low/high split works as intended. The templates carry no usable direction for their own knockouts. This agrees with the sub-agent's result. My check pools states and does not use compartments or the size step, so its numbers differ slightly from the sub-agent's.

## What follows
- The beta-catenin NV file `T3_bcatenin_NV_primary.h5ad` (sha256 10d01b56892209ab2e8c117cea55b65e790fa47da22136d1208fbe0a0138daa0) was built for the record. By the rule it is not eligible.
- T3 falls back to the owner's pick: K-2A (lock files of 22 Nov ready) or K-2B.
- Sub-agent deviations (all minor, listed in its report): tie-breaking details; 3 empty depth bins among the controls; S3 and S4 details; two Mab21l2 controls without a used state in one compartment; compartment label sets chosen by name.
- Not in the folder: `env.sh` (shell scripts are refused by the folder save).
