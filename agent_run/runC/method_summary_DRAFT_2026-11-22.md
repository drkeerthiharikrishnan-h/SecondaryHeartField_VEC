# Method summary — DRAFT for the final entry (team Second Heart Field, Agent track)
Draft by the Claude Science lead session, 21 Nov 2026. It is not final: paragraphs marked **[IF ...]** depend on your choices in task O5 and on the organisers' reply. Delete the ones that do not apply. The locked run C must confirm every sha256 before this text is submitted.

## Shared architecture (Generality Award statement)
One method answers Task 1, Task 2 and Task 3: **real-cell donor transport**. Every submitted cell is a real, released, measured cell (a donor). It is never a synthesised profile. A small task-specific head moves the donor:
- Task 1: continuation of the within-state expression change between the two preceding stages, in count space, zero-preserving.
- Task 2 heart: isotropic growth scaling of the donor coordinates.
- Task 2 embryo: an occupancy scaffold between the two bracketing stages, filled with real cells of both brackets.
- Task 3: a response template applied to a fraction of wild-type cells, coordinates unchanged.
The heads differ only where the tasks differ (gene count, presence of coordinates, time versus genotype). There is no generative model and no per-task unrelated model. We ask to be considered for the Generality Award on this basis.

## Constructions of the submitted files
- **T1:test — T1-DN**, sha256 `f454057edf138945...`, 5,000 cells. Real E10.5 donor cells moved by their state's within-type change (E10.5 minus E9.5), with an unbalanced-OT composition continuation one horizon ahead. The previous stage is thinned to the donor depth before fitting, so the change carries no sequencing-depth component.
- **T2:embryo:test_interp — E-RM**, sha256 `c979f9e8f3074c4c...`, 1,000 cells. Dice-optimal voxel set of the bracket occupancy mixture (E7.5 : E8.0 = 80 : 20), filled with real cells of both brackets 50 : 50; expression mixed in log space with each cell's nearest-state partner in the other bracket.
- **[IF T3 = K-2A] T3:bcatenin — K-2A**, 7,000 cells. A uniform subsample of wild-type E8.75 cells, coordinates verbatim. 30 % of the cells are shifted by three times the pan-tissue response measured in Cre-inactive tissues of the two Gata4-knockout embryos. That component does not depend on Gata4 by construction.
- **[IF T3 = K-2B] T3:bcatenin — K-2B**, sha256 `c9fa65c5fe12f53f...`, 7,000 cells. As K-2A with 50 % of the cells, and inside the Cre lineages the Gata4 lineage response instead of the pan-tissue one.
- **[IF T3 = delay] T3:bcatenin — wild-type delay blend**, 7,000 cells. A uniform subsample of wild-type E8.75 cells. 30 % [or 50 %] of them take the expression of randomly drawn real wild-type E8.5 cells on the same 500-gene panel; every cell keeps its E8.75 coordinates. How we arrived at it: the hypothesis that loss of beta-catenin resembles a developmental delay is the team captain's biological judgement. The idea first came up while reading public model names on the Task 3 leaderboard. No score of any team was used to build, tune or select the file. It uses wild-type data only: no knockout, inhibitor or phenocopy data for the target gene or its pathway, no external data, no literature gene list. The released Gata4 knockouts served only as a stand-in truth for file validity. On that stand-in the template did not beat the wild-type floor on distribution metrics; we submit it as a stated hypothesis, not as a validated model.
- **[IF heart = held] T2:heart:test_extrap — no second submission.** See the heart note.
- **[IF heart = E10.5 heart-only, organisers allowed it]** E10.5 validation cells restricted to cardiac cell types by annotation and panel marker genes (myocardium, endocardium, cushion and valve mesenchyme, epicardium), 20,000 cells, expression verbatim, coordinates scaled isotropically by 1.65 about the centroid (atlas cube-root volume ratio E10.5 to E12.5, 1.53-1.77).
- **[IF heart = E9.5 x2.0, organisers allowed it]** E9.5 heart cells verbatim, 20,000 cells, coordinates scaled by 2.0 (size ladder of the released stages and atlas volumes). Disclosure as agreed with the organisers by e-mail.

## Data
Released training stages of all three tasks. The official P2 validation release obtained through the P3 opt-in (E7.5 embryo, E8.5 and E10.5 heart, E10.5 RNA, the two Gata4 knockouts at E8.75) was used as input, as Rules section 10 permits. **External data: none in any submitted file.** Tested and not used: Feng 2022 (E14.5) and OMG 2024 (E14.0 and later) as late anchors for Task 1; both lowered every metric on the validation board and were rejected. Data credit: Dr Qingquan Zhang and Dr Neil Chi (UCSD).

## Selection, and what was tested and not adopted
Candidates are built from released data and compared on local replicas of the board scorer (pinned veckit 0.1.1). Live board scores were used only to choose among prepared files. Each candidate is registered with its sha256 before submission and reviewed by one fresh-context reviewer per board.
Tested on 21 Nov and not adopted:
- Task 1 lineage-composition extrapolation. A ceiling test showed that knowing the true next-stage composition is worth 11 to 16 headline points on the replicas. No trend rule fitted on the earlier stages came close (best +0.65 against a pre-set threshold of +1.5).
- **[IF T3 is not the delay file]** Task 3 wild-type developmental-delay template (E8.75 moved toward E8.5). It scored below the wild-type floor on distribution metrics on the Gata4 stand-in.

## Heart note
Our first heart submission used E10.5 cells. A second candidate built from E9.5 cells was prepared afterwards. Its choice of donor stage rested on comparing our per-metric pattern with other teams' entries to infer a property of the hidden target. The Official Rules prohibit building from such an inference. Our own reviewer flagged it, and the file was withheld. **[IF held]** The heart board therefore keeps the first submission. **[IF allowed]** We asked the organisers by e-mail on 21 Nov, disclosed this history, and submit the file with their permission.

## Agent evidence and human role
The submitted files were rebuilt by a locked agent run (run C: fixed prompt, fixed harness, fixed configuration) without human steering. Trajectory, prompts and harness of that run are attached to every submission. Interactive sessions before the lock prepared candidates and decision tables. The human captain chose which completed file to submit on each board and uploaded it by hand.

## Website fields
- Model name: `SHF-donor-transport-v18` (or keep `-v17` if run C keeps the name; use ONE on all entries).
- Architecture: "Real-cell donor transport with lineage-family composition and within-state change" (the existing dropdown entry).
- **Framework (free text, required):** proposed: "Claude Science (Anthropic) desktop research agent with our own harness (data lanes, pinned local scorer, format gate, pre-registration log); one lead agent with sub-agents; one fresh-context reviewer per board." Check that this matches what run C actually uses.
- **Model string (free text, required):** the rules ask for the string actually run. Per the owner's instruction for this phase: lead "Fable 5.2", executing sub-agents `claude-opus-5-5`. Run C must write the exact strings it ran into its trajectory, and the field must copy them. I could not confirm any model string from the run records available to me. The run B trajectory records only the reviewer model (`claude-sonnet-5`).
