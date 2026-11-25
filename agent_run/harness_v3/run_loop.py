"""Task 1 board loop, v3 (shared heart vocabulary across T1/T2/T3), derived from v2: adds the eligible late-maturation direction (Feng 2022
E14.5 hearts) and a fresh-context reviewer gate: no candidate is uploaded unless logs/review_round<k>.json
says PASS for exactly the pre-registered sha256s. One invocation advances the run as far as the daily quota
allows, then exits; re-invoking with the configuration unchanged continues the same run.

    uv run python harness/run_loop.py            # advance the run
    uv run python harness/run_loop.py --dry      # build + pre-register round, no uploads

Exit codes: 0 finished, 3 waiting for the UTC quota reset, 4 lock mismatch, 5 no API key,
6 built and pre-registered but waiting for the reviewer's PASS.

Selection rule (pre-registered, Rules s10): every board decision is "pick the candidate with the best
headline". Scores choose among candidates; they never enter a prediction's content.
"""
from __future__ import annotations

import argparse
import copy
import datetime as dt
import json
import os
import re
import sys
import tarfile
import time
import zipfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(ROOT / ".venv/lib/python3.12/site-packages"))

import numpy as np
import yaml

from vec import board
from vec.io import load_stage, write_submission, sha256, lognorm
from vec.model import FAMILY, Model
from vec.score import delta_gate, raw_metrics

LOGS = ROOT / "logs_v3"
OUT = ROOT / "submissions_v3"
EVID = ROOT / "evidence_v3"
CFG_PATH = ROOT / "run_config_v3.yaml"
STATE = LOGS / "state.json"
TRAJ = LOGS / "trajectory.jsonl"
PREREG = LOGS / "preregistration.jsonl"
DECISIONS = LOGS / "decision_log.md"
TRANSCRIPT_DIRS = sorted((Path.home() / ".claude/projects").glob("-Users-keerthi-Desktop-Virtual-Embryo-Challenge*"))
EMAIL_RE = re.compile(r"[A-Za-z0-9._%+-]+@gmail\.com")


def now():
    return dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")


def log(event, **kw):
    LOGS.mkdir(exist_ok=True)
    with open(TRAJ, "a") as f:
        f.write(json.dumps({"t": now(), "event": event, **kw}, default=str) + "\n")
    print(f"[{now()}] {event} {json.dumps(kw, default=str)[:400]}", flush=True)


def decision(text):
    with open(DECISIONS, "a") as f:
        f.write(text.rstrip() + "\n\n")


# ------------------------------------------------------------------ lock
def locked_files():
    files = [CFG_PATH] + sorted(HERE.rglob("*.py")) + sorted((ROOT / "prompts").glob("v3_*.md")) + [ROOT / "external/feng2022_heart_E14.5-E18.5.h5ad"]
    return {str(p.relative_to(ROOT)): sha256(p) for p in files}


def check_lock():
    lock = LOGS / "lock.json"
    cur = locked_files()
    if not lock.exists():
        lock.write_text(json.dumps({"locked_at": now(), "files": cur}, indent=1))
        log("LOCK", files=cur)
        return True
    old = json.loads(lock.read_text())["files"]
    if old != cur:
        diff = {k: (old.get(k), cur.get(k)) for k in set(old) | set(cur) if old.get(k) != cur.get(k)}
        log("LOCK_MISMATCH", diff=diff)
        return False
    return True


# ------------------------------------------------------------------ evidence
def build_evidence():
    """Snapshot trajectory-to-date (loop log + agent transcript), prompts and harness."""
    EVID.mkdir(exist_ok=True)
    tdir = EVID / "trajectory_snapshot"
    tdir.mkdir(exist_ok=True)
    # the agent's own conversation transcript(s); the operator's e-mail address is the only redaction
    for d in TRANSCRIPT_DIRS:
        for p in d.rglob("*.jsonl"):
            (tdir / f"{d.name}__{'__'.join(p.relative_to(d).parts)}").write_text(EMAIL_RE.sub("<redacted-email>", p.read_text()))
    (tdir / "README.txt").write_text(
        "Trajectory for the operator-reviewed v3 shared-heart round (T1).\n"
        "*.jsonl: complete Claude Code transcripts: the development session (pre-lock) and the locked v2 run's\n"
        "  session that built v3, plus the reviewer sub-agent transcripts (one e-mail address redacted).\n"
        "loop/: the locked loop's own live log (trajectory.jsonl), pre-registrations, decisions, state.\n")
    traj = EVID / "trajectory.tar.xz"
    with tarfile.open(traj, "w:xz") as tf:
        tf.add(tdir, arcname="trajectory")
        for p in [TRAJ, PREREG, DECISIONS, STATE, LOGS / "lock.json"] + sorted(LOGS.glob("review_*.json")):
            if p.exists(): tf.add(p, arcname=f"trajectory/loop/{p.name}")
        for p in [ROOT / "external/acquisition_manifest.json", ROOT / "DATA_SOURCES.md", ROOT / "method_summary.md"]:
            if p.exists(): tf.add(p, arcname=f"trajectory/governance/{p.name}")
    prompts = EVID / "prompts.zip"
    with zipfile.ZipFile(prompts, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted((ROOT / "prompts").glob("*")):
            z.write(p, f"prompts/{p.name}")
        for p in [ROOT / "DATA_SOURCES.md", ROOT / "method_summary.md"]:
            if p.exists(): z.write(p, p.name)
    harness = EVID / "harness.zip"
    with zipfile.ZipFile(harness, "w", zipfile.ZIP_DEFLATED) as z:
        for p in sorted(HERE.rglob("*.py")):
            z.write(p, f"harness_v3/{p.relative_to(HERE)}")
        for p in [CFG_PATH, ROOT / "pyproject.toml", ROOT / "uv.lock"]:
            if p.exists(): z.write(p, p.name)
    return {"trajectory": traj, "prompts": prompts, "harness": harness}


# ------------------------------------------------------------------ state
def load_state(cfg):
    if STATE.exists():
        return json.loads(STATE.read_text())
    st = {"run_id": cfg["run_id"], "rounds": [], "best": None, "flat_rounds": 0, "done": False}
    st["rounds"].append(make_round(1, cfg["base"], [dict(v) for v in cfg["round1"]], cfg))
    return st


def save_state(st):
    STATE.write_text(json.dumps(st, indent=1, default=str))


# Operator instruction (hard-coded, not a config knob): a run submits ONE round, then stops and reports so the
# operator can review before configuring the next locked run. Nothing here ever builds or uploads round 2.
HARD_MAX_ROUNDS = 1


def make_round(k, base, variants, cfg, seeds=None):
    if k > HARD_MAX_ROUNDS:
        raise SystemExit(f"refusing to create round {k}: HARD_MAX_ROUNDS = {HARD_MAX_ROUNDS}")
    cands = []
    for i, v in enumerate(variants):
        c = copy.deepcopy(base); c.update({kk: vv for kk, vv in v.items() if kk != "seed"})
        cands.append({"id": f"R{k}_{i + 1:02d}", "cfg": c, "diff": v, "seed": int(v.get("seed", cfg["seed"])),
                      "status": "pending"})
    return {"k": k, "base": base, "candidates": cands, "built": False, "decided": False}


# ------------------------------------------------------------------ build
_MODEL = None


def model():
    global _MODEL
    if _MODEL is None:
        import anndata as ad
        from scipy import sparse as sp
        C8, ct8, _, G = load_stage("E8.5"); C9, ct9, _, _ = load_stage("E9.5")
        _MODEL = Model(C8, ct8, C9, ct9, G)
        L = ad.read_h5ad(ROOT / "external/feng2022_heart_E14.5-E18.5.h5ad")
        L = L[L.obs["donor_stage"] == "E14.5"]                   # nearest eligible stage past the window
        _MODEL.set_late(sp.csr_matrix(L.X), L.obs["cell_type"].astype(str).values, L.var_names)
        # shared heart vocabulary: MERFISH E9.5 states transferred onto T1 E9.5 cells, and the same-lab
        # MERFISH heart ladder E8.75 -> E9.5 (0.75 day) for composition
        from vec.states import MERFISH_FAMILY, STATE_PROGRAMS, transfer
        m95 = ad.read_h5ad(ROOT / "data_t2/E9.5.h5ad"); m875 = ad.read_h5ad(ROOT / "data_t2/E8.75.h5ad")
        gi = [list(G).index(g) for g in m95.var_names]
        P, cls, acc = transfer(sp.csr_matrix(m95.layers["counts"]), m95.obs["celltype"], C9[:, gi])
        log("STATE_TRANSFER", heldout_accuracy=round(acc, 3), states=list(cls))
        _MODEL.set_states(P, cls, STATE_PROGRAMS)
        fam = lambda a: a.obs["celltype"].astype(str).map(MERFISH_FAMILY).dropna().value_counts(normalize=True).to_dict()
        _MODEL.set_ladder(fam(m875), fam(m95), days=0.75)
        log("LADDER", per_day_log_change={k: round(float(v), 3) for k, v in _MODEL.sp_logratio.items()})
    return _MODEL


def build_round(r, cfg):
    M = model()
    rng = np.random.default_rng(12345)
    ref = M.X9[rng.choice(M.X9.shape[0], 1706, replace=False)]
    for c in r["candidates"]:
        if c.get("file") and Path(c["file"]).exists(): continue
        X, ct, donors, sh = M.generate(c["cfg"], n=cfg["n_cells"], seed=c["seed"])
        path = OUT / f"{c['id']}.h5ad"
        c["file"] = str(path)
        c["sha256"] = write_submission(X, path, donor=donors)
        c["diag"] = {**delta_gate(X, ref), "n_cells": int(X.shape[0]),
                     "family_shares": {k: round(float(v), 4) for k, v in
                                       sh.groupby(lambda t: FAMILY[t]).sum().items()}}
        log("BUILT", id=c["id"], cfg=c["cfg"], seed=c["seed"], sha256=c["sha256"], diag=c["diag"])
    r["built"] = True
    with open(PREREG, "a") as f:
        f.write(json.dumps({"t": now(), "round": r["k"], "base": r["base"],
                            "candidates": [{k: c[k] for k in ("id", "cfg", "diff", "seed", "sha256")} for c in r["candidates"]],
                            "rule": "after all candidates are scored: per knob keep the grid value with the best "
                                    "headline if it beats the round base by > threshold; next base = best observed "
                                    "config; extend adopted knobs one grid step, test the untested side of "
                                    "non-adopted knobs, freeze knobs flat on both sides."}) + "\n")
    lines = [f"## Round {r['k']} pre-registered {now()}", f"base: `{json.dumps(r['base'])}`", "",
             "| id | change | seed | sha256[:12] | n genes abs dpb>=0.25 | rho(delta, ref) |", "|---|---|---|---|---|---|"]
    for c in r["candidates"]:
        lines.append(f"| {c['id']} | `{json.dumps(c['diff'])}` | {c['seed']} | {c['sha256'][:12]} | "
                     f"{c['diag']['n_abs_ge_0.25']} | {c['diag']['rho_delta_ref']:.3f} |")
    decision("\n".join(lines))


# ------------------------------------------------------------------ decide
def grid_step(cfg, knob, value, direction):
    g = cfg["grids"][knob]
    i = min(range(len(g)), key=lambda j: abs(g[j] - value))
    j = i + direction
    return g[j] if 0 <= j < len(g) else None


def decide(r, st, cfg):
    th = cfg["threshold"]
    scored = [c for c in r["candidates"] if c.get("headline") is not None]
    base_c = [c for c in scored if not {k: v for k, v in c["diff"].items() if k != "seed"}]
    base_h = np.mean([c["headline"] for c in base_c]) if base_c else None
    # measured seed noise (base replicates)
    if len(base_c) > 1:
        sd = float(np.std([c["headline"] for c in base_c], ddof=1))
        st["seed_sd"] = max(st.get("seed_sd", 0.0), sd)
    th = max(th, 2 * st.get("seed_sd", 0.0))
    prev_best = st["best"]["headline"] if st["best"] else -1
    top = max(scored, key=lambda c: c["headline"])
    if top["headline"] > prev_best:
        st["best"] = {k: top[k] for k in ("id", "cfg", "seed", "headline", "metrics", "file", "sha256", "sub_id")}
    improved = st["best"]["headline"] - prev_best > th if prev_best > 0 else True
    st["flat_rounds"] = 0 if improved else st["flat_rounds"] + 1

    # per-knob verdicts relative to the round base
    verdict = {}
    for c in scored:
        d = {k: v for k, v in c["diff"].items() if k != "seed"}
        if len(d) != 1 or base_h is None: continue
        (knob, val), = d.items()
        gain = c["headline"] - base_h
        if knob not in verdict or gain > verdict[knob]["gain"]:
            verdict[knob] = {"value": val, "gain": gain}
    tested = {}
    for c in scored:
        d = {k: v for k, v in c["diff"].items() if k != "seed"}
        if len(d) == 1:
            (knob, val), = d.items(); tested.setdefault(knob, set()).add(val)

    new_base = copy.deepcopy(st["best"]["cfg"])
    adopted = {k: v for k, v in verdict.items() if v["gain"] > th}
    for k, v in adopted.items():
        new_base[k] = v["value"]
    nxt = []
    frozen = set(st.get("frozen", []))
    for knob in cfg["grids"]:
        if knob in frozen: continue
        b = r["base"][knob]
        if knob in adopted:
            direction = 1 if cfg["grids"][knob].index(adopted[knob]["value"]) > cfg["grids"][knob].index(
                min(cfg["grids"][knob], key=lambda x: abs(x - b))) else -1
            s = grid_step(cfg, knob, adopted[knob]["value"], direction)
            if s is not None: nxt.append({knob: s})
        else:
            sides = [grid_step(cfg, knob, b, -1), grid_step(cfg, knob, b, +1)]
            untested = [s for s in sides if s is not None and s not in tested.get(knob, set())]
            if untested and knob in tested:
                nxt.append({knob: untested[0]})
            elif knob in tested:
                frozen.add(knob)
            else:
                nxt.extend({knob: s} for s in sides if s is not None)
    st["frozen"] = sorted(frozen)
    variants = [{}, {"seed": cfg["seed"] + 1}] + nxt
    variants = variants[: cfg["per_round"]]
    combined_differs = new_base != st["best"]["cfg"]
    text = [f"## Round {r['k']} decision {now()}",
            f"round base headline (mean of {len(base_c)}): {base_h if base_h is None else round(base_h, 3)}; threshold {th:.3f}",
            "| id | change | headline | DES | DCS | MMD | CSS |", "|---|---|---|---|---|---|---|"]
    for c in r["candidates"]:
        m = c.get("metrics") or {}
        text.append(f"| {c['id']} | `{json.dumps(c['diff'])}` | {c.get('headline')} | " +
                    " | ".join(str(m.get(k)) for k in ("de_score", "de_direction", "mmd_u", "variogram")) + " |")
    text += ["", f"per-knob best gain vs base: {json.dumps(verdict)}", f"adopted (> threshold): {json.dumps(adopted)}",
             f"best so far: {st['best']['id']} headline {st['best']['headline']}", f"frozen knobs: {st['frozen']}",
             f"next base: `{json.dumps(new_base)}` (combined: {combined_differs})", f"next variants: {json.dumps(variants)}",
             f"flat rounds: {st['flat_rounds']}"]
    decision("\n".join(text))
    log("DECIDED", round=r["k"], adopted=adopted, best=st["best"]["id"], best_headline=st["best"]["headline"],
        next_base=new_base, next_variants=variants, flat_rounds=st["flat_rounds"])
    r["decided"] = True
    stop = (r["k"] >= HARD_MAX_ROUNDS or st["flat_rounds"] >= cfg["stop_after_flat_rounds"] or r["k"] >= cfg["max_rounds"]
            or len(variants) <= 2 and not combined_differs)
    if stop:
        st["done"] = True
        log("STOP", reason={"flat_rounds": st["flat_rounds"], "round": r["k"], "variants_left": len(variants) - 2})
    else:
        st["rounds"].append(make_round(r["k"] + 1, new_base, variants, cfg))


# ------------------------------------------------------------------ board
def headline_of(d):
    h = d.get("headline")
    return float(h) if h is not None else None


def review_ok(r):
    p = LOGS / f"review_round{r['k']}.json"
    if not p.exists(): return False, "no review file"
    rv = json.loads(p.read_text())
    want = sorted(c["sha256"] for c in r["candidates"])
    if rv.get("verdict") != "PASS": return False, f"verdict {rv.get('verdict')}"
    if sorted(rv.get("approved_sha256", [])) != want: return False, "approved sha256s differ from the pre-registration"
    return True, "PASS"


def run_board(r, st, cfg, ev):
    ident = cfg["identity"]
    ok, why = review_ok(r)
    if not ok:
        log("REVIEW_GATE_BLOCKED", round=r["k"], reason=why); return "review"
    for c in r["candidates"]:
        if c["status"] in ("scored", "rejected"): continue
        if not c.get("sub_id"):
            code, q = board.quota()
            log("QUOTA", code=code, quota=q)
            code, resp = board.submit(c["file"], idem=f"{cfg['run_id']}-{c['id']}-{c['sha256'][:12]}",
                                      model=ident["model"], architecture=ident["architecture"],
                                      framework=ident["framework"], agent_model=ident["agent_model"])
            log("SUBMIT", id=c["id"], code=code, resp={k: resp.get(k) for k in ("id", "status", "bundle_key", "detail", "problems")} if isinstance(resp, dict) else resp)
            if code == 429:
                save_state(st); return "quota"
            if code >= 400 or not isinstance(resp, dict) or not resp.get("id"):
                c["status"] = "rejected"; c["error"] = resp; save_state(st); continue
            c["sub_id"] = resp["id"]; c["status"] = "submitted"; save_state(st)
            ev = build_evidence()
            for kind in ("trajectory", "prompts", "harness"):
                code, e = board.evidence(c["sub_id"], kind, ev[kind], note=f"{cfg['run_id']} {c['id']}")
                log("EVIDENCE", id=c["id"], kind=kind, code=code, resp={k: e.get(k) for k in ("id", "kind", "detail")} if isinstance(e, dict) else e)
    for c in r["candidates"]:
        if c["status"] != "submitted": continue
        d = board.poll(c["sub_id"])
        c["status"] = d.get("status", "unknown")
        c["metrics"] = d.get("metrics"); c["headline"] = headline_of(d)
        c["board_reply"] = {k: d.get(k) for k in ("status", "headline", "metrics", "rank", "board_size", "reject_reason", "scored_at")}
        log("SCORED", id=c["id"], reply=c["board_reply"])
        save_state(st)
    if any(c["status"] not in ("scored", "rejected") for c in r["candidates"]):
        return "pending"
    return "ok"


# ------------------------------------------------------------------ final
def finalize(st, cfg):
    best = st["best"]
    log("FINAL_E10.5", id=best["id"], headline=best["headline"], cfg=best["cfg"], sha256=best["sha256"])
    M = model()
    e12 = copy.deepcopy(best["cfg"])
    e12["steps"] = cfg["e12"]["steps"]
    e12["c"] = e12.get("c", 0) * cfg["e12"]["c_scale"]
    e12["prog_beta"] = e12.get("prog_beta", 0) * cfg["e12"]["prog_scale"]
    X, ct, donors, sh = M.generate(e12, n=cfg["n_cells"], seed=best["seed"])
    path = ROOT / "final_v3" / "submission_E12.5.h5ad"
    h = write_submission(X, path, donor=donors)
    final = {"E10.5": {"file": best["file"], "sha256": best["sha256"], "board_headline": best["headline"],
                       "board_metrics": best["metrics"], "cfg": best["cfg"], "seed": best["seed"], "sub_id": best.get("sub_id")},
             "E12.5": {"file": str(path), "sha256": h, "cfg": e12, "seed": best["seed"],
                       "note": "not submitted: P2 has no test board; E12.5 is scored only in P3"}}
    (ROOT / "final_v3").mkdir(exist_ok=True)
    (ROOT / "final_v3" / "FINAL_MANIFEST.json").write_text(json.dumps(final, indent=1, default=str))
    log("FINAL_E12.5", sha256=h, cfg=e12)
    decision(f"## Final {now()}\nE10.5 = {best['id']} (board headline {best['headline']}), cfg `{json.dumps(best['cfg'])}`\n"
             f"E12.5 built from it with steps=3, c x{cfg['e12']['c_scale']}, prog x{cfg['e12']['prog_scale']}: `{json.dumps(e12)}`")
    build_evidence()
    log("RUN_COMPLETE")


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--dry", action="store_true"); a = ap.parse_args()
    cfg = yaml.safe_load(CFG_PATH.read_text())
    LOGS.mkdir(exist_ok=True); OUT.mkdir(exist_ok=True)
    if not a.dry and not check_lock():
        return 4
    st = load_state(cfg)
    log("INVOKE", dry=a.dry, rounds=len(st["rounds"]), done=st["done"])
    if not a.dry and not board.has_key():
        log("NO_API_KEY"); return 5
    ev = None
    while not st["done"]:
        r = st["rounds"][-1]
        if not r["built"]:
            build_round(r, cfg); save_state(st)
        if a.dry:
            return 0
        res = run_board(r, st, cfg, ev)
        if res == "review":
            return 6
        if res == "quota":
            log("WAIT_UTC_RESET", round=r["k"]); return 3
        if res == "pending":
            log("PENDING_SCORES", round=r["k"]); return 3
        decide(r, st, cfg); save_state(st)
    if not (ROOT / "final_v3" / "FINAL_MANIFEST.json").exists():
        finalize(st, cfg); save_state(st)
    return 0


if __name__ == "__main__":
    sys.exit(main())
