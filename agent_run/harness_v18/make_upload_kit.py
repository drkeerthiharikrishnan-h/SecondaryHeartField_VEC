"""make_upload_kit -- assemble a self-contained MANUAL upload kit for the P3 shot-2 submissions of locked runs C and D (harness v18; nothing is POSTed).

Two locked runs (Rules section 9: the agent selects its own final output inside a locked run; choosing which completed run to submit is a person's decision):
  run C builds T1-DN, E-RM and T3 K-2A (final_v18/, evidence_v18/); run D builds T3 K-2B only (final_v18_runD/, evidence_v18_runD/).
  Each file is uploaded with the evidence of the run that produced it. K-2B is optional: absent (its file AND all run-D bundles missing) -> skipped.
Output: AR/upload_kit/<tag>/  (+ AR/upload_kit/<tag>.zip); with VEC_WORK_DIR set: $VEC_WORK_DIR/upload_kit/<tag>/ (all reads stay on AR)
  README_UPLOAD_CHECKLIST.md   per-board, step-by-step, every website field, expected score, what to attach and verify; a HOLD board is listed last
  SUBMISSION_FIELDS.json       the same, machine-readable; every file record carries its run and its own evidence record; hold + hold_reason on a HOLD board
  MANIFEST.json                sha256 + size + format-gate result of every file in the kit (frozen_sha256 / matches_frozen per file); alternative_absent records
  predictions/<board>/         the file(s) of each uploaded board (named for upload); the choose-one board (T3) holds K-2A and, if present, K-2B side by side
                               and exactly one is uploaded; nothing for a HOLD board
  evidence/                    the bundles of every run with a file in the kit (evidence_v18/*_runC, evidence_v18_runD/*_runD) + the shared runC_supplement_<tag>.zip
  docs/                        DATA_SOURCES.md, runC method summary / decision tables / owner decisions / locked-run notes / frozen list,
                               final_v18 and final_v18_runD reports, hand-offs, fields and reviews, prompts_v18 and prompts_v18_runD lock hashes, runB reports
Pre-flight (before anything is deleted, created or fetched): agent identity, the run-C evidence bundles, every non-held file against
runC/FINAL_FILES_frozen_v18.jsonl (present, sha256 equal to the record of the same board and id, same run), an optional entry either fully absent or fully
present, and the evidence bundles of every other run with a file in the kit; any failure refuses and leaves an existing kit untouched.

Usage:  PYTHONPATH=. python make_upload_kit.py --agent-framework NAME --agent-model STRING [--tag 2026-11-25] [--model NAME] [--architecture NAME] [--no-zip]
        (both agent fields are REQUIRED by the Agent-track Rules; defaults from env VEC_AGENT_FRAMEWORK / VEC_AGENT_MODEL, else refused)
Re-run after any candidate decision changes (edit CANDIDATES below); the kit is rebuilt from scratch.
"""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, sys, zipfile, datetime as dt
from pathlib import Path
HERE = Path(__file__).resolve().parent; AR = HERE.parent
sys.path.insert(0, str(HERE))
import validate_submission as VS
import workdir as W
import evidence_check as EC

# ------------------------------------------------------------------------------------------------ candidate table (edit here)
ARCH_DEFAULT = "Real-cell donor transport with lineage-family composition and within-state change"   # P2 string; confirm against the dropdown
MODEL_DEFAULT = "SHF-donor-transport-v18"
DECISION_V18 = "Owner decision O5 of 21 Nov 2026, delegated to the Claude Science session, which took the S1 recommendation (runC/OWNER_DECISIONS_2026-11-21.md)"
DECISION_T3 = ("Owner, 22 Nov 2026: locked run C built T3 K-2A and locked run D built T3 K-2B; the owner chooses which completed run's T3 file to submit "
               "and uploads exactly ONE (the O5 record of 21 Nov named K-2A; runC/OWNER_DECISIONS_2026-11-21.md)")
HOLD_REASON_HEART = ("HOLD — do not upload. Owner decision of 21 Nov 2026: heart keeps the first submission (48.43). Only with the organisers' written yes "
                     "to question 2 would a separate locked run build the E10.5 heart-only file (strict, × 1.65) and this kit be rebuilt.")
# Owner decisions of 21 Nov 2026: upload order 1 T3, 2 embryo, 3 T1; heart is on HOLD. 22 Nov 2026: T3 is choose_one (K-2A or K-2B, exactly one is uploaded),
# K-2A from locked run C, K-2B from locked run D. Every entry carries the id of its frozen record and its run; optional=True: may be absent; no fallback_src.
CANDIDATES = {
 "T3:bcatenin": dict(order=1, task="T3", setting=None, mode=None, target="bcatenin", shot1="55.07 (K-A pan-tissue Gata4 template, id 469588d2…)", choose_one=True,
   primary=dict(id="K-2A", run="C", src="final_v18/T3_shot2_K-2A.h5ad", upload_as="T3_bcatenin_shot2_K-2A_pan_tissue_30pct_m3.h5ad",
                label="K-2A pan-tissue (Gata4-independent) component, 30 % of cells × 3, 7,000 cells",
                expected="about 56 (55.5–57; estimate of 30 Oct, not re-measured); if lower, shot 1 (55.07) stands", decision=DECISION_T3),
   alternatives=[dict(id="K-2B", run="D", optional=True, src="final_v18_runD/T3_shot2_K-2B.h5ad", upload_as="T3_bcatenin_shot2_K-2B_pan_plus_cardiac_50pct_m3.h5ad",
                      label="K-2B pan-tissue + Gata4 cardiac component in Cre lineages, 50 % of cells × 3, 7,000 cells",
                      expected="about 62 if the Gata4 cardiac direction transfers to beta-catenin; otherwise shot 1 (55.07) stands (estimate of 30 Oct, not re-measured)")]),
 "T2:embryo:test_interp": dict(order=2, task="T2", setting="embryo", mode="interp", target=None, shot1="63.42 (E-A E7.5-shape 80:20, 1,000 cells, id 0ee8e2c2…; occupancy 3.2)",
   primary=dict(id="E-RM", run="C", src="final_v18/T2_embryo_shot2.h5ad", upload_as="T2_embryo_test_interp_shot2_E-RM_E8.0shape_realcells_both_n1000.h5ad",
                label="E-RM: E8.0-shape Dice-optimal voxel set (80:20) filled with real cells of both brackets 50:50, 1,000 cells",
                expected="about 71 (65.5–74; estimate of 30 Oct, not re-measured)", decision=DECISION_V18),
   alternatives=[]),
 "T1:test": dict(order=3, task="T1", setting=None, mode=None, target=None, shot1="68.56 (T1-A transport λ1 h1 κ1, id 313ee4e6…)",
   primary=dict(id="T1-DN", run="C", src="final_v18/T1_shot2.h5ad", upload_as="T1_test_shot2_T1-DN_depthneutral_l1_h1_k1.h5ad",
                label="T1-DN depth-neutral transport λ1 h1 κ1, 5,000 cells", expected="71–72 (falsifier: < 69.4; estimate of 30 Oct, not re-measured)", decision=DECISION_V18),
   alternatives=[]),
 "T2:heart:test_extrap": dict(order=None, hold=True, hold_reason=HOLD_REASON_HEART, task="T2", setting="heart", mode="extrap", target=None,
   shot1="48.43 (H-A E10.5 cells x1.65, 20,000 cells, id 841e22d0…)", primary=None, alternatives=[]),
}
FROZEN = "runC/FINAL_FILES_frozen_v18.jsonl"   # JSON Lines; records with "board" and "status": "chosen" carry the sha256 each primary must match
EVIDENCE_RUNC = ["evidence_v18/trajectory_v18_runC.tar.xz", "evidence_v18/prompts_v18_runC.zip", "evidence_v18/harness_v18_runC.zip"]   # locked run C
EVIDENCE_RUND = ["evidence_v18_runD/trajectory_v18_runD.tar.xz", "evidence_v18_runD/prompts_v18_runD.zip", "evidence_v18_runD/harness_v18_runD.zip"]   # locked run D
EVIDENCE_V18 = EVIDENCE_RUNC   # name kept: the run-C list
EVIDENCE = list(EVIDENCE_RUNC)   # the run-C list (always required); no fallback to older bundles: a missing bundle is refused by the evidence pre-flight
EVIDENCE_BY_RUN = {"C": EVIDENCE_RUNC, "D": EVIDENCE_RUND}
DOCS = ["DATA_SOURCES.md", "runC/method_summary*.md", "runC/S1_DECISION_TABLES_*.md", "runC/OWNER_DECISIONS_*.md", "runC/S2_LOCKED_RUN_C_*.md",
        "runC/FINAL_FILES_frozen_v18.jsonl", "final_v18/REPORT_v18.md", "final_v18/HANDOFF.md", "final_v18/SUBMISSION_FIELDS_v18.jsonl",
        "final_v18/REVIEW_*.md", "prompts_v18/LOCK_HASHES_v18.jsonl",
        "final_v18_runD/REPORT_v18_runD.md", "final_v18_runD/HANDOFF_runD.md", "final_v18_runD/SUBMISSION_FIELDS_v18_runD.jsonl", "final_v18_runD/REVIEW_*.md",
        "prompts_v18_runD/LOCK_HASHES_v18_runD.jsonl",
        "runB/RUNB_REVIEW.md", "runB/A1_A2_anchor_REPORT.md", "runB/A3_A4_depth_REPORT.md", "runB/B_embryo_REPORT.md", "runB/C_T3_REPORT.md", "runB/D1_heart_scale_NOTE.md"]
        # entries are paths or glob patterns relative to AR; a pattern with no match is skipped (AR/method_summary.md, the v17 text, is not copied)
RUNC_SUPPLEMENT = ["runB", "runC", "harness_v18/lanes", "harness_v18/scorer.py", "harness_v18/boards_exact_val.json", "harness_v18/boards_v15.json",
                   "cache_v15/lanes_t1_runB/A2_B2_scores.json", "cache_v15/lanes_t1_runB/A3_A4_B1depth_scores.json", "cache_v15/anchors_ext"]
SUPPLEMENT_PREFIX = "runC_supplement"   # zip name runC_supplement_<tag>.zip, archive prefix runC_supplement/
DEADLINE_TEXT = "Final deadline 25 Nov 2026 23:59 AoE (26 Nov 12:00 UTC) = 26 Nov 17:30 IST; owner uploads on 25 Nov, 26 Nov is buffer only."
DEADLINE = dict(aoe="2026-11-25 23:59 AoE (UTC-12)", utc="2026-11-26T12:00:00Z", text=DEADLINE_TEXT)

def sha256(p, n=None):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): h.update(b)
    return h.hexdigest()[: n] if n else h.hexdigest()

def is_held(c): return bool(c.get("hold"))

def order_key(kv):
    """Sort CANDIDATES / fields items by upload order; a HOLD board (order None) sorts last."""
    o = kv[1].get("order", kv[1].get("upload_order")); return (o is None, o or 0, kv[0])

def supplement_name(tag): return f"{SUPPLEMENT_PREFIX}_{tag}.zip"

def is_choose_one(c): return bool(c.get("choose_one"))

def entries_of(c):
    """[(role, entry)] of a candidate: the primary, then its alternatives (empty for a HOLD board)."""
    return ([("primary", c["primary"])] if c.get("primary") else []) + [("alternative", e) for e in c.get("alternatives", [])]

def run_evidence(run):
    """Bundle paths (relative to AR) of a locked run. Run C reads EVIDENCE (the run-C list), the other runs EVIDENCE_BY_RUN."""
    return list(EVIDENCE) if run == "C" else list(EVIDENCE_BY_RUN[run])

def frozen_record(frozen, board, fid):
    """The frozen record of (board, id), or None. `frozen` is the load_frozen() mapping {board: {id: record}}."""
    return (frozen or {}).get(board, {}).get(fid)

def load_frozen(path=None):
    """Frozen list (JSON Lines) -> {board: {id: record}} for the records that carry "board" and "status": "chosen" (sha256 in field "sha256").
    A board may have several chosen records (T3: K-2A and K-2B), told apart by "id"; every lookup is by (board, id) -- see frozen_record().
    Header and HOLD records are ignored. Missing file -> {}; a line that is not JSON raises ValueError."""
    p = Path(path) if path is not None else AR / FROZEN; out = {}
    if not p.exists(): return out
    with open(p, encoding="utf-8") as fh:
        for line in fh:
            if not line.strip(): continue
            r = json.loads(line)
            if isinstance(r, dict) and r.get("board") and r.get("status") == "chosen": out.setdefault(r["board"], {})[r.get("id")] = r
    return out

def preflight_primaries(candidates=None):
    """Refuse (SystemExit) unless the frozen list exists and, for every non-held board, the primary AND every alternative exists under AR with sha256
    equal to the frozen record of the same board and id (and the same run, when the record names one). An optional entry whose source file AND all
    bundles of its run are missing is ABSENT and skipped; one that is only partly present (file without all its bundles, or bundles without the file)
    is refused. Then every run other than C with a file in the kit must pass the evidence pre-flight on its source bundles.
    Called BEFORE anything is deleted, created or fetched. Returns (frozen, absent): the load_frozen() mapping and the set of absent (board, id)."""
    cands = CANDIDATES if candidates is None else candidates; fp = AR / FROZEN; bad = []; frozen = None; absent = set(); runs = set()
    if not fp.exists(): bad.append(f"frozen list {FROZEN} is missing")
    else:
        try: frozen = load_frozen(fp)
        except ValueError as e: bad.append(f"frozen list {FROZEN} is not valid JSON Lines ({e})")
    for key, c in sorted(cands.items(), key=order_key):
        if is_held(c): continue
        for role, e in entries_of(c):
            rel = e["src"]; fid = e.get("id"); run = e.get("run", "C"); srcp = AR / rel; who = f"{key} {fid} ({role}, run {run})"
            if e.get("optional") and role == "alternative":
                miss = ([rel] if not srcp.is_file() else []) + [b for b in run_evidence(run) if not (AR / b).is_file()]
                if len(miss) == 1 + len(run_evidence(run)): absent.add((key, fid)); continue          # fully absent: skipped
                if miss: bad.append(f"{who}: optional entry is only partly present -- missing: {', '.join(miss)}"); continue
            have = sha256(srcp) if srcp.is_file() else None; rec = frozen_record(frozen, key, fid); want = (rec or {}).get("sha256")
            hs, ws = have or "none (file missing)", want or "none"
            if frozen is None: bad.append(f"{who}: cannot check {rel} -- file sha256 {hs}, frozen sha256 none (no usable frozen list)")
            elif rec is None: bad.append(f"{who}: board {key} id {fid} not in the frozen list {FROZEN} -- file sha256 {hs}, frozen sha256 none")
            elif rec.get("run") not in (None, run): bad.append(f"{who}: the frozen list records run {rec.get('run')} for board {key} id {fid}, the candidate table run {run}")
            elif have is None: bad.append(f"{who}: source file missing: {rel} -- file sha256 {hs}, frozen sha256 {ws}")
            elif have != want: bad.append(f"{who}: {rel} does not match the frozen list -- file sha256 {have}, frozen sha256 {ws}")
            else: runs.add(run)
    if bad: raise SystemExit("make_upload_kit: REFUSED -- primary pre-flight FAILED; nothing was deleted, created or fetched:\n  " + "\n  ".join(bad))
    for run in sorted(runs - {"C"}):   # run C bundles were checked first, in main()
        try: EC.require_evidence([AR / b for b in run_evidence(run)], label=f"pre-flight on the run {run} source bundles")
        except EC.EvidenceError as e: raise SystemExit(f"make_upload_kit: REFUSED -- {e}. Nothing was deleted or built.")
    return frozen, absent

def doc_paths(docs=None):
    """Existing files under AR for the DOCS entries (paths or glob patterns relative to AR), in DOCS order, without duplicates; no match -> skipped."""
    out = []
    for d in (DOCS if docs is None else docs):
        for p in (sorted(AR.glob(d)) if any(ch in d for ch in "*?[") else [AR / d]):
            if p.is_file() and p not in out: out.append(p)
    return out

def require_identity(agent_framework, agent_model):
    """Agent-track Rules: agent framework and agent model string are REQUIRED free-text fields. Returns the stripped pair or raises SystemExit."""
    fw, am = (agent_framework or "").strip(), (agent_model or "").strip()
    miss = [n for n, v in (("the agent framework (--agent-framework / env VEC_AGENT_FRAMEWORK)", fw), ("the agent model string (--agent-model / env VEC_AGENT_MODEL)", am)) if not v]
    if miss: raise SystemExit("make_upload_kit: REFUSED -- missing " + " and ".join(miss) + ". The Agent-track Rules require both fields on every submission; nothing was built or written.")
    return fw, am

def evidence_record(r):
    """SUBMISSION_FIELDS.json form of an evidence_check result (file names relative to the kit)."""
    return dict(ok=r["ok"], files=[dict(file=f"evidence/{Path(x['file']).name}", kind=x["kind"], bytes=x["bytes"]) for x in r["files"]], kinds=r["kinds"], total_bytes=r["total_bytes"],
                limits=dict(per_file_max_bytes=EC.PER_FILE_MAX, per_submission_max_bytes=EC.PER_SUBMISSION_MAX, min_kinds=EC.MIN_KINDS, required_kind=EC.REQUIRED_KIND), errors=r["errors"])

def write_submission_fields(path, *, tag, contract_source, model_name, architecture, agent_framework, agent_model, boards, evidence=None):
    """Write SUBMISSION_FIELDS.json (refuses, writing nothing, if either agent field is empty). `evidence` = optional {board: evidence_record},
    the board-level record (boards with one file); per-file records travel inside each primary / alternative."""
    fw, am = require_identity(agent_framework, agent_model); out = {}
    for key, f in boards.items():
        f = dict(f); f["website_fields"] = dict(f["website_fields"], agent_framework=fw, agent_model=am)
        if evidence and key in evidence: f["evidence"] = evidence[key]
        out[key] = f
    d = dict(tag=tag, created_utc=dt.datetime.utcnow().isoformat() + "Z", contract_source=contract_source, model_name=model_name, architecture=architecture,
             agent_framework=fw, agent_model=am, deadline=DEADLINE, boards=out)
    with open(path, "w") as fh: json.dump(d, fh, indent=1)
    return d

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", default=dt.date.today().isoformat()); ap.add_argument("--model", default=MODEL_DEFAULT)
    ap.add_argument("--architecture", default=ARCH_DEFAULT); ap.add_argument("--no-zip", action="store_true")
    ap.add_argument("--agent-framework", default=os.environ.get("VEC_AGENT_FRAMEWORK", "")); ap.add_argument("--agent-model", default=os.environ.get("VEC_AGENT_MODEL", "")); a = ap.parse_args(argv)
    a.agent_framework, a.agent_model = require_identity(a.agent_framework, a.agent_model)   # refusals come BEFORE anything is deleted, created or fetched
    try: EC.require_evidence([AR / ev for ev in EVIDENCE], label="pre-flight on the source bundles")
    except EC.EvidenceError as e: raise SystemExit(f"make_upload_kit: REFUSED -- {e}. Nothing was deleted or built.")
    frozen, absent = preflight_primaries()   # every non-held file present, equal to the frozen record of its (board, id); optional entries all or nothing
    kit = W.out(AR / "upload_kit") / a.tag
    if kit.exists(): shutil.rmtree(kit)
    (kit / "predictions").mkdir(parents=True); (kit / "evidence").mkdir(); (kit / "docs").mkdir()
    index, src = VS.fetch_contract(refresh=True, verbose=False); boards = index.get("boards", index)
    manifest, fields = [], {}
    for key, c in sorted(CANDIDATES.items(), key=order_key):
        if is_held(c):   # HOLD: no predictions folder, no file, no format gate, no evidence check
            bd = boards.get(key)
            fields[key] = dict(upload_order=None, hold=True, hold_reason=c["hold_reason"], website_fields=dict(submission_target="Final test (P3)", task=c["task"], setting=c["setting"],
                               mode=c["mode"], target=c["target"], model_name=a.model, architecture=a.architecture), shot1=c["shot1"])
            if bd: fields[key]["contract"] = dict(min_cells=bd["min_cells"], max_cells=bd["max_cells"], n_genes=bd["n_genes"], genes_sha256=bd["genes_sha256"], needs_coords=bd["needs_coords"])
            print(f"[HOLD] {key:22s} no file -- {c['hold_reason']}"); continue
        bd = boards[key]; bdir = kit / "predictions" / key.replace(":", "__"); bdir.mkdir(parents=True)
        alt_dir = bdir if is_choose_one(c) else bdir / "alternatives"   # choose_one: the files side by side
        entries = [("primary", c["primary"], bdir)] + [("alternative", alt, alt_dir) for alt in c["alternatives"]]
        recs, gone = [], []
        for role, e, dest_dir in entries:
            if (key, e.get("id")) in absent:   # optional entry, fully absent: recorded, nothing copied
                gone.append(e["id"]); manifest.append(dict(role="alternative_absent", board=key, id=e["id"], run=e.get("run", "C"), source=e["src"], label=e["label"]))
                print(f"[ABS ] {key:22s} {role:11s} {e['id']} not in this kit (run {e.get('run', 'C')} files are not present)"); continue
            srcp = AR / e["src"]; dest_dir.mkdir(parents=True, exist_ok=True)
            dest = dest_dir / e["upload_as"]; shutil.copy2(srcp, dest)
            info = VS.inspect_h5ad(str(dest)); g = VS.gate(info, bd)
            rec = dict(role=role, board=key, id=e.get("id"), run=e.get("run", "C"), file=str(dest.relative_to(kit)), label=e["label"], source=e["src"], sha256=sha256(dest), sha16=sha256(dest, 16),
                       bytes=dest.stat().st_size, n_cells=g["n_cells"], cells_range=g["cells_range"], gate=g["status"], gate_fails=g["fails"], gate_warns=g["warns"])
            fz = frozen_record(frozen, key, e.get("id"))
            rec.update(expected=e.get("expected"), source_used=str(srcp.relative_to(AR)), frozen_sha256=(fz or {}).get("sha256"),
                       matches_frozen=((fz or {}).get("sha256") == rec["sha256"]) if fz is not None else None)
            if role == "primary": rec.update(decision=e["decision"])
            recs.append(rec); manifest.append(rec)
            print(f"[{g['status']:4s}] {key:22s} {role:11s} {e['upload_as']}  run {rec['run']}  cells {g['n_cells']} {g['cells_range']}  sha {rec['sha16']}" + f"  frozen-match {rec['matches_frozen']}")
        fields[key] = dict(upload_order=c["order"], website_fields=dict(submission_target="Final test (P3)", task=c["task"], setting=c["setting"], mode=c["mode"], target=c["target"],
                           model_name=a.model, architecture=a.architecture), contract=dict(min_cells=bd["min_cells"], max_cells=bd["max_cells"], n_genes=bd["n_genes"], genes_sha256=bd["genes_sha256"],
                           needs_coords=bd["needs_coords"]), shot1=c["shot1"], primary=recs[0], alternatives=recs[1:])
        if is_choose_one(c): fields[key]["choose_one"] = True
        if gone: fields[key]["absent_options"] = gone
    kit_runs = sorted({r["run"] for r in manifest if r.get("role") in ("primary", "alternative")})
    for run in kit_runs:   # the bundles of every run that has a file in the kit (file names differ by run)
        for ev in run_evidence(run):
            p = AR / ev; d = kit / "evidence" / p.name; shutil.copy2(p, d); manifest.append(dict(role=f"evidence_run{run}", file=str(d.relative_to(kit)), sha256=sha256(d), bytes=d.stat().st_size))
    supp = kit / "evidence" / supplement_name(a.tag)
    with zipfile.ZipFile(supp, "w", zipfile.ZIP_DEFLATED) as z:
        for item in RUNC_SUPPLEMENT:
            p = AR / item
            if p.is_dir():
                for f in sorted(p.rglob("*")):
                    if f.is_file() and "__pycache__" not in f.parts and f.suffix not in (".h5ad",): z.write(f, f"{SUPPLEMENT_PREFIX}/{f.relative_to(AR)}")
            elif p.exists(): z.write(p, f"{SUPPLEMENT_PREFIX}/{p.relative_to(AR)}")
    manifest.append(dict(role="evidence_runC_supplement", file=str(supp.relative_to(kit)), sha256=sha256(supp), bytes=supp.stat().st_size))   # shared by every run
    ev_set = {run: [kit / "evidence" / Path(ev).name for ev in run_evidence(run)] + [supp] for run in kit_runs}   # per file: its run's bundles + the supplement
    evidence, run_view, bad = {}, {}, []
    for key, f in fields.items():
        if f.get("hold"): continue
        files = [f["primary"]] + f["alternatives"]; checked = []
        for x in files:
            r = EC.check_evidence(ev_set[x["run"]]); er = evidence_record(r); checked.append(dict(x, evidence=er))
            v = run_view.setdefault(x["run"], dict(record=er, used_by=[], ok=True)); v["used_by"].append(f"{key} {x['id']}"); v["ok"] = v["ok"] and r["ok"]
            if not r["ok"]: bad.append(f"{key} {x['id']} (run {x['run']}): " + "; ".join(r["errors"]))
        f["primary"], f["alternatives"] = checked[0], checked[1:]
        if len(files) == 1: evidence[key] = checked[0]["evidence"]   # board-level record: boards with one file
    if bad:
        shutil.rmtree(kit, ignore_errors=True)
        if kit.with_suffix(".zip").exists(): kit.with_suffix(".zip").unlink()
        raise SystemExit("make_upload_kit: REFUSED -- evidence check FAILED; the partial kit was removed:\n  " + "\n  ".join(bad))
    for p in doc_paths():
        q = kit / "docs" / p.name
        if q.exists(): q = kit / "docs" / f"{p.parent.name}__{p.name}"   # same name from two folders (final_v18/ and final_v18_runD/): keep both
        shutil.copy2(p, q); manifest.append(dict(role="doc", file=str(q.relative_to(kit)), source=str(p.relative_to(AR)), sha256=sha256(q), bytes=q.stat().st_size))
    write_submission_fields(kit / "SUBMISSION_FIELDS.json", tag=a.tag, contract_source=src, model_name=a.model, architecture=a.architecture,
                            agent_framework=a.agent_framework, agent_model=a.agent_model, boards=fields, evidence=evidence)
    json.dump(manifest, open(kit / "MANIFEST.json", "w"), indent=1)
    (kit / "README_UPLOAD_CHECKLIST.md").write_text(readme(a, fields, src, run_view))
    print("kit:", kit)
    if not a.no_zip:
        zp = kit.with_suffix(".zip")
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_STORED) as z:    # STORED: h5ad files are already compressed
            for f in sorted(kit.rglob("*")):
                if f.is_file(): z.write(f, f"{kit.name}/{f.relative_to(kit)}")
        print("zip:", zp, f"{zp.stat().st_size/1e6:.0f} MB", "sha256", sha256(zp, 16))

def readme(a, fields, src, evidence=None):
    """`evidence` = optional {run: dict(record=evidence_record, used_by=["<board> <id>", ...], ok=bool)}: one evidence set per run."""
    NW = {2: "two", 3: "three", 4: "four"}
    choose_txt = "".join(f" {f['website_fields']['task']} carries {NW.get(1 + len(f['alternatives']), 1 + len(f['alternatives']))} files and exactly one is uploaded."
                         for _, f in sorted(fields.items(), key=order_key) if f.get("choose_one") and f["alternatives"] and not f.get("absent_options"))
    L = [f"# Manual upload kit — Virtual Embryo Challenge P3 shot 2 (kit {a.tag}; team Second Heart Field)", "", f"**{DEADLINE_TEXT}**", "",
         "**Status of the allowance (29 Oct):** P2 is permanently locked. P3: 1 official shot left on each of the four boards (2 per board for the whole phase; "
         "the website and the API share the count; rejected uploads and free format checks spend nothing).",
         "", f"**Nothing in this kit has been uploaded.** Decisions: owner, 21 Nov 2026 (docs/OWNER_DECISIONS_2026-11-21.md). Three boards are uploaded; T2 heart is on HOLD.{choose_txt} Rebuild with `PYTHONPATH=. python harness_v18/make_upload_kit.py --tag <date> --agent-framework <framework> --agent-model <model string>` if anything changes.", "",
         "## 0. Before the first upload", 
         "1. Account page → accept the current Rules and Terms if prompted.",
         f"2. Decide the two name fields (optional, never change a score, but **Architecture is what the Generality Award is grouped by**): Model name `{a.model}`; Architecture `{a.architecture}` — pick the *existing* P2 architecture string from the dropdown if it is offered (it already qualifies T1·T2·T3); only type a new one if that string is absent. Use the same two strings on every upload. **Required (Agent track, free text, the submission is refused without them):** Agent framework `{a.agent_framework}`; Agent model string `{a.agent_model}` — same two strings on every upload.",
         "3. Submission target must read **Final test (P3)**.",
         "4. Have the evidence files from `evidence/` open in Finder — attach them right after each upload, because an Agent-track entry is held unscored until at least two kinds of evidence, one of them the trajectory, are attached (prize eligibility; kinds trajectory / prompts / harness). If the website has no evidence attachment, send me the submission id right after the upload and I will attach them through the API — only after your explicit go.",
         "5. Optional free check first: the API `format_only=true` probe reports the `bundle_key` the file would land on; on the website use the format check if offered. It spends nothing.", ""]
    if evidence:
        L += ["## Evidence check (one set per run: that run's bundles + the shared supplement; Rules: ≥ 2 kinds incl. trajectory, ≤ 200 MiB per file, ≤ 2 GiB per submission)"]
        for run, v in sorted(evidence.items()):
            r = v["record"]
            L += [f"- **Run {run} set** — attach with: {', '.join(v['used_by'])}"]
            L += [f"  - `{x['file']}` — kind **{x['kind']}** · {x['bytes'] / 2**20:.2f} MiB" for x in r["files"]]
            L += [f"  - Total {r['total_bytes'] / 2**20:.2f} MiB · kinds {', '.join(r['kinds'])} · limits {EC.PER_FILE_MAX // 2**20} MiB per file / {EC.PER_SUBMISSION_MAX // 2**30} GiB per submission / ≥ {EC.MIN_KINDS} kinds incl. {EC.REQUIRED_KIND}",
                  f"  - Result: **{'PASS' if v.get('ok', r['ok']) else 'FAIL'}**"]
        L += [""]
    L += ["## 1. Upload order and per-board fields", ""]
    for key, f in sorted(((k, f) for k, f in fields.items() if not f.get("hold")), key=order_key):
        w = f["website_fields"]; p = f["primary"]
        if f.get("choose_one"):   # exactly ONE of the files is uploaded; each with the evidence of its own run
            opts = [p] + f["alternatives"]; gone = f.get("absent_options", [])
            by_id = {e["id"]: e for _, e in entries_of(CANDIDATES.get(key, {}))}
            head = f"### {f['upload_order']}. {key}" + (f" — upload exactly ONE of the {NW.get(len(opts), len(opts))} files" if len(opts) > 1 else "")
            L += [head, f"- Shot 1 already scored: {f['shot1']}",
                  f"- Website fields: task **{w['task']}**" + (f" · setting **{w['setting']}**" if w['setting'] else "") + (f" · mode **{w['mode']}**" if w['mode'] else "") + (f" · target **{w['target']}**" if w['target'] else "") + f" · model name `{w['model_name']}` · architecture `{w['architecture']}`"]
            for o in opts:
                run = o.get("run", "C")
                L += [f"- **Option {o['id']}:** `{o['file']}` — {o['label']}",
                      f"  - sha256 `{o['sha256']}` · {o['n_cells']} cells (board accepts {f['contract']['min_cells']}–{f['contract']['max_cells']}) · {f['contract']['n_genes']} genes · format gate **{o['gate']}**" + (f" (warn: {'; '.join(o['gate_warns'])})" if o.get('gate_warns') else ""),
                      f"  - Expected: {o['expected']}",
                      f"  - Attach (evidence of run {run}): " + ", ".join(f"`{Path(b).name}`" for b in run_evidence(run)) + " + the supplement"]
            for gid in gone: L += [f"- Option {gid}: not in this kit (run {by_id.get(gid, {}).get('run', '?')} files are not present)."]
            if len(opts) > 1:
                L += ["- K-2A was rebuilt by locked run C and K-2B by locked run D; each must be uploaded with the evidence of its own run. Choosing which completed run to submit is the owner's decision (Rules section 9). Uploading one uses the last T3 shot."]
            L += [f"- Decision: {p['decision']}"]
        else:
            L += [f"### {f['upload_order']}. {key}", f"- Shot 1 already scored: {f['shot1']}",
                  f"- **File:** `{p['file']}` — {p['label']}", f"- sha256 `{p['sha256']}` · {p['n_cells']} cells (board accepts {f['contract']['min_cells']}–{f['contract']['max_cells']}) · {f['contract']['n_genes']} genes · format gate **{p['gate']}**" + (f" (warn: {'; '.join(p['gate_warns'])})" if p['gate_warns'] else ""),
                  f"- Website fields: task **{w['task']}**" + (f" · setting **{w['setting']}**" if w['setting'] else "") + (f" · mode **{w['mode']}**" if w['mode'] else "") + (f" · target **{w['target']}**" if w['target'] else "") + f" · model name `{w['model_name']}` · architecture `{w['architecture']}`",
                  f"- Expected: {p['expected']}", f"- Decision: {p['decision']}"]
            if f["alternatives"]:
                L += ["- Alternatives (upload only if the decision changes):"] + [f"  - `{alt['file']}` — {alt['label']} · sha256[:16] `{alt['sha16']}` · {alt['n_cells']} cells · gate {alt['gate']}" for alt in f["alternatives"]]
        L += ["- After upload: attach the evidence files right after the upload (an Agent-track entry is held unscored until at least two kinds of evidence, one of them the trajectory, are attached) → wait for status `scored` → record headline + per-metric skills + rank in `runC/S4_AFTER_UPLOAD_*.md` → confirm the ⋯ detail shows the evidence attached and the model/architecture names.", ""]
    for key, f in sorted(((k, f) for k, f in fields.items() if f.get("hold")), key=lambda kv: kv[0]):   # HOLD boards last
        L += [f"### {key} — HOLD, do not upload", f"- Shot 1 already scored: {f['shot1']}", f"- {f['hold_reason']}", ""]
    hf = fields.get("T2:heart:test_extrap"); heart_tail = ""   # heart sentence: HOLD, or the actual cell count of the kit file
    if hf is not None and hf.get("hold"): heart_tail = " T2 heart is on HOLD in this kit: no heart file is included."
    elif hf is not None and hf.get("primary"):
        n = hf["primary"].get("n_cells"); ok = isinstance(n, int) and 1000 <= n <= 25179
        heart_tail = f" The kit file has {n:,} cells" + (" — inside both." if ok else " — check it against both ranges before uploading.") if isinstance(n, int) else f" The kit file has {n} cells — check it against both ranges before uploading."
    L += ["## 2. Known traps", 
          "- T2 heart: the scorer actually accepts 500–25,179 cells although the contract says 1,000–34,641 (the 34,641-cell shot-1 upload was rejected)." + heart_tail,
          "- T2 needs BOTH setting (heart/embryo) and mode (extrap/interp); T3 needs target = bcatenin; P3 POSTs via API need `confirm_final=true`.",
          "- One board at a time; check the status line says the intended board (bundle_key) before confirming. Once both shots are used the board is closed.",
          "- Do not upload a HOLD board just because a shot is left: the board keeps the better of the two, but a shot spent on a worse file buys nothing.",
          f"- Deadline: {DEADLINE_TEXT}", "",
          "## 3. After all uploads", 
          "- Prize nomination: `nominations_open` is already true — on the account Submit page nominate the best entry per board (with evidence) and state the Generality Award claim.",
          "- Update the final method summary (task S3) with the final files (ids, sha256) and the shared-architecture statement; external data disclosure stays as 'tested, not used in any submitted file'.", "",
          f"Contract source for the gate: {src}. Files in `predictions/` are byte-identical copies of the frozen candidates (see MANIFEST.json)."]
    return "\n".join(L) + "\n"

if __name__ == "__main__": main()
