# D1 — heart scale factor for shot 2 (confirmed 30 Oct 2026, permitted evidence only)
Shot-2 file: E9.5 heart cells x 2.0, 20,000 cells (`b2f5c4a41f9f07e8`). Shot-1 skills were NOT used (rules: scores select, never compute).
Evidence (prelock_v15/t2_heart_sizes.json, released data + atlas S0012160612002473 cube-root volume ratios):
- measured RMS radii: E8.75 217 um, E9.5 335 um, E10.5 441 um (E10.5 is a different dissection, 29 % pharyngeal mesoderm -> its radius and the
  E9.5->E10.5 step x1.32 are biased HIGH);
- linear continuation of the E9.5->E10.5 log step over 3 days: x2.29 (upper bound, inherits the dissection bias);
- atlas E10.5->E12.5 cube-root volume ratio 1.53-1.77 x measured E9.5->E10.5 step 1.32 = x2.02-2.33 (same bias);
- fits across the released ladder (E8.5-E10.5) give x1.8-1.9 for the same horizon.
x2.0 sits at the low edge of the biased range and above the ladder fits; a x1.15 error either way costs <= 1.5 headline (scale metric weight 8.3 %).
Decision: keep x2.0. No E10.5 cells (MMD floor on this board), no composition edits.
