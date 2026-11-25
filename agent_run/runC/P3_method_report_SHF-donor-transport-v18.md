# SHF-donor-transport-v18 — method report (team Second Heart Field, Agent track, P3)

## Shared architecture
One method answers Task 1, Task 2 and Task 3: **real-cell donor transport**. Every submitted cell is a real, released, measured cell (a donor). It is never a synthesised profile. A small task-specific head moves the donor:
- Task 1: continuation of the within-state expression change between the two preceding stages, in count space, zero-preserving.
- Task 2 embryo: an occupancy scaffold between the two bracketing stages, filled with real cells of both brackets.
- Task 2 heart (first submission): isotropic growth scaling of the donor coordinates.
- Task 3: a response template applied to a fraction of wild-type cells, coordinates unchanged.
The heads differ only where the tasks differ (gene count, presence of coordinates, time versus genotype). There is no generative model and no unrelated per-task model. We ask to be considered for the Generality Award on this basis.

## Submitted files
- **T1:test — T1-DN**, sha256 `f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd`, 5,000 cells. Real E10.5 donor cells moved by their state's within-type change (E10.5 minus E9.5), with an unbalanced-OT composition continuation one horizon ahead. The previous stage is thinned to the donor depth before fitting, so the change carries no sequencing-depth component.
- **T2:embryo:test_interp — E-RM**, sha256 `c979f9e8f3074c4c8bda32c0b2dd3ef5d80b5106b970f89b10c3a197835a3c30`, 1,000 cells. Dice-optimal voxel set of the bracket occupancy mixture (E7.5 : E8.0 = 80 : 20), filled with real cells of both brackets 50 : 50; expression mixed in log space with each cell's nearest-state partner in the other bracket.
- **T3:bcatenin — K-2B**, sha256 `c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9`, 7,000 cells. A uniform subsample of wild-type E8.75 cells, coordinates verbatim. 50 % of the cells are shifted by three times a knockout response template: outside the Cre lineages, the pan-tissue response measured in Cre-inactive tissues of the two released Gata4-knockout embryos; inside the Cre lineages, the Gata4 lineage response. This is a stated hypothesis that part of the response transfers to the test gene; it is not validated on the test gene.
- **T2:heart:test_extrap — no second submission.** See the heart note.

## Data
Released training stages of all three tasks. The official P2 validation release obtained through the P3 opt-in (E7.5 embryo, E8.5 and E10.5 heart, E10.5 RNA, the two Gata4 knockouts at E8.75) was used as input, as Rules section 10 permits. **External data: none in any submitted file.** Tested and not used: Feng 2022 (E14.5) and OMG 2024 (E14.0 and later) as late anchors for Task 1; both lowered every metric on the validation board and were rejected. Data credit: Dr Qingquan Zhang and Dr Neil Chi (UCSD).

## Selection, and what was tested and not adopted
Candidates are built from released data and compared on local replicas of the board scorer (pinned veckit 0.1.1). Live board scores were used only to choose among prepared files, never to build one. Each candidate is registered with its sha256 before submission.
Tested and not adopted:
- Task 1 lineage-composition extrapolation. A ceiling test showed that knowing the true next-stage composition is worth 11 to 16 headline points on the replicas. No trend rule fitted on the earlier stages came close (best +0.65 against a pre-set threshold of +1.5).
- Task 3 wild-type developmental-delay template (E8.75 moved toward E8.5). It scored below the wild-type floor on distribution metrics on the Gata4 stand-in.
- Task 3 template from wild-type natural variation in the Task 1 atlases. It failed its pre-registered adoption rule on all four items.
- Task 3 K-2A (pan-tissue component only, 30 % of cells). Built by a separate locked run (run C); not submitted (see below).

## Heart note
Our first heart submission used E10.5 cells. A second candidate built from E9.5 cells was prepared afterwards. Its choice of donor stage rested on comparing our per-metric pattern with other teams' entries to infer a property of the hidden target. The Official Rules prohibit building from such an inference. Our own reviewer flagged it, and the file was withheld. The heart board keeps the first submission.

## Agent evidence and human role
The submitted files were built by locked agent runs (fixed prompt, fixed harness, fixed configuration, lock hashes recorded) without human steering and without any upload or score read inside the run:
- **Run C** (`v18_P3_runC_lock`) built T1-DN, E-RM and K-2A. Its trajectory, prompts and harness bundles are attached to the T1 and T2 embryo submissions.
- **Run D** (`v18_P3_runD_lock`) built K-2B only. Its trajectory, prompts and harness bundles are attached to the T3 submission.
Two runs were used for Task 3 because Rules section 9 lets a person choose which completed run to submit, but not choose among outputs of one run. The human captain chose run D for Task 3, chose which completed file to submit on each board, and uploaded by hand. Interactive sessions before the lock prepared candidates and decision tables.

## Website fields
- Model name: `SHF-donor-transport-v18`
- Architecture: Real-cell donor transport with lineage-family composition and within-state change
- Framework: Claude Science (Anthropic) desktop research agent with our own harness (data lanes, pinned local scorer, format gate, pre-registration log); one lead agent with sub-agents.
- Model string (as recorded by both locked runs): `claude-fable-5-2`
