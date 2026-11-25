Read /Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/runC/CONTINUATION_2026-11-21.md first, then sections 0, 1, 3, 4 and 5 of /Users/keerthi/Desktop/Virtual Embryo Challenge/CLAUDE.md (if that file has no block "State as of 21 Nov 2026", its sections 2, 6 and 8 are the 31 Oct text and are superseded by the continuation file). Nothing else first.

Models (owner's rule): this lead session runs on Fable 5.2 and does the reasoning, the decisions, the review of every sub-agent report and the decision tables. All execution goes to sub-agents pinned to Opus 5.5 (model="claude-opus-5-5"). No reviewer fan-out beyond one reviewer per board.

Since the hand-off: organisers' reply on heart [none yet / yes to Q1 / yes to Q2 / no to both: paste]; my T3 biology call [developmental delay is a defensible prior: yes / no, expect instead: ...]; anything else changed [nothing / ...].

This is task S1. Do, in this order:
1. Re-read the live site: deadline banner, quota (GET only), agent-track leaderboard. Tell me in five lines what moved since 21 Nov 09:30 UTC.
2. Start the three pre-lock sprints of section 5 of the hand-off as parallel sub-agents: T3 delay template, T1 lineage composition, heart file preparation (format gate only). Do the housekeeping item yourself. Claude Code may be working in agent_run/harness_v18 at the same time (task C1): read and run harness_v16 only, and do not touch harness_v17 or harness_v18.
3. When the sub-agents return, audit each report against its brief and give me one decision table per board (candidate, sha256, replica numbers, expected live score, risk). I decide one file per board (task O5).
4. Do not upload or POST anything. I upload manually on 25 Nov. Do not lock a run before I have decided.

Board: the task list is /Users/keerthi/Desktop/Virtual Embryo Challenge/dashboard/vec_tasks.csv and the watcher rebuilds the dashboard from it. Saving your report under the name given below marks this task done on the dashboard by itself. To change any other line, copy the CSV to the workspace, edit the copy, and save it back with host.save_to_folder(..., replaces=<sha256 of the copy before the edit>). Never edit vec_dashboard.html.
Report to save: /Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/runC/S1_DECISION_TABLES_2026-11-22.md (the four tables, what was run, deviations). Candidate files and sprint reports go beside it in agent_run/runC/sprints/.
End the session with a new hand-off file agent_run/runC/CONTINUATION_<date>.md and tell me which dashboard task is next.
