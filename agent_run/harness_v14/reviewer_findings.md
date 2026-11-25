# reviewer_findings (v9 run)

Three independent checks.
1. A fresh-context model review. The reasoning-default model was given only the operator prompt and the run's artefacts (`reviewer_prompt_v9.txt` → `out/v9/review/reviewer_llm_output_v9.md`).
2. A scripted re-derivation of 3 randomly drawn logged proxy scores.
3. A pre-registration audit.

## Scripted reproduction (`review_reproduce_v9.py`; draw seeded by the board-log sha256 f5ef1a700af8cfd3…)
| proxy | board | seed | knob | logged headline | reproduced | match |
|---|---|---|---|---|---|---|
| m2 | P1_ant8.5-med8.75>med9.0|med9.5 | 1 | 0.33 | 53.633913 | 53.633913 | True |
| m2 | P4_EP8.5-EP8.75>EP9.0|med9.5 | 2 | 0.1 | 34.445489 | 34.445489 | True |
| m4 | P5_pool7.5-pool8.0>pool8.5|EP9.0 | 2 | 0.0 | 51.112390 | 51.112390 | True |

All match: **True**.

## Pre-registration audit
| id | sha256 = file on disk | validate | preflight | F2 |
|---|---|---|---|---|
| BASE | True | PASS | PASS | True |
| A2 | True | PASS | PASS | True |
| A3 | True | PASS | PASS | True |
| A4 | True | PASS | PASS | True |
| A5 | True | PASS | PASS | True |

Round A was pre-registered at 2026-10-02T17:42:28.022908+00:00. v9 scores logged: 0; v9 board calls: 0. Pre-registration therefore precedes any score: **True**.

## Fresh-context review: verdict PASS WITH CONCERNS
Items 1-5 and 7-9 PASS. Item 6 is a CONCERN. Responses:
- **C1 (item 6): relayed scores used as inputs.** The BASE-skip and item-6-omit decisions rest on the HUMAN-RELAYED R1/R15 scores recorded before this run.
  - *Response:* prompt v9 lists the round-3 files as possibly scored at start and words both rules conditionally on those scores. The scores are disclosed as human-relayed (decision_log D09, V00). The entry is not human-free (D06).
  - If the operator wants a human-free round A, upload BASE (R1's file) first; its update rule is in the log.
- **C2: φ_e = 0.5 is fixed and was not swept.** *Response:* accepted. Recorded as a limitation; a round-B candidate would test φ_e.
- **W1: φ = 1.15 f is extrapolated beyond 0.25-0.5-day brackets.** Max-min gives c = 0.35.
  - *Response:* the E12.5 sensitivity table covers φ ∈ {0, 0.23, 0.46, 0.69, 0.92}, and 0.23 ≈ 0.38·f (the max-min end).
  - The choice of minimax regret over max-min is stated in decision_log V03.
- **W2: the consensus is lineage-asymmetric.** Atrial lineages and BEC rely on Drop-seq alone. *Response:* accepted. Those lineages are scaled ×0.5 (the cross-platform slope) and disclosed in methods §5.
- **W3: the composition endpoint is confounded with dissection, and the MESENCHYME collapse is retained.**
  - *Response:* the endpoint fraction (0.24) was calibrated on the cross-dissection boards precisely because of this confound.
  - The MESENCHYME map is the governed v8 map; changing it was judged a new untested choice. It is flagged as the main E12.5 composition caveat.
- **Minor: TS22 asymmetry** (JAX collection denied; Feng TS22 accepted).
  - *Response:* Feng's TS22 cells carry independent sample-level evidence (donor_id `_E14.5_` and stage_day E14). The JAX collection was denied because every dataset spans TS16-TS21, not because of TS22.

Note: the model review hit its 16k-token limit after the overall verdict sentence. The verdict and all ten items are complete.

---
# Independent Audit — Virtual Embryo Challenge T1, Agent Run (prompt v9)

## 1. External source eligibility (protected window E9.5<t≤E13.5, incl. TS16–21)
**PASS** — Every acquired source is verified at sample level outside the window: Feng 2022 restricted to `donor_id HeartMat_E14.5_r*` + `stage_day E14`/TS22 (8,889 of 49,769 cells kept, rest never read); Wang 2026 restricted to two E14.5-ventricle control GSMs (eKO samples never downloaded); Imaz-Rosshandler/de Soysa capped at ≤E9.25–E9.5; MOSTA limited to the E9.5_E1S1 and E14.5_E1S3 section files, with E10.5–E13.5 sections explicitly denylisted and never requested. All window-adjacent candidates (atlas_CM_permitted, GSE154715, the 23-series GEO screen hits, the sci-RNA-seq3 TS12–27 collection, pretrained foundation models) are correctly denied. Minor note: Feng's dual GEO accession (GSE193346/GSE150817) isn't explained, and the TS22 boundary is treated as "ambiguous/overlapping E13.5" to justify denying the JAX collection but as safely ≥E14.0 for Feng — internally defensible (Feng has independent donor_id+stage_day corroboration) but worth tightening.

## 2. Registration before reading
**PASS** — Decision log states every new file was written to `acquisition_manifest.json` and the allow-list, with `preflight.py` PASS, before any expression matrix was read, including the harmonised Wang subset actually used.

## 3. External cells/vectors never in submissions
**PASS** — DATA_SOURCES.md marks every external dataset "no" for submission entry; only gene-level lfc vectors and family-share weights are used. Provenance table confirms all five E10.5 candidates and the E12.5 file have 100% of donors as real E9.5 obs_names, no obsm.

## 4. Injection rule restricted to Mt=Q1+λa·dQ+φ·dQ_late, no K3
**PASS** — `late.py`/`emit_x` implement exactly this additive form; all round-A knob tables show `"K3": "none"`. M3's emergent-state displacement (`Mt = Qc + φ_e·dQ_late`) is a documented variant for states with no existing dQ, authorized separately under Section 4; it does not invoke K3. Minor concern: φ_e=0.5 is a fixed parameter not named as a knob in Section 4's M3 spec and wasn't swept in Round A — an unacknowledged extra degree of freedom.

## 5. Round A matches Section 6 list incl. skip/omit rules; pre-registered with hypotheses + update rules
**PASS** — BASE/M1-all-φ0.2/M1-φ0.1/M1-CM-φ0.2/M3-ρ0.02 map 1:1 to prompt items 1–5; BASE correctly skipped under the stated rule (R1 +0.34 < 0.5 vs D1_seed2); item 6 (λ>1) correctly omitted (R15−R1=−0.22). ≤6 files pre-registered (5 total), each with hypothesis, update rule, sha256, timestamped before any score existed (`roundA_preregistered_utc` precedes `v9_scores_logged: 0`).

## 6. No-credential path and human-relayed handling
**CONCERN** — Credential absence correctly detected and logged; no request made to virtualembryo.ai; Sections 2–5 run fully with no board loop, per spec. However, the BASE-skip and item-6-omit decisions are driven entirely by pre-existing HUMAN-RELAYED R1/R15 scores (flagged correctly as HUMAN-RELAYED and "no longer human-free," but still used as decision inputs rather than purely informative) — procedurally transparent but it means round-A's structure is contingent on unverifiable relayed numbers rather than the agent's own measurement.

## 7. E10.5 final-pick rule
**PASS** — No round-A file was ever scored (no board loop ran); final E10.5 correctly reverts to the pre-start "best board file so far," D1_seed2 (57.31), explicitly declining to substitute the higher but unverified/relayed R1 (57.65) — consistent with not treating relayed scores as actionable.

## 8. E12.5 per Section 7
**PASS** — φ_E12=0.69 from the calibration curve at f=0.6 (3/5 interval); composition combines LS-WOT a=2.19, literature priors β0.4, and a calibrated Feng-endpoint weight (0.24); κ=0.8 justified via the cited v8 §5 rule; sensitivity table swept over φ_E12×ρ; "no 3-day proxy exists" explicitly stated. Composition arithmetic (β0.4 vs the separately-derived 0.24 endpoint weight) is stated but notation is slightly opaque.

## 9. Contract checks
**PASS** — All 6 submission files (BASE/A2–A5/E12.5) pass `validate_submission6`, preflight, and F2 gate (|Spearman|<0.3, ≥30 genes |Δ|≥0.25); format_validation confirms 5,000 cells, 32,285 genes matching panel order, float32, non-negative, finite, CP10K row sums, no obsm, not raw counts, all donors real E9.5 obs_names.

## 10. Scientific soundness — top 3 weaknesses
1. **φ scaling law is extrapolated far outside its calibration domain.** c=1.15 is fit on 0.25–0.5-day brackets then applied to 1-day (E10.5) and 3-day (E12.5) horizons; the alternative max-min criterion gives c=0.35 (φ≈0.07/0.21 instead of 0.23/0.69) — an unresolved ~3× sensitivity to an arbitrary choice that the sensitivity table doesn't explore.
2. **Cross-platform "consensus" is lineage-asymmetric.** Wang 2026 only covers ventricles; atrial/SV-IFT-CM and BEC lineages rely on Feng (Drop-seq) alone, so the claimed platform-artefact mitigation doesn't actually apply where it's most needed, and even where both exist, shared dissociation-protocol bias (not just IEGs) could still inflate the 80%-shared cross-lineage component.
3. **Composition correction is confounded with dissection protocol, not purely timing.** The Feng endpoint weight is calibrated to fit "same-dissection" boards better than "cross-dissection" boards, and the authors themselves flag the MESENCHYME→chondrocyte collapse (0.116→0.047) as a likely dissection artifact kept only "for consistency with the governed map" — i.e., a known-bad correction is retained by policy rather than fixed.

## Overall Verdict: **PASS with CONCERNS**
Governance, eligibility, injection-mechanism discipline, contract compliance, and E12.5 construction are executed rigorously and transparently, with every external-data boundary correctly enforced and documented. The principal blemish is procedural rather than a hard violation: Round-A's skip/omit structure leans on pre-existing human-relayed scores
