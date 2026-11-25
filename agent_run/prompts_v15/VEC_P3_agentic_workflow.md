# Virtual Embryo Challenge · P3 agentic workflow (team Second Heart Field, Agent track)

Written 28 Oct 2026 from the live challenge pages/API (phase, contract, leaderboards pulled 15:28 UTC) and the 16
prior sessions (board log of 42 T1 submissions, REPORT_v14, VEC_learnings_and_P3_plan, reviewer findings).
Deadline: **final submissions due 2 Dec 2026** (official evaluation 4 Dec, winners 11 Dec).

---

## 1. Live facts that fix the design (verified 28 Oct)

| Fact | Value | Source |
|---|---|---|
| Phase | **P3**, test split, `accepts_submissions: true`, `data_open: true` | `kg.virtualembryo.ai/challenge/phase` |
| Our quota | **0 / 2 official submissions used on each of the 4 test boards**; 8 uploads/day; format checks free | `/challenge/integration/quota` (team Second Heart Field, track agent) |
| Validation answers | Released **only by explicit opt-in** on the data page (opening the page is not opt-in). Access does not consume a P3 attempt. Official E10.5 files are the *sole* exception to the held-out rule; external data in (E9.5, E13.5] stays prohibited (E13.5 itself included); anything **after E13.5** allowed with disclosure (Rules §10, changed 28 Oct). The team keeps a conservative internal margin of ≥ E14.0 — a policy, not the rule | Rules §10 + team governance |
| T1:test contract | E12.5 target, 32,285 genes (same list + sha as T1:val), **min 638 / max 5118 cells**, no coords | `virtualembryo.ai/challenge/panels/index.json` |
| **T1:test reference stage** | **E9.5**, not E10.5: `max_cells = 3 × max(truth_half, ref_cells)` = 3 × 1706 (E9.5's 10 % subsample); truth half ≈ 638 cells. Confirmed by the board: a "Last-Observed" (E10.5-copy) entry scores 69.4, impossible if copy_last were E10.5 | Data page cap rule + leaderboard |
| T2:heart:test_extrap | E12.5, 500 genes (same sha as val), 1000–34,641 cells (truth half ≈ 11,547) | index.json |
| T2:embryo:test_interp | E7.75, **497 genes, new panel sha `68d63317ac18edac`** (val was 498) — download `T2__embryo__test_interp.genes.txt` | index.json |
| T3:bcatenin | E8.75 β-catenin KO, 500 genes (heart sha), 1000–7449 cells | index.json |
| Test anchors | **not published** (`anchors: null`) — local skill numbers for the test horizon must use locally computed anchors | index.json |

### Test leaderboards on day 2 of P3 (28 Oct)

| Board | #1 | Agent #1 | Floor-type entries | What separates the top |
|---|---|---|---|---|
| T1:test | 74.64 GISL (DES 67 / DCS 75 / MMD 81 / CSS 74) | **73.06 Ablation** | E10.5-copy ≈ 69.4 ("Parallax-Last-Observed") | +5 over E10.5-copy from a late anchor: "E10.5 cells + Wu E16.5 anchor 50 %" = 72.1; "heartonly_sqrt_bracket_cpca_cons" = 74.6 |
| T2:heart:test_extrap | 56.19 | 52.76 dzchen | most teams **< 50** (MMD 35–50) | nobody has it; scale_log_ratio 74–89 is the only metric people win |
| T2:embryo:test_interp | 73.53 **YB-Salvectors (agent)** | same | — | **occupancy_dice 100 (top 3) vs 2–16 (everyone else)** ≈ +7.8 headline |
| T3:bcatenin | 67.02 **dzchen (agent)** | same | wt_identity = 54.3 (rank 11/21) | severity_slope 80–89 + DES/DCS 65–71; MMD/variogram < 50 for nearly all |

Only 3–4 agent teams have posted; the P2 agent field had ~86 teams, so expect the cut-offs to rise. Overall standing =
T1 + mean(T2 boards) + T3; a board never attempted counts 0.

### Targets (what the workflow is built to deliver, with today's boards as the yardstick)

| Board | Floor-safe base | Target shot 1 | Stretch shot 2 |
|---|---|---|---|
| T1 | E10.5 donors verbatim ≈ 69 | ≥ 71 | 74+ |
| T2 heart | E10.5 heart verbatim = 50 | ≥ 52 | 55+ |
| T2 embryo | bracket of real E7.5/E8.0 cells ≈ 68 | ≥ 71 | 74+ |
| T3 | WT E8.75 verbatim ≈ 54 | ≥ 60 | 66+ |
| **Total** | ≈ 184 | **≈ 192** | ≈ 205 |

≈ 192 would be first in the Agent track and top-3 overall as of today.

---

## 2. What 16 sessions taught us (board-verified; every item is a rule in the prompt)

### 2.1 Positive, keep
1. **Real-cell donor transport beats synthesis.** Every predicted cell is a real released cell (resampled, moved, or convex-mixed). Co-variation (CSS) and local structure are inherited. All of our 50.8–57.7 T1 band came from this; mean-shift and quantile-flow baselines scored 47–50.
2. **Depth thinning κ ≈ 0.63 gave CSS +10** (57.5 → 68.6) at MMD −4; κ must be *re-tuned on the real scorer*, never carried over.
3. **Forward cell-state progression is what MMD rewards.** λ = 0.25 (pull back toward reference) cost MMD −8.
4. **Pre-registration (sha256 + hypothesis + falsifier before submission) is what made negative results usable.** Keep it.
5. **Board noise ≈ ±0.12 headline; treat < 0.30 as a tie.**

### 2.2 Negative, closed (each cost points on the board)
1. Post-hoc pseudobulk correction in every form: TA/TB/TBc/TB15 rescaling (55.1–56.4), log-space de-trend, **T-fix S1 (56.20: DES −2.8, MMD −2.6)**, K3 forced continuation (**48.99 / 50.44**). The level-correlated Δ carried real DE signal; removing it after emission destroys it.
2. Any per-cell renormalisation with cell-dependent factors (moves every cell in the truth-fitted PC basis → MMD loss).
3. Maturation donor tilt (S2 β 0.5: MMD −0.7); "more cardiomyocytes" composition (51.2, the worst); un-thinning top-6000 genes (50.8, CSS −17).
4. **Uncalibrated proxies.** Local proxies said 72–98 while the board said 50–57, on every one of 7 proxy boards. Rule: no knob is adopted unless it wins on a board whose scorer, truth and anchors are the real ones or an exact structural replica with locally computed anchors.
5. Circular success metrics (rho_cont vs the Δ it was built from).

### 2.3 Process failures (each is a hard gate now)
1. Three rejections for cell count / gene panel → **format gate with the board's own `index.json` limits, every file, before any POST**.
2. **Three of five v14 slots lapsed because a POST waited on an operator approval across the deadline** → the submission path must be pre-authorised end-to-end inside the lock, and every shot has a hard UTC time box.
3. Human-relayed scores and screenshot loops → nothing enters the run except the agent's own API reads.
4. Assistant/model identifiers once reached a payload → payload fields come only from `run_config.board_identity` (empty allowed).
5. veckit version drift (0.1.1 vs 0.1.2) → pin the commit, record it in the trajectory.
6. Local scoring needs ≤ 2 min per T1 file; a 300-candidate sweep fits in an afternoon on 18 cores — so the loop is local, and the board is used only twice.

### 2.4 Why DE sat below the floor (43–47.5 on every T1 entry) and why that changes now
DES subtracts a null built from reference expression level; DCS partials level out. Our Δ was dominated by a
level-correlated artifact (ρ(Δ, level) −0.6) created by the transport + thinning on E9.5 donors. On the test board
the reference is E9.5 and the donors are **E10.5 cells**, so the baseline Δ is a *measured* one-day change; the
artifact mechanism (moving E9.5 cells to a guessed E10.5) is gone. DES/DCS now have to be *protected*, not created.

---

## 3. The new leverage: exact local boards

With E10.5 (and the other validation answers) in hand, every board has an honest structural replica:

| Test board | Structure | Local replica(s), all from released + permitted data | Anchors |
|---|---|---|---|
| T1 E12.5: ref E9.5, donors E10.5, +2 d | ref t−2, donor t−1, target t | **B1: ref E8.5, donors E9.5 → target E10.5** (identical structure, 1 d shorter) | computed locally (copy_last E8.5 floor; E10.5 half-vs-half ceiling) |
| | late-anchor bracket | **B2: donors E9.5 + E14.5 anchor → E10.5, ref E9.5** = the exact T1:val board (published anchors) | published |
| | | **B3: interpolate E9.5 from E8.5 + E10.5, ref E8.5** (bracket machinery test) | local |
| T2 heart E12.5: ref E10.5(?)/E9.5, +2 d | extrapolation | **H1: E8.25…E9.5 → E10.5 = exact val_extrap board** (published anchors); H2: E8.25…E8.75 → E9.5 | published / local |
| T2 embryo E7.75: bracket E7.5–E8.0 | interpolation | **E1: E7.25 + E8.0 → E7.5 = exact val_interp board** (published); E2: E6.75 + E7.5 → E7.25 | published / local |
| T3 β-catenin E8.75 | KO from WT + templates | **K1: predict Gata4 KO from WT E8.75 + Mab21l2 template = exact T3:gata4 board** (published anchors); K2: predict Mab21l2 from WT E9.5 + Gata4 template | published / local |

**Gate 0 (calibration), before any modelling:** re-score our 40 previously board-scored T1 files, the 8 T2 files
and 8 T3 files on the exact val replicas with the published anchors. Required: local headline within ±0.5 of the
board for ≥ 90 % of files (the board subsamples stages to 10 % and halves the truth, so the replica must emulate
that with ≥ 5 seeds and report the mean). Then reproduce the published val anchors from the released truth to
within noise; this validates the local-anchor machinery that the +2-day replicas (B1, H2, E2, K2) depend on.
If Gate 0 fails, the run reports it and falls back to floor-safe shots (section 5.4); it does not tune on a scorer
that cannot reproduce the board.

---

## 4. The agentic system

### 4.1 Roles (sub-agents; one orchestrator, four lanes, two services, one reviewer)

| Role | Count | Responsibility | Hard limits |
|---|---|---|---|
| **Orchestrator** | 1 | reads config, runs Gate 0, dispatches lanes, owns the clock, owns the two shots per board, writes the trajectory | never edits a prediction file; never steers on anything but the agent's own measurements |
| **Scorer service** | 1 (cached, parallel) | exact veckit panel on every replica board, with anchor computation, seed emulation of the 10 %/half subsampling, result cache keyed by file sha256 | pinned veckit commit; returns raw + skill; refuses files failing the contract |
| **Format gate** | 1 | official loader, `allow_reorder=False`, `index.json` min/max cells, gene sha, finite/non-negative, expm1 row-sum check for T1, obsm key for spatial boards | every file, every time |
| **Lane T1 / T2-heart / T2-embryo / T3** | 4 (parallel) | build candidates from the shared architecture, run the backtest ladders, return a ranked, pre-registered candidate set with per-board predicted skill and sensitivity | may not call the board; may not read another lane's board result |
| **Reviewer** | 1 fresh-context | before each POST: rules audit (R1–R7), external-data eligibility (rule: stage ≤ E9.5 or > E13.5; team margin ≥ E14.0; sample-level), reproduction of the candidate from code, pre-registration timestamp precedes any score | a FAIL blocks the POST; the orchestrator must fix or substitute the next pre-registered candidate |

### 4.2 Phases inside one locked run (time boxes are UTC, written into the prompt)

| Phase | Wall clock | Output | Gate to pass |
|---|---|---|---|
| P0 Preflight | ≤ 1 h | phase == p3, quota, `index.json` snapshot (sha), input sha256 manifest, veckit commit, E10.5 file integrity (gene order == panel) | all green or stop with handoff |
| P1 Calibration | ≤ 4 h | Gate 0 table | §3 Gate 0 |
| P2 Lane ladders | ≤ 48 h (parallel) | per lane: ≥ 3 pre-registered candidates with replica scores, sensitivities, sha256 | each candidate beats the lane's floor-safe base on **every** replica by ≥ 0.5, and on the structural replica by ≥ 1.0 |
| P3 Shot 1 | by run-hour 56, never within 2 h of a daily reset | one POST per board: the candidate with the best *minimum* over replicas (minimax), evidence attached ≤ 10 min after POST, polled to `scored` | reviewer PASS; format PASS; pre-registration precedes POST |
| P4 Read & attribute | ≤ 2 h after the 4 scores land | per-metric attribution vs replica prediction; transfer-gap table | — |
| P5 Shot 2 | **only** if a pre-registered candidate is expected to beat shot 1 by ≥ 1.0 on the structural replica *and* shot 1 landed within 2.0 of its replica prediction; otherwise hold shot 2 for the next locked run | same gates as shot 1 |
| P6 Deliverables | ≤ 2 h | REPORT, method_summary (external sources, data credit, Generality Award statement), REVIEW, handoff for the next run, final trajectory re-uploaded to every submission id | `RUN_COMPLETE` |

Two locked runs are planned (section 6): run A takes shot 1 on all four boards; the human reads the completed
run (permitted by Rules §9), rewrites the prompt, and run B takes shot 2. Holding shot 2 is the default because an
unexplained transfer gap on shot 1 is exactly the failure mode that sank every earlier proxy.

### 4.3 Rules the agent operates under (unchanged from v14, plus P3 additions)
R1 scores select, never compute (no inversion/differencing/regression of board scores) · R2 held-out data: only the
opt-in validation files; external strictly ≤ E9.5 or > E13.5 by the rule; the team's internal margin is ≥ E14.0 at sample level, registered before any expression is
read · R3 every submitted file is generated by code in the run · R4 evidence (trajectory + prompts + harness)
attached immediately · R5 secrets read inside Python only · R6 payload identity fields from config only · R7 live,
never-edited trajectory · **R8 (new) two official shots per board for the whole phase, no withdrawal; a POST
without reviewer PASS, format PASS and a prior pre-registration line is forbidden** · **R9 (new) no POST within
48 h of 2 Dec 23:59 UTC**.

---

## 5. Lane plans (shared architecture: real-cell donor transport with task-specific heads)

### 5.1 T1 · E12.5 (ref E9.5, donors E10.5)
Base **T1-0**: 5,000 E10.5 cells resampled, log1p CP10K, untouched (expected ≈ 69; this is the floor-safe shot).
Candidate ladder (each = base + one mechanism; every weight set on B1 → checked on B2/B3):
1. **Composition continuation.** Three-point family-share trend E8.5 → E9.5 → E10.5 (classifier on E10.5 labels transferred to all stages), extrapolated one step in logit space with shrinkage s ∈ {0, 0.5, 1}; blended toward the E14.5 external composition (Feng 2022 heart; OMG ≥ E14.0 for the non-cardiac part of the dissection; ≥ E14.0 is our internal margin inside the rule's > E13.5) with weight w_c ∈ {0, 0.15, 0.3}. The B1 analog: E8.5 → E9.5 trend → E10.5 truth.
2. **Within-type bracket transport.** For each E10.5 donor, move along the per-type platform-corrected direction toward matched ≥ E14.0 cells by fraction α(t); the prior says α ≈ 0.5 at the midpoint, but the time-scaling (linear vs sqrt — the top entry's name says "sqrt") is chosen on B1/B2. Platform correction = remove the platform axis (cPCA / per-gene rank mapping) learned from E9.5-vs-external-E9.5 pairs where available; frozen-gene list limited to sex + haemoglobin.
3. **Cell-convex mixing** (the 78-scoring agent recipe on val was "cell_convex_multires"): each predicted cell = (1−a)·E10.5 donor + a·nearest matched late cell in count space, a ∈ {0.3, 0.5}, matching at family then state resolution. Tested as an alternative to 2, not stacked blindly.
4. **Depth/detection.** κ re-tuned ∈ {1.0, 0.8, 0.63} against the E8.5 → E9.5 → E10.5 depth trend (if depth is flat across stages, κ = 1).
5. **Emergent states** (valve mesenchyme, epicardium/EPDC, compact/trabecular CM, coronary endothelium at E12.5): seeded only from real late cells, weight ≤ the composition blend; sign from mechanism literature only.
Selection: shot 1 = best minimax over {B1, B2, B3} with predicted DES ≥ floor on B1 (we never again submit a DES-negative file); shot 2 = the stretch (α or a one step up) only under the §4.2 P5 rule.

### 5.2 T2 heart · E12.5 (MERFISH, coords)
Base **H-0**: every E10.5 heart cell with its coordinates, expression untouched → 50 by construction (currently rank ≈ 6/20).
Ladder: isotropic growth scale fitted on the 5 released heart stages (log size vs stage, extrapolated 2 days) → wins scale_log_ratio (teams reach 74–89); composition continuation on the 5-stage ladder with donors reweighted (no expression edits); within-type continuation at small λ only if H1 shows DES/DCS gain without MMD loss (on val everyone loses MMD here — be conservative). Target ≥ 52; never submit anything that loses to H-0 on H1.

### 5.3 T2 embryo · E7.75 (bracket E7.5–E8.0, **497-gene panel**)
Base **E-0**: bracket scaffold of real E7.5 and E8.0 cells (coordinates from a real embryo of interpolated size, expression partly matched from the other bracket), the recipe tuned on E1 (exact val board). The lane's first job is the **occupancy_dice** investigation: the top-3 reach 100 while most sit at 2–16, which is a frame/size/voxel-occupancy question, not biology — test canonicalisation (right-handed PCA frame, veckit `_canonicalise`), isotropic size interpolation, and cell count = truth-like density on E1, where the metric is reproducible locally. Target ≥ 71.

### 5.4 T3 · β-catenin KO E8.75
Base **K-0**: WT E8.75 cells and coordinates verbatim (≈ 54 on the test board).
Ladder, each validated on K1 (exact Gata4 board, answers now released) and K2: (i) **generic KO delta** — the component of the Mab21l2 and Gata4 responses shared across the two KOs, retargeted to the β-catenin-expressing lineages ("retarget-generic-delta" scored 66.8); (ii) Wnt/β-catenin module direction from WT within-state co-variation of Ctnnb1/Lef1/Axin2 targets present in the panel, with sign checked against K1 behaviour of the same construction for Gata4; (iii) response magnitude/sparsity set so severity_slope matches the two released KOs (the 25 % that most teams score 80–99 on). No composition edits; no cell removal; sparse gene set only. External β-catenin mutant or phenocopy data is prohibited (rules §10) — do not acquire it. Target ≥ 60.

### 5.5 Generality Award
One architecture across all four boards: real-cell donor transport (donor resampling by composition, within-state
transport along measured or bracketed directions, task heads for coordinates/scale and for the KO operator).
Stated in `method_summary.md` with the boundary between shared and task-specific parts.

---

## 6. Calendar (35 days)

| Window | Who | Work |
|---|---|---|
| 28 Oct – 2 Nov | **Operator (pre-lock, human-led is permitted)** | opt in and download validation answers + all four test panels; govern external late sources (Feng 2022, Wang 2026, OMG subsets) at the team's ≥ E14.0 margin (rule: > E13.5); sample-level manifest; build harness v15 (scorer service with anchors, replicas B1–K2, format gate from `index.json`, board client with pre-authorised key, evidence bundler); dry-run Gate 0 and read it; write prompt v15 |
| 3 Nov | Operator | **Lock A** (prompt v15 + harness v15 + config; sha256 of all three recorded) |
| 3 – 7 Nov | **Agent run A** | P0–P3: shot 1 on all four boards by 7 Nov; P4; shot 2 held unless the P5 rule fires; P6 |
| 8 – 14 Nov | Operator | read run A (allowed), write prompt v16 from the transfer-gap table; build only what the gap says |
| 15 Nov | Operator | **Lock B** |
| 15 – 24 Nov | **Agent run B** | shot 2 on every board where a pre-registered candidate beats shot 1 on the replicas by ≥ 1.0; otherwise shot 2 is deliberately left unused |
| 25 – 30 Nov | Operator | evidence completeness check on every submission id (trajectory, prompts, harness all `attached`); method summary + Generality statement; nothing new is built |
| 1 – 2 Dec | — | no uploads (R9) |

---

## 7. Operator pre-lock checklist
1. Data page → **opt in** to the P2 validation answers (this ends P2 eligibility, which no longer matters) → download `T1/E10.5_RNA.h5ad`, T2 heart E8.5 + E10.5, T2 embryo E7.5, T3 Gata4 KO, and the four test `genes.txt` files; record sha256 in `INPUT_MANIFEST_v15.json`.
2. Pin veckit to one commit; run `score_h5ad.py` on `R1.h5ad` vs E10.5 and check the published anchors reproduce.
3. Build `harness_v15/` from the surviving v14 parts (`validate_submission6.py`, `scorer6.py`, `board_client`/`vec/board.py`, `evidence.py`, `preflight.py`, `r1_rebuild.py` for the calibration set) plus the new replica/anchor module. Nothing in it may contain a skill-map inversion or score differencing.
4. Pre-authorise the submission path: key present, network to `kg.virtualembryo.ai` allowed, no interactive approval between the agent and a POST. Test with a format-only check (spends nothing).
5. Put the external ≥ E14.0 subsets behind the governance manifest (kept/removed counts per sample) before the lock; the run reads only governed files.
6. `run_config_v15.yaml`: board identity fields (may be empty), time boxes, shot policy, candidate caps, paths.
7. Lock: record sha256 of prompt, harness zip and config in the first trajectory line; start the run; do not read anything until `RUN_COMPLETE`.

---

## 8. Risk register

| Risk | Mitigation in the workflow |
|---|---|
| Replica scores do not transfer to the test board (the historical failure) | Gate 0 calibration on 56 already-scored files; shot 1 = minimax over three replicas; shot 2 held unless shot 1 lands within 2.0 of prediction |
| 2-day horizon vs 1-day replicas | B1 is structurally identical (ref t−2, donor t−1); α(t) sensitivity reported; conservative end chosen for shot 1 |
| Wrong reference assumption for T1 | contract math + leaderboard both say E9.5; the run re-derives it from `index.json` at P0 and logs it; the base candidate (E10.5 verbatim) is safe under either reading |
| Approval or network stall across a time box (v14) | pre-authorised path; the orchestrator aborts a shot that has not POSTed by its time box and logs why, instead of waiting |
| Format rejection | gate from `index.json` limits; the 497-gene embryo panel is downloaded, not assumed |
| External data eligibility | sample-level stage filter at the team margin ≥ E14.0 (rule allows > E13.5), registered before reading; reviewer audit before each POST; disclosure in method summary |
| Evidence incompleteness (prize eligibility) | evidence POSTed within 10 min of each submission; final trajectory re-uploaded to every id; 200 MB/file, 600 MB/team caps checked |
| Identifiers in payloads | only `board_identity` from config; reviewer greps the request log |
