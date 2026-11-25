# Method summary — Shared heart donor-transport (team Second Heart Field)

**Architecture (shared across T1, T2, T3; task-specific input and output heads).** Every predicted cell is a
real released cell (a "donor"), so gene-gene co-variation and, for T2/T3, local 3D organisation are inherited
rather than synthesised. A prediction is a re-weighted, transported set of donors:
1. *Composition* — donors are resampled by lineage family, using a shared family vocabulary across the scRNA
   (T1) and MERFISH (T2/T3) labels; optional direction from the same-lab MERFISH heart ladder E8.75 -> E9.5.
2. *Emergent states* — a classifier trained on MERFISH E9.5 heart states (85% held-out accuracy) is
   transferred onto T1 E9.5 cells over the 500 shared genes, resolving cushion EndoMT endocardium, DMP,
   proepicardium, great-artery endothelium and chamber myocardium. Donors are tilted toward these states with
   signs from qualitative literature only (Markwald, Kern, Wessels; proepicardium and cardiac neural crest).
3. *Within-type change* — a zero-preserving count-space shift by the matched-type change between the two
   preceding released stages (continuation strength c), plus optionally a platform-corrected per-lineage
   maturation direction from eligible E14.5 hearts (Feng 2022), strength phi.
4. *Depth* — binomial thinning (T1).
5. *Heads* — T1: log1p CP10K over 32,285 genes. T2: 500-gene panel plus donor 3D coordinates with an
   isotropic growth scale (extrapolation), or a bracket scaffold whose cells partly take matched expression
   from the other bracket, resized log-linearly in time (interpolation). T3: wild-type E8.75 donors and
   positions with a perturbation operator in Mesp1-lineage states (Gata4 to ~0, Gata6 halved, response genes
   = WT within-state Gata4 co-variation; magnitude/sparsity from the Mab21l2 KO template only).

**Training data and external sources** — see DATA_SOURCES.md (Feng 2022: E14.5 read; P0-P7 removed by sample
before any expression was read; nothing in (E9.5, E13.5]).

**Selection** — candidates are pre-registered (sha256) and reviewed by a fresh-context reviewer agent before
upload; board scores are used only to choose among candidates. The T1 v3 base and the T2 round-2 settings
were chosen from earlier rounds' board scores (operator-reviewed between rounds). The E12.5 file is the best
T1 configuration carried forward with fixed pre-set horizon factors.

**Generality Award** — we request consideration: the same donor-transport architecture answers T1, T2 and T3.

---

## Run v14 update (T1:val, 26 Oct 2026)

**Architecture:** real-cell donor transport (unchanged).
**External sources:** **none in this run** — no external expression data of any stage was added. Every
emitted cell is a transformed or resampled released E9.5 challenge cell.
**Data credit:** Dr Qingquan Zhang and Dr Neil Chi (UCSD).

**What was run.** A 5-slot board ladder on R1 (LS-WOT λ 1.0, κ 0.63, seed 7; board 57.6485). Two slots
were scored before the T1:val board closed at the P3 transition; the remaining three lapsed. R1 was not
displaced and remains the T1 file of record.

| Slot | Change | Headline | Verdict |
|---|---|---|---|
| S1 | abundant-gene correction: frozen-gene donor replacement + two-compartment renormalisation | 56.1952 | lost −1.45 |
| S2 | maturation donor tilt β 0.5 (30-PC family E8.5→E9.5 axis, frozen genes excluded) | 57.3612 | no win −0.29 |
| S3 / S4 | λ 1.5 / κ 0.50 | not scored | built, format-gated, unsubmitted |

**Finding that changes the architecture going forward.** The downward displacement of abundant genes in
the transport output is **not** a technical artifact to be corrected. Removing it (S1) met every local
objective — top-200 mean Δ −0.199 → −0.057, technical genes in the top-300 |Δ| 82 → 4 — while costing
2.81 DES and 2.55 MMD on the board. Post-hoc pseudobulk correction is now closed as a direction: S1 joins
the TA/TB/TBc/TB15 rescaling family and the log-space de-trend as the fifth and most expensive failure of
that idea. Separately, any per-cell renormalisation with cell-dependent factors damages MMD mechanically,
because it moves every cell in the PC basis the metric is fitted in.

**Selection** — unchanged and as specified: candidates pre-registered with sha256, hypothesis and
falsifier before submission (`logs_v14/preregistration.jsonl`); board scores used only to choose among
candidates, never inverted or regressed; both falsifiers fired and were honoured. Release gate by a
fresh-context reviewer: `final_v14/REVIEW_v14.md`.


## Run v16 update (P3 run A, 29 Oct 2026)
**Architecture (shared across T1/T2/T3 — Generality Award statement).** "Real-cell donor transport": every submitted cell is a real
measured cell from the latest eligible stage, moved by a model of the change between stages, never a synthesised profile.
T1 — E10.5 scRNA donors moved by the LS-WOT within-type continuation fitted on E9.5→E10.5 (λ 1, h 1, κ 1; 5,000 cells; seed 7).
T2 heart — E10.5 MERFISH donors verbatim with an isotropic growth scale 1.65 (34,641 cells). T2 embryo — real E7.5 cells placed on a
deterministic occupancy scaffold between E7.5 and E8.0 (80:20), expression mixed 50:50 with nearest-state E8.0 partners (1,000 cells).
T3 — real WT E8.75 cells shifted by the Gata4-independent pan-tissue KO component measured in Cre-inactive tissues of the two Gata4 KO embryos.
**Data.** External sources: none in this run. The P2 opt-in validation release (E7.5, E8.5, E10.5 heart, E10.5 RNA, E8.75 Gata4 KO ×2) was
used as training input; all inputs are listed with sha256 in `harness_v16/INPUT_MANIFEST_v16.json`. Data credit: Dr Qingquan Zhang and
Dr Neil Chi, UCSD. **Selection.** Candidates pre-registered with sha256, expected range and falsifier before any POST
(`logs_v16/preregistration.jsonl`); fresh-context reviewer PASS per board (`final_v16/REVIEW_*.md`).
**Status.** Shot-1 POSTs were held by a platform approval gate and not made in run A (see `final_v16/REPORT_v16.md` §0, §4).
