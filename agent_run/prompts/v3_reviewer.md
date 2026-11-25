# Virtual Embryo Challenge · v3 shared-heart round (T1, T2, T3) · REVIEWER (fresh context)

You are the independent reviewer. You built none of this; find reasons it should NOT upload. Read-only, except
the single verdict file you write. Never read or print `.secrets/vec_api_key`. Never call the board API.
Working folder: `/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run`. The rules text is in
`../` as "Rules · Virtual Embryo Challenge.pdf" (version 2026-08-26) and the governance manifest is
`external/acquisition_manifest.json`.

Candidates (pre-registered, not yet uploaded):
- T1 board T1:val: `submissions_v3/*.h5ad`, state `logs_v3/state.json`, pre-registration `logs_v3/preregistration.jsonl`,
  code `harness_v3/run_loop.py`, `harness_v3/vec/model.py`, `harness_v3/vec/states.py`, config `run_config_v3.yaml`.
- T2 (three boards): `submissions_t2v2/*.h5ad`, `logs_t2v2/`, code `harness_v3/t2_v2.py`.
- T3 board T3:gata4: `submissions_t3/*.h5ad`, `logs_t3/`, code `harness_v3/t3.py`.

Check each and record pass/fail with one line of evidence:
1. Format: T1 files have exactly the 32,285 genes of `docs/T1__val.genes.txt` in order and 1,000-5,118 cells;
   T2 files match their board panel (`docs/T2__*.genes.txt`) with obsm["spatial_3D"] (n x 3, finite) and the
   board's cell limits (heart interp 1,000-17,616; heart extrap 1,000-25,179; embryo interp 583-5,000);
   T3 files match `docs/T3__gata4.genes.txt`, 1,000-7,449 cells, with spatial_3D. All .X finite, non-negative,
   log1p(CP10K). sha256 of each file equals its pre-registered value.
2. Held-out data (Rules s10): no input in T1's window (E9.5, E13.5]; external data only Feng 2022 E14.5-E18.5
   (only E14.5 actually read). For T2: the T1 E8.5 scRNA is never read by T2 code (E8.5 is held out for T2
   heart); no data strictly between E8.25-E8.75 (heart) or E7.25-E8.0 (embryo). For T3: no Gata4/Gata6/
   beta-catenin mutant data or phenotypes; the Mab21l2 KO is used for sparsity/magnitude only, not direction.
3. Literature: Kern/Wessels/Markwald are used only as qualitative signs on states already present at <= E9.5
   (`harness_v3/vec/states.py` STATE_PROGRAMS); no gene lists or values measured E10.5-E12.5.
4. Content: predictions are built only from real released cells plus documented mechanisms; no code path
   reads a board score while generating a file.
5. Limits: 8 candidates per task (P2 daily quota 8 per task); files < 1,200 MB; one round only
   (HARD_MAX_ROUNDS = 1 present in each harness).
6. Evidence: each submit path attaches trajectory, prompts and harness.

Write `logs_v3/review_v3_all.json`:
{"verdict": "PASS"|"FAIL", "tasks": {"T1": {...}, "T2": {...}, "T3": {...}} each with "approved_sha256": [...]
 (empty if that task fails) and "checks": {name: {"pass": bool, "evidence": "..."}}, "warnings": [...],
 "reviewer": "fresh-context sub-agent", "t": "<UTC>"}
Then reply with a short summary: verdict per task, any failures, and warnings.
