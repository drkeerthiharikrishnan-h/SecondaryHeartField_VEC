# Community contributions to the Virtual Embryo Challenge — team Second Heart Field

Two independent, self-contained resources, each filed separately for the Community Contribution Award. Each folder has its own README with the result, the evidence, how to rerun it, and what it does not claim.

| folder | kind | one line |
|---|---|---|
| [`t1-depth-covariate/`](t1-depth-covariate/) | write + teach | E10.5 cells are sequenced ~40 % shallower than E8.5/E9.5, within cell type; any model that continues the E9.5 → E10.5 change to E12.5 inherits a depth signature; five post-hoc corrections lost 1.3–6.8 board points; thinning the earlier stage before fitting recovers +3.5 locally. Notebook reproduces every number from the release in a minute. |
| [`board-calibration/`](board-calibration/) | build | 29 sha256-pinned files → board headline and per-metric skills → exact-geometry local replica, on all five validation boards (T1 bias −0.13 ± 0.34, rank concordance 1.00; T3 +1.07 ± 0.27), with the scorer protocol and constants that reproduce 26 of 29 board records to four decimals, and the three that do not. |

No challenge data are redistributed: only derived summary tables, hashes, scores and counts. Data credit: Dr Qingquan Zhang and Dr Neil Chi (UCSD); challenge by the Qiu Lab, Stanford University. Scorer: `veckit` 0.1.1 commit 46d41e6.

Text, tables and figures: CC BY 4.0. Code: MIT. © 2026 Keerthi Harikrishnan.
