# CLAUDE.md — Virtual Embryo Challenge 2026, team "Second Heart Field" (Agent track, captain Keerthi)
Last updated 21 Nov 2026 (the block below; the numbered sections are the 31 Oct text). Read this first in every new session; it replaces re-reading the transcript. Detailed documents are linked, not duplicated.

## State as of 21 Nov 2026 (NEWEST; supersedes sections 2, 6 and 8 where they conflict)
- **Read `agent_run/runC/CONTINUATION_2026-11-21.md` next.** Plan and tables: `agent_run/runC/` (plan, leaderboard, per-board metrics, next-session prompt).
- Deadline moved forward: **25 Nov 2026 23:59 AoE = 26 Nov 17:30 IST** (was 2 Dec). The owner uploads on 25 Nov.
- Agent track now has 56 teams. Ours 179.54, **rank 32**; 5th 204.57, 6th (last prize) 201.20. Six prizes per track.
- Still 1 of 2 shots unused on each board. Contract unchanged since 30 Oct. Evidence rule: two kinds, one the trajectory, before an agent entry is scored.
- The frozen v17 kit is worth about 186-193 on today's board; not enough. Three pre-lock sprints are planned (T3 developmental-delay template, T1 lineage composition, heart file preparation); embryo keeps E-RM.
- Heart: the owner e-mailed the organisers on 21 Nov (two questions). Cut-off Tue 24 Nov evening IST; no reply or a no = heart stays on hold.
- Models: lead session on Fable 5.2 (reasoning, decisions, review); sub-agents on Opus 5.5 (`model="claude-opus-5-5"`).
- With the sandbox on, this folder is read-only to code: write in the workspace, save with `host.save_to_folder`.

## 0. Working rules with the user
- Plain, short answers; one idea per sentence. The user reviews every candidate table and gives one decision per board.
- **Nothing is ever uploaded/POSTed by the agent.** The user uploads manually from the kit. Only GET calls are allowed (`phase`, `quota`, `me`, public `overall`, leaderboard, contract). If the user ever asks for an API evidence attach, do it only after an explicit "go" in that message.
- **Models (owner, 21 Nov 2026):** Fable 5.2 is the advisor: the lead session reasons, decides, reviews sub-agent reports and writes the decision tables. Execution runs in sub-agents pinned to Opus 5.5 (`model="claude-opus-5-5"`).
- Agent-track rule: no human steers a *locked run*; the human may choose which completed run's output to submit (Rules §9). Interactive analysis sessions (like this one) only prepare candidates; a locked run rebuilds the chosen files and produces the evidence.
- Rules p. 5 ("scores select, never compute"): scores may pick among prepared predictions; using score returns — including **differencing scores across submissions** — to infer a held-out property and then building from it is prohibited. This is why the heart shot-2 file is HELD (see §4).

## 1. Paths and environment
- `ROOT = /Users/keerthi/Desktop/Virtual Embryo Challenge/` (granted rw), `AR = ROOT/agent_run/`. Second grant: `~/Desktop/TrialMindKG` (ro, unrelated).
- Conda env **`sc`** (python 3.11, scanpy/anndata). `bash` has no conda on PATH — call `python` via the `sc` environment parameter. Run lane code from `AR/harness_v16` (operator tools) with `PYTHONPATH=. NUMBA_CACHE_DIR=$PWD/../.numba`. `harness_v17/` is the **locked** copy — never edit it (lock hashes in `AR/prompts_v17/LOCK_HASHES_v17.json`).
- API key: `AR/.secrets/vec_api_key` (never print). Client: `harness_v16/board_client.py` (`phase()`, `quota()`, `submit(..., mode, target, confirm_final)`, `probe()`, `evidence()`, `poll()`).
- Local scorer: `harness_v16/scorer.py` (`score_file(path, board, seeds=(0..4))`; boards in `boards_v15.json` / `boards_exact_val.json`; caches in `cache_v15/{scores,anchors,boards}`). Format gate: `validate_submission.py` (`SCORER_CAPS` heart 500–25,179).
- Kit builder: `harness_v16/make_upload_kit.py --tag <date>` → `AR/upload_kit/<tag>/` + `.zip` (rebuilds from `final_v17/` copies, gates against the live contract, checks frozen sha, writes README/MANIFEST/SUBMISSION_FIELDS).

## 2. Status (31 Oct 2026)
- Phase P3 since 27 Oct; final deadline **2 Dec 2026 23:59 UTC**. 2 official shots per board for the whole phase; **1 used, 1 left on each of the four boards**; P2 permanently locked. Rejected uploads and `format_only` probes spend nothing. T2 heart and embryo share a *daily* T2 counter of 2 (resets 00:00 UTC) — irrelevant for per-board allowance.
- Shot 1 (29 Oct): T1 68.56 · heart 48.43 · embryo 63.42 · T3 55.07 → total 179.54, agent rank 9/13 (30 Oct). Leaders: 195.3 / 195.3 / 193.6; top-5 cut 189.7. Shot-1 POSTs carried empty model/architecture fields.
- Sprints 1–3 and the locked run B are **done**. Manual upload kit ready: `AR/upload_kit/2026-10-30_final/` (+ `.zip`, sha256[:16] `6e30bac274e1f031`).
- **User plan: upload manually on 25 Nov 2026.** New candidate work (if any) must be locked by 17 Nov. Nothing after 30 Nov.

## 3. Final shot-2 files (decided by the user 30 Oct; rebuilt bit-identically by locked run B, prompt v17; evidence in `AR/evidence_v17/`)
| board | id | kit file | sha256[:16] | website fields | expected |
|---|---|---|---|---|---|
| T3:bcatenin | K-2B pan-tissue + Gata4 cardiac component in Cre lineages, 50 % of cells × 3, 7,000 cells | `predictions/T3__bcatenin/T3_bcatenin_shot2_K-2B_…` | `c9fa65c5fe12f53f` | task T3 · target bcatenin | ≈ 62 if the cardiac direction transfers (p ≈ 0.4), else 55.1 stands |
| T2:embryo:test_interp | E-RM E8.0-shape Dice-optimal voxel set (80:20) filled with real cells of both brackets 50:50, 1,000 cells | `predictions/T2__embryo__test_interp/…E-RM…` | `c979f9e8f3074c4c` | task T2 · setting embryo · mode interp | ≈ 71 (65.5–74) |
| T1:test | T1-DN depth-neutral LS-WOT transport λ1 h1 κ1, 5,000 cells | `predictions/T1__test/…T1-DN…` | `f454057edf138945` | task T1 | 71–72 (falsifier < 69.4) |
| T2:heart:test_extrap | H-2A E9.5 cells ×2.0, 20,000 cells — **HELD, do not upload** | in kit for the record | `68c3eff7c0891e2b` | — | heart keeps shot 1 (48.43) |
Identity fields for all uploads: model name `SHF-donor-transport-v17`; architecture = the existing P2 dropdown entry (user chose "Real-cell donor transport with lineage-family composition and within-state change"; 'opus 4.6', 'donor-transport-k3', 'Opus 5.5' also qualify — use ONE on all entries). Submission target: Final test (P3). Evidence (`evidence/trajectory_v17_runB.tar.xz`, `prompts_v17_runB.zip`, `harness_v17_runB.zip`) within 10 min of each upload. Upload order T3 → embryo → T1.

## 4. Why the heart file is held
Shot 1 used E10.5 cells; every E10.5-based entry on the board sits at MMD ≈ 38, from which we inferred the board's reference is E9.5 and built from E9.5 cells. That is "differencing scores across submissions to solve for a held-out property" (Rules p. 5) — prohibited. The locked run's reviewer failed it (`AR/final_v17/REVIEW_T2_heart.md`); I first called it permitted selection, then corrected myself. The heart shot stays unused unless a **score-free** heart candidate exists (e.g. an E10.5-based scale variant pre-registered in prompt v16: H-B scale 1.90 — small expected gain, ≈ +1). `method_summary.md` carries the honest note.

## 5. Key findings per board (reports under `AR/runB/`)
- T1 (`A1_A2_anchor_REPORT.md`, `A3_A4_depth_REPORT.md`): external E14.5 anchors (Feng 2022 Drop-seq, OMG 2024 sci-RNA-seq3, platform-axis removed) lower every metric on the exact val board → rejected (disclosed as "tested, not used"). Deep donor pool −7.6 on the depth replica. λ/h plateau flat. Depth-neutral transport (+2.5 over verbatim) is the recipe. Shot-1 CSS 63.9 is in the pre-registered hold band.
- Embryo (`B_embryo_REPORT.md`): live board — we trail by ~13 on MMD and ~11 on neighbourhood-MMD; five entries have occupancy 100 (the top four + Brahma), ours 3 (E7.5-like shape). Real cells from both brackets (`mode="plainmix"`/`"realmix"` in `lanes/t2_embryo.py`) lift MMD/nbhd by +8–13/+5–9 on both replicas; E-RM keeps the E8.0-shape occupancy bet (+8 if right) and dominates E-2A. sd_z/sd_xy is monotonic across stages (1.44 → 1.02 → 0.86 → 0.40).
- T3 (`C_T3_REPORT.md`): leaders win on direction (DES/DCS +10–15), not distribution. Fractional shift (`apply_delta_frac`, 30 % × 3) gives +1.0 out-of-sample (below the +1.5 rule). The Gata4 lineage-split template with 50 % × 3 scores 75.7/73.2 Gata4→Gata4; its transfer to β-catenin is untestable — chosen as the free bet (board keeps the better shot).
- Heart (`D1_heart_scale_NOTE.md`): ×2.0 from the size ladder + atlas only. See §4 for why it is held anyway.
- Scorer/contract facts: `scorer.py` reproduces the board (T1 ±0.75, heart ±0.45, embryo/T3 +0.4–1.6 high). Heart scorer cap 500–25,179 vs contract 1,000–34,641. T2 needs setting AND mode; T3 needs target=bcatenin; P3 API POSTs need `confirm_final=true`. `nominations_open: true` already.

## 6. Open items (see `AR/runB/TODO_remaining_tasks.md` §H and §G)
- H1 (optional, until ~15 Nov): T3 direction work from permitted biology only (no β-catenin mutant/phenocopy data; panel lacks canonical Wnt targets); a score-free heart argument. Anything adopted → new locked run (copy `prompts_v17` → v18, update `shot2` rows + frozen JSON, re-zip harness, dispatch a fresh-context agent with the operator message) + rebuilt kit by 17 Nov; user review 18–21 Nov.
- H2 (24 Nov): diff `https://virtualembryo.ai/challenge/panels/index.json` vs `AR/docs_p3/index_2026-10-30T173538Z.json`; read rules-watch (github xxx12e/vec-community-kit); `quota()` must still show 1/2 per board; rebuild kit `--tag 2026-11-25`; confirm PASS.
- H3 (25 Nov): user uploads T3 → embryo → T1 with evidence; record ids, headline, per-metric skills, rank in `runB/RUNB_REVIEW.md` (F5); verify each shows `scored` with evidence attached and the model/architecture names. Also verify T1 shot-1 (313ee4e6…) shows its evidence attached (a "reclaimed" note appeared on 29 Oct).
- H4 (26–30 Nov): G1 prize nomination on the account Submit page (Generality Award claim: one real-cell donor-transport architecture across T1/T2/T3); G2 `method_summary.md` final; G3 final report for the organisers (shot-1/shot-2 tables, what transferred). Optional G4: report the heart cell-cap discrepancy to virtual.embryo.moonshot@gmail.com.

## 7. Documents (all under `AR/`)
`runB/CONTINUATION_2026-10-29.md` (+ §8 update) · `runB/TODO_remaining_tasks.md` · `runB/RUNB_REVIEW.md` (decision tables, 31 Oct correction) · `runB/FINAL_FILES_frozen_2026-10-30.json` · `final_v17/REPORT_v17.md`, `SUBMISSION_FIELDS.json`, `HANDOFF.md`, `REVIEW_*.md` · `prompts_v17/` (locked prompt, config, operator message, lock hashes) · `upload_kit/2026-10-30_final/README_UPLOAD_CHECKLIST.md` · `method_summary.md` · `DATA_SOURCES.md` · live snapshots in `prompts_v15/live_snapshots_2026-10-28/` (embryo/T3 boards 30 Oct).

## 8. How to resume (paste into a new session)
"Read /Users/keerthi/Desktop/Virtual Embryo Challenge/CLAUDE.md and continue from the open items in §6 (today's date decides which). Do not upload anything; I upload manually on 25 Nov."
