"""make_upload_kit -- assemble a self-contained MANUAL upload kit for the P3 shot-2 submissions (nothing is POSTed).

Output: AR/upload_kit/<tag>/  (+ AR/upload_kit/<tag>.zip)
  README_UPLOAD_CHECKLIST.md   per-board, step-by-step, every website field, expected score, fallback, what to verify afterwards
  SUBMISSION_FIELDS.json       the same, machine-readable (task / setting / mode / target / model / architecture / file / sha256)
  MANIFEST.json                sha256 + size + format-gate result of every file in the kit
  predictions/<board>/         primary file (named for upload) and alternatives/
  evidence/                    run-A evidence bundles (shot 1) + run-B supplement (this session's analyses and lane code)
  docs/                        method_summary.md, DATA_SOURCES.md, RUNB_REVIEW.md, REPORT_v16.md, A1/A2 and A3/A4 reports

Usage:  PYTHONPATH=. python make_upload_kit.py [--tag 2026-10-29] [--model NAME] [--architecture NAME] [--no-zip]
Re-run after any candidate decision changes (edit CANDIDATES below); the kit is rebuilt from scratch.
"""
from __future__ import annotations
import argparse, hashlib, json, os, shutil, sys, zipfile, datetime as dt
from pathlib import Path
HERE = Path(__file__).resolve().parent; AR = HERE.parent
sys.path.insert(0, str(HERE))
import validate_submission as VS

# ------------------------------------------------------------------------------------------------ candidate table (edit here)
ARCH_DEFAULT = "Real-cell donor transport with lineage-family composition and within-state change"   # P2 string; confirm against the dropdown
MODEL_DEFAULT = "SHF-donor-transport-v17"
CANDIDATES = {
 "T3:bcatenin": dict(order=1, task="T3", setting=None, mode=None, target="bcatenin", shot1="55.07 (K-A pan-tissue Gata4 template, id 469588d2…)",
   primary=dict(src="cache_v15/t3_runB/T3_pan_mean_30pct_m3.h5ad", upload_as="T3_bcatenin_shot2_K-2A_pan30pct_m3.h5ad", label="K-2A pan-mean, 30 % cells, magnitude 3, 7,000 cells",
                expected="56–57", decision="PENDING Sprint 3 (C1/C2): adopt only if replica gain >= +1.5 over shot-1 recipe with variogram >= 45; otherwise HOLD (do not spend the shot)"),
   alternatives=[]),
 "T2:heart:test_extrap": dict(order=2, task="T2", setting="heart", mode="extrap", target=None, shot1="48.43 (H-A E10.5 cells x1.65, 20,000 cells, id 841e22d0…)",
   primary=dict(src="cache_v15/t2_heart_runB/T2_heart_E12.5_fromE9.5_s2.00_n20000_seed0.h5ad", upload_as="T2_heart_test_extrap_shot2_E9.5cells_x2.00_n20000.h5ad", label="E9.5 cells scaled x2.0, 20,000 cells",
                expected="52–55 (floor 50 guaranteed by E9.5 cells + scale)", decision="RECOMMENDED (D1: confirm x2.0 from ladder + atlas only; never from shot-1 skills)"),
   alternatives=[dict(src="cache_v15/t2_heart_runB/T2_heart_E12.5_fromE9.5_s1.00_n20000_seed0.h5ad", upload_as="ALT_T2_heart_E9.5cells_x1.00_n20000.h5ad", label="E9.5 cells unscaled (pure floor)")]),
 "T2:embryo:test_interp": dict(order=3, task="T2", setting="embryo", mode="interp", target=None, shot1="63.42 (E-A E7.5-shape 80:20, 1,000 cells, id 0ee8e2c2…; occupancy 3.2)",
   primary=dict(src="cache_v15/t2_embryo_runB/E7.75_hiprimary_mix80_20_n1000.h5ad", upload_as="T2_embryo_test_interp_shot2_E-2A_E8.0primary_80_20_n1000.h5ad", label="E-2A E8.0-primary 80:20, 1,000 cells",
                expected="~71 if E7.75 is E8.0-shaped, else 63 stands (high-variance bet)", decision="PENDING Sprint 2 (B1–B3): choose between E-2A / E-2B / E-2C / E-B / union / plain mixture"),
   alternatives=[dict(src="cache_v15/t2_embryo_runB/E7.75_hiprimary_mix67_33_n1000.h5ad", upload_as="ALT_T2_embryo_E-2B_E8.0primary_67_33_n1000.h5ad", label="E-2B E8.0-primary 67:33"),
                 dict(src="cache_v15/t2_embryo_runB/E7.75_hiprimary_pure_n1000.h5ad", upload_as="ALT_T2_embryo_E-2C_E8.0pure_n1000.h5ad", label="E-2C E8.0 pure"),
                 dict(src="cache_v15/t2_embryo_runB/E7.75_loprimary_mix67_33_n1000.h5ad", upload_as="ALT_T2_embryo_E-B_E7.5primary_67_33_n1000.h5ad", label="E-B E7.5-primary 67:33")]),
 "T1:test": dict(order=4, task="T1", setting=None, mode=None, target=None, shot1="68.56 (T1-A transport λ1 h1 κ1, id 313ee4e6…)",
   primary=dict(src="out_v16/T1_test/T1_lswot_l1_h1_k1_depthneutral.h5ad", upload_as="T1_test_shot2_T1-DN_depthneutral_l1_h1_k1.h5ad", label="T1-DN depth-neutral transport λ1 h1 κ1, 5,000 cells",
                expected="71–72 (falsifier: < 69.4)", decision="RECOMMENDED (A1–A5 closed 29 Oct: anchor, deep pool, λ/h all failed to beat it)"),
   alternatives=[dict(src="out_v16/T1_test/T1_0_E10.5_verbatim_k1.h5ad", upload_as="ALT_T1_test_T1-0_E10.5_verbatim.h5ad", label="T1-0 E10.5 cells verbatim (~69.4)")]),
}
EVIDENCE = ["evidence_v16/trajectory_v16_runA.tar.xz", "evidence_v16/prompts_v16_runA.zip", "evidence_v16/harness_v16_runA.zip"]
DOCS = ["method_summary.md", "DATA_SOURCES.md", "runB/RUNB_REVIEW.md", "runB/TODO_remaining_tasks.md", "runB/CONTINUATION_2026-10-29.md",
        "runB/A1_A2_anchor_REPORT.md", "runB/A3_A4_depth_REPORT.md", "final_v16/REPORT_v16.md", "final_v16/HANDOFF.md"]
RUNB_SUPPLEMENT = ["runB", "harness_v16/lanes", "harness_v16/scorer.py", "harness_v16/boards_exact_val.json", "harness_v16/boards_v15.json",
                   "cache_v15/lanes_t1_runB/A2_B2_scores.json", "cache_v15/lanes_t1_runB/A3_A4_B1depth_scores.json", "cache_v15/anchors_ext"]

def sha256(p, n=None):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): h.update(b)
    return h.hexdigest()[: n] if n else h.hexdigest()

def main(argv=None):
    ap = argparse.ArgumentParser(); ap.add_argument("--tag", default=dt.date.today().isoformat()); ap.add_argument("--model", default=MODEL_DEFAULT)
    ap.add_argument("--architecture", default=ARCH_DEFAULT); ap.add_argument("--no-zip", action="store_true"); a = ap.parse_args(argv)
    kit = AR / "upload_kit" / a.tag
    if kit.exists(): shutil.rmtree(kit)
    (kit / "predictions").mkdir(parents=True); (kit / "evidence").mkdir(); (kit / "docs").mkdir()
    index, src = VS.fetch_contract(refresh=True, verbose=False); boards = index.get("boards", index)
    manifest, fields = [], {}
    for key, c in sorted(CANDIDATES.items(), key=lambda kv: kv[1]["order"]):
        bd = boards[key]; bdir = kit / "predictions" / key.replace(":", "__"); (bdir / "alternatives").mkdir(parents=True)
        entries = [("primary", c["primary"], bdir)] + [("alternative", alt, bdir / "alternatives") for alt in c["alternatives"]]
        recs = []
        for role, e, dest_dir in entries:
            srcp = AR / e["src"]; dest = dest_dir / e["upload_as"]; shutil.copy2(srcp, dest)
            info = VS.inspect_h5ad(str(dest)); g = VS.gate(info, bd)
            rec = dict(role=role, board=key, file=str(dest.relative_to(kit)), label=e["label"], source=e["src"], sha256=sha256(dest), sha16=sha256(dest, 16),
                       bytes=dest.stat().st_size, n_cells=g["n_cells"], cells_range=g["cells_range"], gate=g["status"], gate_fails=g["fails"], gate_warns=g["warns"])
            if role == "primary": rec.update(expected=e["expected"], decision=e["decision"])
            recs.append(rec); manifest.append(rec)
            print(f"[{g['status']:4s}] {key:22s} {role:11s} {e['upload_as']}  cells {g['n_cells']} {g['cells_range']}  sha {rec['sha16']}")
        fields[key] = dict(upload_order=c["order"], website_fields=dict(submission_target="Final test (P3)", task=c["task"], setting=c["setting"], mode=c["mode"], target=c["target"],
                           model_name=a.model, architecture=a.architecture), contract=dict(min_cells=bd["min_cells"], max_cells=bd["max_cells"], n_genes=bd["n_genes"], genes_sha256=bd["genes_sha256"],
                           needs_coords=bd["needs_coords"]), shot1=c["shot1"], primary=recs[0], alternatives=recs[1:])
    for ev in EVIDENCE:
        p = AR / ev; d = kit / "evidence" / p.name; shutil.copy2(p, d); manifest.append(dict(role="evidence_runA", file=str(d.relative_to(kit)), sha256=sha256(d), bytes=d.stat().st_size))
    supp = kit / "evidence" / f"runB_supplement_{a.tag}.zip"
    with zipfile.ZipFile(supp, "w", zipfile.ZIP_DEFLATED) as z:
        for item in RUNB_SUPPLEMENT:
            p = AR / item
            if p.is_dir():
                for f in sorted(p.rglob("*")):
                    if f.is_file() and "__pycache__" not in f.parts and f.suffix not in (".h5ad",): z.write(f, f"runB_supplement/{f.relative_to(AR)}")
            elif p.exists(): z.write(p, f"runB_supplement/{p.relative_to(AR)}")
    manifest.append(dict(role="evidence_runB_supplement", file=str(supp.relative_to(kit)), sha256=sha256(supp), bytes=supp.stat().st_size))
    for d in DOCS:
        p = AR / d
        if p.exists(): q = kit / "docs" / p.name; shutil.copy2(p, q); manifest.append(dict(role="doc", file=str(q.relative_to(kit)), sha256=sha256(q), bytes=q.stat().st_size))
    json.dump(dict(tag=a.tag, created_utc=dt.datetime.utcnow().isoformat() + "Z", contract_source=src, model_name=a.model, architecture=a.architecture, boards=fields), open(kit / "SUBMISSION_FIELDS.json", "w"), indent=1)
    json.dump(manifest, open(kit / "MANIFEST.json", "w"), indent=1)
    (kit / "README_UPLOAD_CHECKLIST.md").write_text(readme(a, fields, src))
    print("kit:", kit)
    if not a.no_zip:
        zp = kit.with_suffix(".zip")
        with zipfile.ZipFile(zp, "w", zipfile.ZIP_STORED) as z:    # STORED: h5ad files are already compressed
            for f in sorted(kit.rglob("*")):
                if f.is_file(): z.write(f, f"{kit.name}/{f.relative_to(kit)}")
        print("zip:", zp, f"{zp.stat().st_size/1e6:.0f} MB", "sha256", sha256(zp, 16))

def readme(a, fields, src):
    L = [f"# Manual upload kit — Virtual Embryo Challenge P3 shot 2 (kit {a.tag}; team Second Heart Field)", "",
         "**Status of the allowance (29 Oct):** P2 is permanently locked. P3: 1 official shot left on each of the four boards (2 per board for the whole phase; "
         "the website and the API share the count; rejected uploads and free format checks spend nothing). Final deadline 2 Dec 2026 23:59 UTC; team plan: upload 18–21 Nov, nothing after 30 Nov.",
         "", "**Nothing in this kit has been uploaded.** Decisions marked PENDING wait for Sprint 2/3; the kit is rebuilt with `PYTHONPATH=. python harness_v16/make_upload_kit.py` after each decision.", "",
         "## 0. Before the first upload", 
         "1. Account page → accept the current Rules and Terms if prompted.",
         f"2. Decide the two name fields (optional, never change a score, but **Architecture is what the Generality Award is grouped by**): Model name `{a.model}`; Architecture `{a.architecture}` — pick the *existing* P2 architecture string from the dropdown if it is offered (it already qualifies T1·T2·T3); only type a new one if that string is absent. Use the same two strings on all four boards.",
         "3. Submission target must read **Final test (P3)**.",
         "4. Have the three evidence files from `evidence/` open in Finder — they must be attached to each submission **within 10 minutes** of the upload (prize eligibility). Attach the run-B supplement as a fourth file if the form allows extra evidence.",
         "5. Optional free check first: the API `format_only=true` probe reports the `bundle_key` the file would land on; on the website use the format check if offered. It spends nothing.", "",
         "## 1. Upload order and per-board fields", ""]
    for key, f in sorted(fields.items(), key=lambda kv: kv[1]["upload_order"]):
        w = f["website_fields"]; p = f["primary"]
        L += [f"### {f['upload_order']}. {key}", f"- Shot 1 already scored: {f['shot1']}",
              f"- **File:** `{p['file']}` — {p['label']}", f"- sha256 `{p['sha256']}` · {p['n_cells']} cells (board accepts {f['contract']['min_cells']}–{f['contract']['max_cells']}) · {f['contract']['n_genes']} genes · format gate **{p['gate']}**" + (f" (warn: {'; '.join(p['gate_warns'])})" if p['gate_warns'] else ""),
              f"- Website fields: task **{w['task']}**" + (f" · setting **{w['setting']}**" if w['setting'] else "") + (f" · mode **{w['mode']}**" if w['mode'] else "") + (f" · target **{w['target']}**" if w['target'] else "") + f" · model name `{w['model_name']}` · architecture `{w['architecture']}`",
              f"- Expected: {p['expected']}", f"- Decision: {p['decision']}"]
        if f["alternatives"]:
            L += ["- Alternatives (upload only if the decision changes):"] + [f"  - `{alt['file']}` — {alt['label']} · sha256[:16] `{alt['sha16']}` · {alt['n_cells']} cells · gate {alt['gate']}" for alt in f["alternatives"]]
        L += ["- After upload: attach evidence ×3 within 10 min → wait for status `scored` → record headline + per-metric skills + rank in `runB/RUNB_REVIEW.md` → confirm the ⋯ detail shows the evidence attached and the model/architecture names.", ""]
    L += ["## 2. Known traps", 
          "- T2 heart: the scorer actually accepts 500–25,179 cells although the contract says 1,000–34,641 (the 34,641-cell shot-1 upload was rejected). The kit file has 20,000 cells — inside both.",
          "- T2 needs BOTH setting (heart/embryo) and mode (extrap/interp); T3 needs target = bcatenin; P3 POSTs via API need `confirm_final=true`.",
          "- One board at a time; check the status line says the intended board (bundle_key) before confirming. Once both shots are used the board is closed.",
          "- Do not upload a HOLD board just because a shot is left: the board keeps the better of the two, but a shot spent on a worse file buys nothing.",
          "- Nothing is uploaded in the last 48 h before the deadline (team rule).", "",
          "## 3. After all uploads", 
          "- Prize nomination: `nominations_open` is already true — on the account Submit page nominate the best entry per board (with evidence) and state the Generality Award claim.",
          "- Update `docs/method_summary.md` with the final four files (ids, sha256) and the shared-architecture statement; external data disclosure stays as 'tested, not used in any submitted file'.", "",
          f"Contract source for the gate: {src}. Files in `predictions/` are byte-identical copies of the frozen candidates (see MANIFEST.json)."]
    return "\n".join(L) + "\n"

if __name__ == "__main__": main()
