# VEC P3 method form — answers (SHF-donor-transport-v18)

## What is shared, and what differs across tasks?
Shared: one method, real-cell donor transport, for Task 1, Task 2 and Task 3. Every submitted cell is a real, released, measured cell (a donor); no profile is synthesised and there is no generative model. One harness (data lanes, format gate, pre-registration log, sha256 locks) builds every file, and every file is rebuilt by a locked agent run without human steering.
Differs: only a small task-specific head that moves the donor cells, where the tasks themselves differ (gene count, presence of coordinates, time versus genotype):
- Task 1: real E10.5 cells moved by their cell state's within-type change (E10.5 minus E9.5), in count space and zero-preserving, with an unbalanced optimal-transport composition step one horizon ahead.
- Task 2 embryo: an occupancy scaffold between the two bracketing stages (E7.5 : E8.0 = 80 : 20), filled with real cells of both brackets.
- Task 2 heart (first submission): isotropic growth scaling of donor coordinates.
- Task 3: a knockout response template applied to a fraction of wild-type cells, coordinates unchanged.
There is no per-task unrelated model.

## Method summary
Real-cell donor transport. Each prediction is a set of real released cells with a task-specific displacement.
T1 (T1-DN, 5,000 cells): E10.5 donors shifted by their state's E9.5-to-E10.5 within-type change; the earlier stage is thinned to donor depth before fitting so the change carries no sequencing-depth component; composition continued one horizon by unbalanced OT.
T2 embryo (E-RM, 1,000 cells): Dice-optimal voxel set of the bracket occupancy mixture (E7.5 : E8.0 = 80 : 20), filled 50 : 50 with real cells of both brackets; expression mixed in log space with each cell's nearest-state partner in the other bracket.
T3 beta-catenin (K-2B, 7,000 cells): uniform subsample of wild-type E8.75 cells, coordinates verbatim; 50 % of cells shifted by three times a response template from the two released Gata4 knockouts (pan-tissue component outside the Cre lineages, Gata4 lineage response inside them). This is a stated hypothesis, not validated on the test gene.
Candidates were compared on local replicas of the board scorer; live scores were used only to choose among prepared files, never to build one. Files were rebuilt bit-identically by locked agent runs (run C: T1, T2 embryo; run D: T3) with fixed prompt, harness and configuration.

## Data used
Released training stages of Tasks 1-3 and the official P2 validation release obtained through the P3 opt-in (E7.5 embryo, E8.5 and E10.5 heart, E10.5 RNA, the two Gata4 knockouts at E8.75), as Rules section 10 permits. Submitted-file inputs: E9.5 and E10.5 RNA (T1); E7.5 and E8.0 embryo (T2); E8.75 wild-type and the two E8.75 Gata4 knockouts (T3). External data: none in any submitted file. Tested and rejected: Feng 2022 (E14.5) and OMG 2024 (E14.0 and later) as late anchors for Task 1. Data credit: Dr Qingquan Zhang and Dr Neil Chi (UCSD).

## Pre-trained models
None. No pre-trained or foundation model produces, embeds or scores any cell. The agent (Claude Science, model string as recorded by the runs: claude-fable-5-2) wrote and ran the code; it is not part of the prediction.

## External code used
Open-source Python libraries: numpy, scipy, pandas, scikit-learn, scanpy, anndata, h5py (Python 3.11; full list in the run's pip freeze). veckit 0.1.1 (https://github.com/aristoteleo/veckit, commit 46d41e63f42a9aab815db20b742feeccd249cb17), pinned copy used only for local scoring before the lock; not used inside the locked runs. All method code (harness_v18) is our own.

## Your code link (optional)
https://github.com/drkeerthiharikrishnan-h/SecondaryHeartField_VEC

## Reproduction instructions (optional)
1. Python 3.11 with the libraries above (pip freeze in the run C trajectory bundle, logs_v18/pip_freeze.txt).
2. Place the released challenge data at the paths in harness_v18/paths.json; harness_v18/INPUT_MANIFEST_v16.json lists every input with its sha256 (35 files).
3. Set PYTHONPATH=agent_run/harness_v18 and VEC_WORK_DIR=<a work folder>.
4. Run the locked-run prompts: agent_run/prompts_v18/ (run C: T1, T2 embryo, T3 K-2A) and agent_run/prompts_v18_runD/ (run D: T3 K-2B). The build scripts actually run are in the trajectory bundles (logs_v18/scripts/build_T1.py, build_T2_embryo.py, build_T3.py).
5. Check outputs against the registered sha256: T1 f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd; T2 embryo c979f9e8f3074c4c8bda32c0b2dd3ef5d80b5106b970f89b10c3a197835a3c30; T3 K-2B c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9. Builds are deterministic (seed 0) and reproduced bit-identically.
