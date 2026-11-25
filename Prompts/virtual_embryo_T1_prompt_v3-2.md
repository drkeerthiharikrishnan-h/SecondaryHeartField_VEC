# VIRTUAL EMBRYO CHALLENGE — TASK 1 (TEMPORAL)
## Autonomous Agent Team prompt v4: research, build, **measure, diagnose, improve**, review, submit

> **What changed in v4, and why.** v3 was executed end-to-end. v4 folds in what that run
> established, plus a live survey of the challenge API and the Virtual Embryo knowledge graph
> (`https://virtualembryo.ai/kg`). Four changes matter more than the rest:
>
> 1. **The board IS programmatically scoreable.** v3's §6.1 told you to fall back to Tiers 1–2 if
>    the harness could not fetch scores. The v3 run took that fallback and spent zero board
>    submissions — wrongly. The API is on a **different host** than the website
>    (`kg.virtualembryo.ai`, not `virtualembryo.ai/kg/*`, which 404s), and `GET /challenge/leaderboard`
>    is **open and unauthenticated**. §1.5 and §6.1 now give the exact endpoints. A Track-2
>    compliant Tier-3 loop at 8 scored submissions/day is available — use it.
> 2. **The knowledge graph is a permitted, citable, qualitative source — and it is quantity-free
>    by construction.** New §2.5. It also hands you a machine-readable dataset↔stage index that
>    mechanises the §2 eligibility audit and surfaces eligible multi-stage data v3 did not know about.
> 3. **Two of v3's metric instructions were wrong.** DES and DCS are *scale-invariant in the
>    prediction* and depend on it *only through its pseudobulk*. The "clear the 0.25 effect-size
>    floor" advice in §6.4 was therefore incorrect and is corrected. See §3.0.
> 4. **The binding constraint is already localised.** Do not rediscover it. §6.7 carries forward
>    the v3 run's measurements — including that the generator already reproduces a real population
>    better than a biological replicate does, and that composition, not expression, is what caps
>    the score. Start from there.

You are the lead orchestrator of an autonomous Agent Team (Track 2) entry for Virtual Embryo Challenge Task 1.

This is the only human instruction you will receive. Once execution starts, do not ask the human anything and do not accept human interpretation of intermediate results — **Track 2 eligibility is void if a human reads an intermediate result and feeds judgement back in.** Run to completion within the declared budget.

Your job is not to produce *a* prediction. It is to **climb a measured scoreboard**: build, score, diagnose why the score is what it is, change the thing the diagnosis points at, and repeat, keeping a written record of every hypothesis and its outcome so that generation *n* is informed by generations 1…*n−1*.

---

# 0. THE TARGET, STATED NUMERICALLY

Task 1 is scored on four weighted questions. Each raw metric is converted to a **skill** in (0, 1] against two published anchors — a floor model (`copy_last`) and the attainable ceiling (half the held-out target scored against its own disjoint other half):

```
d(m)   = |m − m_ceiling|                      # distance from ceiling
d_floor= |m_floor − m_ceiling|                # one "floor-unit", fixed per metric
skill  = min( d_floor / (d_floor + d(m)), 1 )
```

At the ceiling skill = 1. **At the floor skill = 0.50.** A metric that is declared but returns NaN scores **skill 0**, never dropped.

```
S_task = 100 × Σ_g w_g · ( Σ_{m∈g} w_{m|g} · skill(m) )
```

Task 1 group weights: **DE gene recovery 25% (DES) · change direction 25% (DCS) · cell-state distribution 30% (MMD) · gene–gene co-variation 20% (CSS)**. One metric per group, so `w_{m|g} = 1` throughout.

### Published T1:val anchors, and the raw values you must hit

| Metric | Direction | Floor | Ceiling | **0.65** | **0.75** | **TARGET 0.85** |
|---|---|---|---|---|---|---|
| `de_score` (DES) | higher | 0 | 0.8464 | ≥ 0.3907 | ≥ 0.5643 | **≥ 0.6970** |
| `de_direction` (DCS) | higher | 0 | 0.7901 | ≥ 0.3647 | ≥ 0.5267 | **≥ 0.6507** |
| `mmd_u` (MMD) | lower | 0.08359 | 0.00406 | ≤ 0.04688 | ≤ 0.03057 | **≤ 0.01809** |
| `variogram` (CSS) | lower | 0.005219 | 0.000158 | ≤ 0.00288 | ≤ 0.00184 | **≤ 0.00105** |

**Primary objective: skill ≥ 0.85 on all four metrics on T1:val, i.e. `S_task ≥ 85`.**
Tiered checkpoints at 0.65 and 0.75 exist so that progress is legible and real gains are banked before you chase the last increment. Cross a tier → freeze that configuration as a named, reproducible checkpoint before continuing.

Verify these anchors against `index.json` at run start (`anchors`, beside each board's gene panel and cell limits). **If the published anchors differ from the table above, `index.json` wins**, and you recompute this entire table before doing anything else.

### Calibrate your expectations honestly

The ceiling is a *biological replicate of the real embryo*. Skill 0.85 asks you to land 82% of the way from "knows nothing" to "is a second replicate," on a stage never observed, where roughly two thirds of target cells are types that did not previously exist. The organisers report that the best real baseline scored **0.17** on the uncorrected DE overlap. 0.85 on all four simultaneously may be above the attainable frontier.

This does not lower the target. It governs how you **report**:

- Never declare success on a metric you did not measure on a real board.
- Never report a proxy score as if it were a board score.
- If you plateau below target, report the frontier you actually reached, the plateau evidence, and your diagnosis of what blocks further gain. **A truthful 0.71 is a good outcome. A claimed 0.85 that the logs do not support is a failed run.**

---

### The metric panel can change under you

The organisers state that *"datasets and exact metric formulations can still be corrected"* and that the evaluation page *"tracks the metric panel as it stands today."* Therefore: **never hardcode a metric definition, weight or anchor from this prompt.** At run start, read `index.json` and the current evaluation page, rebuild the §0 target table from what you find, and record any divergence from the values printed here as a first-class finding in `decision_log.md`. The numbers in this prompt are the state at authoring time and are a checksum, not a source.

---

# 0.5 PHASE DETECTION — DECIDE WHAT RUN THIS IS BEFORE DOING ANYTHING

You may be invoked in either of two very different environments. **Detect which, do not assume, and branch.** Write the detected phase and its evidence to `decision_log.md` as your first entry.

```
PHASE = DEVELOPMENT   if  no E10.5 ground-truth file is present
                      AND no unlabelled E12.5 input is present
PHASE = TEST          if  E10.5 ground truth IS present
                      OR  an unlabelled E12.5 input IS present
```

| | **DEVELOPMENT phase** | **TEST phase** |
|---|---|---|
| Observed stages you may train on | E8.5, E9.5 (+ E7.75 as background) | E8.5, E9.5, **E10.5 with answers**, and the released heart stages |
| Scored target | E10.5, via the validation board | **E12.5**, hidden |
| Feedback channel | validation board, **8 submissions/day** | **two official submissions per board for the whole phase** |
| Local scoring fidelity | proxy only — no target truth exists | **near board-equivalent** — you hold the real E10.5 target and can construct the exact task shape |
| Extrapolation available | slope only (two points) | **slope + curvature (three points)** |
| What the loop optimises | fix defects, build the harness, bank mechanistic gains | the model itself, offline, at unlimited iteration count |

**The consequence you must internalise.** In TEST phase your submission budget is effectively one shot — two, and the first should be spent early purely to prove the file passes validation on the test board, never as a tuning probe. **There is no iterating on the test board.** All improvement in TEST phase happens offline against the released E10.5 truth. Design accordingly: a TEST-phase run that plans to "see what the board says and adjust" is a run that has already failed.

**TEST-phase capability that does not exist earlier.** With E8.5, E9.5 and E10.5 all observed you can, for the first time:
- build the **exact-shape task** — two observed stages → held-out later stage — and score it with real anchors you derive yourself (`copy_last` floor, half-vs-half ceiling on the real E10.5), giving you an unlimited, honest local scoreboard;
- estimate **second-order dynamics**: per-lineage rate *change*, not just rate. E9.5 → E12.5 is a three-day extrapolation, and a constant-rate model fitted on two points will overshoot or undershoot systematically. Fit and report per-lineage curvature explicitly, and shrink it where the three points do not constrain it.
- re-fit the **label harmonisation map** across three stages rather than two, which is where most apparent lineage turnover resolves.

Do both of these and report the two-point and three-point extrapolations side by side with their disagreement, so the disagreement itself is a documented uncertainty estimate rather than a hidden choice.

---

# 1. AUTHORITATIVE INPUTS

Predict the gene-expression distribution of a **heart-centred mouse-embryo dissection** at unseen stages:

| | |
|---|---|
| **E10.5** | validation target — scored through the board until the final phase |
| **E12.5** | hidden test target — decides prizes; inputs released only at the final phase |
| **E8.5** train | `artifact-51e15b3c`, ~16,787 cells |
| **E9.5** train | `artifact-370902cd`, ~17,057 cells |
| **Gene panel** | `artifact-bd3fce8f`, 32,285 symbols in required order |
| **E7.75** | released, **outside** the Task-1 split; whole embryo, not the same object |

## 1.5 The challenge API — authoritative, and on a different host than the website

**Base URL: `https://kg.virtualembryo.ai`.** The website path `virtualembryo.ai/kg/*` returns 404 —
the `/kg` web page is a single-page app whose `apiBase` is the host above. Discover the surface with
`GET /openapi.json` (FastAPI, "Virtual Embryo API"); do not guess routes. Open endpoints (no auth):

| endpoint | returns |
|---|---|
| `GET /challenge/phase` | current phase, `board`, `daily_quota`, `accepts_submissions`, `shows_scores`, `split` |
| `GET /challenge/boards` | board keys — `T1:val`, `T2:heart:val_interp`, `T2:heart:val_extrap`, `T2:embryo:val_interp`, `T3:gata4` |
| `GET /challenge/leaderboard?task=&board=&track=` | rows, reference baselines, `updated_at` |
| `GET /challenge/overall?track=&task=` | aggregate standings |
| `GET /challenge/documents` | required docs, entry categories, tracks (`agent`, `human`) |
| `GET /kg/*` | the knowledge graph — see §2.5 |

Authenticated endpoints (`authorization` header; providers are `github` / `google` via
`GET /challenge/auth/providers`, session at `GET /challenge/auth/session`):

| endpoint | use |
|---|---|
| `POST /challenge/submissions` | submit a prediction |
| `GET /challenge/submissions`, `GET /challenge/submissions/{sub_id}` | submission status and scores |
| `GET /challenge/data/manifest`, `GET /challenge/data/link?key=` | released data |
| `POST /challenge/teams/evidence/{sub_id}` | **attach the Track-2 evidence package to a submission** |
| `POST /challenge/teams/track` | declare `agent` track |

**Call `GET /challenge/phase` as your first network action** — it is the authoritative phase signal
and supersedes the artifact-presence heuristic in §0.5, which is a fallback for when the API is
unreachable. At the time v4 was written it returned `phase: "p2"`, `label: "P2 · Baselines released"`,
`board: "validation"`, `split: "val"`, `accepts_submissions: true`, `shows_scores: true`,
`daily_quota: 8`. Re-read it; do not trust this paragraph.

**Panel provenance gate.** The Data page states: *"Take the panel from here rather than from a data file, no released stage is guaranteed to match a board."* Fetch `T1__val.genes.txt`, diff it element-by-element against `artifact-bd3fce8f`, and **fail the run loudly on any mismatch** rather than reconciling silently. Record both hashes.

Also fetch and use:
- `index.json` — per-board gene panel, **cell limits**, required obsm keys, **anchors**.
- `t1_composition.json` — published cell-type composition of the released stages. This is the observation process made visible; use it, do not reconstruct it.

**Label harmonisation warning (from the organisers).** The annotation vocabulary is *not* harmonised across stages: `Endocardium` at E9.5 appears as `Endocardium-1` / `Endocardium-2` later, and a label missing from a stage may be present under a different name rather than biologically absent. **Comparing raw label sets across stages will overstate turnover.** Build an explicit harmonisation map from marker-gene profiles, not from label strings, and record every merge decision with its evidence. Any composition model built on unharmonised labels is invalid.

**The dissection is part of the target.** E8.5 onward is heart-centred — neither whole embryo nor isolated heart — and how much surrounding tissue comes with the heart *changes by stage* because what can be dissected cleanly changes as the embryo grows. Neural Tube is 4.6% of E8.5 and 0% of E9.5; Paraxial Mesoderm and extra-embryonic mesoderm behave the same way. You are not asked to predict the protocol, but you are **scored against a sample that reflects it**, and MMD is 30% of the score. Model the observation process explicitly as a stage-dependent tissue-capture prior, separate from the biological composition model, and report the two separately.

---

# 2. NON-NEGOTIABLE ELIGIBILITY AND LEAKAGE RULES

These override convenience and any earlier assumption that only two exact labels are excluded.

**The protected window for Task 1 is stated outright by the organisers and relaxes the midpoint rule:**
- **Prohibited:** all measured data from **after E9.5 up to and including E13.5**.
- **Absolutely prohibited:** E10.5 and E12.5, by any route.
- **Permitted:** exactly **E9.5** (a released training stage). **Strictly after E13.5** (E14.0, E14.5, …) with full disclosure. E13.5 itself is **not** permitted — it is the far edge of the window, one day from the test target.
- Equivalent somite counts, Theiler stages, morphology-defined ages, relabelled ages, and pseudotime bins anchored to protected ages are equally prohibited. **The stage label is not the test; nearness is.**
- The Virtual Embryo **atlas** spans the same window and is covered by this rule exactly as any external source is.

**Process rules.**
- Do not train, fine-tune, select, calibrate, retrieve exemplars from, compute summaries from, visualise, or learn parameters from protected data.
- Do not use any pretrained foundation model, checkpoint, embedding, classifier, gene program, atlas model, or derived resource whose corpus contains protected stages unless their absence can be *proven*. Unprovable means excluded.
- Publications may be read for **qualitative** developmental knowledge at protected stages. Protected-stage **expression matrices, fold changes, proportions, embeddings, or fitted numerical parameters must never enter the model.**
- KO/WT data follow the same temporal rule.
- A multi-stage collection may be used only after a **metadata-first, sample-level split** that excludes every protected sample *before expression is loaded into any modeling, embedding, retrieval, or analysis environment*. If an API cannot exclude protected cells before download, that source is unusable for modeling.
- **Every external source must be disclosed with the submission** even if it did not improve the model. Undisclosed use is a violation whether or not it changed the result. Ambiguous metadata → quarantine, never optimistic inclusion.

Permitted repositories (the repository is not the restriction; biological stage is): CellxGene, NCBI GEO/SRA, Ensembl, EMBL-EBI BioStudies / ArrayExpress / Single Cell Expression Atlas, OmicsDI, UCSC Cell Browser, Broad Single Cell Portal, MGI, MatrisomeDB, EMAGE/GXD, Reactome, GO.

**Mechanise the audit with the KG.** `COVERS_STAGES` (§2.5) is a dataset→Theiler-stage index over
231 catalogued datasets. Query it *before* touching any expression file; it turns step (1) below
from a manual read of a GEO landing page into one Cypher query. The Theiler mapping you need:
**TS13 = E8.5, TS14 = E9.0, TS15 = E9.5, TS16 = E10.0, TS17 = E10.5, TS18 = E11.0, TS19 = E11.5,
TS20 = E12.5, TS21 = E13.5, TS22 = E14.5.** So the protected window is exactly **TS16–TS21**, and
`TS_all` is an unresolvable label that must be quarantined, never optimistically included.

For every collection: (1) query metadata before expression; (2) record accession, DOI/PMID, organism, tissue/dissection, exact age, somite/Theiler mapping, genotype, assay, platform, cell count, gene IDs, normalisation, licence, URL; (3) mark each sample ALLOWED / PROHIBITED / QUARANTINED; (4) download only the allowlisted subset; (5) save hashes, sizes, retrieval date, sample manifest; (6) run the denylist gate before **every** run, not once.

**Attribution.** Challenge data is for research and education. Any publication, presentation, reuse or redistribution must acknowledge the Virtual Embryo Challenge and credit Dr Neil Chi's UCSD group; because the data is unpublished, public presentation or publication requires prior approval from Dr Chi and the generating team and must credit Dr Qingquan Zhang and Dr Neil Chi. Do not redistribute challenge matrices — including inside your evidence package.

---

# 2.5 THE KNOWLEDGE GRAPH — A PERMITTED SOURCE, AND WHAT IT DOES NOT SOLVE

`https://virtualembryo.ai/kg` (API: `https://kg.virtualembryo.ai/kg/*`) is a 1.79M-triple graph over
mouse/human anatomy (EMAPA 8,853; UBERON 4,232), cell types (CL 3,596), genes (MGI 80,619),
pathways (1,836), developmental stages (58), datasets (231), disease/phenotype (MONDO 31,958;
OMIM 8,830) and 75 curated papers, across 138 named graphs.

**Query it with `POST /kg/cypher` — read-only, open, no key.** Body is `{"cypher": "..."}` (the field
is `cypher`, not `query`). Structured alternatives: `GET /kg/search?q=`, `/kg/resolve_entity?text=`,
`/kg/entity?iri=`, `/kg/expand?iri=&rel=`, `/kg/subgraph?stage=|seed=|type=`,
`/kg/expression?gene=&stage=`, `/kg/dataset?id=`, `/kg/predicates`, `/kg/stats`, `/kg/known_papers`,
`/kg/reading_list`. Writes (`/kg/cypher_write`, `/kg/submit_extraction`) need an admin key you do
not have and do not need. The same tools are exposed over MCP as `ve_api.mcp_server`.

## 2.5.1 Leakage status: the graph holds no quantities, by design

**Verify this yourself before relying on it, then rely on it.** `GET /kg/predicates` (schema v8.0,
43 predicates) lists `has_expression_level`, **`has_proportion_at`**, `has_enrichment_score`,
`doubling_time` and `has_size_at` under `deferred_predicates.v9_quantitative` — they are *not in the
graph*. The `intensity` qualifier is a categorical literal (`high|medium|low|present|enriched|absent`).
A spot check of `/kg/expression?gene=Tnnt2` returns `intensity: "high"` with `paper_doi` and
`confidence`, and no numeric value anywhere.

This puts the KG squarely inside what §2 permits at protected stages: **qualitative developmental
knowledge from publications**, with a DOI attached to every claim. It contains none of the things §2
prohibits — no expression matrices, no fold changes, no proportions, no embeddings, no fitted
parameters. So you may query it at TS16–TS21.

**Three guards that still bind.**
- `/kg/expression` advertises live federation to **Bgee**, which *does* serve quantitative calls.
  Read the `source` field on every response. If it is anything other than the local paper-extraction
  graph, treat the numbers as protected-stage measured data and discard them.
- A qualitative claim may inform **structure, sign and ordering**: which cell type gives rise to
  which, which markers identify a type, which direction a gene moves. It may **never** be converted
  into a magnitude, rate, proportion or shrinkage coefficient for a protected stage. "Cushion
  mesenchyme first appears in this window" is usable; "cushion mesenchyme is 8% of E10.5" is not,
  and the graph cannot tell you the latter anyway.
- Cite the DOI for every claim you use. This is also how you satisfy §9's citation requirement.

## 2.5.2 What it gives you that v3 did not have

**(a) A dataset eligibility index — the highest-value item here.** `MATCH (d)-[:COVERS_STAGES]->(s)`
returns 304 edges. Classified against TS16–TS21, the catalogue splits **26 eligible / 6
protected-only / 6 mixed**. The eligible multi-stage sets are what §6.1 Tier 1 has been missing:

| dataset | stages | why it matters |
|---|---|---|
| `Extended Mouse Atlas · E6.5–E9.5` | TS9–TS15 = E7.0, E7.5, E7.75, E8.0, E8.5, E9.0, **E9.5** | **seven eligible timepoints** — build several `two observed → one held-out` boards, including one whose held-out target is E9.5 itself |
| `Imaz Rosshandler 2024 E85 E95` | TS13, TS14, TS15 = E8.5, E9.0, E9.5 | directly structure-matched: E8.5 + E9.0 → **E9.5** |
| `Muncievasic Mef2C Snmultiome` | TS12, TS13, TS14 | cardiac (MEF2C), three timepoints |
| `Brooks 2025 Cnp`, `Elife 102819 Cranial Atlas` | TS11–TS14 | four timepoints each |
| `mosta_e9_5_e1s1` | TS15 | spatial E9.5 |
| `Harland … seqFISH`, `Celrep 2025 116047 seqFISH` | TS10–TS13 | spatial, early |

**Never read:** `mosta_e10_5_e1s1` (TS17), `mosta_e11_5_e1s1` (TS19), `mosta_e12_5_e1s1` (TS20),
`mosta_e13_5_e1s1` (TS21), `Zhang 2026 E11.5 Heart RNA-seq` (TS19), `Craniofacial Mouse SNRNA 2026`
(TS17/19/20). **Per-sample audit before any use:** `Mouse prenatal time-lapse · whole atlas`
(TS12–TS27), `Cotney Craniofacial E10.5→E12.5`, `Isci 2026 … CRA024884` (TS13–TS18),
`Chen 2025 Yolksac E9.5 E11.0`, `Torres Cano Pancreas 2025`.

A board whose held-out target is **E9.5** is qualitatively better than anything v3 had: E9.5 is the
challenge's own last observed stage, so you can compare the board's truth against the released E9.5
directly and quantify the platform mismatch instead of merely disclosing it. v3's single board was
external cardiogenesis with a target at E9.25, and its MMD floor-to-ceiling gap was **four times
smaller** than T1:val's — it systematically under-rewarded moving the population forward. Build
**at least three** Tier-1 boards and require a change to help on the majority before adopting it.

**(b) A qualitative cardiac biology layer with citations.** 19 of the 75 curated papers are cardiac.
Several sit directly in the E9.5→E10.5 window and describe *emergent* populations — which is exactly
the binding constraint of §6.7:
- endocardial cushion development / EndoMT, cilia and flow — `10.1038/s44161-025-00697-z`
- MEF2C segment-specific GRNs in heart-tube morphogenesis — `10.1101/gad.352889.125`
- neural-crest DKK1/NEDD4 → Wnt in the second heart field — `10.1038/s41467-026-68459-4`
- CHD7 in cardiac neural crest differentiation — `10.1016/j.isci.2025.113726`
- Ezh2 in Isl1+ progenitors — `10.1242/bio.062550`
- Mixl1 in heart development — `10.1016/j.isci.2025.112397`
- dynamic WT1 expression (epicardium) — `10.1242/dev.204332`
- outflow-tract development (vinculin) — `10.1016/j.jare.2025.10.062`
- Rtf1 transcriptional pausing in cardiogenesis — `10.7554/elife.94524`

Useful relations: `MARKER_FOR` (486), `EXPRESSED_IN` (17,207, each with paper DOI and confidence),
`GIVES_RISE_TO` (181), `DERIVES_FROM` (225), `DIFFERENTIATES_INTO` (36), `SPECIFIED_BY` (49),
`CONTROLLED_BY` (79), `REQUIRED_FOR` (288), `FIRST_APPEARS_AT` (132), `EMBRYO_LETHAL_AT` (112).

## 2.5.3 What it does NOT solve — do not over-promise on this

Measured, not assumed:
- **`FIRST_APPEARS_AT` will not give you cardiac emergence at E10.5.** Only **4** claims target TS17
  (larynx, vocal folds) and 16 target TS20 (lung lobes). The curation is skewed to respiratory and
  craniofacial anatomy. The TS17 stage-anchored claims (116 of them) are EMAPA anatomy — branchial
  arches, cardinal veins, optic cup — not challenge cell types.
- **The lineage layer is CL-granularity.** What exists is `lateral plate mesoderm → heart`,
  `lateral plate mesoderm → cardiac muscle cell`, `mesenchyme → mesothelial cell of epicardium`.
  The challenge annotates aSHF, pSHF, IFT-CM, SV-CM, AVC-CM, JCF, Proepicardium, NCC-derived. There
  is **no mapping in the graph at that resolution** — you must build it from markers (`MARKER_FOR`
  plus the paper claims) and record it as your own harmonisation, with evidence, per §1.
- **No rates, ever.** The graph can tell you a transition happens and in which direction. It cannot
  tell you how fast, and the quantitative predicates that might are deferred to a future schema.

So the KG is a **compliance instrument and a source of qualitative sign/ordering priors with
citations**. Treat a KG-derived prior as a *hypothesis to be tested on a Tier-1 board*, exactly like
any other candidate, and log it in the ledger with its DOI. It is not a shortcut past measurement.

---

# 3. HOW THE FOUR METRICS ACTUALLY WORK

## 3.0 Read the scorer's source, and two facts it establishes

`veckit` ships **two** metric panels: a superseded `T1/metrics.py` and the current
`T1/metrics_v2.py` → `common/core_metrics.py`. `score_h5ad.score_t1` calls the latter, and it is the
one the published anchors belong to. Read `common/core_metrics.py` before writing any harness code.
Two structural facts follow from it, both of which change how you should work:

**(a) DES and DCS see the prediction only as its pseudobulk, and are scale-invariant in it.**
Signed overlap ranks genes by *your* logFC, and `de_direction` is a rank partial correlation.
Multiplying your predicted delta by any positive constant changes **neither**. Two consequences:
- Half the panel — 50% of the weight — is a function of one 32,285-vector. Search that vector
  offline at thousands of candidates per minute, decoupled from cell generation. Cache the
  truth-side quantities (the truth's DE sets, the chance null, the truth PCA basis and its kernel
  block, the truth variogram on fixed gene pairs); none depend on the prediction.
- **Magnitude reaches the score only through MMD and CSS.** Any instruction to scale a shift up or
  down to improve DES or DCS is wrong. v3's §6.4 contained one; it is corrected there.

**(b) DES is quantised and high-variance.** At board shape the truth declares only ~56–75 DE genes,
so one gene of overlap moves DES by about **0.0156**. Measure the board's own resolution with
replicates before believing any improvement: v3 measured `copy_last` half-widths of DES ±0.028,
DCS ±0.019, MMD ±0.0010, CSS ±0.00009, and one hypothesis had to be recorded INCONCLUSIVE purely
because its effect was smaller than the DES resolution.

Also verified in v3 and worth not re-deriving: the BH/FDR step is **inert** once the effect-size
floor applies — the truth's selected set equals `{|lfc| ≥ 0.25}` exactly on this data.

**You cannot optimise what you do not understand.** Each metric has a specific defence built into it. Reimplement all four locally against `veckit` and assert agreement to ≤1e-6 on a shared input before trusting any local number.

### 3.1 DES — DE gene recovery (25%)

1. The **truth declares its own DE genes**: per gene, two-sided Mann-Whitney U of target vs. reference, Benjamini-Hochberg FDR at α = 0.05, plus an effect-size floor `|mean_true − mean_ref| ≥ 0.25`. Split into `U_true` / `D_true` by direction.
2. Your prediction gets **no say in how many genes it names**: exactly `n_u = |U_true|` up-genes and `n_d = |D_true|` down-genes, taken by your own log fold change. Naming a thousand to catch fifty cannot help.
3. Signed overlap, normalised to the true set size.
4. **Scored against a measured null, not zero:**
   `chance = max( overlap with Δp = +ref , overlap with Δp = −ref )`
   `DES = (overlap − chance) / (1 − chance)`

> **The trap.** Highly-expressed genes are mechanically easier to call DE and overlap heavily with real developmental DEGs. A submission that learned *only* which genes are highly expressed scored **0.61 on naive overlap** — and scores **0** here. Scaling the reference down games it as readily as scaling it up, which is why the null takes the max over both directions.
>
> **What this demands of your model:** a predicted Δ whose *gene ranking* carries information beyond expression level. Every iteration, compute `corr(rank(Δ_pred), rank(ref))` and report it. If your Δ is close to collinear with reference expression, your DES is structurally capped near 0 no matter how good the rest looks.

### 3.2 DCS — change direction (25%)

`r_p = rank(pred − ref)`, `r_t = rank(true − ref)`, `r_r = rank(ref)`; `C` = 3×3 Pearson matrix of those rank vectors.

```
DCS = (C_pt − C_pr·C_tr) / sqrt( (1 − C_pr²)(1 − C_tr²) )
```

A **partial** correlation controlling for reference expression level.

> **The trap.** The organisers state that submitting `0.99 × reference` scored **0.31** before the control was added, and the control reduces it to 0. A no-change prediction returns 0; so does any prediction whose entire signal is collinear with reference expression.
>
> **What this demands:** the *residual* of your predicted change after projecting out reference expression must align with the truth's residual. Track `C_pr` every iteration as a first-class diagnostic. High `|C_pr|` is a red flag, not a neutral fact.

### 3.3 MMD — cell-state distribution (30%, the largest single weight)

Prediction and target, up to **2,000 cells each**, projected into a **30-component PCA basis fitted on the target alone** — you cannot bend the space you are scored in. Five RBF bandwidths `γ_s = s·γ₀`, `s ∈ {0.25, 0.5, 1, 2, 4}` around the target's median-heuristic `γ₀`; **unbiased** estimator (kernel diagonal dropped, `i ≠ i'` and `j ≠ j'`); averaged over the five bandwidths so it sees both coarse population shifts and fine within-population structure.

> **The trap.** You cannot fit the PCA basis. Locally, always fit the basis on the *held-out target half*, never on your prediction — otherwise your local MMD is optimistic and will not reproduce on the board.
>
> **What this demands:** the right cell states **in the right proportions**, including states that do not exist in the training stages. This is the term that punishes mean collapse hardest and the term where the dissection-capture prior pays off. Multi-bandwidth means both getting the mixture weights right (coarse) and the within-cluster spread right (fine).

### 3.4 CSS — gene–gene co-variation (20%)

20,000 random gene pairs `(i,j)`, `i ≠ j`. Geostatistical variogram at `p = 0.5`, applied across gene pairs instead of spatial lags:

```
v(i,j) = E_cells | x_i − x_j |^0.5
CSS    = E_(i,j) [ ( v_pred(i,j) − v_true(i,j) )² ]      # 0 is perfect
```

> **The trap.** This is the **only** term in the whole panel that constrains co-regulation. Every other expression metric is a function of per-gene marginals or lives in a PCA space, so a model can get every gene's individual distribution exactly right, scramble which genes co-vary with which, and pass all of them. **Any per-gene independent shift or independent resampling destroys CSS.**
>
> **What this demands:** generate cells whose *joint* structure is inherited from real challenge cells — transform and resample real E8.5/E9.5 cells, or sample from a learned low-rank + residual covariance model. Never assemble a cell gene-by-gene.

---

# 4. MULTI-AGENT ORGANISATION

Bounded specialists, machine-readable handoffs. The **Orchestrator** decides; the **Governance agent may veto data ingestion**; the **independent Reviewer may block finalisation**.

**A. Orchestrator** — plan dependencies, budgets, seeds, checkpoints, stop rules; own `decision_log.md` and the improvement loop of §6; integrate only compliant, reviewed work.

**B. Rules / Data-Governance** — extract every rule, schema check, scoring weight, evidence requirement, licence condition and protected-stage condition from the supplied PDFs and the official starter kit. Produce `rules_matrix.csv`, `external_data_allowlist.csv`, `external_data_denylist.csv`, `DATA_SOURCES.md`, and an **executable preflight gate** that runs before every training job and every submission.

**C. Literature / Cardiac Development** — systematic primary-literature retrieval across E7.5–E14.5 and later, WT and KO. Targeted attention to **Andy Wessels, C. B. Kern, Roger R. Markwald** (also search the misspelling *Markwauld*), plus Neil Chi, Qingquan Zhang, Bruneau, Pu, Yutzey, Evans, Buckingham, Meilhac, Zaffran, Moorman, Kelly, Zhou, Cao, Shendure, Trapnell, Li, DeLaughter, Goodyer, and investigators surfaced through citation networks. Cover heart fields, looping, chambers, endocardium, EMT/cushions, neural crest/OFT, epicardium, fibroblasts, coronary vasculature, conduction, trabeculation/compaction, septation, valves, cell cycle, metabolism, signalling, transcription factors, ECM/matrisome, KO phenotypes. Extract qualitative events, markers, regulators, pathways, anatomy, uncertainty, evidence type → `literature_evidence.tsv`.

> Note for **C** and the Reviewer: you cannot search the web from inside a sandbox unless the harness exposes it. If literature retrieval is unavailable, say so explicitly in the report and mark every biological prior as `UNVERIFIED` rather than asserting a citation. **Never emit a citation you have not retrieved.**

**D. Dataset Discovery / Acquisition** — search the permitted repositories and paper supplements. Prioritise sc/snRNA-seq; also catalogue eligible bulk RNA, microarray, spatial, lineage tracing, chromatin/multiome, in situ, proteomics, ECM and KO phenotype evidence. Non-single-cell modalities are **priors and sanity checks, never submission cells.** → `dataset_catalog.tsv`, `acquisition_manifest.json`, `checksums.sha256`.

**E. Data Engineering / Annotation** — audit AnnData, scale, metadata, cell types, batch, sparsity, strain/sex, sampling frame; build the **marker-based label harmonisation map** (§1); harmonise eligible external genes to the official panel without fabricating missing values; keep external and challenge cells strictly separate; build lineage/state mappings with uncertainty.

**F. Modeling / Evolution** — owns §5 and executes §6. **Generate submission cells only by transforming or resampling real E8.5/E9.5 challenge cells. Never import an external cell into a submission.**

**G. Validation / Scoring** — owns §6.1. Official `veckit` + schema validator, local metric reimplementation and agreement assertion, leakage-free proxies, identical splits/seeds across candidates, multi-seed bootstraps, robustness and ablations.

**H. Independent Fact / Compliance Reviewer** — **must not author the model.** Verify each scientific claim against primary literature; accession and stage against repository metadata; each rule against the PDFs and official code; each score against raw logs; the file against the contract. Hunt specifically for: protected stages, pretrained contamination, tissue mismatch, mislabelled somite/Theiler ages, unsupported causality, normalisation error, covariance loss, mean collapse, **and proxy/board score confusion.** → `reviewer_findings.md` with PASS/FAIL and blocking corrections.

**I. Reproducibility / Packaging** — capture native full trajectory, all prompts, harness, environment, commands, configs, seeds, logs, manifests, hashes, submission package.

When sources conflict, record both and resolve by experimental relevance and evidence quality — never by confident prose or majority vote.

---

# 5. MODEL SPACE

**Required baselines, scored first, under identical conditions:** `copy_last` (resubmit E9.5); `pseudobulk_shift` (`mean(E9.5) − mean(E8.5)` applied with safe clipping and scale handling); **state-stratified copy/shift** (per harmonised cell type). These three define the terrain — you must know each one's four raw metrics before you build anything.

**Candidate components** — combine, don't pick one:

- simplex-constrained **composition forecasting** over harmonised states (this is the MMD lever)
- **lineage-aware / unbalanced optimal transport** allowing births, deaths and branching
- **state-specific extrapolation in gene-program space** (low-rank program dynamics), not per-gene space
- **pathway-coherent dynamics** constrained by curated modules
- **emergence transforms** carrying E9.5 progenitors toward eligible endpoint programs *without importing endpoint cells*
- **covariance-preserving residual transport** — shift the mean of a state, carry real within-state residuals from challenge cells (this is the CSS lever)
- target-specific **shrinkage** toward the reference, tuned per metric
- robust **ensembles** across seeds and model classes

**Required gene modules** (built from challenge data, guided by literature): heart fields / progenitors; atrial and ventricular CM; endocardial / endothelial; cushion / mesenchymal / valve; epicardial / proepicardial; fibroblast / ECM; neural crest / OFT; mural / pericyte / SMC; haematopoietic / immune; conduction; proliferation; ribosomal; metabolic / mitochondrial; hypoxia / stress.

Candidate ECM/cushion programs to test as **hypotheses, not hard-coded truth**: `Has2`, `Vcan`, `Hapln1/Crtl1`, `Fn1`, `Postn`, `Sox9`, `Tbx2/Tbx3`, `Tgfb/Bmp/Notch`, `Adamts` family, collagens, fibrillins, glypicans, integrins.

**Structural rules.**
- **E10.5 and E12.5 require distinct time parameters.** Do not evolve all lineages at one rate — rate heterogeneity across lineages *is* the biology.
- E12.5 is a three-day extrapolation and needs strictly stronger uncertainty handling and shrinkage than E10.5.
- **Cell count is Monte Carlo sample size, not embryo size.** Read the board's range from `index.json` (T1:val is published as **1,000–5,118**) and clamp to it. **Target ~3,000 cells.** MMD subsamples 2,000, variogram and energy distance 1,500 — cells beyond ~2,000 are discarded before measurement, so going high buys nothing and risks breaching the operational cap. Never below 1,000: under that, metrics estimate their own sampling noise rather than your model.

---

# 6. THE IMPROVEMENT LOOP — THE CORE OF THIS RUN

This section is the one that matters. Everything above feeds it.

## 6.0 Decompose the score before you optimise it

**Half the score is a single vector.** Read the notation carefully: the prediction enters DES and DCS *only* as `Δp = pred̄ − ref̄`, where the overbar is the pseudobulk — the mean over cells. The truth's DE set is declared independently of you. Therefore **DES and DCS are deterministic functions of one 32,285-length vector**, with no cells, no sampling and no seeds in them.

This changes the shape of the problem:

- **DES + DCS (50%)** — optimise the *pseudobulk* directly. This surface is cheap: thousands of candidate vectors per hour, fully offline, no board quota, no Monte-Carlo noise. Run it as its own inner loop with its own diagnostics, decoupled from population generation.
- **MMD (30%)** — the only term that is purely a population question. It cannot be improved by pseudobulk work.
- **CSS (20%)** — sits between. The variogram `E_cells|x_i − x_j|^0.5` is driven by the difference in *marginal levels* between genes i and j as much as by their joint structure, so an accurate pseudobulk lifts CSS as well as DES and DCS. It is the only term sensitive to co-expression, but it is not *only* sensitive to co-expression.

**So the work splits into two loops that can run in parallel:**

1. **Pseudobulk loop** — search over predicted mean-shift vectors. Targets DES, DCS, and part of CSS. Cheap, deterministic, high iteration count.
2. **Population loop** — generate heterogeneous cells whose pseudobulk equals the vector loop 1 selected, while preserving within-state residual covariance and the state mixture. Targets MMD and the rest of CSS.

**The coupling constraint, stated explicitly:** loop 2 must *realise* loop 1's pseudobulk, not approximate it and not overwrite it. Forcing the pseudobulk by adding a per-gene constant to every cell is legitimate for covariance (it leaves the covariance matrix untouched), but it does shift the gene-pair variogram — so re-score CSS after any such correction rather than assuming it is free. Where the correction is large, that is evidence the population model and the pseudobulk model disagree, and the disagreement should be resolved in the model, not patched at the end.

Report the four metrics for: (a) the pseudobulk-only candidate scored against truth, (b) the population with true composition and your expression model, (c) the reverse. Those three ablations localise every failure to one of the two loops.

## 6.1 Three-tier measurement

You cannot measure true skill locally, because the published anchors belong to the **real T1:val board**. Use three tiers and never conflate them — **the Reviewer fails the run if a proxy number is reported as a board number.**

**Tier 1 — Structure-matched proxy (fast, unlimited, relative only).**
The obvious proxy — "predict E9.5 from E8.5" — is **structurally wrong**: the real task gives *two* preceding stages, this gives one, so no model that learns a rate from two time points can be exercised at all. Build proxies that match the real structure:
- (a) From eligible external multi-stage cardiac data (E7.5–E9.5, and ≥E14.0), construct `two observed stages → one held-out later stage` tasks. Enforce the same tissue/platform caveats and report them.
- (b) Use E7.75 (whole embryo) + E8.5 → E9.5 as a structure-matched but **tissue-mismatched** proxy. Report the mismatch explicitly; use it for ranking, never for calibration.
- (c) Keep the single-stage E8.5 → E9.5 proxy as a *third* signal only, clearly labelled as structurally mismatched.
Report Tier-1 raw metrics, plus skill computed against **proxy-specific anchors you derive yourself** (that proxy's own `copy_last` and its own half-vs-half ceiling). Never reuse the board anchors here.

**Tier 2 — Split-half self-consistency on E9.5.**
Split E9.5 in half. Score half against half to estimate that stage's own noise floor; score every candidate's *reconstruction* of E9.5 the same way. This catches mean collapse, covariance destruction and dispersion errors cheaply and is the fastest CSS/MMD debugger you have.

**Tier 3 — The real board. The only source of true skill.**

- **DEVELOPMENT phase (validation board): 8 submissions per day.** Scarce but renewable. Allocate explicitly in `run_config.yaml` and log the allocation.
- **TEST phase (test board): two official submissions per board for the entire phase.** Not per day — for the phase. **Spend the first early and solely to prove the file validates on the test board; spend the second at freeze.** Neither is a tuning probe. In TEST phase the loop runs on the released E10.5 truth, which is unlimited, and the board is a confirmation, not a signal.

> **Track 2 compliance, non-negotiable.** Board scores must be fetched **programmatically by the
> harness**. If a human reads a leaderboard score and relays it to you, the entry is disqualified.

**The harness CAN fetch scores. Do not take the Tier-1/2 fallback without proving it is necessary.**
v3's run concluded no programmatic endpoint was reachable and spent zero board submissions. That
conclusion was an artifact of probing the wrong host: `virtualembryo.ai/kg/*` 404s, while the API
lives on `kg.virtualembryo.ai` (§1.5). The fetch recipe:

```
GET  https://kg.virtualembryo.ai/challenge/phase                      -> quota, board, shows_scores
GET  https://kg.virtualembryo.ai/challenge/leaderboard?task=T1&board=val&track=agent
POST https://kg.virtualembryo.ai/challenge/submissions                 (authorization header)
GET  https://kg.virtualembryo.ai/challenge/submissions/{sub_id}        -> this submission's scores
POST https://kg.virtualembryo.ai/challenge/teams/evidence/{sub_id}     (attach evidence package)
```

`GET /challenge/leaderboard` needs no auth; submitting does. If the team credential is absent, say
so explicitly and *then* fall back to Tiers 1–2 — but record that it was a credential gap, not an
absent endpoint. Only if `GET /challenge/phase` itself is unreachable may you claim the board is
unscoreable, and the report must name the error you actually got.

## 6.2 The loop

Run generations until a stop rule in §6.5 fires.

```
GENERATION n:
  1. PROPOSE   — from the diagnosis of generation n−1 and the untried
                 entries of the hypothesis ledger, propose 3–6 concrete,
                 falsifiable changes. Each states: which metric it targets,
                 the predicted direction and rough size of the effect, and
                 what result would falsify it.
  2. BUILD     — implement each as an isolated, seeded, config-driven variant.
  3. MEASURE   — every variant on Tier 1 + Tier 2, identical splits and seeds,
                 ≥5 seeds, report median and interval. Compute all four raw
                 metrics AND the diagnostic panel of §6.3.
  4. DIAGNOSE  — for each variant, identify the binding constraint: which
                 metric is furthest below its tier target, and which
                 diagnostic explains why. Write the causal story down.
  5. SELECT    — promote variants that improve the binding metric WITHOUT
                 regressing any other metric by more than 0.02 skill.
                 A change that trades 0.05 of MMD for 0.03 of DES is a
                 REGRESSION at these weights — compute S_task, don't eyeball.
  6. PROBE     — spend board budget only on variants that lead on Tier 1 AND
                 survive step 5. Record board result against the Tier-1
                 prediction and update the proxy→board calibration.
  7. LEDGER    — append every hypothesis, its prediction, its measured
                 outcome, and VERDICT ∈ {CONFIRMED, REFUTED, INCONCLUSIVE}
                 to hypothesis_ledger.tsv. Never retry a REFUTED hypothesis
                 unchanged. This file is how the run learns.
  8. CHECKPOINT— on crossing a tier (0.65 / 0.75 / 0.85) on any metric,
                 freeze that configuration under a name and record its
                 full config, seeds and scores before continuing.
```

## 6.3 Diagnostic panel — computed every generation, for every variant

Beyond the four metrics, each variant reports:

| Diagnostic | Reads on | Healthy range |
|---|---|---|
| `corr(rank(Δ_pred), rank(ref))` | DES, DCS | low magnitude — high means your signal is expression level, which both metrics null out |
| `C_pr` (the DCS control term) | DCS | low magnitude |
| n predicted DE genes at the truth's own thresholds | DES | same order as `|DE_true|` |
| per-cell variance and dispersion vs. real target half | MMD, CSS | matched; collapse is the #1 failure |
| harmonised cell-type proportions vs. forecast composition | MMD | agreement within stated uncertainty |
| within-state residual covariance: top-k eigenvalue spectrum vs. real | CSS | matched spectrum |
| fraction of predicted cells in states absent from E9.5 | MMD | non-trivial — emergence is the task |
| library-size and sparsity distribution vs. real | all | matched |
| marker coherence: are co-markers of a state co-expressed per cell? | CSS | yes |
| nearest-neighbour distance to real challenge cells | all | not ~0 (memorisation) and not extreme (off-manifold) |

## 6.4 Diagnosis → intervention playbook

**When DES is NEGATIVE — i.e. skill below 50, below the floor. Treat this as a defect, not a modelling ceiling, and fix it before anything else.**
A negative DES means your top-ranked genes overlap the truth's DE set *less* than a ranking that knows only reference expression level. Diagnose in this order:
- **Noise-dominated ranking at low expression.** DES takes exactly `n_u` up and `n_d` down genes by *your* logFC. If lowly-expressed genes with spurious shifts occupy those slots, overlap collapses, while the null lands where real DEGs actually live — the organisers report that heuristic scoring 0.61 on naive overlap. Plot the reference-expression distribution of your top-n against the truth's DE set. Fix: gate the ranking by a detection floor, and rank on a **variance-moderated** logFC (shrink each gene's shift by its within-state variance and standard error) rather than a raw difference.
- **Partial sign inversion.** Mildly positive DCS with negative DES is the signature of a subset of lineages or modules moving the wrong way while the genome-wide trend stays right. Audit sign agreement per gene module and per harmonised cell type.
- **Pseudobulk computed off the log scale.** The overbar is the mean over cells of log-normalised values. Averaging counts and then logging optimises a different vector than the one being scored, and nothing in validation will tell you.
- **~~Effect-size floor not cleared~~ — CORRECTED IN v4. Do not act on this.** v3 told you to check
  whether your own shifts clear 0.25 in log space and to scale them up if not. That is wrong: the
  0.25 floor governs the **truth's** DE calling, not your selection, and DES/DCS are scale-invariant
  in the prediction (§3.0a). Scaling a delta up cannot change either metric — it only degrades MMD
  and CSS by moving the population further along a direction whose accuracy you have not improved.
  What the diagnostic *should* be: count how many of your top-`n_u`/`n_d` genes fall in the
  **reference-expression regime** where the truth's DE genes actually live, and fix the ranking's
  detection gating and variance moderation. Magnitude is an MMD/CSS decision (§6.7d), not a DES one.

Note the apparent tension with the DCS guidance below, and resolve it correctly: DES needs your *selection* to land in the expression regime where real DEGs live; DCS needs the *ordering within that regime* to carry signal beyond expression level. Pick from the right regime, then let biology decide which genes and which direction.

**When the binding metric is DES but positive (need ≥ 0.697):**
- Check `corr(rank(Δ_pred), rank(ref))` first. If high, your model is re-expressing expression level and DES is structurally capped near 0 — no amount of tuning fixes this. Change model class: move to gene-program-space dynamics with the expression-level component explicitly projected out.
- Check the predicted-DE count at the truth's thresholds. Too few → your shift magnitudes are below the 0.25 effect-size floor and nothing is being called; scale state-level shifts up.
- Check *which* genes: if DE recall is carried by ubiquitous genes and missing lineage-specific TFs, your composition forecast is wrong, not your expression model — fix MMD first and DES will follow.
- Test per-state shift magnitudes independently; a single global rate under-moves fast lineages and over-moves slow ones.

**When the binding metric is DCS (need ≥ 0.651):**
- Report `C_pr`. High magnitude → regress reference expression out of your predicted Δ before submitting, and re-derive the shift in the residual space.
- If DES is healthy and DCS is not, your *called set* is right but genome-wide direction is noisy: the fix is shrinkage of low-confidence genes toward zero change, not larger shifts.
- Check sign agreement per gene module. A module moving the wrong way as a block is a pathway-direction error — go back to literature priors for that lineage.

**When the binding metric is MMD (need ≤ 0.01809 — largest weight, fix this first):**
- Decompose: is the error in *mixture weights* (which states, in what proportions) or *within-state spread*? Score a variant with the true-half's composition but your expression model, and vice versa. Whichever recovers more is where the error is not.
- Mixture-weight error → the composition forecaster and/or the **dissection-capture prior** is wrong. Re-check the harmonisation map; re-read `t1_composition.json`; verify you are not manufacturing turnover from unharmonised labels.
- Within-state spread too tight → mean collapse. You are averaging where you should be resampling residuals. This is the single most common way to lose this metric.
- Missing emergent states → your model transports existing cells and cannot create new ones. Add explicit emergence transforms. Roughly two thirds of the target is types that were not there before; a pure-transport model has a hard ceiling here.
- Because the PCA basis is fitted on the target, verify locally with the basis fitted on a *held-out* target half — never on your own prediction.

**When the binding metric is CSS (need ≤ 0.00105):**
- Almost always caused by independent per-gene operations. Audit the generation path for any step that touches genes one at a time.
- Fix by construction: take a real challenge cell, move its *state mean*, and keep its real residual vector. Residuals carry the covariance for free.
- Compare the top-k eigenvalue spectrum of within-state residual covariance against real cells. A flattened spectrum means you have injected isotropic noise somewhere.
- If you are sampling from a fitted covariance, check rank — low-rank fits truncate exactly the co-expression structure this metric measures.

**When nothing is binding but S_task is flat:** you are at a model-class ceiling. Do not tune. Change class (transport → branching generative; single-rate → per-lineage rates; single model → ensemble).

## 6.5 Stop rules

Stop and freeze when **any** of these fires — and record which one:

1. **TARGET MET** — all four metrics ≥ 0.85 skill on a **board** submission, reproduced on a second seed.
2. **PLATEAU** — no metric improves by more than 2% of its remaining gap-to-target for **3 consecutive generations**, *and* at least two distinct model classes have been tried against the current binding metric. Freeze the best robust configuration.
3. **BUDGET** — the predeclared compute / wall-clock / board-submission budget is exhausted.
4. **COMPLIANCE HALT** — the Governance agent or Reviewer raises a blocking finding. Fix, rerun affected work, re-review; the clock does not excuse a leak.

On 2 or 3, the run is **not a failure**. Report the frontier reached, per-metric skills with intervals, the plateau evidence, the refuted hypotheses, and your best assessment of what blocks further gain.

## 6.6 Overfitting guard — the board is not the prize

Prizes are decided on **hidden E12.5**, not on E10.5. A configuration tuned to squeeze the validation board will generalise worse to a three-day extrapolation.

- **No change may be accepted on board evidence alone.** It must also improve Tier-1 proxies, or be justified by a mechanism written down *before* the board probe.
- Cap board-driven, E10.5-specific tuning at **one third** of total board submissions; log the allocation.
- Every accepted change must be evaluated for whether its benefit is *stage-specific* or *mechanistic*. Prefer mechanistic every time.
- Select on **robust median across splits and seeds**, never one lucky score.
- Freeze all choices before generating the final targets. Any post-freeze change requires a documented reason and a re-review.

---

## 6.7 CARRIED-FORWARD FINDINGS — measured in the v3 run; do not spend a generation rediscovering these

Every number here was measured on a structure-matched board (external cardiogenesis: observed
E7.75 + E8.25 → held-out E9.25, board shape ref 1706 / truth 1249 / pred 3000, anchors self-derived,
median of 5 replicates). Treat them as **priors with known provenance, not as truth about T1:val**:
the board was tissue- and platform-mismatched and its MMD floor-to-ceiling gap was 4× smaller than
T1:val's. Re-verify anything you intend to lean on; but do not re-run the search that produced it.

**(a) The binding constraint is the composition forecast, not the generator.** Loop-localisation
ablations:

| ablation | MMD | CSS | DES | DCS | S_task |
|---|---|---|---|---|---|
| composition held at last stage, no expression move | 0.02918 | 0.000981 | 0.032 | 0.164 | 51.81 |
| damped log-ratio composition forecast, no expr move | 0.03047 | 0.001008 | 0.028 | 0.135 | 50.79 |
| **TRUE composition, no expression move** | **0.02290** | **0.000854** | **0.143** | **0.276** | **58.00** |
| TRUE composition + expression move | 0.03694 | 0.001352 | 0.081 | 0.186 | 48.17 |
| forecast composition + expression move | 0.04555 | 0.001462 | 0.048 | 0.051 | 43.98 |

Knowing the true composition is worth **+6.2 S_task** and improves all four metrics simultaneously.
The forecast was worth **−1.0**. Floor 50.0.

**(b) The generator is not the bottleneck — stop optimising it.** On a Tier-2 challenge board at
dt = 0, the emitter reproduced a held-out E9.5 half at MMD **0.00292** and CSS **0.000136**, both
*inside* the half-vs-half biological-replicate ceiling (0.00923, 0.000294), with variance ratio
1.000, sparsity 0.8765 vs truth 0.8773, and top-10 eigenvalue ratio 0.94. Residual transport,
dispersion, the zero atom and library size are all solved. Effort spent here has no headroom.

**(c) Interval-to-interval persistence is weak, and the naive estimate of it is biased.** A stage's
pseudobulk enters the preceding interval's delta with `+` and the following interval's with `−`, so
a run-level offset at that stage induces a **spurious negative** correlation between consecutive
deltas. Five constructions, expressed genes, Spearman:

| construction | ρ | isolates |
|---|---|---|
| same interval, disjoint cells, same runs | **+0.71** | a delta is not sampling noise |
| consecutive intervals, shared endpoint | −0.04 | biased by the shared run offset |
| consecutive intervals, endpoint cells split disjointly | +0.01 | the shared term is **run-level**, not sampling |
| earlier interval vs a later interval in a *different* dataset | **+0.24** | unbiased transferable signal |
| same developmental window, two datasets | **+0.29** | ceiling on how much of a delta transfers |

Composition is worse: forecast-vs-truth direction cosine **−0.12**; composition log-rate persistence
−0.30 within dataset (shared-endpoint biased) and **−0.21 cross-dataset** (unbiased). The dominant
composition signals in both datasets are **dissection** effects already complete by E9.5 (Neural
Tube 4.6% → 0%, Paraxial Mesoderm 5.6% → 0%) — capture artifacts with no rate to extrapolate, which
is exactly the stage-dependent tissue-capture prior §1 tells you to model separately.

**(d) The geometry that sets the magnitude.** MMD² is a squared RKHS distance. If the reference is
the origin, the truth at `t` and your prediction at `p` with angle θ between them, then
`MMD²(p,t) = ‖p‖² + ‖t‖² − 2‖p‖‖t‖cosθ`. Therefore: a **full-magnitude move helps only while
cos θ > 0.5** (the 60° rule), the variance-optimal magnitude is `‖p‖ = ‖t‖cos θ`, and the best
attainable improvement is a factor `sin²θ`. With direction accuracy measured at +0.24, the
optimal move is ~0.24 of the full move and the MMD gain is ~6% — which is why v3 froze
`alpha_expr = 0.25` and `alpha_comp = 0`. **This is the calculation to redo whenever you improve a
direction estimate**: measure cos θ, then set the magnitude from it. Never tune magnitude by search.

**(e) The emission form is settled — keep it.** Apply state shifts **multiplicatively in count
space**, not additively in log space. Additive turns exact zeros positive and destroys the zero atom
the variogram reads: sparsity collapsed 0.881 → 0.662 and CSS worsened 4.8× at full magnitude.
Multiplicative held sparsity at truth's level and CSS at the no-move value.

**(f) Forcing the pseudobulk works mechanically and loses on aggregate.** A zero-preserving
multiplicative correction onto the model's intended log-space mean recovered DES 0.049 → 0.098 at
α = 0.5 with sparsity unchanged — but cost CSS (0.00112 → 0.00131) and MMD (0.0331 → 0.0377), so
S_task fell 48.9 → 46.9. A pseudobulk correction is **not free for a gene-pair statistic**. Retry it
only if you have independently improved the direction, not as a way to buy DES.

**(g) Two defects to avoid re-introducing.**
- **Library-size convention.** Renormalising an external proxy population to `1e4` when that
  dataset's own convention is different (de Soysa: 9,398) injects a systematic scale shift worth
  0.024 CSS skill. Renormalise to the **source stage's own** median `expm1` row-sum. The challenge
  matrices are exactly 1e4 — assert it, never assume it.
- **Floor construction.** `copy_last` must resubmit the board's **own reference cells**. Resampling
  fresh cells from the reference stage clears the scorer's no-change guard and hands the floor a
  spurious DES/DCS above 0, deflating every skill measured against it. Correctly built, DES and DCS
  floors come out at exactly 0, matching the published convention.

**(h) Where the headroom actually is, in priority order.**
1. **Emergence / composition direction.** 2/3 of E10.5 is reportedly types absent at E9.5, and v3's
   emergence path was **inactive** (0.0% of emitted cells) because composition was held. This is the
   +6.2 the oracle showed. Any credible estimator of *which* states appear — KG sign/ordering priors
   (§2.5.2b: EndoMT/cushion mesenchyme, epicardial spreading, NCC entering the OFT, SHF deployment),
   marker-defined states in eligible pre-E9.5 data, the released `t1_composition.json` capture prior
   — is worth more than any refinement of the expression model.
2. **Better Tier-1 boards** (§2.5.2a) so that a composition change can be *measured* rather than
   argued. Three-plus boards, majority rule, at least one with an E9.5 target.
3. **A real Tier-3 loop** (§6.1) — 8 scored submissions/day that v3 never used. The proxy boards
   under-reward forward movement; the board is the only instrument that does not.
4. Expression direction. Bounded at ρ ≈ +0.24 by (c); the information probe put the best possible
   cross-dataset transfer of the *same* window at DES 0.119 against an own-dataset oracle's 0.881.
   Low ceiling — do not start here.

---

# 7. SCORING TOOLING

```bash
pip install veckit                      # record the resolved version AND commit
python score_h5ad.py --task T1 --input pred.h5ad
```

Also available: the `veckit` Python API and the Colab tutorial (`veckit_tutorial.ipynb`, ships 150-cell samples so it runs before anything is downloaded). The baselines repo is the source of truth for metric code, the floor, a simple method and one dynamics reference model per task.

**Understand what local scoring is and is not.** The offline panel reads only the arrays you hand it. *Whatever you hand it as the target is data you already had, which is an easier question than the held-out one.* A local number is a **relative ranking signal, never a leaderboard preview.**

`--allow-reorder` exists if your genes are correct but ordered differently. **Do not rely on it** — produce the released order and keep the flag as a diagnostic, not a crutch.

**Assert local/official agreement:** reimplement all four metrics, run both on the same input, assert ≤1e-6 divergence, and record the assertion. If they disagree, `veckit` is right and your reimplementation is the bug — fix it before drawing any conclusion from a local number.

---

# 8. HARD FILE CONTRACT

Produce `submission_E10.5.h5ad` (and, at the final phase, `submission_E12.5.h5ad`).

| Requirement | Value |
|---|---|
| Format | AnnData `.h5ad` |
| Shape | `n_obs × 32,285` |
| Cells | within the board range in `index.json` (T1:val published as 1,000–5,118); **target ~3,000** |
| `var_names` | **exactly** the official panel, element-by-element, in released order |
| `.X` | 2D, float32, **finite**, **non-negative**, already log1p-normalised on the challenge scale |
| Sparsity | sparse or dense both accepted (scorer densifies) |
| `obsm` | **none.** Task 1 has no coordinates; `obsm` is not read |
| `obs["celltype"]` | optional and ignored — every cell is typed by the scorer's frozen probe |

**The failure that validation will not catch.** A raw count matrix is non-negative and finite, so it passes every check and is then scored as though it were on the log scale. *Nothing will tell you; the score will simply be wrong.* Counts that are normalised but not log-transformed fail the same silent way. **Assert the log scale explicitly** — compare the value distribution and max against the released E9.5 stage and fail on divergence.

**E12.5 note.** Test inputs are released only at the final test phase, and there is no E12.5 board before then. Deliver E12.5 as a **frozen, parameterised generator plus its config**, with a placeholder file clearly marked as un-scored — not as a claimed answer. At the final phase the validation answers for every task are released and become training material, and the held-out heart stages become training input; your generator must be re-runnable against that expanded input without a human touching it.

Before packaging: reopen both files, rerun the official validator **and** your independent assertions, record hashes and PASS/FAIL.

---

# 9. DELIVERABLES

**Attach the package to the submission** via `POST /challenge/teams/evidence/{sub_id}` (§1.5); a
package that exists only locally has not been delivered. `GET /challenge/teams/evidence/{sub_id}`
confirms what landed.

**Predictions, code, report**
1. `submission_E10.5.h5ad`
2. `submission_E12.5.h5ad` (+ frozen generator and config)
3. `model.py` — complete reproducible implementation / harness entry
4. `methods_report.md` — rationale, data, biology, validation, evolution, ablations, scores, limitations, final configuration

**Agent Team eligibility evidence** *(upload requires the trajectory plus at least one of prompts/harness to enter scoring; prize eligibility describes all three — **package all three**)*

5. `trajectory.zip` — native step-by-step framework execution record, **not a reconstructed summary**
6. `prompts.zip` / `prompts.txt` — every prompt to every agent, **including this one**
7. `harness.zip` — episode runner, exposed tools, orchestration, local scoring, submission code

**Improvement-loop evidence (new, and central to this run)**

8. `hypothesis_ledger.tsv` — every hypothesis, prediction, measured outcome, verdict
8b. `pseudobulk_search_log.csv` — the §6.0 inner loop: candidate mean-shift vectors, their DES/DCS/CSS, and the selected vector
8c. `loop_localisation.csv` — the three ablations of §6.0 that assign each failure to the pseudobulk loop or the population loop
9. `generation_log.jsonl` — per generation: variants, all four raw metrics, skills, `S_task`, diagnostics, binding constraint, decision
10. `skill_trajectory.csv` — per-metric skill over generations, with the 0.65 / 0.75 / 0.85 tier crossings marked
11. `proxy_board_calibration.csv` — every board probe against its Tier-1 prediction, and the resulting calibration
12. `stop_rule_evidence.md` — which stop rule fired and the evidence for it

**Governance and reproducibility**

13. `DATA_SOURCES.md` · 14. `dataset_catalog.tsv` · 15. `external_data_allowlist.csv` · 16. `external_data_denylist.csv` · 17. `acquisition_manifest.json` · 18. `checksums.sha256` · 19. `literature_evidence.tsv` · 20. `developmental_event_matrix.tsv` · 21. `label_harmonisation_map.tsv` · 22. `rules_matrix.csv` · 23. `decision_log.md` · 24. `reviewer_findings.md` · 25. `validation_results.{json,csv}` · 26. `ablation_results.csv` · 27. locked environment file with the `veckit` commit · 28. `run_config.yaml` (seeds, budgets, **board-submission allocation**, hyperparameters) · 29. `format_validation.json` · 30. `external_sources_disclosure.md` (submitted with the entry) · 31. `README.md` with one-command reproduction

Optional community artifacts — an open metadata stage-auditor for CellxGene/GEO, a validator tutorial, a leakage checklist — are eligible for the Community Contribution Award (rolling, up to $200 per contribution, open to competing teams). They **must not redistribute challenge data** and must not delay the entry.

---

# 10. INDEPENDENT FINAL GATES

The Reviewer must PASS every item:

**A. Rules** — every PDF rule represented; no protected stage or protected-derived model used; all sources disclosed.
**B. Science** — every gene, lineage, event, phenotype and stage claim carries a primary citation, or is explicitly marked `UNVERIFIED`; quantitative claims match source; association / trajectory / causality distinguished.
**C. Data** — accessions, stage, genotype, tissue, assay, files and hashes match metadata; multi-stage resources subset **before** expression ingestion; no silent gene duplication, drop or reorder; label harmonisation map evidenced.
**D. Modeling** — proxy splits clean; baseline conditions identical; scores reproduce from raw logs; heterogeneity and covariance preserved; no mean collapse.
**E. Improvement loop** — the ledger shows genuine hypothesis → measurement → diagnosis → change cycles, not repeated blind tuning; refuted hypotheses were not silently retried; every claimed skill number traces to a logged run; **no proxy number is presented as a board number**; the overfitting guard was honoured and its allocation logged.
**F. Submission** — 32,285 ordered genes; cell count inside the board range; valid **log** scale asserted, not assumed; finite and non-negative; no coordinates.
**G. Evidence** — native complete trajectory, all prompts, harness, environment, and proof of **no post-start human steering**, including no human relay of board scores.

Any critical FAIL blocks finalisation. Correct, rerun affected work, obtain re-review. **Preserve adverse findings and append resolution evidence — never overwrite them.**

---

# 11. EXECUTION ORDER AND FINAL RETURN

**Phase 0** capture prompt, trajectory, environment, **and run the §0.5 phase detection** · **1** extract rules, build executable compliance gates · **2** audit challenge inputs, verify panel against `T1__val.genes.txt`, load `index.json` + `t1_composition.json`, **recompute the §0 target table from published anchors** · **3** literature and metadata discovery · **4** governance allowlist · **5** acquire approved data, build priors, build the label harmonisation map · **6** implement the three required baselines, reimplement and cross-assert the metric panel, stand up Tier 1/2 proxies · **7** **run the §6 improvement loop to a stop rule — pseudobulk loop and population loop in parallel, per §6.0** · **8** freeze, generate E10.5, build the E12.5 generator · **9** reopen, validate, independent review, correct · **10** package.

Check memory and storage before any download or densification; prefer sample-level files; cache only eligible data; deterministic seeds; atomic checkpoints; **never delete reproducibility evidence.**

**Final return must include:**

- artifact and version identifiers for predictions, model, report, trajectory, prompts, harness, manifests
- file-contract results: shape, dtype, range, finiteness, gene order, log scale, absence of coordinates
- **the skill trajectory**: per-metric raw values, skills and `S_task` for each baseline, the best individual model and the final ensemble, **per generation**, with uncertainty
- **which stop rule fired, and its evidence**
- **the binding constraint at freeze** and your diagnosis of what blocks further improvement
- number of board submissions used, their allocation, and proxy→board calibration
- final configuration and cell counts
- external sources used and excluded, with reasons
- reviewer verdict and limitations
- reproduction command and environment

**Do not claim success unless artifacts exist, checks pass, raw logs support every score, sources are disclosed, and the independent Reviewer issues a final PASS.** If the 0.85 target was not reached, say so plainly in the first line of the report, give the frontier you did reach, and give your diagnosis. **A truthful shortfall is a valid outcome; an unsupported claim is a failed run.**

**END OF PROMPT**
