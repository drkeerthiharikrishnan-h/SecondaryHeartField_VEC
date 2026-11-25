"""Offline tests for make_upload_kit (stdlib unittest). Everything is mocked: no contract fetch, no network, every path in a temp dir
(a fake AR); the real AR/upload_kit is never touched, and no real v18 file (final_v18/, evidence_v18/, the frozen list) is needed."""
import contextlib, io, json, os, shutil, sys, tempfile, time, types, unittest, zipfile
from pathlib import Path
from unittest import mock
HERE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(HERE))
for _i in range(5):   # validate_submission is edited in parallel by another agent: retry a transient import failure
    try: import make_upload_kit as K; break
    except Exception:
        if _i == 4: raise
        time.sleep(3)
import evidence_check as EC
import workdir as W

FW, AM = "Claude Code (agent SDK)", "claude-test-model-1"
ENV_CLEAR = {k: "" for k in ("VEC_WORK_DIR", "VEC_AGENT_FRAMEWORK", "VEC_AGENT_MODEL")}

class TestRequireIdentity(unittest.TestCase):
    def test_both_present_stripped(self): self.assertEqual(K.require_identity("  fw \n", "\tam "), ("fw", "am"))
    def test_refusals(self):
        for fw, am, want, notwant in [("", "m", "agent framework", "agent model string"), ("f", "", "agent model string", "agent framework (--"),
                                      ("   ", "m", "agent framework", "agent model string"), ("f", " \t", "agent model string", "agent framework (--"),
                                      (None, "m", "agent framework", "agent model string"), ("f", None, "agent model string", "agent framework (--")]:
            with self.assertRaises(SystemExit) as cm: K.require_identity(fw, am)
            m = str(cm.exception.code); self.assertIn("REFUSED", m); self.assertIn(want, m); self.assertNotIn(notwant, m.split(". The")[0])
    def test_both_missing_names_both(self):
        with self.assertRaises(SystemExit) as cm: K.require_identity(None, "  ")
        m = str(cm.exception.code); self.assertIn("agent framework", m); self.assertIn("agent model string", m)

BOARDS = {"T1:test": dict(upload_order=1, website_fields=dict(submission_target="Final test (P3)", task="T1", setting=None, mode=None, target=None, model_name="M", architecture="A"), shot1="s")}

class TestWriteSubmissionFields(unittest.TestCase):
    def setUp(self): self.td = tempfile.TemporaryDirectory(); self.p = Path(self.td.name) / "SUBMISSION_FIELDS.json"
    def tearDown(self): self.td.cleanup()
    def kw(self, **o):
        d = dict(tag="t", contract_source="src", model_name="M", architecture="A", agent_framework=FW, agent_model=AM, boards=BOARDS); d.update(o); return d
    def test_refuses_and_writes_nothing(self):
        for o in (dict(agent_framework=""), dict(agent_model=" "), dict(agent_framework=None, agent_model=None)):
            with self.assertRaises(SystemExit): K.write_submission_fields(self.p, **self.kw(**o))
            self.assertFalse(self.p.exists())
    def test_writes_expected_keys(self):
        ev = {"T1:test": dict(ok=True, files=[], kinds=["prompts", "trajectory"], total_bytes=2, limits={})}
        K.write_submission_fields(self.p, **self.kw(agent_framework=f" {FW} ", evidence=ev)); d = json.loads(self.p.read_text())
        for k in ("tag", "created_utc", "contract_source", "model_name", "architecture", "boards", "agent_framework", "agent_model", "deadline"): self.assertIn(k, d)
        self.assertEqual((d["tag"], d["contract_source"], d["model_name"], d["architecture"]), ("t", "src", "M", "A"))
        self.assertEqual((d["agent_framework"], d["agent_model"]), (FW, AM)); self.assertTrue(d["created_utc"].endswith("Z"))
        self.assertEqual(d["deadline"]["utc"], "2026-11-26T12:00:00Z"); self.assertIn("2026-11-25 23:59 AoE", d["deadline"]["aoe"])
        w = d["boards"]["T1:test"]["website_fields"]; self.assertEqual((w["agent_framework"], w["agent_model"]), (FW, AM))
        self.assertEqual(w["task"], "T1"); self.assertEqual(w["submission_target"], "Final test (P3)"); self.assertEqual(d["boards"]["T1:test"]["evidence"], ev["T1:test"])
        self.assertNotIn("agent_framework", BOARDS["T1:test"]["website_fields"])   # caller's dict not mutated
    def test_no_evidence_key_when_absent(self):
        K.write_submission_fields(self.p, **self.kw()); self.assertNotIn("evidence", json.loads(self.p.read_text())["boards"]["T1:test"])

HELD = "T2:heart:test_extrap"
LIVE = [k for k, c in K.CANDIDATES.items() if not c.get("hold")]
STALE = ("final_v17", "evidence_v17")   # K-2B is a run-C file since 22 Nov 2026 and may appear
T3 = "T3:bcatenin"
FILES = [(k, e["id"]) for k in LIVE for _, e in K.entries_of(K.CANDIDATES[k])]   # every (board, id) of the kit
DEC_T3 = ("Owner, 22 Nov 2026: locked run C built T3 K-2A and locked run D built T3 K-2B; the owner chooses which completed run's T3 file to submit "
          "and uploads exactly ONE (the O5 record of 21 Nov named K-2A; runC/OWNER_DECISIONS_2026-11-21.md)")
EVD = ["evidence_v18_runD/trajectory_v18_runD.tar.xz", "evidence_v18_runD/prompts_v18_runD.zip", "evidence_v18_runD/harness_v18_runD.zip"]
RUN_OF = {("T3:bcatenin", "K-2A"): "C", ("T3:bcatenin", "K-2B"): "D", ("T2:embryo:test_interp", "E-RM"): "C", ("T1:test", "T1-DN"): "C"}
TWO_RUNS = ("- K-2A was rebuilt by locked run C and K-2B by locked run D; each must be uploaded with the evidence of its own run. "
            "Choosing which completed run to submit is the owner's decision (Rules section 9). Uploading one uses the last T3 shot.")
ATTACH_C = "  - Attach (evidence of run C): `trajectory_v18_runC.tar.xz`, `prompts_v18_runC.zip`, `harness_v18_runC.zip` + the supplement"
ATTACH_D = "  - Attach (evidence of run D): `trajectory_v18_runD.tar.xz`, `prompts_v18_runD.zip`, `harness_v18_runD.zip` + the supplement"
EXP_K2B = "about 62 if the Gata4 cardiac direction transfers to beta-catenin; otherwise shot 1 (55.07) stands (estimate of 30 Oct, not re-measured)"

def fake_fields():
    rec = dict(file="predictions/x/f.h5ad", label="L", sha256="0" * 64, sha16="0" * 16, n_cells=1, gate="PASS", gate_warns=[], expected="E", decision="D")
    out = {}
    for k, c in K.CANDIDATES.items():
        w = dict(task=c["task"], setting=c["setting"], mode=c["mode"], target=c["target"], model_name="M", architecture="A")
        if c.get("hold"): out[k] = dict(upload_order=None, hold=True, hold_reason=c["hold_reason"], website_fields=w, shot1=c["shot1"])
        else:
            out[k] = dict(upload_order=c["order"], website_fields=w, contract=dict(min_cells=1, max_cells=9, n_genes=3), shot1="s",
                          primary=dict(rec, id=c["primary"]["id"], run=c["primary"]["run"], label=c["primary"]["label"], expected=c["primary"]["expected"]),
                          alternatives=[dict(rec, id=a["id"], run=a["run"], file=f"predictions/x/{a['upload_as']}", label=a["label"], expected=a["expected"], sha256="1" * 64, sha16="1" * 16)
                                        for a in c["alternatives"]])
            if c.get("choose_one"): out[k]["choose_one"] = True
    return out

class TestCandidateTableV18(unittest.TestCase):
    """The v18 table: owner decisions of 21 Nov 2026 (order T3, embryo, T1; heart HOLD); only files of locked run C."""
    DEC = "Owner decision O5 of 21 Nov 2026, delegated to the Claude Science session, which took the S1 recommendation (runC/OWNER_DECISIONS_2026-11-21.md)"
    def test_defaults(self):
        self.assertEqual(K.MODEL_DEFAULT, "SHF-donor-transport-v18")
        self.assertEqual(K.ARCH_DEFAULT, "Real-cell donor transport with lineage-family composition and within-state change")
    def test_order_and_hold(self):
        self.assertEqual(sorted(K.CANDIDATES), sorted(["T3:bcatenin", "T2:embryo:test_interp", "T1:test", HELD]))
        self.assertEqual([k for k, _ in sorted(K.CANDIDATES.items(), key=K.order_key)], ["T3:bcatenin", "T2:embryo:test_interp", "T1:test", HELD])
        self.assertEqual({k: K.CANDIDATES[k]["order"] for k in LIVE}, {"T3:bcatenin": 1, "T2:embryo:test_interp": 2, "T1:test": 3})
        h = K.CANDIDATES[HELD]; self.assertIs(h["hold"], True); self.assertIsNone(h["primary"]); self.assertEqual(h["alternatives"], [])
        self.assertEqual(h["hold_reason"], "HOLD — do not upload. Owner decision of 21 Nov 2026: heart keeps the first submission (48.43). Only with the organisers' "
                         "written yes to question 2 would a separate locked run build the E10.5 heart-only file (strict, × 1.65) and this kit be rebuilt.")
        self.assertEqual(h["shot1"], "48.43 (H-A E10.5 cells x1.65, 20,000 cells, id 841e22d0…)")
        self.assertEqual((h["task"], h["setting"], h["mode"], h["target"]), ("T2", "heart", "extrap", None))
    def test_primaries(self):
        want = {"T3:bcatenin": ("final_v18/T3_shot2_K-2A.h5ad", "T3_bcatenin_shot2_K-2A_pan_tissue_30pct_m3.h5ad",
                                "K-2A pan-tissue (Gata4-independent) component, 30 % of cells × 3, 7,000 cells",
                                "about 56 (55.5–57; estimate of 30 Oct, not re-measured); if lower, shot 1 (55.07) stands"),
                "T2:embryo:test_interp": ("final_v18/T2_embryo_shot2.h5ad", "T2_embryo_test_interp_shot2_E-RM_E8.0shape_realcells_both_n1000.h5ad",
                                          "E-RM: E8.0-shape Dice-optimal voxel set (80:20) filled with real cells of both brackets 50:50, 1,000 cells",
                                          "about 71 (65.5–74; estimate of 30 Oct, not re-measured)"),
                "T1:test": ("final_v18/T1_shot2.h5ad", "T1_test_shot2_T1-DN_depthneutral_l1_h1_k1.h5ad", "T1-DN depth-neutral transport λ1 h1 κ1, 5,000 cells",
                            "71–72 (falsifier: < 69.4; estimate of 30 Oct, not re-measured)")}
        shot1 = {"T3:bcatenin": "55.07 (K-A pan-tissue Gata4 template, id 469588d2…)", "T2:embryo:test_interp": "63.42 (E-A E7.5-shape 80:20, 1,000 cells, id 0ee8e2c2…; occupancy 3.2)",
                 "T1:test": "68.56 (T1-A transport λ1 h1 κ1, id 313ee4e6…)"}
        for k in LIVE:
            p = K.CANDIDATES[k]["primary"]
            self.assertEqual((p["src"], p["upload_as"], p["label"], p["expected"]), want[k], k); self.assertEqual(p["decision"], DEC_T3 if k == T3 else self.DEC)
            self.assertNotIn("fallback_src", p); self.assertEqual(K.CANDIDATES[k]["shot1"], shot1[k])
            self.assertFalse(K.CANDIDATES[k].get("hold", False))
    def test_ids_choose_one_and_t3_alternative(self):
        self.assertEqual({k: [e["id"] for _, e in K.entries_of(K.CANDIDATES[k])] for k in LIVE},
                         {T3: ["K-2A", "K-2B"], "T2:embryo:test_interp": ["E-RM"], "T1:test": ["T1-DN"]})
        self.assertEqual(K.entries_of(K.CANDIDATES[HELD]), [])
        self.assertIs(K.CANDIDATES[T3]["choose_one"], True); self.assertEqual([k for k in K.CANDIDATES if K.is_choose_one(K.CANDIDATES[k])], [T3])
        self.assertEqual(K.CANDIDATES[T3]["primary"]["decision"], DEC_T3); self.assertEqual(K.DECISION_T3, DEC_T3)
        for k in ("T2:embryo:test_interp", "T1:test"): self.assertEqual(K.CANDIDATES[k]["primary"]["decision"], self.DEC); self.assertEqual(K.CANDIDATES[k]["alternatives"], [])
        self.assertEqual(K.CANDIDATES[T3]["alternatives"], [dict(id="K-2B", run="D", optional=True, src="final_v18_runD/T3_shot2_K-2B.h5ad", upload_as="T3_bcatenin_shot2_K-2B_pan_plus_cardiac_50pct_m3.h5ad",
                         label="K-2B pan-tissue + Gata4 cardiac component in Cre lineages, 50 % of cells × 3, 7,000 cells", expected=EXP_K2B)])
    def test_runs_and_optional(self):
        self.assertEqual({(k, e["id"]): e["run"] for k in LIVE for _, e in K.entries_of(K.CANDIDATES[k])}, RUN_OF)
        self.assertEqual([(k, e["id"]) for k in LIVE for _, e in K.entries_of(K.CANDIDATES[k]) if e.get("optional")], [(T3, "K-2B")])
        self.assertEqual(K.EVIDENCE_RUNC, ["evidence_v18/trajectory_v18_runC.tar.xz", "evidence_v18/prompts_v18_runC.zip", "evidence_v18/harness_v18_runC.zip"])
        self.assertEqual(K.EVIDENCE_RUND, EVD); self.assertEqual(K.EVIDENCE_BY_RUN, {"C": K.EVIDENCE_RUNC, "D": EVD})
        self.assertEqual(K.EVIDENCE_V18, K.EVIDENCE_RUNC); self.assertEqual(K.EVIDENCE, K.EVIDENCE_RUNC)
        self.assertEqual(K.run_evidence("C"), K.EVIDENCE_RUNC); self.assertEqual(K.run_evidence("D"), EVD)
        with mock.patch.object(K, "EVIDENCE", ["x/trajectory_x.tar.xz"]): self.assertEqual(K.run_evidence("C"), ["x/trajectory_x.tar.xz"])   # run C reads EVIDENCE
    def test_no_v17_in_table(self):
        t = json.dumps(K.CANDIDATES, ensure_ascii=False)
        for s in STALE + ("out_v16", "cache_v15", "out_v17", "fallback"): self.assertNotIn(s, t)
    def test_frozen_evidence_docs_supplement_constants(self):
        self.assertEqual(K.FROZEN, "runC/FINAL_FILES_frozen_v18.jsonl")
        self.assertEqual(K.EVIDENCE_V18, ["evidence_v18/trajectory_v18_runC.tar.xz", "evidence_v18/prompts_v18_runC.zip", "evidence_v18/harness_v18_runC.zip"])
        self.assertEqual(K.EVIDENCE, K.EVIDENCE_V18); self.assertFalse(hasattr(K, "EVIDENCE_V17")); self.assertFalse(hasattr(K, "EVIDENCE_V16"))
        self.assertEqual(K.RUNC_SUPPLEMENT, ["runB", "runC", "harness_v18/lanes", "harness_v18/scorer.py", "harness_v18/boards_exact_val.json", "harness_v18/boards_v15.json",
                                             "cache_v15/lanes_t1_runB/A2_B2_scores.json", "cache_v15/lanes_t1_runB/A3_A4_B1depth_scores.json", "cache_v15/anchors_ext"])
        self.assertEqual(K.supplement_name("2026-11-25"), "runC_supplement_2026-11-25.zip")
        self.assertEqual(K.DOCS, ["DATA_SOURCES.md", "runC/method_summary*.md", "runC/S1_DECISION_TABLES_*.md", "runC/OWNER_DECISIONS_*.md", "runC/S2_LOCKED_RUN_C_*.md",
                                  "runC/FINAL_FILES_frozen_v18.jsonl", "final_v18/REPORT_v18.md", "final_v18/HANDOFF.md", "final_v18/SUBMISSION_FIELDS_v18.jsonl",
                                  "final_v18/REVIEW_*.md", "prompts_v18/LOCK_HASHES_v18.jsonl",
                                  "final_v18_runD/REPORT_v18_runD.md", "final_v18_runD/HANDOFF_runD.md", "final_v18_runD/SUBMISSION_FIELDS_v18_runD.jsonl", "final_v18_runD/REVIEW_*.md",
                                  "prompts_v18_runD/LOCK_HASHES_v18_runD.jsonl",
                                  "runB/RUNB_REVIEW.md", "runB/A1_A2_anchor_REPORT.md", "runB/A3_A4_depth_REPORT.md", "runB/B_embryo_REPORT.md", "runB/C_T3_REPORT.md",
                                  "runB/D1_heart_scale_NOTE.md"])
        self.assertNotIn("method_summary.md", K.DOCS)
        for s in STALE + ("evidence_v16", "prompts_v17", "final_v16"): self.assertNotIn(s, json.dumps(K.DOCS + K.EVIDENCE + K.RUNC_SUPPLEMENT))

class TestLoadFrozen(unittest.TestCase):
    def setUp(self): self.td = tempfile.TemporaryDirectory(); self.ar = Path(self.td.name).resolve(); self.p = self.ar / "runC" / "FINAL_FILES_frozen_v18.jsonl"; self.p.parent.mkdir()
    def tearDown(self): self.td.cleanup()
    def write(self, recs, extra=""): self.p.write_text("\n".join(json.dumps(r) for r in recs) + "\n" + extra)
    def test_chosen_only(self):
        self.write([dict(record="header", list="FINAL_FILES_frozen_v18"), dict(board="T1:test", status="chosen", sha256="a" * 64, id="T1-DN"),
                    dict(board="T3:bcatenin", status="chosen", sha256="b" * 64, path=None), dict(board=HELD, status="hold", sha256=None),
                    dict(status="chosen", sha256="c" * 64)], extra="\n   \n")
        d = K.load_frozen(self.p)
        self.assertEqual(sorted(d), ["T1:test", "T3:bcatenin"]); self.assertEqual(d["T1:test"]["T1-DN"]["sha256"], "a" * 64); self.assertEqual(K.frozen_record(d, "T1:test", "T1-DN")["id"], "T1-DN")
        self.assertEqual(list(d["T3:bcatenin"]), [None]); self.assertNotIn(HELD, d)
    def test_several_records_per_board_by_id(self):
        self.write([dict(board=T3, status="chosen", id="K-2A", sha256="a" * 64), dict(board=T3, status="chosen", id="K-2B", sha256="b" * 64),
                    dict(board="T1:test", status="chosen", id="T1-DN", sha256="c" * 64)])
        d = K.load_frozen(self.p)
        self.assertEqual(sorted(d[T3]), ["K-2A", "K-2B"])
        self.assertEqual((K.frozen_record(d, T3, "K-2A")["sha256"], K.frozen_record(d, T3, "K-2B")["sha256"]), ("a" * 64, "b" * 64))
        self.assertIsNone(K.frozen_record(d, T3, "K-2C")); self.assertIsNone(K.frozen_record(d, "T1:test", "K-2A")); self.assertIsNone(K.frozen_record(d, HELD, None))
        self.assertIsNone(K.frozen_record(None, T3, "K-2A"))
    def test_default_path_is_AR_FROZEN(self):
        self.write([dict(board="T1:test", status="chosen", sha256="d" * 64)])
        with mock.patch.object(K, "AR", self.ar): self.assertEqual(K.load_frozen()["T1:test"][None]["sha256"], "d" * 64)
    def test_missing_and_invalid(self):
        self.assertEqual(K.load_frozen(self.ar / "nope.jsonl"), {})
        self.p.write_text('{"board": "T1:test", "status": "chosen", "sha256": "x"}\nnot json\n')
        with self.assertRaises(ValueError): K.load_frozen(self.p)

class TestDocPaths(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.ar = Path(self.td.name).resolve()
        for rel in ("DATA_SOURCES.md", "method_summary.md", "runC/method_summary_DRAFT_2026-11-22.md", "runC/method_summary_FINAL.md",
                    "runC/OWNER_DECISIONS_2026-11-21.md", "runB/C_T3_REPORT.md"):
            p = self.ar / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_text(rel)
        (self.ar / "runC" / "S1_DECISION_TABLES_dir.md").mkdir()   # a directory matching a pattern is not a doc
        self.pa = mock.patch.object(K, "AR", self.ar); self.pa.start()
    def tearDown(self): self.pa.stop(); self.td.cleanup()
    def rel(self, ps): return [str(p.relative_to(self.ar)) for p in ps]
    def test_glob_order_skip_dedupe(self):
        got = self.rel(K.doc_paths(["DATA_SOURCES.md", "runC/method_summary*.md", "runC/S2_LOCKED_RUN_C_*.md", "runC/S1_DECISION_TABLES_*.md",
                                    "final_v18/REPORT_v18.md", "runC/method_summary_FINAL.md", "runB/C_T3_REPORT.md"]))
        self.assertEqual(got, ["DATA_SOURCES.md", "runC/method_summary_DRAFT_2026-11-22.md", "runC/method_summary_FINAL.md", "runB/C_T3_REPORT.md"])
    def test_default_DOCS_excludes_old_method_summary(self):
        got = self.rel(K.doc_paths())
        self.assertEqual(got, ["DATA_SOURCES.md", "runC/method_summary_DRAFT_2026-11-22.md", "runC/method_summary_FINAL.md", "runC/OWNER_DECISIONS_2026-11-21.md", "runB/C_T3_REPORT.md"])
        self.assertNotIn("method_summary.md", got)

class TestReadme(unittest.TestCase):
    A = types.SimpleNamespace(tag="t", model="M", architecture="A", agent_framework=FW, agent_model=AM)
    def test_deadline_and_stale_lines(self):
        a = self.A
        for ev in (None, {"C": dict(record=dict(ok=True, files=[dict(file="evidence/trajectory.tar.xz", kind="trajectory", bytes=2**20)], kinds=["trajectory"], total_bytes=2**20),
                                    used_by=["T1:test T1-DN"], ok=True)}):
            t = K.readme(a, fake_fields(), "src", ev)
            self.assertIn(K.DEADLINE_TEXT, t); self.assertIn("25 Nov 2026 23:59 AoE (26 Nov 12:00 UTC)", t)
            self.assertIn("= 26 Nov 17:30 IST; owner uploads on 25 Nov, 26 Nov is buffer only", t)
            self.assertNotIn("2 Dec 2026", t); self.assertNotIn("48 h", t); self.assertNotIn("harness_v16/make_upload_kit.py", t)
            self.assertIn("harness_v18/make_upload_kit.py", t); self.assertIn("--agent-framework", t); self.assertIn("--agent-model", t)
            self.assertIn(f"Agent framework `{FW}`", t); self.assertIn(f"Agent model string `{AM}`", t)
            self.assertLess(t.index(K.DEADLINE_TEXT), t.index("## 0."))
            self.assertEqual("## Evidence check" in t, ev is not None)
        self.assertIn("kind **trajectory** · 1.00 MiB", t); self.assertIn("**PASS**", t)
    def test_v18_text_changes(self):
        t = K.readme(self.A, fake_fields(), "src", None)
        self.assertIn("Decisions: owner, 21 Nov 2026 (docs/OWNER_DECISIONS_2026-11-21.md). Three boards are uploaded; T2 heart is on HOLD. T3 carries two files and exactly one is uploaded. Rebuild", t)
        self.assertNotIn("All four boards are DECIDED", t)
        held = "an Agent-track entry is held unscored until at least two kinds of evidence, one of them the trajectory, are attached"
        self.assertIn("4. Have the evidence files from `evidence/` open in Finder — attach them right after each upload, because " + held, t)
        self.assertEqual(t.count(held), 4)   # step 4 + the three uploaded boards
        for gone in ("within 10 minutes", "10 min", "three evidence files", "×3", "runB/RUNB_REVIEW.md", "docs/method_summary.md"): self.assertNotIn(gone, t)
        self.assertEqual(t.count("record headline + per-metric skills + rank in `runC/S4_AFTER_UPLOAD_*.md`"), 3)
        self.assertIn("- Update the final method summary (task S3) with the final files (ids, sha256)", t); self.assertNotIn("final four files", t)
    CAP = "(the 34,641-cell shot-1 upload was rejected)."
    HOLD_TRAP = "T2 heart is on HOLD in this kit: no heart file is included."
    def traps(self, t): return t[t.index("## 2. Known traps"):t.index("## 3. After all uploads")]
    def test_followup_wording(self):
        t = K.readme(self.A, fake_fields(), "src", None)
        self.assertEqual(t.count("Use the same two strings on every upload."), 1); self.assertEqual(t.count("— same two strings on every upload."), 1)
        self.assertNotIn("all four boards", t); self.assertNotIn("final four files", t)
        self.assertIn("[--tag 2026-11-25]", K.__doc__); self.assertNotIn("2026-10-29", K.__doc__)
    def test_heart_trap_when_held(self):
        t = K.readme(self.A, fake_fields(), "src", None); tr = self.traps(t)
        self.assertIn(self.CAP + " " + self.HOLD_TRAP, tr); self.assertEqual(t.count(self.HOLD_TRAP), 1)
        self.assertNotIn("20,000 cells", tr); self.assertNotIn("The kit file has", t); self.assertNotIn("inside both", t)
        # the only "20,000 cells" left in the README is the held board's (unchanged) shot-1 text
        self.assertEqual([l for l in t.splitlines() if "20,000 cells" in l], [f"- Shot 1 already scored: {K.CANDIDATES[HELD]['shot1']}"])
    def test_heart_trap_when_not_held_uses_manifest_count(self):
        for n, tail in ((12345, "The kit file has 12,345 cells — inside both."), (30000, "The kit file has 30,000 cells — check it against both ranges before uploading.")):
            f = fake_fields(); rec = dict(f["T1:test"]["primary"], n_cells=n)
            f[HELD] = dict(upload_order=4, website_fields=f[HELD]["website_fields"], contract=dict(min_cells=1, max_cells=9, n_genes=3), shot1="s", primary=rec, alternatives=[])
            tr = self.traps(K.readme(self.A, f, "src", None))
            self.assertIn(self.CAP + " " + tail, tr); self.assertNotIn(self.HOLD_TRAP, tr); self.assertNotIn("20,000", tr)
    CHOOSE = TWO_RUNS
    def test_choose_one_section(self):
        t = K.readme(self.A, fake_fields(), "src", None)
        sec = t[t.index("### 1. T3:bcatenin"):t.index("### 2.")]
        self.assertNotIn("Alternatives (upload only if the decision changes)", sec); self.assertNotIn("**File:**", sec)
        self.assertEqual(t.count(self.CHOOSE), 1); self.assertIn(self.CHOOSE, sec); self.assertIn("- Decision: D", sec)
        a, b = sec.index("- **Option K-2A:**"), sec.index("- **Option K-2B:**"); self.assertLess(a, b)
        for blk, c in ((sec[a:b], K.CANDIDATES[T3]["primary"]), (sec[b:sec.index(self.CHOOSE)], K.CANDIDATES[T3]["alternatives"][0])):
            self.assertIn(f"`predictions/x/", blk); self.assertIn(c["label"], blk); self.assertIn("sha256 `", blk); self.assertIn(" cells (board accepts 1–9)", blk)
            self.assertIn("format gate **PASS**", blk); self.assertIn(f"  - Expected: {c['expected']}", blk)
        self.assertEqual(sec.count("- After upload: attach the evidence files right after the upload"), 1)
        self.assertIn("1 cells", sec)
        self.assertIn(ATTACH_C, sec[a:b]); self.assertIn(ATTACH_D, sec[b:]); self.assertNotIn(ATTACH_D, sec[a:b]); self.assertNotIn(ATTACH_C, sec[b:])
        self.assertNotIn("The owner chooses at upload time", t); self.assertNotIn("not in this kit", t)
    def test_choose_one_section_with_absent_option(self):
        f = fake_fields(); f[T3]["alternatives"] = []; f[T3]["absent_options"] = ["K-2B"]
        t = K.readme(self.A, f, "src", None); sec = t[t.index("### 1. T3:bcatenin"):t.index("### 2.")]
        self.assertEqual(sec.splitlines()[0], "### 1. T3:bcatenin"); self.assertNotIn("upload exactly ONE", t)
        self.assertIn("- Option K-2B: not in this kit (run D files are not present).", sec); self.assertIn(ATTACH_C, sec); self.assertNotIn(ATTACH_D, t)
        self.assertNotIn("T3 carries two files", t); self.assertIn("T2 heart is on HOLD. Rebuild", t); self.assertNotIn(TWO_RUNS, t)
        self.assertNotIn("- **Option K-2B:**", t); self.assertIn("- **Option K-2A:**", sec)
    def test_evidence_section_per_run(self):
        rc = dict(ok=True, files=[dict(file="evidence/trajectory_v18_runC.tar.xz", kind="trajectory", bytes=2**20), dict(file="evidence/runC_supplement_t.zip", kind="supplement", bytes=2**20)],
                  kinds=["supplement", "trajectory"], total_bytes=2**21)
        rd = dict(rc, files=[dict(file="evidence/trajectory_v18_runD.tar.xz", kind="trajectory", bytes=2**20), dict(file="evidence/runC_supplement_t.zip", kind="supplement", bytes=2**20)])
        t = K.readme(self.A, fake_fields(), "src", {"C": dict(record=rc, used_by=["T3:bcatenin K-2A", "T1:test T1-DN"], ok=True), "D": dict(record=rd, used_by=["T3:bcatenin K-2B"], ok=True)})
        sec = t[t.index("## Evidence check"):t.index("## 1.")]
        self.assertIn("- **Run C set** — attach with: T3:bcatenin K-2A, T1:test T1-DN", sec); self.assertIn("- **Run D set** — attach with: T3:bcatenin K-2B", sec)
        c, d = sec.index("**Run C set**"), sec.index("**Run D set**"); self.assertLess(c, d)
        self.assertIn("trajectory_v18_runC.tar.xz", sec[c:d]); self.assertNotIn("runD", sec[c:d]); self.assertIn("trajectory_v18_runD.tar.xz", sec[d:]); self.assertNotIn("_runC.tar", sec[d:])
        self.assertEqual(sec.count("runC_supplement_t.zip"), 2); self.assertEqual(sec.count("Result: **PASS**"), 2)
    def test_alternatives_sentence_kept_for_non_choose_one_board(self):
        f = fake_fields(); f["T1:test"]["alternatives"] = [dict(f["T1:test"]["primary"], id="T1-X", label="LX", sha16="2" * 16)]
        t = K.readme(self.A, f, "src", None)
        self.assertEqual(t.count("Alternatives (upload only if the decision changes)"), 1)
        self.assertGreater(t.index("Alternatives (upload only"), t.index("### 3. T1:test"))
        f[T3].pop("choose_one"); t2 = K.readme(self.A, f, "src", None)
        self.assertNotIn("carries two files", t2); self.assertIn("### 1. T3:bcatenin\n", t2); self.assertNotIn(self.CHOOSE, t2)
    def test_order_and_hold_section(self):
        t = K.readme(self.A, fake_fields(), "src", None)
        heads = [l for l in t.splitlines() if l.startswith("### ")]
        self.assertEqual(heads, ["### 1. T3:bcatenin — upload exactly ONE of the two files", "### 2. T2:embryo:test_interp", "### 3. T1:test", f"### {HELD} — HOLD, do not upload"])
        sec = t[t.index(f"### {HELD} — HOLD"):t.index("## 2. Known traps")]
        self.assertIn(K.CANDIDATES[HELD]["hold_reason"], sec); self.assertIn(K.CANDIDATES[HELD]["shot1"], sec)
        self.assertNotIn("**File:**", sec); self.assertNotIn("After upload", sec)
        for s in STALE: self.assertNotIn(s, t)

GATE = dict(status="PASS", n_cells=1, cells_range="x", fails=[], warns=[])
EV18 = list(K.EVIDENCE_V18)

class TestMainEndToEnd(unittest.TestCase):
    """main() against a fake AR in a temp dir, with fetch_contract / inspect_h5ad / gate mocked."""
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.ar = Path(self.td.name).resolve() / "agent_run"; self.ar.mkdir()
        for k, fid in FILES: self.touch(self.src(k, fid), b"h5ad-" + k.encode() + b"-" + fid.encode())
        self.write_frozen()
        for ev in EV18 + EVD: self.touch(ev, b"evidence:" + ev.encode())
        for rel in ("runB/RUNB_REVIEW.md", "method_summary.md", "DATA_SOURCES.md", "runC/method_summary_DRAFT_2026-11-22.md", "runC/OWNER_DECISIONS_2026-11-21.md",
                    "runC/S1_DECISION_TABLES_2026-11-22.md", "final_v18/REPORT_v18.md", "runC/sprints/heart/x.h5ad", "runC/sprints/heart/heart_prep.py",
                    "harness_v18/scorer.py", "harness_v18/lanes/t3_delta.py", "harness_v18/lanes/__pycache__/t3_delta.cpython-311.pyc", "cache_v15/anchors_ext/a.json"):
            self.touch(rel, rel.encode())
        self.boards = {k: dict(min_cells=1, max_cells=10, n_genes=3, genes_sha256="g" * 64, needs_coords=False) for k in K.CANDIDATES}
        self.fetch = mock.Mock(return_value=({"boards": self.boards}, "fake-contract")); self.gate = mock.Mock(return_value=dict(GATE))
        self.tag = "2026-11-21"; self.kit = self.ar / "upload_kit" / self.tag
        self.patches = [mock.patch.object(K, "AR", self.ar), mock.patch.object(K, "EVIDENCE", list(EV18)), mock.patch.object(W, "AR", self.ar),
                        mock.patch.object(K.VS, "fetch_contract", self.fetch), mock.patch.object(K.VS, "inspect_h5ad", mock.Mock(return_value={})),
                        mock.patch.object(K.VS, "gate", self.gate), mock.patch.dict(os.environ, ENV_CLEAR)]
        for p in self.patches: p.start()
    def tearDown(self):
        for p in reversed(self.patches): p.stop()
        self.td.cleanup()
    def touch(self, rel, data=b"x"):
        p = self.ar / rel; p.parent.mkdir(parents=True, exist_ok=True); p.write_bytes(data); return p
    def src(self, board, fid): return next(e["src"] for _, e in K.entries_of(K.CANDIDATES[board]) if e["id"] == fid)
    def write_frozen(self, override=None, drop=()):
        """One chosen record per (board, id) with the fixture file's sha256; override = {(board, id): sha}, drop = {(board, id)}."""
        recs = [dict(record="header", list="FINAL_FILES_frozen_v18")]
        for k, fid in FILES:
            if (k, fid) in drop: continue
            sha = (override or {}).get((k, fid)) or K.sha256(self.ar / self.src(k, fid))
            recs.append(dict(board=k, status="chosen", id=fid, sha256=sha, run=RUN_OF[(k, fid)]))
        recs.append(dict(board=HELD, status="hold", sha256=None))
        p = self.ar / K.FROZEN; p.parent.mkdir(parents=True, exist_ok=True); p.write_text("".join(json.dumps(r) + "\n" for r in recs)); return p
    def run_main(self, *extra, fw=FW, am=AM):
        argv = ["--tag", self.tag] + (["--agent-framework", fw] if fw is not None else []) + (["--agent-model", am] if am is not None else []) + list(extra)
        with contextlib.redirect_stdout(io.StringIO()): K.main(argv)
    def fields(self): return json.loads((self.kit / "SUBMISSION_FIELDS.json").read_text())
    def assert_refused_untouched(self, *want):
        self.kit.mkdir(parents=True); (self.kit / "old.txt").write_text("old")
        with self.assertRaises(SystemExit) as cm: self.run_main()
        m = str(cm.exception.code); self.assertIn("make_upload_kit: REFUSED --", m)
        for w in want: self.assertIn(w, m)
        self.assertEqual(sorted(os.listdir(self.kit)), ["old.txt"]); self.assertEqual((self.kit / "old.txt").read_text(), "old")
        self.assertEqual(sorted(os.listdir(self.ar / "upload_kit")), [self.tag]); self.fetch.assert_not_called(); self.gate.assert_not_called()
        return m

    def test_i_identity_refusal_leaves_existing_kit(self):
        (self.kit).mkdir(parents=True); marker = self.kit / "old.txt"; marker.write_text("old")
        for fw, am in (("", AM), (FW, ""), ("  ", AM), (FW, "\t"), (None, None)):
            with self.assertRaises(SystemExit) as cm: self.run_main(fw=fw, am=am)
            self.assertIn("REFUSED", str(cm.exception.code)); self.assertEqual(marker.read_text(), "old")
            self.assertEqual(sorted(os.listdir(self.kit)), ["old.txt"])
        self.fetch.assert_not_called()

    def test_identity_from_env(self):
        with mock.patch.dict(os.environ, {"VEC_AGENT_FRAMEWORK": FW, "VEC_AGENT_MODEL": AM}): self.run_main(fw=None, am=None)
        d = self.fields(); self.assertEqual((d["agent_framework"], d["agent_model"]), (FW, AM))

    def test_ii_happy_path(self):
        self.run_main()
        self.fetch.assert_called_once()
        d = self.fields()
        self.assertEqual((d["agent_framework"], d["agent_model"]), (FW, AM)); self.assertEqual(d["deadline"]["utc"], "2026-11-26T12:00:00Z")
        self.assertEqual(sorted(d["boards"]), sorted(K.CANDIDATES)); self.assertEqual(d["contract_source"], "fake-contract")
        self.assertEqual(d["model_name"], "SHF-donor-transport-v18"); self.assertEqual(d["architecture"], K.ARCH_DEFAULT)
        for key, b in d["boards"].items():
            self.assertEqual((b["website_fields"]["agent_framework"], b["website_fields"]["agent_model"]), (FW, AM))
            self.assertEqual(b["website_fields"]["model_name"], "SHF-donor-transport-v18")
            if key == HELD: continue
            for x in [b["primary"]] + b["alternatives"]:   # every file record carries its run and its own evidence record
                e = x["evidence"]; self.assertEqual(x["run"], RUN_OF[(key, x["id"])]); self.assertTrue(e["ok"]); self.assertEqual(e["errors"], [])
                self.assertEqual(e["kinds"], ["harness", "prompts", "supplement", "trajectory"]); self.assertEqual(len(e["files"]), 4)
                self.assertEqual(e["total_bytes"], sum(f["bytes"] for f in e["files"]))
                self.assertEqual(e["limits"]["per_file_max_bytes"], EC.PER_FILE_MAX); self.assertEqual(e["limits"]["per_submission_max_bytes"], EC.PER_SUBMISSION_MAX)
                for f in e["files"]: self.assertTrue((self.kit / f["file"]).is_file(), f["file"])
                self.assertEqual(sorted(Path(f["file"]).name for f in e["files"]), sorted([Path(v).name for v in K.EVIDENCE_BY_RUN[x["run"]]] + [f"runC_supplement_{self.tag}.zip"]))
            if len([b["primary"]] + b["alternatives"]) == 1: self.assertEqual(b["evidence"], b["primary"]["evidence"])   # board-level record for one-file boards
            else: self.assertNotIn("evidence", b)
            p = b["primary"]; self.assertTrue(p["file"].startswith("predictions/"))
            self.assertEqual(p["file"], f"predictions/{key.replace(':', '__')}/{K.CANDIDATES[key]['primary']['upload_as']}")
            self.assertEqual(p["source_used"], K.CANDIDATES[key]["primary"]["src"]); self.assertTrue(p["source_used"].startswith("final_v18/"))
            self.assertEqual(b["upload_order"], K.CANDIDATES[key]["order"]); self.assertEqual(p["decision"], DEC_T3 if key == T3 else TestCandidateTableV18.DEC)
            self.assertEqual(p["id"], K.CANDIDATES[key]["primary"]["id"]); self.assertEqual([x["id"] for x in b["alternatives"]], [a["id"] for a in K.CANDIDATES[key]["alternatives"]])
            self.assertEqual(b.get("choose_one"), True if key == T3 else None)
        t = (self.kit / "README_UPLOAD_CHECKLIST.md").read_text()
        self.assertIn(K.DEADLINE_TEXT, t); self.assertIn("## Evidence check", t); self.assertIn("**PASS**", t); self.assertNotIn("2 Dec 2026", t)
        self.assertIn(f"Agent framework `{FW}`", t); self.assertIn("`SHF-donor-transport-v18`", t)
        names = {Path(m["file"]).name for m in json.loads((self.kit / "MANIFEST.json").read_text())}
        self.assertIn(f"runC_supplement_{self.tag}.zip", names); self.assertIn("trajectory_v18_runC.tar.xz", names)
        zp = self.ar / "upload_kit" / f"{self.tag}.zip"; self.assertTrue(zp.is_file())
        with zipfile.ZipFile(zp) as z: self.assertIn(f"{self.tag}/SUBMISSION_FIELDS.json", z.namelist())
        self.assertEqual(sorted(os.listdir(self.kit / "predictions")), sorted(k.replace(":", "__") for k in LIVE))
        for k in LIVE: self.assertEqual(sorted(os.listdir(self.kit / "predictions" / k.replace(":", "__"))), sorted(e["upload_as"] for _, e in K.entries_of(K.CANDIDATES[k])))   # no alternatives/ folder

    def test_manifest_frozen_fields(self):
        self.run_main()
        man = json.loads((self.kit / "MANIFEST.json").read_text()); files = [m for m in man if m.get("role") in ("primary", "alternative")]
        self.assertEqual(sorted((m["board"], m["id"]) for m in files), sorted(FILES))
        self.assertEqual([(m["board"], m["id"]) for m in files if m["role"] == "alternative"], [(T3, "K-2B")])
        for m in files:
            self.assertTrue(m["matches_frozen"], m["id"]); self.assertEqual(m["frozen_sha256"], m["sha256"])
            self.assertEqual(m["sha256"], K.sha256(self.ar / self.src(m["board"], m["id"]))); self.assertEqual(m["source_used"], self.src(m["board"], m["id"]))

    def test_held_board_outputs(self):
        self.run_main()
        self.assertFalse((self.kit / "predictions" / HELD.replace(":", "__")).exists())
        self.assertFalse([p for p in self.kit.rglob("*") if "heart" in p.name.lower()])
        b = self.fields()["boards"][HELD]
        self.assertIs(b["hold"], True); self.assertEqual(b["hold_reason"], K.CANDIDATES[HELD]["hold_reason"]); self.assertEqual(b["shot1"], K.CANDIDATES[HELD]["shot1"])
        self.assertIn("upload_order", b); self.assertIsNone(b["upload_order"])
        for gone in ("primary", "alternatives", "evidence"): self.assertNotIn(gone, b)
        self.assertEqual((b["website_fields"]["task"], b["website_fields"]["setting"], b["website_fields"]["mode"]), ("T2", "heart", "extrap"))
        for k in LIVE: self.assertNotIn("hold", self.fields()["boards"][k])
        self.assertEqual(self.gate.call_count, len(FILES))   # format gate only on the files of uploaded boards (T3: two)
        self.assertFalse(any(c.args[1] is self.boards[HELD] for c in self.gate.call_args_list))
        self.assertTrue(all(any(c.args[1] is self.boards[k] for c in self.gate.call_args_list) for k in LIVE))
        t = (self.kit / "README_UPLOAD_CHECKLIST.md").read_text()
        heads = [l for l in t.splitlines() if l.startswith("### ")]
        self.assertEqual(heads[-1], f"### {HELD} — HOLD, do not upload"); self.assertEqual(len(heads), 4)
        self.assertIn(K.CANDIDATES[HELD]["hold_reason"], t[t.index(heads[-1]):])
        self.assertIn("- **Run C set** — attach with: T3:bcatenin K-2A, T2:embryo:test_interp E-RM, T1:test T1-DN", t)   # evidence sets name only uploaded files
        self.assertIn("- **Run D set** — attach with: T3:bcatenin K-2B", t)
        self.assertNotIn(HELD, t[t.index("## Evidence check"):t.index("## 1.")])
        self.assertIn("(the 34,641-cell shot-1 upload was rejected). T2 heart is on HOLD in this kit: no heart file is included.", t)
        self.assertNotIn("The kit file has 20,000 cells", t); self.assertNotIn("20,000 cells", t[t.index("## 2. Known traps"):])

    def test_evidence_check_only_on_uploaded_boards(self):
        calls = []; orig = EC.check_evidence
        with mock.patch.object(EC, "check_evidence", lambda paths, sizes=None: calls.append(list(paths)) or orig(paths, sizes)): self.run_main()
        kit_calls = [c for c in calls if all("upload_kit" in str(x) for x in c)]   # the other call is the pre-flight on the source bundles
        self.assertEqual(len(kit_calls), len(FILES)); self.assertEqual(len(calls), len(FILES) + 2)   # + pre-flight on the run C and on the run D source bundles
        self.assertEqual(sorted(self.fields()["boards"][k].get("evidence") is not None for k in K.CANDIDATES), [False, False, True, True])   # T3 (two files): per file only

    def test_no_v17_strings_in_outputs(self):
        self.touch("evidence_v17/trajectory_v17_runB.tar.xz", b"old"); self.touch("final_v17/T3_shot2.h5ad", b"old"); self.touch("final_v17/REPORT_v17.md", b"old")
        self.run_main()
        for name in ("README_UPLOAD_CHECKLIST.md", "SUBMISSION_FIELDS.json", "MANIFEST.json"):
            t = (self.kit / name).read_text(encoding="utf-8")
            for s in STALE: self.assertNotIn(s, t, f"{s} in {name}")
        self.assertFalse([p for p in self.kit.rglob("*") if "v17" in p.name])

    def test_supplement_name_prefix_and_roles(self):
        self.run_main()
        man = json.loads((self.kit / "MANIFEST.json").read_text()); roles = [m["role"] for m in man]
        self.assertEqual(roles.count("evidence_runC"), 3); self.assertEqual(roles.count("evidence_runD"), 3); self.assertEqual(roles.count("evidence_runC_supplement"), 1)
        self.assertEqual(sorted(Path(m["file"]).name for m in man if m["role"] == "evidence_runD"), sorted(Path(e).name for e in EVD))
        self.assertNotIn("evidence_runA", roles); self.assertNotIn("evidence_runB_supplement", roles)
        self.assertEqual(sorted(Path(m["file"]).name for m in man if m["role"] == "evidence_runC"), sorted(Path(e).name for e in EV18))
        sup = next(m for m in man if m["role"] == "evidence_runC_supplement"); self.assertEqual(sup["file"], f"evidence/runC_supplement_{self.tag}.zip")
        self.assertFalse(list((self.kit / "evidence").glob("runB_supplement*")))
        with zipfile.ZipFile(self.kit / sup["file"]) as z: n = z.namelist()
        self.assertTrue(n and all(x.startswith("runC_supplement/") for x in n))
        for want in ("runC_supplement/runB/RUNB_REVIEW.md", "runC_supplement/runC/OWNER_DECISIONS_2026-11-21.md", "runC_supplement/runC/sprints/heart/heart_prep.py",
                     "runC_supplement/harness_v18/scorer.py", "runC_supplement/harness_v18/lanes/t3_delta.py", "runC_supplement/cache_v15/anchors_ext/a.json"):
            self.assertIn(want, n)
        self.assertFalse([x for x in n if x.endswith(".h5ad") or "__pycache__" in x])

    def test_docs_glob_in_kit(self):
        self.run_main()
        self.assertFalse([d for d in os.listdir(self.kit / "docs") if d.startswith("REVIEW_") or "runD" in d])
        self.assertEqual(sorted(os.listdir(self.kit / "docs")), sorted(["DATA_SOURCES.md", "method_summary_DRAFT_2026-11-22.md", "OWNER_DECISIONS_2026-11-21.md",
                                                                        "S1_DECISION_TABLES_2026-11-22.md", "FINAL_FILES_frozen_v18.jsonl", "REPORT_v18.md", "RUNB_REVIEW.md"]))
        self.assertNotIn("method_summary.md", os.listdir(self.kit / "docs"))   # the v17 AR/method_summary.md is not copied
        docs = [m for m in json.loads((self.kit / "MANIFEST.json").read_text()) if m["role"] == "doc"]; self.assertEqual(len(docs), 7)
    def test_docs_runD_and_review_globs(self):
        for rel in ("final_v18/REVIEW_T1.md", "final_v18/REVIEW_T3.md", "final_v18_runD/REVIEW_T3.md", "final_v18_runD/REPORT_v18_runD.md", "final_v18_runD/HANDOFF_runD.md",
                    "final_v18_runD/SUBMISSION_FIELDS_v18_runD.jsonl", "prompts_v18_runD/LOCK_HASHES_v18_runD.jsonl", "final_v18_runD/notes.md"): self.touch(rel, rel.encode())
        self.run_main(); names = os.listdir(self.kit / "docs")
        for n in ("REVIEW_T1.md", "REVIEW_T3.md", "final_v18_runD__REVIEW_T3.md", "REPORT_v18_runD.md", "HANDOFF_runD.md", "SUBMISSION_FIELDS_v18_runD.jsonl", "LOCK_HASHES_v18_runD.jsonl"): self.assertIn(n, names)
        self.assertNotIn("notes.md", names)
        self.assertEqual((self.kit / "docs" / "REVIEW_T3.md").read_bytes(), b"final_v18/REVIEW_T3.md")   # same name from two folders: both kept
        self.assertEqual((self.kit / "docs" / "final_v18_runD__REVIEW_T3.md").read_bytes(), b"final_v18_runD/REVIEW_T3.md")
        src = {m["file"]: m["source"] for m in json.loads((self.kit / "MANIFEST.json").read_text()) if m["role"] == "doc"}
        self.assertEqual(src["docs/final_v18_runD__REVIEW_T3.md"], "final_v18_runD/REVIEW_T3.md")

    def test_preflight_missing_primary(self):
        rel = K.CANDIDATES["T1:test"]["primary"]["src"]; want = K.sha256(self.ar / rel); (self.ar / rel).unlink()
        m = self.assert_refused_untouched("T1:test T1-DN (primary, run C): source file missing", rel, f"frozen sha256 {want}", "file sha256 none (file missing)")
        self.assertNotIn("T3:bcatenin", m); self.assertNotIn(HELD, m)

    def test_preflight_sha_mismatch(self):
        rel = K.CANDIDATES["T3:bcatenin"]["primary"]["src"]; want = K.sha256(self.ar / rel); (self.ar / rel).write_bytes(b"a different file")
        have = K.sha256(self.ar / rel)
        m = self.assert_refused_untouched("T3:bcatenin", f"file sha256 {have}", f"frozen sha256 {want}", "does not match the frozen list")
        self.assertNotIn("T1:test", m)

    def test_preflight_mismatch_without_existing_kit_creates_nothing(self):
        self.write_frozen(override={("T2:embryo:test_interp", "E-RM"): "e" * 64})
        with self.assertRaises(SystemExit) as cm: self.run_main()
        self.assertIn("T2:embryo:test_interp", str(cm.exception.code)); self.assertIn("e" * 64, str(cm.exception.code))
        self.assertFalse((self.ar / "upload_kit").exists()); self.fetch.assert_not_called()

    def test_preflight_frozen_list_missing_or_incomplete(self):
        (self.ar / K.FROZEN).unlink()
        m = self.assert_refused_untouched(f"frozen list {K.FROZEN} is missing", *LIVE)
        self.assertNotIn(HELD, m)
        self.write_frozen(drop={("T1:test", "T1-DN")})
        with self.assertRaises(SystemExit) as cm: self.run_main()
        m = str(cm.exception.code); self.assertIn("T1:test T1-DN (primary, run C): board T1:test id T1-DN not in the frozen list", m); self.assertIn(K.sha256(self.ar / K.CANDIDATES["T1:test"]["primary"]["src"]), m)
        self.assertEqual(sorted(os.listdir(self.kit)), ["old.txt"]); self.fetch.assert_not_called()

    def test_preflight_hold_record_does_not_count_as_frozen(self):
        p = self.ar / K.FROZEN; p.write_text(p.read_text().replace('"board": "T1:test", "status": "chosen"', '"board": "T1:test", "status": "hold"'))
        with self.assertRaises(SystemExit) as cm: self.run_main()
        self.assertIn("board T1:test id T1-DN not in the frozen list", str(cm.exception.code)); self.fetch.assert_not_called()

    def test_t3_two_files_side_by_side(self):
        self.run_main()
        d = self.kit / "predictions" / "T3__bcatenin"
        self.assertEqual(sorted(os.listdir(d)), sorted(["T3_bcatenin_shot2_K-2A_pan_tissue_30pct_m3.h5ad", "T3_bcatenin_shot2_K-2B_pan_plus_cardiac_50pct_m3.h5ad"]))
        self.assertFalse((d / "alternatives").exists()); self.assertFalse(list(self.kit.rglob("alternatives")))
        for fid, name in (("K-2A", "T3_bcatenin_shot2_K-2A_pan_tissue_30pct_m3.h5ad"), ("K-2B", "T3_bcatenin_shot2_K-2B_pan_plus_cardiac_50pct_m3.h5ad")):
            self.assertEqual((d / name).read_bytes(), (self.ar / self.src(T3, fid)).read_bytes())

    def test_choose_one_in_submission_fields(self):
        self.run_main()
        b = self.fields()["boards"][T3]; self.assertIs(b["choose_one"], True)
        for k in K.CANDIDATES:
            if k != T3: self.assertNotIn("choose_one", self.fields()["boards"][k])
        opts = [b["primary"]] + b["alternatives"]; self.assertEqual([o["id"] for o in opts], ["K-2A", "K-2B"])
        for o, c in zip(opts, [K.CANDIDATES[T3]["primary"]] + K.CANDIDATES[T3]["alternatives"]):
            self.assertEqual(o["file"], f"predictions/T3__bcatenin/{c['upload_as']}"); self.assertEqual(o["sha256"], K.sha256(self.ar / c["src"]))
            self.assertEqual(o["expected"], c["expected"]); self.assertTrue(o["matches_frozen"])
        self.assertNotIn("evidence", b); self.assertNotIn("absent_options", b); self.assertEqual(b["upload_order"], 1)
        for o in opts:
            self.assertEqual(o["run"], RUN_OF[(T3, o["id"])]); self.assertTrue(o["evidence"]["ok"])
            self.assertEqual(sorted(Path(f["file"]).name for f in o["evidence"]["files"]), sorted([Path(v).name for v in K.EVIDENCE_BY_RUN[o["run"]]] + [f"runC_supplement_{self.tag}.zip"]))

    def test_readme_choose_one_end_to_end(self):
        self.run_main(); t = (self.kit / "README_UPLOAD_CHECKLIST.md").read_text()
        heads = [l for l in t.splitlines() if l.startswith("### ")]
        self.assertEqual(heads, ["### 1. T3:bcatenin — upload exactly ONE of the two files", "### 2. T2:embryo:test_interp", "### 3. T1:test", f"### {HELD} — HOLD, do not upload"])
        self.assertIn("T2 heart is on HOLD. T3 carries two files and exactly one is uploaded.", t)
        self.assertNotIn("Alternatives (upload only if the decision changes)", t)
        sec = t[t.index(heads[0]):t.index(heads[1])]
        self.assertIn("- **Option K-2A:** `predictions/T3__bcatenin/T3_bcatenin_shot2_K-2A_pan_tissue_30pct_m3.h5ad`", sec)
        self.assertIn("- **Option K-2B:** `predictions/T3__bcatenin/T3_bcatenin_shot2_K-2B_pan_plus_cardiac_50pct_m3.h5ad`", sec)
        for fid in ("K-2A", "K-2B"): self.assertIn(f"sha256 `{K.sha256(self.ar / self.src(T3, fid))}`", sec)
        self.assertIn(TestReadme.CHOOSE, sec); self.assertIn(f"  - Expected: {EXP_K2B}", sec); self.assertIn(f"- Decision: {DEC_T3}", sec)
        a, b = sec.index("- **Option K-2A:**"), sec.index("- **Option K-2B:**"); self.assertIn(ATTACH_C, sec[a:b]); self.assertIn(ATTACH_D, sec[b:])

    def test_k2b_present_with_run_d_evidence(self):
        self.run_main()
        ev = sorted(os.listdir(self.kit / "evidence"))
        self.assertEqual(ev, sorted([Path(e).name for e in EV18 + EVD] + [f"runC_supplement_{self.tag}.zip"]))   # run D bundles copied next to run C's
        for e in EVD: self.assertEqual((self.kit / "evidence" / Path(e).name).read_bytes(), (self.ar / e).read_bytes())
        b = self.fields()["boards"][T3]; k2a, k2b = b["primary"], b["alternatives"][0]
        self.assertEqual((k2a["id"], k2a["run"], k2b["id"], k2b["run"]), ("K-2A", "C", "K-2B", "D"))
        self.assertEqual(sorted(f["file"] for f in k2a["evidence"]["files"]), sorted([f"evidence/{Path(e).name}" for e in EV18] + [f"evidence/runC_supplement_{self.tag}.zip"]))
        self.assertEqual(sorted(f["file"] for f in k2b["evidence"]["files"]), sorted([f"evidence/{Path(e).name}" for e in EVD] + [f"evidence/runC_supplement_{self.tag}.zip"]))
        self.assertEqual(k2b["source_used"], "final_v18_runD/T3_shot2_K-2B.h5ad")
        t = (self.kit / "README_UPLOAD_CHECKLIST.md").read_text(); sec = t[t.index("### 1. T3:bcatenin"):t.index("### 2.")]
        self.assertEqual(sec.count("  - Attach (evidence of run "), 2); self.assertIn(ATTACH_C, sec); self.assertIn(ATTACH_D, sec)
        self.assertFalse([m for m in json.loads((self.kit / "MANIFEST.json").read_text()) if m["role"] == "alternative_absent"])

    def k2b_remove(self, file=True, bundles=EVD):
        if file: (self.ar / self.src(T3, "K-2B")).unlink()
        for e in bundles: (self.ar / e).unlink()

    def test_k2b_absent_builds_with_k2a_only(self):
        self.k2b_remove(); shutil.rmtree(self.ar / "evidence_v18_runD"); shutil.rmtree(self.ar / "final_v18_runD")   # no run D folder at all
        self.run_main()
        self.assertEqual(os.listdir(self.kit / "predictions" / "T3__bcatenin"), ["T3_bcatenin_shot2_K-2A_pan_tissue_30pct_m3.h5ad"])
        self.assertFalse([n for n in os.listdir(self.kit / "evidence") if "runD" in n])
        man = json.loads((self.kit / "MANIFEST.json").read_text())
        self.assertEqual([m for m in man if m["role"] == "alternative_absent"],
                         [dict(role="alternative_absent", board=T3, id="K-2B", run="D", source="final_v18_runD/T3_shot2_K-2B.h5ad", label=K.CANDIDATES[T3]["alternatives"][0]["label"])])
        self.assertNotIn("evidence_runD", [m["role"] for m in man]); self.assertEqual([m["id"] for m in man if m.get("role") == "alternative"], [])
        self.assertEqual(self.gate.call_count, len(FILES) - 1)
        b = self.fields()["boards"][T3]
        self.assertEqual(b["absent_options"], ["K-2B"]); self.assertIs(b["choose_one"], True); self.assertEqual(b["alternatives"], [])
        self.assertEqual(b["evidence"], b["primary"]["evidence"]); self.assertEqual(b["primary"]["run"], "C")   # one file: board-level record again
        t = (self.kit / "README_UPLOAD_CHECKLIST.md").read_text()
        heads = [l for l in t.splitlines() if l.startswith("### ")]; self.assertEqual(heads[0], "### 1. T3:bcatenin")
        self.assertIn("- Option K-2B: not in this kit (run D files are not present).", t); self.assertNotIn("upload exactly ONE", t)
        self.assertNotIn("T3 carries two files", t); self.assertNotIn(TWO_RUNS, t); self.assertNotIn("**Run D set**", t); self.assertNotIn(ATTACH_D, t)
        self.assertIn(ATTACH_C, t)

    def test_k2b_partly_present_file_without_bundles(self):
        self.k2b_remove(file=False)   # file present, no run D bundle
        m = self.assert_refused_untouched("T3:bcatenin K-2B (alternative, run D): optional entry is only partly present -- missing: " + ", ".join(EVD))
        self.assertNotIn("final_v18_runD/T3_shot2_K-2B.h5ad", m)

    def test_k2b_partly_present_file_with_some_bundles(self):
        self.k2b_remove(file=False, bundles=[EVD[1]])   # file present, prompts bundle missing
        m = self.assert_refused_untouched("T3:bcatenin K-2B (alternative, run D): optional entry is only partly present -- missing: " + EVD[1])
        self.assertNotIn(EVD[0], m)

    def test_k2b_partly_present_bundles_without_file(self):
        self.k2b_remove(bundles=())   # all run D bundles present, file missing
        m = self.assert_refused_untouched("T3:bcatenin K-2B (alternative, run D): optional entry is only partly present -- missing: final_v18_runD/T3_shot2_K-2B.h5ad")
        self.assertNotIn("K-2A", m)

    def test_preflight_frozen_run_mismatch(self):
        p = self.ar / K.FROZEN; p.write_text(p.read_text().replace('"run": "D"', '"run": "C"'))   # the only run-D record is K-2B
        self.assert_refused_untouched("T3:bcatenin K-2B (alternative, run D): the frozen list records run C for board T3:bcatenin id K-2B, the candidate table run D")

    def test_run_d_evidence_preflight_fails_only_run_d(self):
        orig = EC.file_size
        with mock.patch.object(EC, "file_size", lambda p: EC.PER_FILE_MAX + 1 if "trajectory_v18_runD" in str(p) else orig(p)):
            m = self.assert_refused_untouched("pre-flight on the run D source bundles", "200 MiB per-file", "trajectory_v18_runD.tar.xz")
        self.assertNotIn("trajectory_v18_runC", m)

    def test_run_d_evidence_post_build_fails_only_run_d(self):
        orig = EC.file_size
        with mock.patch.object(EC, "file_size", lambda p: 0 if "upload_kit" in str(p) and "trajectory_v18_runD" in str(p) else orig(p)):
            with self.assertRaises(SystemExit) as cm: self.run_main()
        m = str(cm.exception.code); self.assertIn("partial kit was removed", m); self.assertIn("T3:bcatenin K-2B (run D): ", m); self.assertIn("no trajectory", m)
        for x in ("K-2A", "E-RM", "T1-DN"): self.assertNotIn(x, m)
        self.assertFalse(self.kit.exists()); self.fetch.assert_called_once()

    def test_preflight_k2b_differs(self):
        rel = self.src(T3, "K-2B"); want = K.sha256(self.ar / rel); (self.ar / rel).write_bytes(b"another K-2B"); have = K.sha256(self.ar / rel)
        m = self.assert_refused_untouched("T3:bcatenin K-2B (alternative, run D)", "does not match the frozen list", f"file sha256 {have}", f"frozen sha256 {want}")
        self.assertNotIn("K-2A", m)

    def test_preflight_lookup_by_board_and_id(self):
        a, b = K.sha256(self.ar / self.src(T3, "K-2A")), K.sha256(self.ar / self.src(T3, "K-2B"))
        self.write_frozen(override={(T3, "K-2A"): b, (T3, "K-2B"): a})   # ids swapped: each file matches the OTHER record
        m = self.assert_refused_untouched(f"T3:bcatenin K-2A (primary, run C): final_v18/T3_shot2_K-2A.h5ad does not match the frozen list -- file sha256 {a}, frozen sha256 {b}",
                                          f"T3:bcatenin K-2B (alternative, run D): final_v18_runD/T3_shot2_K-2B.h5ad does not match the frozen list -- file sha256 {b}, frozen sha256 {a}")
        self.write_frozen(drop={(T3, "K-2B")})   # only K-2A frozen
        with self.assertRaises(SystemExit) as cm: self.run_main()
        m = str(cm.exception.code); self.assertIn("board T3:bcatenin id K-2B not in the frozen list", m); self.assertNotIn("K-2A", m.replace(m.split("\n  ")[0], ""))
        self.fetch.assert_not_called(); self.assertEqual(sorted(os.listdir(self.kit)), ["old.txt"])

    def test_no_fallback_to_v17_evidence(self):
        for ev in ("evidence_v17/trajectory_v17_runB.tar.xz", "evidence_v17/prompts_v17_runB.zip", "evidence_v17/harness_v17_runB.zip",
                   "evidence_v16/trajectory_v16_runA.tar.xz", "evidence_v16/prompts_v16_runA.zip", "evidence_v16/harness_v16_runA.zip"): self.touch(ev, b"old")
        (self.ar / EV18[0]).unlink()
        with mock.patch.object(K, "EVIDENCE", list(K.EVIDENCE_V18)):
            m = self.assert_refused_untouched("missing evidence file", "trajectory_v18_runC.tar.xz", "pre-flight")
        self.assertNotIn("v17", m.replace("v18", ""))

    def test_no_zip(self):
        self.run_main("--no-zip")
        self.assertTrue((self.kit / "SUBMISSION_FIELDS.json").is_file()); self.assertFalse((self.ar / "upload_kit" / f"{self.tag}.zip").exists())

    def test_iii_no_trajectory_preflight(self):
        with mock.patch.object(K, "EVIDENCE", [e for e in EV18 if "trajectory" not in e]):
            with self.assertRaises(SystemExit) as cm: self.run_main()
        m = str(cm.exception.code); self.assertIn("no trajectory", m); self.assertIn("pre-flight", m)
        self.assertFalse(self.kit.exists()); self.assertFalse((self.ar / "upload_kit").exists()); self.fetch.assert_not_called()

    def test_iii_preflight_refusal_leaves_existing_kit(self):
        self.kit.mkdir(parents=True); (self.kit / "old.txt").write_text("old"); (self.ar / EV18[0]).unlink()
        with self.assertRaises(SystemExit) as cm: self.run_main()
        self.assertIn("missing evidence file", str(cm.exception.code)); self.assertEqual((self.kit / "old.txt").read_text(), "old"); self.fetch.assert_not_called()

    def test_iii_post_build_failure_removes_kit_and_zip(self):
        stale = self.ar / "upload_kit" / f"{self.tag}.zip"; stale.parent.mkdir(parents=True); stale.write_bytes(b"stale")
        orig = EC.file_size
        with mock.patch.object(EC, "file_size", lambda p: 0 if "upload_kit" in str(p) and "trajectory" in str(p) else orig(p)):
            with self.assertRaises(SystemExit) as cm: self.run_main()
        m = str(cm.exception.code); self.assertIn("partial kit was removed", m); self.assertIn("no trajectory", m)
        for key in LIVE: self.assertIn(key, m)
        self.assertNotIn(HELD, m)
        self.assertFalse(self.kit.exists()); self.assertFalse(stale.exists()); self.fetch.assert_called_once()

    def test_iv_work_dir(self):
        with tempfile.TemporaryDirectory() as t2:
            t2 = Path(t2).resolve()
            with mock.patch.dict(os.environ, {"VEC_WORK_DIR": str(t2)}): self.run_main()
            kit2 = t2 / "upload_kit" / self.tag
            self.assertTrue((kit2 / "SUBMISSION_FIELDS.json").is_file()); self.assertTrue((t2 / "upload_kit" / f"{self.tag}.zip").is_file())
            self.assertFalse((self.ar / "upload_kit").exists())
            d = json.loads((kit2 / "SUBMISSION_FIELDS.json").read_text())
            self.assertTrue(all(x["evidence"]["ok"] for k, b in d["boards"].items() if k != HELD for x in [b["primary"]] + b["alternatives"])); self.assertTrue(d["boards"][HELD]["hold"])
            self.assertTrue(all(not b["primary"]["source_used"].startswith("/") for k, b in d["boards"].items() if k != HELD))   # still relative to AR

    def test_v_oversize_preflight(self):
        orig = EC.file_size
        with mock.patch.object(EC, "file_size", lambda p: EC.PER_FILE_MAX + 1 if "trajectory" in str(p) else orig(p)):
            with self.assertRaises(SystemExit) as cm: self.run_main()
        self.assertIn("200 MiB per-file", str(cm.exception.code)); self.assertFalse(self.kit.exists()); self.fetch.assert_not_called()

    def test_v_oversize_total_post_build(self):
        orig = EC.file_size
        with mock.patch.object(EC, "file_size", lambda p: EC.PER_FILE_MAX if "upload_kit" in str(p) and "supplement" in str(p) else orig(p)):
            self.run_main()   # exactly 200 MiB per file passes
        self.assertTrue(self.kit.exists())
        with mock.patch.object(EC, "file_size", lambda p: EC.PER_FILE_MAX + 1 if "upload_kit" in str(p) and "supplement" in str(p) else orig(p)):
            with self.assertRaises(SystemExit) as cm: self.run_main()
        self.assertIn("200 MiB per-file", str(cm.exception.code)); self.assertFalse(self.kit.exists())

if __name__ == "__main__": unittest.main()
