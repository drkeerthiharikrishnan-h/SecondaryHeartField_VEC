"""Register the operator-supplied challenge spatial files (Task 2/3 training releases, 500-gene imaging panel, all <= E9.5)
BEFORE any expression is read. Stage evidence = obs metadata read in backed mode (file name, obs 'time' where present)."""
import csv, hashlib, json, os, sys, datetime
G = os.path.dirname(os.path.abspath(__file__))
FILES = json.load(open(sys.argv[1]))     # {name: path}
STAGE = {"E6.75": "E6.75", "E7.25": "E7.25", "E8.0": "E8.0", "E8.25_late": "E8.25", "E8.75": "E8.75", "E9.5": "E9.5", "E9.5_mab21l2_ko": "E9.5"}
def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 24), b""): h.update(c)
    return h.hexdigest()
m = json.load(open(os.path.join(G, "acquisition_manifest.json"))); have = {e["sha256"] for e in m["files"]}
for k, p in FILES.items():
    h = sha(p)
    if h in have: continue
    m["files"].append(dict(file=os.path.basename(p), name=k, dataset_id="CHAL_SPATIAL_LE_E95" if "ko" not in k else "CHAL_SPATIAL_KO_E95",
        role="Task 2/3 challenge training release used for Task 1 priors (composition ladder, 500-gene replication, state labels); never emitted",
        local=p, provenance="operator upload 2026-10-04 (virtualembryo.ai challenge release, Task 2/3)", stage=STAGE[k],
        stage_evidence="file name stage label; obs 'time'=9.5 where present (KO file); all <= E9.5 (exactly E9.5 permitted)",
        sha256=h, bytes=os.path.getsize(p), registered_utc=datetime.datetime.utcnow().isoformat() + "Z"))
json.dump(m, open(os.path.join(G, "acquisition_manifest.json"), "w"), indent=1)
p = os.path.join(G, "external_data_allowlist.csv"); rows = list(csv.DictReader(open(p))); cols = list(rows[0].keys()); ids = {r["dataset_id"] for r in rows}
add = [dict(dataset_id="CHAL_SPATIAL_LE_E95", description="Challenge spatial atlas (Task 2 releases): E6.75, E7.25, E8.0, E8.25_late, E8.75, E9.5; 500-gene imaging panel; spatial_3D",
            stages="E6.75-E9.5", verdict="allow", subset_filter="all files (every stage <= E9.5)", reason="challenge training release, all stages <= E9.5; same consortium as Task 1",
            role="Task 1 priors: same-lab composition ladder (M4), 500-gene replication gate, refined E9.5 state labels (M3); no cells emitted"),
       dict(dataset_id="CHAL_SPATIAL_KO_E95", description="Challenge spatial E9.5 Mab21l2 KO (Task 3 example perturbation)", stages="E9.5", verdict="allow",
            subset_filter="all cells (genotype mab21l2, time 9.5)", reason="E9.5 KO; KO/WT follow the same temporal rule", role="Task 3 only; not used for Task 1")]
for a in add:
    if a["dataset_id"] not in ids: rows.append({c: a.get(c, "") for c in cols})
w = csv.DictWriter(open(p, "w", newline=""), fieldnames=cols); w.writeheader(); w.writerows(rows)
print("registered", len(FILES))
