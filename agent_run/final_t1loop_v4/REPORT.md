# T1 local loop report (test boards built from released / eligible data)

Scores are skills on SELF-DERIVED test-board anchors (floor = copy reference stage, ceiling = truth half vs half);
they are not leaderboard numbers. The top-5 leaderboard comparison starts on 27 Oct with the released E10.5 answers.
Seeds per board: 8; accept if mean gain > max(0.5, 2 x pooled s.d.) and no board loses > 1; 27 distinct configs scored.

DE predictor: best signal weights {"pb": -1.0, "within": 0.5, "comp": 1.0, "clock": 0.0, "level": 0.0, "lit": 0.0}; within-only baseline {"MF heart E8.25+E8.75->E9.5": 48.0, "DS cardiac E7.75+E8.25->E9.25": 53.0}
best DE weights per board (mean of DE and direction skill): {"MF heart E8.25+E8.75->E9.5": 58.0, "DS cardiac E7.75+E8.25->E9.25": 57.099999999999994}

Population loop best: `{"w": {"pb": -1.0, "within": 0.5, "comp": 1.0, "clock": 0.0, "level": 0.0, "lit": 0.0}, "c": 1.0, "lam": 1.0, "m": 0.0}`

| board | headline | DE | direction | cell states | co-variation |
|---|---|---|---|---|---|
| MF heart E8.25+E8.75->E9.5 | 58.43 ± 0.47 | 56.7 | 57.2 | 59.0 | 61.4 |
| DS cardiac E7.75+E8.25->E9.25 | 55.71 ± 0.59 | 61.5 | 59.8 | 51.6 | 49.4 |
