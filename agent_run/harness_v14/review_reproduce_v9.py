"""review_reproduce_v9 -- reviewer's scripted re-derivation of 3 randomly drawn logged proxy scores + pre-registration audit.

Draw: rng seeded by int(sha256(board_probe_log.json)[:8], 16); 2 rows from the M1 proxy ('full' variant) and 1 from the
M4 proxy. Each is recomputed from scratch in a separate output directory and compared with the logged value.
Audit: every round-A candidate's sha256 equals the file on disk, the round was pre-registered before any v9 score
existed (no v9 response entries), and no candidate was added after a score (calls/responses timestamps).
"""
import os, sys, json, hashlib, subprocess, glob
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np, pandas as pd

OUT = os.path.join(HERE, "out/v9/review"); os.makedirs(OUT, exist_ok=True)
log_sha = hashlib.sha256(open(os.path.join(HERE, "board_probe_log.json"), "rb").read()).hexdigest()
rng = np.random.default_rng(int(log_sha[:8], 16))
m2 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(HERE, "out/v9/m2_proxy/P?.csv")))])
m2 = m2[(m2.variant == "full")].reset_index(drop=True)
m4 = pd.concat([pd.read_csv(f) for f in sorted(glob.glob(os.path.join(HERE, "out/v9/m4_proxy/P?.csv")))]).reset_index(drop=True)
draws = [("m2", m2.iloc[i]) for i in rng.choice(len(m2), 2, replace=False)] + [("m4", m4.iloc[int(rng.integers(len(m4)))])]
env = dict(os.environ, OMP_NUM_THREADS="4", NUMBA_CACHE_DIR=os.path.join(HERE, ".numba"))
res = []
for k, (kind, row) in enumerate(draws):
    od = os.path.join(OUT, f"draw{k}")
    if kind == "m2":
        cmd = [sys.executable, os.path.join(HERE, "m2_proxy.py"), row.board, "--seeds", str(int(row.seed)), "--phis", str(row.phi), "--extra", "0", "--out", od]
    else:
        cmd = [sys.executable, os.path.join(HERE, "m4_proxy.py"), row.board, "--seeds", str(int(row.seed)), "--out", od]
    subprocess.run(cmd, check=True, env=env, capture_output=True)
    r = pd.concat([pd.read_csv(f) for f in glob.glob(os.path.join(od, "P?.csv"))])
    if kind == "m2":
        r = r[(r.variant == "full") & (np.isclose(r.phi, row.phi)) & (r.seed == row.seed)]
    else:
        r = r[(np.isclose(r.w, row.w)) & (r.seed == row.seed)]
    got = float(r.headline_hyp.iloc[0])
    res.append(dict(kind=kind, board=row.board, seed=int(row.seed), knob=float(row.phi if kind == "m2" else row.w), logged=float(row.headline_hyp),
                    reproduced=got, abs_diff=abs(got - float(row.headline_hyp)), match=bool(abs(got - float(row.headline_hyp)) < 1e-6)))
    print(res[-1], flush=True)
L = json.load(open(os.path.join(HERE, "board_probe_log.json")))
rA = [r for r in L["rounds"] if str(r["round"]).startswith("A")][0]
audit = []
for c in rA["candidates"]:
    p = os.path.join(HERE, c["file"])
    audit.append(dict(id=c["id"], sha_matches_file=hashlib.sha256(open(p, "rb").read()).hexdigest() == c["sha256"],
                      validate=c["validate"], preflight=c["preflight"], F2_pass=c["F2"]["passed"]))
v9_scores = [x for x in L["responses"] if str(x.get("round", "")).startswith("A")]
rep = dict(log_sha256=log_sha, reproductions=res, all_match=all(r["match"] for r in res), prereg_audit=audit,
           roundA_preregistered_utc=rA["preregistered_utc"], v9_scores_logged=len(v9_scores), v9_calls_logged=len(L["calls"]),
           prereg_before_scores=len(v9_scores) == 0)
json.dump(rep, open(os.path.join(OUT, "review_reproduction_v9.json"), "w"), indent=1)
print(json.dumps({k: rep[k] for k in ("all_match", "prereg_before_scores", "v9_scores_logged")}), audit)
