# Virtual Embryo Challenge: task dashboard and watcher
Built 21 Nov 2026. Python standard library only. Nothing here uploads anything; the only network calls are GETs of the challenge's phase and public standings.

## Start (your Terminal, not Claude Science)
```
cd "/Users/keerthi/Desktop/Virtual Embryo Challenge/dashboard"
python3 watch_vec.py --open
```
The page opens at http://127.0.0.1:8765/ and refreshes itself every 30 seconds. Leave the Terminal window open; Ctrl-C stops the watcher. Without the local server: `python3 watch_vec.py --no-serve` and open `vec_dashboard.html` (it reloads every 2 minutes).

## What it does
- Every 5 minutes: reads `vec_tasks.csv`, the prompts in `prompts/`, the deadline and the agent-track standings; rewrites `vec_dashboard.html`.
- macOS notification when a task becomes ready to start, a task becomes overdue, a task is done, the deadline on the site changes, our rank changes, or fewer than 24 hours remain.
- "Run now" lists every task whose dependencies are done. "Copy prompt" copies the prompt for that session; a line with the current board state is added to every Claude Science and Claude Code prompt.
- A task counts as done when its status is `done` or `skipped`, or when its output file exists (column `done_file`, a pattern relative to the challenge folder). So a session that saves its report marks its own task done.

## Changing a task
- In the served page: "Mark running" / "Mark done".
- In Terminal: `python3 vec_dashboard.py --set S1 done` (statuses: todo, running, done, blocked, skipped). `python3 vec_dashboard.py --list` prints the board.
- By hand: edit `vec_tasks.csv` (columns: id, who [YOU, CS, CC], title, status, depends_on [ids separated by ;], due_ist [YYYY-MM-DD HH:MM], done_file, notes, updated). A prompt is the file `prompts/<id>.md`.
- Never edit `vec_dashboard.html`; it is rewritten every cycle. Restart the watcher after changing either script.

## Files
`vec_dashboard.py` (builder and command line) · `watch_vec.py` (watcher, notifications, local server) · `test_vec_dashboard.py` (13 tests: `python3 test_vec_dashboard.py`) · `vec_tasks.csv` · `prompts/` · `vec_dashboard.html` (output) · `watch_state.json` (written by the watcher).

## Not checked
The scripts were tested in the Claude Science sandbox, which cannot open a network port, launch a browser or send a macOS notification. The request handler was tested without a port and the page in a headless DOM. The first real run of the server, the notifications and the page in a browser is yours.
