"""Offline tests for workdir.py and every VEC_WORK_DIR write site of harness_v18 (stdlib unittest; no network, no .h5ad data).
Every test sets/restores VEC_WORK_DIR itself; every write goes to a temp dir. The last test class (Z_...) walks AR and fails if any
file or directory under AR (outside .venv/.secrets) was created or modified while this module ran.
    cd harness_v18 && PYTHONDONTWRITEBYTECODE=1 ../.venv/bin/python -m unittest discover -s tests -p 'test_workdir*.py' -v
"""
import contextlib, datetime, io, json, os, subprocess, sys, tarfile, tempfile, time, types, unittest, zipfile
from pathlib import Path
from unittest import mock
H = Path(__file__).resolve().parent.parent
AR = H.parent
sys.path.insert(0, str(H))
T_START = time.time()
_NUMBA_TMP = tempfile.mkdtemp(prefix="wd_numba_")
os.environ["NUMBA_CACHE_DIR"] = _NUMBA_TMP          # in-process numba (scanpy) never caches under AR, whatever is imported below
import numpy as np
import scipy.sparse as sp
import workdir as W

ENV = "VEC_WORK_DIR"
PY = sys.executable


@contextlib.contextmanager
def env(value):
    """VEC_WORK_DIR=value for the block (None -> unset); always restored."""
    old = os.environ.get(ENV)
    if value is None: os.environ.pop(ENV, None)
    else: os.environ[ENV] = str(value)
    try: yield
    finally:
        if old is None: os.environ.pop(ENV, None)
        else: os.environ[ENV] = old


@contextlib.contextmanager
def cwd(d):
    old = os.getcwd(); os.chdir(d)
    try: yield
    finally: os.chdir(old)


class TmpCase(unittest.TestCase):
    def setUp(self):
        self._td = tempfile.TemporaryDirectory(prefix="wd_"); self.tmp = Path(self._td.name).resolve()
        self.wd = self.tmp / "work"; self.other = self.tmp / "other"; self.other.mkdir()
    def tearDown(self): self._td.cleanup()
    def assertNotUnderAR(self, *paths):
        for p in paths: self.assertFalse(os.path.lexists(p), f"{p} exists under AR")


def tiny_adata(n=6, genes=("g0", "g1", "g2"), coords=False, counts=False, seed=0):
    import anndata as ad, pandas as pd
    rng = np.random.default_rng(seed); C = rng.integers(1, 6, size=(n, len(genes))).astype(np.float64)
    X = np.log1p(C / C.sum(1, keepdims=True) * 1e4) if counts else C.astype(np.float32)
    a = ad.AnnData(X=sp.csr_matrix(X.astype(np.float32)), var=pd.DataFrame(index=pd.Index(list(genes))))
    a.obs.index = [f"c{i}" for i in range(n)]; a.obs["celltype"] = pd.Categorical(["A", "B"] * (n // 2))
    if coords: a.obsm["spatial_3D"] = rng.normal(size=(n, 3)).astype(np.float32)
    return a


# ================================================================================================ workdir.py
class TestWorkdirUnset(unittest.TestCase):
    def test_identity_same_object_and_type(self):
        for v in (None, "", "   "):
            with env(v):
                self.assertIsNone(W.work_root()); self.assertFalse(W.active())
                for p in (str(AR / "cache_v15" / "x.json"), AR / "cache_v15" / "x.json", "rel/x.json", Path("rel/x.json"), "/elsewhere/x"):
                    self.assertIs(W.out(p), p); self.assertIs(W.cached(p), p); self.assertIs(W.mkparent(p), p)
                self.assertEqual(W.numba_cache_dir(), str(AR / ".numba"))
    def test_mkparent_unset_creates_nothing(self):
        with tempfile.TemporaryDirectory() as td, env(None):
            p = Path(td) / "a" / "b" / "c.json"; self.assertIs(W.mkparent(p), p); self.assertFalse((Path(td) / "a").exists())
    def test_import_has_no_side_effects(self):
        r = subprocess.run([PY, "-c", "import os,sys; b=dict(os.environ); n=set(os.listdir('.')); import workdir as W; "
                            "assert dict(os.environ)==b; assert set(os.listdir('.'))==n; print(W.AR)"],
                           cwd=H, env={**os.environ, "PYTHONDONTWRITEBYTECODE": "1", ENV: "/nonexistent/wd_probe"}, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr); self.assertEqual(r.stdout.strip(), str(AR)); self.assertFalse(os.path.exists("/nonexistent/wd_probe"))


class TestWorkdirSet(TmpCase):
    def test_mapping(self):
        with env(self.wd):
            self.assertEqual(W.work_root(), self.wd); self.assertTrue(W.active())
            p = AR / "cache_v15" / "scores" / "x.json"; q = W.out(p)
            self.assertIsInstance(q, Path); self.assertEqual(q, self.wd / "cache_v15" / "scores" / "x.json")
            s = W.out(str(p)); self.assertIsInstance(s, str); self.assertEqual(s, str(self.wd / "cache_v15" / "scores" / "x.json"))
            self.assertEqual(W.out("logs/trajectory.jsonl"), str(self.wd / "logs" / "trajectory.jsonl"))
            self.assertEqual(W.out(Path("evidence")), self.wd / "evidence")
            o = str(self.other / "x.json"); self.assertIs(W.out(o), o)                     # absolute outside AR: unchanged, same object
            op = self.other / "x.json"; self.assertIs(W.out(op), op)
            self.assertEqual(W.out(AR), self.wd / ".")                                     # AR itself -> work root
            self.assertEqual(W.numba_cache_dir(), str(self.wd / ".numba"))
            self.assertFalse(self.wd.exists())                                             # out() never creates anything
    def test_expanduser_and_strip(self):
        with env("  ~/wd_probe_not_created  "):
            self.assertEqual(W.work_root(), (Path.home() / "wd_probe_not_created").resolve())
        self.assertFalse((Path.home() / "wd_probe_not_created").exists())
    def test_symlinked_ar(self):
        link = self.tmp / "ar_link"; link.symlink_to(AR)                                   # symlink lives in temp, points at AR
        with env(self.wd):
            self.assertEqual(W.out(link / "cache_v15" / "a.json"), self.wd / "cache_v15" / "a.json")
            self.assertEqual(W.out(str(link / "prelock_v15")), str(self.wd / "prelock_v15"))
    def test_symlinked_work_root(self):
        real = self.tmp / "realwd"; real.mkdir(); lnk = self.tmp / "wdlink"; lnk.symlink_to(real)
        with env(lnk):
            self.assertEqual(W.out(AR / "x" / "y.json"), real / "x" / "y.json")
            p = lnk / "x" / "y.json"; self.assertIs(W.out(p), p)                          # already inside (via symlink): unchanged
    def test_no_nesting_when_already_inside_work_root(self):
        with env(self.wd):
            q = W.out(AR / "cache_v15" / "a.json"); self.assertIs(W.out(q), q); self.assertEqual(W.out(W.out(str(AR / "a"))), str(self.wd / "a"))
        wd_in_ar = AR / "harness_v18" / "_wd_probe_never_created"                         # pure path arithmetic, nothing is created
        with env(wd_in_ar):
            q = W.out(AR / "cache_v15" / "a.json"); self.assertEqual(q, wd_in_ar / "cache_v15" / "a.json")
            self.assertIs(W.out(q), q)                                                     # without the fix this nested to wd/harness_v18/_wd.../cache_v15
        self.assertFalse(wd_in_ar.exists())
    def test_env_read_at_call_time(self):
        p = AR / "cache_v15" / "a.json"
        with env(None): self.assertIs(W.out(p), p)
        with env(self.wd): self.assertEqual(W.out(p), self.wd / "cache_v15" / "a.json")
        with env(self.other): self.assertEqual(W.out(p), self.other / "cache_v15" / "a.json")
        with env(None): self.assertIs(W.out(p), p); self.assertEqual(W.numba_cache_dir(), str(AR / ".numba"))
    def test_mkparent_set(self):
        with env(self.wd):
            q = W.mkparent(AR / "prelock_v15" / "deep" / "x.json"); self.assertEqual(q, self.wd / "prelock_v15" / "deep" / "x.json")
            self.assertTrue(q.parent.is_dir()); self.assertFalse(q.exists())
            s = W.mkparent("rel/d/x.json"); self.assertIsInstance(s, str); self.assertTrue(Path(s).parent.is_dir())
            o = self.other / "n" / "x.json"; self.assertIs(W.mkparent(o), o); self.assertFalse(o.parent.exists())


class TestWorkdirCached(TmpCase):
    """cached() precedence, on a fake AR in temp (W.AR patched)."""
    def setUp(self):
        super().setUp(); self.far = self.tmp / "fakeAR"; (self.far / "cache_v15").mkdir(parents=True)
        self.p = mock.patch.object(W, "AR", self.far); self.p.start()
    def tearDown(self): self.p.stop(); super().tearDown()
    def test_three_cases(self):
        orig = self.far / "cache_v15" / "a.json"; work = self.wd / "cache_v15" / "a.json"
        with env(self.wd):
            self.assertEqual(W.cached(orig), work)                                         # neither exists -> work path
            orig.write_text("o"); self.assertIs(W.cached(orig), orig)                     # only original -> original
            so = str(orig); self.assertIs(W.cached(so), so)
            work.parent.mkdir(parents=True); work.write_text("w"); self.assertEqual(W.cached(orig), work)   # both -> work copy
            self.assertEqual(W.cached(so), str(work)); self.assertIsInstance(W.cached(so), str)
            orig.unlink(); self.assertEqual(W.cached(orig), work)                          # only work copy -> work copy
            o = self.other / "z"; self.assertIs(W.cached(o), o)                           # outside AR: unchanged
        with env(None): self.assertIs(W.cached(orig), orig)
    def test_relative(self):
        with env(self.wd), cwd(self.other):
            self.assertEqual(W.cached("x.json"), str(self.wd / "x.json"))
            Path("x.json").write_text("cwd"); self.assertEqual(W.cached("x.json"), "x.json")
            (self.wd).mkdir(); (self.wd / "x.json").write_text("w"); self.assertEqual(W.cached("x.json"), str(self.wd / "x.json"))


# ================================================================================================ scorer.py
import scorer as S


def _fake_bs(spec, s, *a):
    return types.SimpleNamespace(n_ref=1, n_true=1, n_ceil=1, describe=lambda: {"fake": True})


class _Stop(Exception): pass


def _spec(name):
    return {"name": name, "task": "T1", "reference_path": "/nonexistent/ref.h5ad", "target_path": "/nonexistent/tgt.h5ad", "panel_genes_path": None}


class TestScorer(TmpCase):
    def test_unset_identity_at_real_call_site(self):
        """make_anchors with VEC_WORK_DIR unset targets AR/cache_v15/anchors/... -- captured, nothing written."""
        spec = S.resolve_board(_spec("WDTEST_unset_probe")); bid = S.board_id(spec)
        target = AR / "cache_v15" / "anchors" / f"{bid}_0.json"; self.assertNotUnderAR(target)
        seen = {"open": [], "mkdir": []}
        def fake_open(p, mode="r", *a, **k):
            seen["open"].append((Path(p), mode)); return io.StringIO()
        with env(None), mock.patch.object(S, "BoardSeed", _fake_bs), \
             mock.patch.object(S, "make_anchors_seed", lambda bs, fp: {"seed": 0, "anchors": {"m": {"floor": 1.0, "ceiling": 2.0}}}), \
             mock.patch("builtins.open", fake_open), mock.patch.object(Path, "mkdir", lambda self, *a, **k: seen["mkdir"].append(self)):
            S.make_anchors(spec, seeds=(0,), verbose=False)
        self.assertEqual(S.CACHE, AR / "cache_v15")
        self.assertEqual(seen["open"], [(target, "w")]); self.assertEqual(seen["mkdir"], [target.parent])
        self.assertNotUnderAR(target)
    def test_anchor_cache_write_and_readthrough(self):
        spec = S.resolve_board(_spec("WDTEST_anchors")); bid = S.board_id(spec)
        rec = {"seed": 0, "anchors": {"m": {"floor": 1.0, "ceiling": 2.0}}}
        with env(self.wd), mock.patch.object(S, "BoardSeed", _fake_bs), mock.patch.object(S, "make_anchors_seed", lambda bs, fp: dict(rec)):
            r = S.make_anchors(spec, seeds=(0,), verbose=False)
        w = self.wd / "cache_v15" / "anchors" / f"{bid}_0.json"
        self.assertTrue(w.exists()); self.assertEqual(json.load(open(w))["anchors"], rec["anchors"]); self.assertEqual(r["mean"]["m"]["floor"], 1.0)
        self.assertNotUnderAR(AR / "cache_v15" / "anchors" / f"{bid}_0.json")
        def boom(*a): raise AssertionError("recomputed although the work-dir cache exists")
        with env(self.wd), mock.patch.object(S, "make_anchors_seed", boom), mock.patch.object(S, "BoardSeed", _fake_bs):
            self.assertEqual(S.make_anchors(spec, seeds=(0,), verbose=False)["mean"]["m"]["ceiling"], 2.0)
    def test_anchor_cache_reads_original_ar_copy(self):
        far = self.tmp / "fakeAR"; spec = S.resolve_board(_spec("WDTEST_orig")); bid = S.board_id(spec)
        o = far / "cache_v15" / "anchors" / f"{bid}_0.json"; o.parent.mkdir(parents=True)
        o.write_text(json.dumps({"seed": 0, "anchors": {"m": {"floor": 7.0, "ceiling": 9.0}}}))
        def boom(*a): raise AssertionError("recomputed although the AR cache exists")
        with env(self.wd), mock.patch.object(W, "AR", far), mock.patch.object(S, "CACHE", far / "cache_v15"), \
             mock.patch.object(S, "make_anchors_seed", boom), mock.patch.object(S, "BoardSeed", _fake_bs):
            self.assertEqual(S.make_anchors(spec, seeds=(0,), verbose=False)["mean"]["m"]["floor"], 7.0)
        self.assertFalse(self.wd.exists())                                                 # a pure read writes nothing
    def test_score_cache_write_and_readthrough(self):
        spec = S.resolve_board(_spec("WDTEST_score")); bid = S.board_id(spec); sha = "wdtest" + "0" * 58
        anchors = {"per_seed": [{"seed": 0, "anchors": {}}], "mean": {}}
        pats = [mock.patch.object(S, "sha256_file", lambda p: sha), mock.patch.object(S, "make_anchors", lambda *a, **k: anchors),
                mock.patch.object(S, "load_h5ad", lambda *a, **k: {"X": np.zeros((2, 2), np.float32), "C": None}),
                mock.patch.object(S, "BoardSeed", _fake_bs), mock.patch.object(S, "raw_metrics", lambda *a, **k: {"mmd_u": 0.5}),
                mock.patch.object(S, "skills_and_headline", mock.Mock(side_effect=_Stop))]
        with env(self.wd), contextlib.ExitStack() as st:
            for p in pats: st.enter_context(p)
            with self.assertRaises(_Stop): S.score_file("/nonexistent/pred.h5ad", spec, seeds=(0,), verbose=False)
        w = self.wd / "cache_v15" / "scores" / f"{sha}_{bid}_0.json"
        self.assertEqual(json.load(open(w))["raw"], {"mmd_u": 0.5}); self.assertNotUnderAR(AR / "cache_v15" / "scores" / f"{sha}_{bid}_0.json")
        with env(self.wd), contextlib.ExitStack() as st:
            for p in pats: st.enter_context(p)
            st.enter_context(mock.patch.object(S, "raw_metrics", mock.Mock(side_effect=AssertionError("recomputed"))))
            with self.assertRaises(_Stop): S.score_file("/nonexistent/pred.h5ad", spec, seeds=(0,), verbose=False)
    def test_de_cache(self):
        spec = S.resolve_board(_spec("WDTEST_de")); bid = S.board_id(spec)
        bs = object.__new__(S.BoardSeed); bs.spec, bs.seed, bs._de, bs.true_X, bs.ref_X = spec, 0, None, None, None
        up, dn, lfc = np.array([1, 2]), np.array([3]), np.array([0.5, -0.5])
        with env(self.wd), mock.patch.object(S.CM, "de_genes", lambda a, b: (up, dn, lfc)):
            r = bs.de()
        w = self.wd / "cache_v15" / "boards" / f"{bid}_0_de.npz"; self.assertTrue(w.exists()); np.testing.assert_array_equal(r[0], up)
        self.assertNotUnderAR(AR / "cache_v15" / "boards" / f"{bid}_0_de.npz")
        bs._de = None
        with env(self.wd), mock.patch.object(S.CM, "de_genes", mock.Mock(side_effect=AssertionError("recomputed"))):
            np.testing.assert_array_equal(bs.de()[2], lfc)
    def test_cli_json(self):
        res_a = {"board": "b", "task": "T1", "mean": {}}
        res_s = {"pred_sha256": "x", "board": "b", "headline_local": 1, "headline_meananchor": 1, "skill_local_mean": {}, "raw_summary": {}}
        with env(self.wd), cwd(self.other), contextlib.redirect_stdout(io.StringIO()), \
             mock.patch.object(S, "make_anchors", lambda *a, **k: res_a), mock.patch.object(S, "score_file", lambda *a, **k: res_s):
            S.main(["anchors", "--board", "b", "--json", "out/a.json"])
            S.main(["score", "--board", "b", "--pred", "p.h5ad", "--json", str(AR / "prelock_v15" / "wdtest_s.json")])
            S.main(["score", "--board", "b", "--pred", "p.h5ad", "--json", str(self.other / "abs.json")])
        self.assertEqual(json.load(open(self.wd / "out" / "a.json")), res_a); self.assertFalse((self.other / "out").exists())
        self.assertEqual(json.load(open(self.wd / "prelock_v15" / "wdtest_s.json")), res_s); self.assertNotUnderAR(AR / "prelock_v15" / "wdtest_s.json")
        self.assertTrue((self.other / "abs.json").exists())                                # explicit absolute path outside AR is honoured
    def test_numba_cache_dir(self):
        code = "import os, scorer; print(os.environ.get('NUMBA_CACHE_DIR'))"
        base = {k: v for k, v in os.environ.items() if k not in (ENV, "NUMBA_CACHE_DIR")}; base["PYTHONDONTWRITEBYTECODE"] = "1"
        r = subprocess.run([PY, "-c", code], cwd=H, env={**base, ENV: str(self.wd)}, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr); self.assertEqual(r.stdout.strip(), str(self.wd / ".numba"))
        r = subprocess.run([PY, "-c", code], cwd=H, env=base, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr); self.assertEqual(r.stdout.strip(), "None")     # unset: scorer leaves it alone (as v16)
        r = subprocess.run([PY, "-c", code], cwd=H, env={**base, ENV: str(self.wd), "NUMBA_CACHE_DIR": "/x/keep"}, capture_output=True, text=True)
        self.assertEqual(r.stdout.strip(), "/x/keep")                                     # an explicit NUMBA_CACHE_DIR wins
        r = subprocess.run([PY, "-c", "import os, sys; sys.path.insert(0, 'lanes'); import t2_heart; print(os.environ.get('NUMBA_CACHE_DIR'))"],
                           cwd=H, env={**base, ENV: str(self.wd)}, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr); self.assertEqual(r.stdout.strip().splitlines()[-1], str(self.wd / ".numba"))
        r = subprocess.run([PY, "-c", "import os, sys; sys.path.insert(0, 'lanes'); import t2_heart; print(os.environ.get('NUMBA_CACHE_DIR'))"],
                           cwd=H, env=base, capture_output=True, text=True)
        self.assertEqual(r.stdout.strip().splitlines()[-1], str(AR / ".numba"))           # unset: exactly the v16 value
        r = subprocess.run([PY, "-c", "import os, t1v6; print(os.environ.get('NUMBA_CACHE_DIR'))"], cwd=H, env={**base, ENV: str(self.wd)}, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr); self.assertEqual(r.stdout.strip().splitlines()[-1], str(self.wd / ".numba"))


# ================================================================================================ lanes
sys.path.insert(0, str(H / "lanes"))


class TestLocalScore(TmpCase):
    def test_dump(self):
        import local_score as LS
        with env(self.wd), cwd(self.other):
            LS.dump({"a": np.float64(1.5)}, AR / "prelock_v15" / "wdtest_ls.json"); LS.dump({"b": 2}, "rel/ls.json")
            LS.dump({"c": 3}, str(self.other / "abs.json"))
        self.assertEqual(json.load(open(self.wd / "prelock_v15" / "wdtest_ls.json")), {"a": 1.5}); self.assertNotUnderAR(AR / "prelock_v15" / "wdtest_ls.json")
        self.assertEqual(json.load(open(self.wd / "rel" / "ls.json")), {"b": 2}); self.assertTrue((self.other / "abs.json").exists())
        with env(None), cwd(self.other): LS.dump({"d": 4}, "u/x.json")
        self.assertTrue((self.other / "u" / "x.json").exists())                            # unset: relative to cwd, as v16


class TestT2Heart(TmpCase):
    def setUp(self):
        super().setUp(); import t2_heart as T2H; self.T = T2H
    def test_score_arrays_cache(self):
        T = self.T; spec = S.resolve_board(dict(_spec("WDTEST_heart"), task="T2")); bid = S.board_id(spec)
        X = np.ones((2, 3), np.float32); C = np.zeros((2, 3), np.float32); sha = T._arr_sha(X, C)
        pats = [mock.patch.object(T.SC, "make_anchors", lambda *a, **k: {"per_seed": [{"seed": 0, "anchors": {}}], "mean": {}}),
                mock.patch.object(T.SC, "BoardSeed", _fake_bs), mock.patch.object(T.SC, "raw_metrics", lambda *a, **k: {"d2": 0.1}),
                mock.patch.object(T.SC, "skills_and_headline", mock.Mock(side_effect=_Stop))]
        with env(self.wd), contextlib.ExitStack() as st:
            for p in pats: st.enter_context(p)
            with self.assertRaises(_Stop): T.score_arrays(spec, X, C, seeds=(0,))
            st.enter_context(mock.patch.object(T.SC, "raw_metrics", mock.Mock(side_effect=AssertionError("recomputed"))))
            with self.assertRaises(_Stop): T.score_arrays(spec, X, C, seeds=(0,))
        w = self.wd / "cache_v15" / "scores" / f"{sha}_{bid}_0.json"; self.assertEqual(json.load(open(w))["raw"], {"d2": 0.1})
        self.assertNotUnderAR(AR / "cache_v15" / "scores" / f"{sha}_{bid}_0.json")
    def test_build_out(self):
        T = self.T; a = tiny_adata(coords=True); target = AR / "prelock_v15" / "wdtest_heart.h5ad"
        with env(self.wd), contextlib.redirect_stdout(io.StringIO()), mock.patch.object(T, "build_H", lambda *x, **k: a):
            T.main(["build", "--donor", "x", "--scale", "1", "--n-cells", "6", "--out", str(target)])
        self.assertTrue((self.wd / "prelock_v15" / "wdtest_heart.h5ad").exists()); self.assertNotUnderAR(target)
    def test_sizes_json(self):
        T = self.T; fit = {"slope_per_day": 0.1, "rmse": 0.0}
        with env(self.wd), contextlib.redirect_stdout(io.StringIO()), mock.patch.object(T, "size_ladder", lambda: {"E9.5": 1}), \
             mock.patch.object(T, "fit_growth", lambda *a: fit), mock.patch.object(T, "scale_from_fit", lambda f, d: 1.0), \
             mock.patch.object(T, "composition", lambda a: {}), mock.patch.object(T, "load_stage", lambda p: None):
            T.main(["sizes"])
        self.assertEqual(json.load(open(self.wd / "prelock_v15" / "t2_heart_sizes.json"))["ladder"], {"E9.5": 1})
        self.assertEqual(T.OUT_DIR, AR / "prelock_v15")


class TestT3Delta(TmpCase):
    def test_build_candidates(self):
        import t3_delta as T3, anndata as ad
        wt = tiny_adata(); p_wt, p_k = self.tmp / "wt.h5ad", self.tmp / "ko.h5ad"; wt.write_h5ad(p_wt); wt.write_h5ad(p_k)
        z = np.zeros(3)
        with env(self.wd), mock.patch.object(T3, "extract_response", lambda w, k: {}), \
             mock.patch.object(T3, "mean_components", lambda r: {"pan_tissue": z, "lineage": z}), \
             mock.patch.object(T3, "apply_delta", lambda w, **k: tiny_adata()):
            files = T3.build_candidates(str(p_wt), [str(p_k)], str(AR / "prelock_v15" / "wdtest_t3"), n_cells=6)
        d = self.wd / "prelock_v15" / "wdtest_t3"
        self.assertEqual(sorted(files.values()), sorted(str(d / (n + ".h5ad")) for n in files)); self.assertTrue(all(os.path.exists(v) for v in files.values()))
        self.assertTrue((d / "gata4_components.npz").exists()); self.assertNotUnderAR(AR / "prelock_v15" / "wdtest_t3")


class TestT1Anchor(TmpCase):
    def test_save_load_roundtrip(self):
        import t1_anchor as TA
        av = {"start_stage": "E9.5", "G": 3, "diag": {"k": 1.0}, "axes": {"a": np.arange(3, dtype=np.float32)},
              "lineages": {"L1": {"n": 2, "v": np.array([1.0, 2.0], np.float32)}}}
        base = os.path.join(TA.CACHE, "wdtest_av")
        with env(self.wd):
            TA.save_anchor_vectors(av, base); back = TA.load_anchor_vectors(base)
        self.assertTrue((self.wd / "cache_v15" / "anchors_ext" / "wdtest_av.npz").exists()); self.assertTrue((self.wd / "cache_v15" / "anchors_ext" / "wdtest_av.json").exists())
        self.assertNotUnderAR(base + ".npz", base + ".json")
        np.testing.assert_array_equal(back["axes"]["a"], av["axes"]["a"]); np.testing.assert_array_equal(back["lineages"]["L1"]["v"], av["lineages"]["L1"]["v"])
        self.assertEqual(back["lineages"]["L1"]["n"], 2)
        with env(None):                                                                     # unset: path used verbatim
            p = str(self.other / "x" / "av"); TA.save_anchor_vectors(av, p); self.assertTrue(os.path.exists(p + ".npz"))
            self.assertEqual(TA.load_anchor_vectors(p)["G"], 3)
    def test_load_reads_original_when_no_work_copy(self):
        import t1_anchor as TA
        far = self.tmp / "fakeAR"; base = str(far / "cache_v15" / "anchors_ext" / "o")
        av = {"start_stage": "E8.5", "G": 1, "diag": {}, "axes": {"a": np.ones(2)}, "lineages": {}}
        with env(None): TA.save_anchor_vectors(av, base)
        with env(self.wd), mock.patch.object(W, "AR", far):
            self.assertEqual(TA.load_anchor_vectors(base)["start_stage"], "E8.5")
        self.assertFalse(self.wd.exists())


class TestT1Transport(TmpCase):
    def test_load_counts_cache(self):
        import t1_transport as TT
        p = self.tmp / "c.h5ad"; tiny_adata(counts=True).write_h5ad(p); cache = str(AR / "cache_v15" / "wdtest_counts.npz")
        with env(self.wd):
            C, lab = TT.load_counts(str(p), cache)
            w = self.wd / "cache_v15" / "wdtest_counts.npz"; self.assertTrue(w.exists()); self.assertNotUnderAR(cache)
            with mock.patch.object(TT.data6, "recover_counts", mock.Mock(side_effect=AssertionError("recomputed"))):
                C2, _ = TT.load_counts(str(p), cache)
        self.assertEqual((C != C2).nnz, 0); self.assertEqual(list(lab[:2]), ["A", "B"])
    def test_cli_out_subprocess(self):
        a = tiny_adata(n=8, counts=True); pp, pd_ = self.tmp / "prev.h5ad", self.tmp / "donor.h5ad"; a.write_h5ad(pp); a.write_h5ad(pd_)
        panel = self.tmp / "panel.txt"; panel.write_text("g0\ng1\ng2\n"); target = AR / "prelock_v15" / "wdtest_t1.h5ad"
        e = {k: v for k, v in os.environ.items() if k != "NUMBA_CACHE_DIR"}; e.update({ENV: str(self.wd), "PYTHONDONTWRITEBYTECODE": "1"})
        r = subprocess.run([PY, str(H / "lanes" / "t1_transport.py"), "--prev", str(pp), "--donor", str(pd_), "--panel", str(panel), "--out", str(target),
                            "--n-cells", "4", "--no-transport", "--prev-npz", str(AR / "cache_v15" / "wdtest_prev.npz")], cwd=self.other, env=e, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertTrue((self.wd / "prelock_v15" / "wdtest_t1.h5ad").exists()); self.assertTrue((self.wd / "cache_v15" / "wdtest_prev.npz").exists())
        self.assertNotUnderAR(target, AR / "cache_v15" / "wdtest_prev.npz")


class TestT2Embryo(TmpCase):
    def test_build_out(self):
        import t2_embryo as TE
        panel = self.tmp / "panel.txt"; panel.write_text("g0\ng1\ng2\n"); target = AR / "prelock_v15" / "wdtest_emb.h5ad"
        with env(self.wd), contextlib.redirect_stdout(io.StringIO()), mock.patch.object(TE, "build_E", lambda *a, **k: (tiny_adata(coords=True), {"ok": 1})):
            TE.main(["build", "--lo", "a", "--hi", "b", "--t-frac", "0.5", "--panel", str(panel), "--n-cells", "6", "--out", str(target)])
        self.assertTrue((self.wd / "prelock_v15" / "wdtest_emb.h5ad").exists()); self.assertNotUnderAR(target)


# ================================================================================================ top-level scripts
class TestValidateScorer(TmpCase):
    def test_out(self):
        import validate_scorer as VS
        self.assertEqual(VS.OUT, AR / "prelock_v15" / "scorer_validation_v15.json")
        before = os.stat(VS.OUT).st_mtime_ns if VS.OUT.exists() else None
        fake = {k: [50.0, 50.0] for k in ("headline_floor_own_anchors", "headline_ceiling_own_anchors", "headline_floor_mean_anchors", "headline_ceiling_mean_anchors")}
        with env(self.wd), contextlib.redirect_stderr(io.StringIO()), mock.patch.object(VS, "validate_board", lambda b, s: dict(fake)):
            VS.main(["--boards", "R0", "--preds"])
        self.assertEqual(json.load(open(self.wd / "prelock_v15" / "scorer_validation_v15.json"))["boards"]["R0"]["headline_floor_own_anchors"], [50.0, 50.0])
        self.assertEqual(os.stat(VS.OUT).st_mtime_ns if VS.OUT.exists() else None, before)


class TestTestScorerUnits(TmpCase):
    def test_subprocess(self):
        ar_json = AR / "prelock_v15" / "scorer_unit_checks_v15.json"; before = os.stat(ar_json).st_mtime_ns if ar_json.exists() else None
        e = {k: v for k, v in os.environ.items() if k != "NUMBA_CACHE_DIR"}; e.update({ENV: str(self.wd), "PYTHONDONTWRITEBYTECODE": "1"})
        r = subprocess.run([PY, "test_scorer_units.py"], cwd=H, env=e, capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr[-2000:])
        self.assertEqual(json.load(open(self.wd / "prelock_v15" / "scorer_unit_checks_v15.json")), json.loads(r.stdout))
        self.assertEqual(os.stat(ar_json).st_mtime_ns if ar_json.exists() else None, before)


class TestCalibrationSet(TmpCase):
    def setUp(self):
        super().setUp(); import calibration_set as C; self.C = C
        self.far = self.tmp / "fakeAR"; (self.far / "submissions").mkdir(parents=True); self.f = self.far / "submissions" / "a.h5ad"; self.f.write_bytes(b"abc")
        self.ps = [mock.patch.object(C, "AR", str(self.far)), mock.patch.object(C, "CAL", str(self.far / "calibration")), mock.patch.object(W, "AR", self.far)]
        for p in self.ps: p.start()
    def tearDown(self):
        for p in self.ps: p.stop()
        super().tearDown()
    def _files(self):
        with contextlib.redirect_stdout(io.StringIO()): return self.C.collect_files()
    def test_hash_cache(self):
        import hashlib
        with env(self.wd):
            r = self._files(); self.assertEqual(r[0]["sha256"], hashlib.sha256(b"abc").hexdigest())
            w = self.wd / "calibration" / "file_hashes.json"; self.assertTrue(w.exists()); self.assertFalse((self.far / "calibration").exists())
            st = os.stat(os.path.realpath(self.f)); key = f"{os.path.realpath(self.f)}|{st.st_size}|{int(st.st_mtime)}"
            w.write_text(json.dumps({key: "fromwork"})); (self.far / "calibration").mkdir(); (self.far / "calibration" / "file_hashes.json").write_text(json.dumps({key: "fromar"}))
            self.assertEqual(self._files()[0]["sha256"], "fromwork")                       # work copy wins
            w.unlink(); self.assertEqual(self._files()[0]["sha256"], "fromar")              # else the AR copy is read ...
            self.assertEqual(json.load(open(self.far / "calibration" / "file_hashes.json")), {key: "fromar"})   # ... and not rewritten
            self.assertEqual(json.load(open(w)), {key: "fromar"})
        with env(None):
            self.assertEqual(self._files()[0]["sha256"], "fromar")                          # unset: v16 location
    def test_main_outputs_and_symlinks(self):
        C = self.C; m = {"board": "T1:val", "sha256": "s" * 64, "headline": 55.5, "rel": "submissions/a.h5ad", "file_path": str(self.f),
                         "submission_id": "sub12345", "match_confidence": "exact"}
        with env(self.wd), contextlib.redirect_stdout(io.StringIO()), mock.patch.object(C, "t1_board_records", lambda: []), \
             mock.patch.object(C, "t2t3_board_records", lambda: []), mock.patch.object(C, "match", lambda f, r: ([dict(m)], [])), \
             mock.patch.object(C, "never_scored_shas", lambda: {}):
            C.main()
        cal = self.wd / "calibration"
        for n in ("file_hashes.json", "board_scores.json", "MANIFEST.md"): self.assertTrue((cal / n).exists(), n)
        link = cal / "T1_val" / "55.5000_a.h5ad"; self.assertTrue(link.is_symlink()); self.assertEqual(os.readlink(link), str(self.f))
        self.assertFalse((self.far / "calibration").exists())


class TestValidateSubmission(TmpCase):
    def setUp(self):
        super().setUp(); import validate_submission as VSu; self.V = VSu
        self.far = self.tmp / "fakeAR"; self.dp = self.far / "docs_p3"; self.dp.mkdir(parents=True)
        self.ps = [mock.patch.object(VSu, "DOCS_P3", self.dp), mock.patch.object(W, "AR", self.far)]
        for p in self.ps: p.start()
        self.today = datetime.date.today().isoformat()
    def tearDown(self):
        for p in self.ps: p.stop()
        super().tearDown()
    def fake_requests(self, live=None, fail=False):
        def get(url, timeout=None):
            assert url == self.V.INDEX_URL
            if fail: raise ConnectionError("offline (mocked)")
            return types.SimpleNamespace(status_code=200, json=lambda: live, content=json.dumps(live).encode())
        return mock.patch.dict(sys.modules, {"requests": types.SimpleNamespace(get=get)})
    def fetch(self, **k):
        with contextlib.redirect_stderr(io.StringIO()): return self.V.fetch_contract(refresh=True, verbose=True)
    def test_new_snapshot_goes_to_work_dir(self):
        with env(self.wd), self.fake_requests({"v": 1}):
            idx, src = self.fetch()
        self.assertEqual(idx, {"v": 1}); self.assertEqual(json.load(open(self.wd / "docs_p3" / f"index_{self.today}.json")), {"v": 1})
        self.assertEqual(os.listdir(self.dp), [])
    def test_identical_ar_snapshot_is_read_not_rewritten(self):
        (self.dp / f"index_{self.today}.json").write_text(json.dumps({"v": 1}))
        with env(self.wd), self.fake_requests({"v": 1}):
            idx, src = self.fetch()
        self.assertIn(f"index_{self.today}.json", src); self.assertFalse(self.wd.exists())
    def test_differing_snapshot_goes_to_work_dir(self):
        (self.dp / f"index_{self.today}.json").write_text(json.dumps({"v": 1}))
        with env(self.wd), self.fake_requests({"v": 2}):
            idx, src = self.fetch()
        new = list((self.wd / "docs_p3").glob(f"index_{self.today}T*.json")); self.assertEqual(len(new), 1); self.assertEqual(json.load(open(new[0])), {"v": 2})
        self.assertEqual(sorted(os.listdir(self.dp)), [f"index_{self.today}.json"])
    def test_offline_uses_newest_of_ar_and_work_snapshots(self):
        (self.dp / "index_2026-01-01.json").write_text(json.dumps({"from": "ar_old"})); (self.dp / "index_2026-03-01.json").write_text(json.dumps({"from": "ar_new"}))
        (self.wd / "docs_p3").mkdir(parents=True); (self.wd / "docs_p3" / "index_2026-02-01.json").write_text(json.dumps({"from": "work"}))
        with env(self.wd), self.fake_requests(fail=True):
            self.assertEqual(self.fetch()[0], {"from": "ar_new"})                           # snapshots are still READ from AR/docs_p3
        (self.wd / "docs_p3" / "index_2026-04-01.json").write_text(json.dumps({"from": "work_new"}))
        with env(self.wd), self.fake_requests(fail=True):
            idx, src = self.fetch(); self.assertEqual(idx, {"from": "work_new"}); self.assertIn("snapshot index_2026-04-01.json", src)
        (self.dp / "index_2026-04-01.json").write_text(json.dumps({"from": "ar_same_name"}))
        with env(self.wd), self.fake_requests(fail=True):
            self.assertEqual(self.fetch()[0], {"from": "work_new"})                         # same name in both: the work copy wins
        with env(None), self.fake_requests(fail=True):
            self.assertEqual(self.fetch()[0], {"from": "ar_same_name"})                     # unset: AR/docs_p3 only
    def test_unset_writes_into_docs_p3(self):
        with env(None), self.fake_requests({"v": 3}):
            self.fetch()
        self.assertTrue((self.dp / f"index_{self.today}.json").exists())
    def test_cli_json(self):
        V = self.V
        with env(self.wd), cwd(self.other), contextlib.redirect_stdout(io.StringIO()), contextlib.redirect_stderr(io.StringIO()), \
             mock.patch.object(V, "fetch_contract", lambda refresh=True, verbose=True: ({"B": {}}, "mock")), \
             mock.patch.object(V, "inspect_h5ad", lambda f: {}), mock.patch.object(V, "gate", lambda info, b, *a: {"status": "PASS"}), \
             mock.patch.object(V, "table", lambda rows: ""), mock.patch.object(V, "sweep", lambda index: ([], [])), mock.patch.object(V, "AR", self.far):
            V.main(["f.h5ad", "--board", "B", "--json", "rows.json", "--no-fetch"])
            V.main(["--sweep", "--no-fetch"])
        self.assertEqual(json.load(open(self.wd / "rows.json")), [{"status": "PASS"}]); self.assertFalse((self.other / "rows.json").exists())
        self.assertEqual(json.load(open(self.wd / "prelock_v15" / "format_gate_v15.json"))["contract_source"], "mock")
        self.assertFalse((self.far / "prelock_v15").exists())


class TestEvidence(TmpCase):
    def test_log_and_build_redirected(self):
        import evidence as E
        run = self.other
        (run / "decision_log.md").write_text("decisions\n"); (run / "prompt.md").write_text("prompt\n")
        with env(self.wd), cwd(run):
            E.log("probe", x=1)
            out = E.build("S1", ["prompt.md"])
        traj = self.wd / "logs" / "trajectory.jsonl"; self.assertTrue(traj.exists()); self.assertFalse((run / "logs").exists())
        self.assertEqual([json.loads(l)["event"] for l in traj.read_text().splitlines()], ["probe", "evidence_built"])
        self.assertEqual(out["trajectory"], str(self.wd / "evidence" / "trajectory_S1.tar.xz")); self.assertEqual(out["prompts"], str(self.wd / "evidence" / "prompts_S1.zip"))
        self.assertFalse((run / "evidence").exists()); self.assertFalse((run / "evidence_ledger.json").exists())
        with tarfile.open(out["trajectory"]) as tf:
            self.assertEqual(sorted(tf.getnames()), ["decision_log.md", "logs/trajectory.jsonl"])     # archive names unchanged
            self.assertIn(b'"probe"', tf.extractfile("logs/trajectory.jsonl").read())                  # the trajectory actually written
        with zipfile.ZipFile(out["prompts"]) as z: self.assertEqual(z.namelist(), ["prompt.md"])
        led = json.load(open(self.wd / "evidence_ledger.json")); self.assertEqual(led["bundles"][0]["sub_id"], "S1")
        with env(self.wd), cwd(run): E.build("S2", ["prompt.md"])
        self.assertEqual([b["sub_id"] for b in json.load(open(self.wd / "evidence_ledger.json"))["bundles"]], ["S1", "S2"])   # ledger read back from work dir
    def test_ledger_read_through_from_cwd(self):
        import evidence as E
        run = self.other; (run / "evidence_ledger.json").write_text(json.dumps({"bundles": [{"sub_id": "OLD"}], "total_bytes": 10})); (run / "p.md").write_text("p")
        with env(self.wd), cwd(run): E.build("N", ["p.md"])
        self.assertEqual([b["sub_id"] for b in json.load(open(self.wd / "evidence_ledger.json"))["bundles"]], ["OLD", "N"])
        self.assertEqual(json.load(open(run / "evidence_ledger.json"))["bundles"], [{"sub_id": "OLD"}])   # original untouched
    def test_unset_is_cwd_relative(self):
        import evidence as E
        run = self.other; (run / "p.md").write_text("p")
        with env(None), cwd(run):
            E.log("x"); out = E.build("U", ["p.md"])
        self.assertEqual(out["trajectory"], "evidence/trajectory_U.tar.xz"); self.assertTrue((run / "logs" / "trajectory.jsonl").exists())
        self.assertTrue((run / "evidence_ledger.json").exists())
        with tarfile.open(run / out["trajectory"]) as tf: self.assertEqual(tf.getnames(), ["logs/trajectory.jsonl"])


# ================================================================================================ AR untouched (runs last: classes load alphabetically)
class Z_ARUntouched(unittest.TestCase):
    def test_nothing_created_or_modified_under_AR(self):
        skip = {str(AR / ".venv"), str(AR / ".secrets")}; hits = []
        for root, dirs, files in os.walk(AR):
            dirs[:] = [d for d in dirs if os.path.join(root, d) not in skip]
            for n in dirs + files:
                p = os.path.join(root, n)
                try: st = os.lstat(p)
                except FileNotFoundError: continue
                if st.st_mtime > T_START or (not os.path.isdir(p) and st.st_ctime > T_START and st.st_mtime > T_START - 1): hits.append(p)
            if os.lstat(root).st_mtime > T_START and root not in hits: hits.append(root)
        self.assertEqual(hits, [], "created/modified under AR during the test run")


def setUpModule():   # inside the runner's warnings context: keep the output readable
    import warnings; warnings.simplefilter("ignore", ResourceWarning); warnings.filterwarnings("ignore", message=".*infer_string.*")


def tearDownModule():
    import shutil; shutil.rmtree(_NUMBA_TMP, ignore_errors=True)


if __name__ == "__main__":
    unittest.main()
