"""evidence.py -- trajectory logging + per-submission evidence bundles (Rules s9, s11; prompt v11 Section 8).

Every Agent Team submission is held unscored until >= 2 kinds of evidence are attached, one being the trajectory.
Evidence is capped at 200 MB per file and 600 MB per TEAM in total (all runs, all submissions), so bundles are small:
  trajectory_<sub>.tar.xz : logs/trajectory.jsonl (append-only, written live) + decision_log.md + board_probe_log.json
                            (+ the platform transcript export when available)          target <= 15 MB
  prompts_<sub>.zip       : the locking prompt + every agent-issued sub-prompt (delegation tasks, reviewer prompts)
  harness_<sub>.zip       : only for final picks and P3 submissions (code, no data)       target <= 5 MB
The ledger (evidence_ledger.json) refuses a bundle that would exceed run_config budget_mb.
Evidence is never edited after the fact; bundles are snapshots of the live logs at submission time.
"""
from __future__ import annotations
import datetime as dt, hashlib, json, os, sys, tarfile, zipfile
sys.path.append(os.path.dirname(os.path.abspath(__file__))) if os.path.dirname(os.path.abspath(__file__)) not in sys.path else None
import workdir as W   # VEC_WORK_DIR write redirection (cwd-relative paths land under the work dir); identity when unset

TRAJ = "logs/trajectory.jsonl"
LEDGER = "evidence_ledger.json"


def utc():
    return dt.datetime.now(dt.timezone.utc).isoformat()


def log(event, **kw):
    """Append one trajectory record: what was tried, what was observed, what is decided next."""
    os.makedirs(os.path.dirname(W.out(TRAJ)), exist_ok=True)
    rec = dict(utc=utc(), event=event, **kw)
    with open(W.out(TRAJ), "a") as f:
        f.write(json.dumps(rec, default=str) + "\n")
    return rec


def _ledger():
    return json.load(open(W.cached(LEDGER))) if os.path.exists(W.cached(LEDGER)) else dict(bundles=[], total_bytes=0)


def _size(p):
    return os.path.getsize(p)


def build(sub_id, prompt_files, extra_traj=(), harness_dir=None, budget_mb=450, per_file_mb=200):
    os.makedirs(W.out("evidence"), exist_ok=True)
    out = {}
    t = W.out(f"evidence/trajectory_{sub_id}.tar.xz")
    with tarfile.open(t, "w:xz") as tf:
        for p in [TRAJ, "decision_log.md", "board_probe_log.json", *extra_traj]:
            if os.path.exists(W.cached(p)):
                tf.add(W.cached(p), arcname=p)    # read the work-dir copy if there is one; archive name unchanged
    out["trajectory"] = t
    pz = W.out(f"evidence/prompts_{sub_id}.zip")
    with zipfile.ZipFile(pz, "w", zipfile.ZIP_DEFLATED) as z:
        for p in prompt_files:
            z.write(p)
    out["prompts"] = pz
    if harness_dir:
        hz = W.out(f"evidence/harness_{sub_id}.zip")
        with zipfile.ZipFile(hz, "w", zipfile.ZIP_DEFLATED) as z:
            for root, _, files in os.walk(harness_dir):
                if any(x in root for x in ("/out", "/results", "__pycache__", "/evidence", "/.numba")):
                    continue
                for fn in files:
                    if fn.endswith((".py", ".md", ".yaml", ".json", ".csv", ".tsv", ".txt", ".sh")):
                        z.write(os.path.join(root, fn))
        out["harness"] = hz
    led = _ledger()
    add = sum(_size(p) for p in out.values())
    big = [p for p in out.values() if _size(p) > per_file_mb * 2**20]
    if big:
        raise RuntimeError(f"evidence file over {per_file_mb} MB: {big} -- file in full elsewhere and summarise")
    if led["total_bytes"] + add > budget_mb * 2**20:
        raise RuntimeError(f"evidence budget exceeded: {(led['total_bytes'] + add) / 2**20:.1f} MB > {budget_mb} MB")
    led["bundles"].append(dict(utc=utc(), sub_id=sub_id, files={k: dict(path=v, bytes=_size(v),
                         sha256=hashlib.sha256(open(v, "rb").read()).hexdigest()) for k, v in out.items()}))
    led["total_bytes"] += add
    json.dump(led, open(W.out(LEDGER), "w"), indent=1)
    log("evidence_built", sub_id=sub_id, bytes=add, cumulative_mb=round(led["total_bytes"] / 2**20, 2))
    return out
