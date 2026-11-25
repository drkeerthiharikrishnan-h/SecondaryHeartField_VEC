"""Offline unit tests for evidence_check (stdlib unittest; all files in a temp dir)."""
import os, sys, tempfile, unittest
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import evidence_check as EC

MiB, GiB = 2**20, 2**30

class Base(unittest.TestCase):
    def setUp(self):
        self.td = tempfile.TemporaryDirectory(); self.d = Path(self.td.name)
    def tearDown(self): self.td.cleanup()
    def mk(self, name, data=b"x"):
        p = self.d / name; p.write_bytes(data); return str(p)

class TestConstants(unittest.TestCase):
    def test_constants(self):
        self.assertEqual(EC.PER_FILE_MAX, 200 * MiB); self.assertEqual(EC.PER_SUBMISSION_MAX, 2 * GiB)
        self.assertEqual(EC.MIN_KINDS, 2); self.assertEqual(EC.REQUIRED_KIND, "trajectory")
        self.assertTrue(issubclass(EC.EvidenceError, ValueError))

class TestKind(unittest.TestCase):
    def test_kinds(self):
        for n, k in [("trajectory_v17_runB.tar.xz", "trajectory"), ("/a/b/prompts_v17_runB.zip", "prompts"), ("harness_v17_runB.zip", "harness"),
                     ("runB_supplement_2026-11-21.zip", "supplement"), ("notes.txt", "other"), (Path("/x/trajectory.json"), "trajectory"),
                     ("my_trajectory.zip", "other"), ("harness_supplement.zip", "harness")]:
            self.assertEqual(EC.evidence_kind(n), k, n)
    def test_kind_uses_basename_not_dir(self):
        self.assertEqual(EC.evidence_kind("/trajectory/notes.txt"), "other")

class TestCheck(Base):
    def test_trajectory_plus_prompts_ok(self):
        r = EC.check_evidence([self.mk("trajectory.tar.xz"), self.mk("prompts.zip")])
        self.assertTrue(r["ok"], r["errors"]); self.assertEqual(r["errors"], []); self.assertEqual(r["kinds"], ["prompts", "trajectory"])
        self.assertEqual(r["total_bytes"], 2); self.assertEqual([f["kind"] for f in r["files"]], ["trajectory", "prompts"]); self.assertEqual(r["files"][0]["bytes"], 1)
    def test_full_kit_set_ok(self):
        r = EC.check_evidence([self.mk("trajectory_v17_runB.tar.xz"), self.mk("prompts_v17_runB.zip"), self.mk("harness_v17_runB.zip"), self.mk("runB_supplement_t.zip")])
        self.assertTrue(r["ok"]); self.assertEqual(r["kinds"], ["harness", "prompts", "supplement", "trajectory"])
    def test_one_kind_only(self):
        r = EC.check_evidence([self.mk("trajectory_a.tar.xz")])
        self.assertFalse(r["ok"]); self.assertTrue(any("fewer than 2 distinct" in e for e in r["errors"])); self.assertEqual(len(r["errors"]), 1)
    def test_two_kinds_without_trajectory(self):
        r = EC.check_evidence([self.mk("prompts.zip"), self.mk("harness.zip")])
        self.assertFalse(r["ok"]); self.assertEqual(len(r["errors"]), 1); self.assertIn("no trajectory", r["errors"][0])
    def test_duplicate_kinds_count_once(self):
        r = EC.check_evidence([self.mk("trajectory_a.tar.xz"), self.mk("trajectory_b.tar.xz")])
        self.assertFalse(r["ok"]); self.assertEqual(r["kinds"], ["trajectory"]); self.assertEqual(len(r["files"]), 2)
        self.assertTrue(any("fewer than 2" in e for e in r["errors"]))
    def test_other_counts_as_kind(self):
        self.assertTrue(EC.check_evidence([self.mk("trajectory.tar.xz"), self.mk("notes.txt")])["ok"])
    def test_missing_file(self):
        t = self.mk("trajectory.tar.xz"); miss = str(self.d / "prompts.zip")
        r = EC.check_evidence([t, miss])
        self.assertFalse(r["ok"]); self.assertTrue(any("missing evidence file" in e and miss in e for e in r["errors"]))
        self.assertTrue(any("fewer than 2" in e for e in r["errors"])); self.assertEqual(len(r["files"]), 1)
    def test_missing_trajectory_collects_all_errors(self):
        r = EC.check_evidence([str(self.d / "trajectory.tar.xz")])
        self.assertEqual(len(r["errors"]), 3)   # missing + fewer than 2 kinds + no trajectory
    def test_zero_byte_file(self):
        r = EC.check_evidence([self.mk("trajectory.tar.xz", b""), self.mk("prompts.zip")])
        self.assertFalse(r["ok"]); self.assertTrue(any("empty (0-byte)" in e for e in r["errors"]))
        self.assertTrue(any("no trajectory" in e for e in r["errors"]))   # an empty trajectory is not trajectory evidence
    def test_per_file_boundary_via_sizes(self):
        t, p = self.mk("trajectory.tar.xz"), self.mk("prompts.zip")
        self.assertTrue(EC.check_evidence([t, p], sizes={t: 200 * MiB})["ok"])
        r = EC.check_evidence([t, p], sizes={t: 200 * MiB + 1})
        self.assertFalse(r["ok"]); self.assertEqual(len(r["errors"]), 1); self.assertIn("200 MiB per-file", r["errors"][0])
        self.assertEqual(r["files"][0]["bytes"], 200 * MiB + 1)
    def test_sizes_key_as_path_object(self):
        t, p = self.mk("trajectory.tar.xz"), self.mk("prompts.zip")
        self.assertFalse(EC.check_evidence([Path(t), p], sizes={t: 200 * MiB + 1})["ok"])
        self.assertFalse(EC.check_evidence([t, p], sizes={Path(t): 200 * MiB + 1})["ok"])
    def test_total_boundary_via_sizes(self):
        names = ["trajectory_1.tar.xz", "prompts_1.zip", "harness_1.zip", "a_supplement.zip", "other1", "other2", "other3", "other4", "other5", "other6", "other7"]
        ps = [self.mk(n) for n in names]   # 11 files; 10 x 200 MiB + 1 x 48 MiB = exactly 2 GiB
        sz = {p: 200 * MiB for p in ps[:10]}; sz[ps[10]] = 2 * GiB - 10 * 200 * MiB
        r = EC.check_evidence(ps, sizes=sz); self.assertTrue(r["ok"], r["errors"]); self.assertEqual(r["total_bytes"], 2 * GiB)
        sz[ps[10]] += 1; r = EC.check_evidence(ps, sizes=sz)
        self.assertFalse(r["ok"]); self.assertEqual(len(r["errors"]), 1); self.assertIn("2 GiB per-submission", r["errors"][0]); self.assertEqual(r["total_bytes"], 2 * GiB + 1)
    def test_real_size_used_without_override(self):
        r = EC.check_evidence([self.mk("trajectory.tar.xz", b"abc"), self.mk("prompts.zip", b"de")])
        self.assertEqual([f["bytes"] for f in r["files"]], [3, 2]); self.assertEqual(r["total_bytes"], 5)
    def test_file_size_patchable(self):
        t, p = self.mk("trajectory.tar.xz"), self.mk("prompts.zip"); orig = EC.file_size
        try:
            EC.file_size = lambda q: 201 * MiB if "trajectory" in str(q) else orig(q)
            self.assertFalse(EC.check_evidence([t, p])["ok"])
        finally: EC.file_size = orig
    def test_empty_list(self):
        r = EC.check_evidence([]); self.assertFalse(r["ok"]); self.assertEqual(r["total_bytes"], 0); self.assertEqual(r["kinds"], [])

class TestRequire(Base):
    def test_ok_returns_result(self):
        r = EC.require_evidence([self.mk("trajectory.tar.xz"), self.mk("prompts.zip")]); self.assertTrue(r["ok"])
    def test_raises_with_all_errors_and_label(self):
        with self.assertRaises(EC.EvidenceError) as cm: EC.require_evidence([self.mk("prompts.zip", b"")], label="board T1")
        m = str(cm.exception); self.assertTrue(m.startswith("board T1: evidence check FAILED"))
        for frag in ("empty (0-byte)", "fewer than 2", "no trajectory"): self.assertIn(frag, m)
        self.assertIsInstance(cm.exception, ValueError)
    def test_raises_without_label(self):
        with self.assertRaises(EC.EvidenceError) as cm: EC.require_evidence([self.mk("prompts.zip")])
        self.assertTrue(str(cm.exception).startswith("evidence check FAILED"))

if __name__ == "__main__": unittest.main()
