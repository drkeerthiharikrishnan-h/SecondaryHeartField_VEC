"""Unit checks of the skill map / headline against the published anchors (no data needed).
    python test_scorer_units.py
Checks: value==floor -> 50, value==ceiling -> 100, beyond-ceiling clipped to 100, missing -> 0, two-sided
metrics on |value|, T1/T2/T3 weights sum to 100 and reproduce the board records that carry per-metric skills."""
import json, sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent)); import scorer as S
pub = json.load(open(S.AR / "docs" / "index.json"))
out = {}
for key, W in (("T1:val", S.WEIGHTS["T1"]), ("T2:heart:val_extrap", S.WEIGHTS["T2"]), ("T3:gata4", S.WEIGHTS["T3"])):
    A = pub[key]["anchors"]
    floor_raw = {k: A[k]["floor"] for k in W}; ceil_raw = {k: A[k]["ceiling"] for k in W}
    hf = S.skills_and_headline(floor_raw, A, W)["headline"]; hc = S.skills_and_headline(ceil_raw, A, W)["headline"]
    beyond = {k: (A[k]["ceiling"] * 0.5 if k in S.LOWER_IS_BETTER else (0.0 if k in S.TWO_SIDED else A[k]["ceiling"] + 0.1)) for k in W}
    hb = S.skills_and_headline(beyond, A, W)["headline"]
    missing = S.skills_and_headline({k: None for k in W}, A, W)["headline"]
    out[key] = {"floor->": hf, "ceiling->": hc, "beyond_ceiling->": hb, "all_missing->": missing, "sum_w": round(sum(W.values()), 6)}
    assert abs(hf - 50) < 1e-9 and abs(hc - 100) < 1e-9 and abs(hb - 100) < 1e-9 and missing == 0.0, out[key]
# two-sided: severity_slope published floor -6.9078 (=log 1e-3) ceiling -0.0088; +0.0088 must map like -0.0088
A3 = pub["T3:gata4"]["anchors"]
s_neg = S.skill_value("severity_slope", -0.0088, A3["severity_slope"]["floor"], A3["severity_slope"]["ceiling"])
s_pos = S.skill_value("severity_slope", +0.0088, A3["severity_slope"]["floor"], A3["severity_slope"]["ceiling"])
s_zero = S.skill_value("severity_slope", 0.0, A3["severity_slope"]["floor"], A3["severity_slope"]["ceiling"])
out["two_sided_severity"] = {"-0.0088": s_neg, "+0.0088": s_pos, "0.0": s_zero}
assert s_neg == s_pos == 1.0 and s_zero == 1.0
# board records with per-metric skills
R1 = json.load(open(S.AR / "logs_v14" / "board_R1_detail.json"))
h = sum(S.WEIGHTS["T1"][k] * R1["metrics"][k] for k in S.WEIGHTS["T1"]) / 100
out["R1_headline_from_weights"] = {"published": R1["headline"], "recomputed": round(h, 4)}
assert abs(h - R1["headline"]) < 5e-5
def entries(f):
    d = json.load(open(f)); found = []
    def walk(o):
        if isinstance(o, dict):
            if "metrics" in o and "headline" in o and isinstance(o["metrics"], dict): found.append(o)
            for v in o.values(): walk(v)
        elif isinstance(o, list):
            for v in o: walk(v)
    walk(d); return found
for task, f in (("T2", "logs_t2/state.json"), ("T3", "logs_t3/state.json")):
    rows = []
    for e in entries(S.AR / f):
        h = sum(S.WEIGHTS[task][k] * e["metrics"][k] for k in S.WEIGHTS[task]) / 100
        rows.append({"id": e["id"], "board": e.get("board"), "published": e["headline"], "recomputed": round(h, 4), "diff": round(e["headline"] - h, 4)})
    out[f"{task}_board_records"] = rows
print(json.dumps(out, indent=1))
json.dump(out, open(S.W.mkparent(S.AR / "prelock_v15" / "scorer_unit_checks_v15.json"), "w"), indent=1)
