
"""Fresh-process review-packet collector: re-runs the board's build under a file-open audit hook, records every path opened
(outside the Python installation), re-hashes the output, and collects obs/uns/coords/gene facts for the reviewer."""
import sys, os, json, hashlib, re, datetime
AR = "/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run"; H = f"{AR}/harness_v17"
board_key = sys.argv[1]
opened = set()
def hook(event, args):
    if event == "open":
        p = str(args[0])
        if p.startswith("/") and "site-packages" not in p and "/conda/" not in p and "/lib/python" not in p and "/.numba" not in p and "/__pycache__/" not in p and not p.startswith("/dev") and not p.startswith("/private") and not p.startswith("/System") and not p.startswith("/Library") and not p.startswith("/etc") and not p.startswith("/usr") and "/.cache/" not in p and "/.matplotlib" not in p and "/.config/" not in p:
            opened.add(p)
sys.addaudithook(hook)
import h5py
_orig_init = h5py.File.__init__
def _traced_init(self, name, *a, **kw):
    try: opened.add(os.path.abspath(str(name if isinstance(name, (str, bytes, os.PathLike)) else getattr(name, "name", name))))
    except Exception: pass
    return _orig_init(self, name, *a, **kw)
h5py.File.__init__ = _traced_init
import runpy
# run the build script in-process so the audit hook sees its opens (it writes the file again -> same bytes)
runpy.run_path(f"{AR}/logs_v17/scripts/build_{board_key}.py", run_name="__main__")
import numpy as np, scipy.sparse as sp, anndata as ad
od = {"T1":"T1_test","T2_heart":"T2_heart_test_extrap","T2_embryo":"T2_embryo_test_interp","T3":"T3_bcatenin"}[board_key]
rec = json.load(open(f"{AR}/out_v17/{od}/build_record.json")); rec_frozen_path = rec["frozen_path"]
out_path = f"{AR}/{rec['file']}"
man = json.load(open(f"{H}/INPUT_MANIFEST_v17.json"))["files"]
man_abs = {os.path.normpath(os.path.join(AR, k)) for k in man}
COMPARISON_ONLY = {f"{AR}/runB/FINAL_FILES_frozen_2026-10-30.json"}  # opened by finish() AFTER write_h5ad for the sha comparison; not a generator input
compare_opened = sorted(p for p in opened if p in COMPARISON_ONLY or p.startswith(f"{AR}/{os.path.dirname(rec_frozen_path)}"))
inputs = sorted(p for p in opened if not p.startswith(f"{AR}/out_v17") and not p.startswith(f"{AR}/logs_v17") and not p.startswith(f"{H}/") and p not in COMPARISON_ONLY)
in_manifest = {p: (os.path.normpath(p) in man_abs) for p in inputs}
code_files = sorted(p for p in opened if p.startswith(f"{H}/") and p.endswith(".py"))
a = ad.read_h5ad(out_path)
X = a.X.toarray() if sp.issparse(a.X) else np.asarray(a.X)
genes = list(map(str, a.var_names)); gsha = hashlib.sha256("\n".join(genes).encode()).hexdigest()[:16]
obs_summary = {c: {"dtype": str(a.obs[c].dtype), "n_unique": int(a.obs[c].nunique()), "examples": [str(v) for v in a.obs[c].unique()[:8]]} for c in a.obs.columns}
coords = {}
for k in a.obsm.keys():
    C = np.asarray(a.obsm[k], float); coords[k] = {"shape": list(C.shape), "finite": bool(np.isfinite(C).all()), "min": C.min(0).tolist(), "max": C.max(0).tolist()}
# scan obs/uns/var text for identifying strings
blob = json.dumps(dict(a.uns), default=str) + " ".join(a.obs.columns) + " ".join(map(str, a.var.columns)) + " ".join(str(v) for c in a.obs.columns for v in a.obs[c].unique()[:50])
ident_hits = re.findall(r"(?i)second heart field|keerthi|harikrishnan|ucsd|team|@|score|skill|headline|rank", blob)
packet = {"utc": datetime.datetime.now(datetime.timezone.utc).isoformat(), "board": rec["board"], "id": rec["id"], "file": rec["file"], "sha256_this_run": rec["sha256"],
          "sha256_rerun_in_review": hashlib.sha256(open(out_path,"rb").read()).hexdigest(), "frozen_sha256": rec["frozen_sha256"], "frozen_path": rec["frozen_path"], "verdict": rec["verdict"],
          "n_obs": int(a.n_obs), "n_vars": int(a.n_vars), "genes_sha16": gsha, "X": {"dtype": str(X.dtype), "finite": bool(np.isfinite(X).all()), "min": float(X.min()), "max": float(X.max()), "median_expm1_rowsum": float(np.median(np.expm1(X).sum(1)))},
          "obs": obs_summary, "obs_index_examples": [str(i) for i in a.obs.index[:3]], "uns": json.loads(json.dumps(dict(a.uns), default=str)), "obsm": coords, "var_columns": list(map(str, a.var.columns)),
          "identifying_text_hits": ident_hits, "data_inputs_opened": in_manifest, "all_inputs_in_manifest": all(in_manifest.values()), "harness_code_opened": [os.path.relpath(p, AR) for p in code_files],
          "n_opened_total": len(opened), "comparison_only_opened_post_build": compare_opened}
json.dump(packet, open(f"{AR}/logs_v17/review_packet_{board_key}.json", "w"), indent=1)
print(json.dumps({k: packet[k] for k in ("board","sha256_this_run","sha256_rerun_in_review","all_inputs_in_manifest","genes_sha16","identifying_text_hits")}))
print("\n".join(f"  {p} manifest={m}" for p, m in in_manifest.items()))
