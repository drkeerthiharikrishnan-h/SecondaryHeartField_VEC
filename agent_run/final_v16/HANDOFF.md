# HANDOFF — after run v16_P3_runA (2026-10-29T04:53:11.876983+00:00)

## State
* All four shot-1 files are built, gated, reviewed (PASS) and pre-registered; **none has been POSTed** — the platform required operator approval for the submission step and no human was available (R9). Quota: 0/2 used on every board (as of preflight).
* To complete run A: approve the submission step (the agent re-raises exactly R8: `format_only` probe → check `bundle_key` → POST with Idempotency-Key = sha256 → evidence ×3 within 10 min → poll ≤ 60 min), in the order T3 → T2 heart → T2 embryo → T1, then record headline + per-metric skills in REPORT_v16 §3 and apply §6.3.
* Before the heart POST decide on the `uns.t2_heart_build.donor` absolute-path string (operator name inside the file). Leaving it is what the lock produces; changing it is a new lock (re-zip, new sha, new pre-registration).

## What run B should test (unchanged from the prompt, conditional on run A's scores)
* **T1** depth direction: CSS ≥ 70 & headline ≥ 71 → T1-B (λ 1.5, h 2); CSS < 60 → T1-C (deepest-60 % donors); 60–70 → hold / T1-D (κ 0.8) only with evidence. Never κ < 0.8 without it.
* **T2 embryo** occupancy branch: occupancy_dice skill < 50 → E-B (67:33 hedge); ≥ 90 → hold or E-C (pure E7.5 shape).
* **T3**: headline ≥ 58 → K-B (`T3_pan_m1_card05`); K-C stays an upper bound only.
* **T2 heart**: hold after one scale guess; H-B (1.90) is the only other pre-registered scale. Composition reweighting stays closed.

## Harness notes for the next lock
* `lanes/t2_embryo.py` should import `_PROPER_FLIPS` from `harness_v16/veckit_pin` (currently v15 path; source-identical today).
* `lanes/t2_heart.py build_H` should store the donor as a relative path.
* T1 count caches (`cache/E9.5_counts.npz`, `cache_v15/counts/E10.5_counts.npz`) should be added to the manifest with sha256 (reviewer T1 recommendation).
* The pre-lock T1 candidate files predate the lane's final edit; their sha256 values are not a valid R3 reference — this run's `builds_v16.jsonl` is.
