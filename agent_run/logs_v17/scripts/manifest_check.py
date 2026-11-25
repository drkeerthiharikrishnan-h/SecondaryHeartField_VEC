
import json, hashlib, os, sys, datetime
AR = "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run"
man = json.load(open(f"{AR}/harness_v17/INPUT_MANIFEST_v17.json"))
def sha(p):
    h=hashlib.sha256()
    with open(p,"rb") as f:
        for b in iter(lambda: f.read(1<<24), b""): h.update(b)
    return h.hexdigest()
res = {}
for rel, meta in man["files"].items():
    p = os.path.normpath(os.path.join(AR, rel))
    if not os.path.exists(p): res[rel] = {"status": "MISSING"}; continue
    b = os.path.getsize(p); s = sha(p)
    res[rel] = {"status": "OK" if (s == meta["sha256"] and b == meta["bytes"]) else "MISMATCH", "bytes": b, "sha256": s}
    print(rel, res[rel]["status"], flush=True)
out = {"utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "n": len(res), "n_ok": sum(r["status"]=="OK" for r in res.values()), "files": res}
json.dump(out, open(f"{AR}/logs_v17/manifest_check.json","w"), indent=1)
print("DONE", out["n_ok"], "/", out["n"])
