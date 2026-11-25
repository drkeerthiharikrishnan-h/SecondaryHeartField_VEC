#!/usr/bin/env python
"""Preflight gate -- run before EVERY generation.

    python preflight.py --manifest acquisition_manifest.json --allowlist external_data_allowlist.csv \
                        --denylist external_data_denylist.csv --inputs <file> [<file> ...]

Exit 0 and print {"verdict": "PASS", ...} only if every input file's sha256 is registered in the
acquisition manifest with an 'allow' or 'allow-subset' verdict in the allowlist, and none is denylisted.
Otherwise exit 2 with {"verdict": "FAIL", "failures": [...]}. Hashes are computed, never trusted from names.
"""
import argparse, csv, hashlib, json, os, sys


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 24), b""):
            h.update(c)
    return h.hexdigest()


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--manifest", required=True); ap.add_argument("--allowlist", required=True)
    ap.add_argument("--denylist", required=True); ap.add_argument("--inputs", nargs="+", required=True)
    ap.add_argument("--hash-cache", default=None, help="optional JSON {path: sha256} to skip re-hashing")
    a = ap.parse_args()
    man = json.load(open(a.manifest))
    by_hash = {e["sha256"]: e for e in man["files"]}
    allow = {r["dataset_id"]: r for r in csv.DictReader(open(a.allowlist))}
    deny_hashes = {r.get("sha256", "") for r in csv.DictReader(open(a.denylist))} - {""}
    deny_ids = {r["dataset_id"] for r in csv.DictReader(open(a.denylist))}
    cache = json.load(open(a.hash_cache)) if a.hash_cache and os.path.exists(a.hash_cache) else {}
    fails, ok = [], []
    for p in a.inputs:
        if not os.path.exists(p):
            fails.append(dict(file=p, reason="missing")); continue
        h = cache.get(os.path.abspath(p)) or sha256(p)
        e = by_hash.get(h)
        if h in deny_hashes:
            fails.append(dict(file=p, sha256=h, reason="denylisted hash")); continue
        if e is None:
            fails.append(dict(file=p, sha256=h, reason="hash not in acquisition manifest")); continue
        if e["dataset_id"] in deny_ids:
            fails.append(dict(file=p, sha256=h, dataset=e["dataset_id"], reason="denylisted dataset")); continue
        al = allow.get(e["dataset_id"])
        if al is None or al["verdict"] not in ("allow", "allow-subset"):
            fails.append(dict(file=p, sha256=h, dataset=e["dataset_id"], reason="not allowlisted")); continue
        ok.append(dict(file=os.path.basename(p), dataset=e["dataset_id"], verdict=al["verdict"],
                       subset_filter=al.get("subset_filter", ""), role=e.get("role", "")))
    out = dict(verdict="PASS" if not fails else "FAIL", passed=ok, failures=fails)
    print(json.dumps(out, indent=1))
    sys.exit(0 if not fails else 2)


if __name__ == "__main__":
    main()
