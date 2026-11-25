# SecondaryHeartField_VEC — team Second Heart Field, Virtual Embryo Challenge 2026 (Agent track)

Method: SHF-donor-transport-v18, real-cell donor transport for Tasks 1-3.

## Layout
- `agent_run/harness_v18/` — the harness used by the final locked runs (method code, format gate, pinned scorer copy).
- `agent_run/prompts_v18/`, `agent_run/prompts_v18_runD/` — locked-run prompts, configurations and lock hashes (run C: T1, T2 embryo, T3 K-2A; run D: T3 K-2B).
- `agent_run/runC/` — decision tables, hand-off notes, sprint reports, method report and form answers.
- `agent_run/final_v18/`, `agent_run/final_v18_runD/` — run reports, manifests and submission fields of runs C and D.
- `evidence/` — the evidence bundles of runs C and D (trajectory, prompts, harness), as uploaded.
- Earlier harness versions, prompts, logs and reports — the full development history.

## Not included
- Challenge data, caches and prediction files (`.h5ad`, `.npz`): released data are not redistributed here; see `harness_v18/INPUT_MANIFEST_v16.json` for inputs and sha256.
- Local environments, credentials and the challenge site's own pages.

## Submitted files (P3)
| Board | File id | sha256 |
|---|---|---|
| T1:test | T1-DN | f454057edf13894514e834665c57c9c32d57eeaf91391537a7b03a8b831f11bd |
| T2:embryo:test_interp | E-RM | c979f9e8f3074c4c8bda32c0b2dd3ef5d80b5106b970f89b10c3a197835a3c30 |
| T3:bcatenin | K-2B | c9fa65c5fe12f53f1fbb07ef400c051c736c11a667f7385c1ad85aa2e169e0a9 |

See `agent_run/runC/VEC_P3_method_form_answers.md` for the method summary and reproduction steps.
