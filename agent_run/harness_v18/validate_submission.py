"""validate_submission -- contract-driven format gate for Virtual Embryo Challenge .h5ad submissions (harness_v15).

Contract source: GET https://virtualembryo.ai/challenge/panels/index.json (a GET only; never a POST). The live
copy is snapshotted to AR/docs_p3/index_<date>.json (a differing same-day copy gets a time suffix) and wins over
older snapshots; if the fetch fails the newest snapshot on disk is used and the result is flagged
`contract_source = snapshot`.

Checks per board (all from the contract; nothing is assumed):
  cells        min_cells <= n_obs <= max_cells                                   FAIL
  genes        var_names == the board's gene list, same order (allow_reorder=False);
               the list is resolved by `genes_sha256` (= first 16 hex of sha256('\\n'.join(genes))) among
               AR/docs/*.genes.txt and AR/docs_p3/*.genes.txt -- if no file on disk carries that sha the gate
               reports 'panel file missing' (status BLOCKED) rather than assuming a list                FAIL/BLOCKED
  X            2-D, finite, non-negative                                         FAIL;  dtype != float32  WARN
  rowsum       T1 only: median expm1(X).sum(1) within 5 % of 1e4                 WARN
  coords       obsm[k] for every k in obsm_required (spatial_3D): shape (n_obs, >=3), finite     FAIL
  obs          every column in obs_required present                               FAIL
Status: PASS | WARN | FAIL | BLOCKED.

CLI:
  python validate_submission.py --refresh                        (fetch + snapshot the live contract)
  python validate_submission.py FILE [FILE ...] --board T1:val   (gate files against one board)
  python validate_submission.py --sweep                           (all files under AR/submissions*, out_v14,
                                                                   uploads_ready vs their val board AND the
                                                                   matching test board; prints two tables and
                                                                   writes AR/prelock_v15/format_gate_v15.json)
Board inference for --sweep: n_genes 32285 -> T1; 498/497 -> T2 embryo; 500 -> T2 heart (HI*/interp ->
val_interp, HX*/extrap -> val_extrap) or T3 (submissions_t3*, T3_* names) -- the inferred board is printed.
"""
from __future__ import annotations
import argparse, datetime, glob, hashlib, json, os, sys
from pathlib import Path
import numpy as np
import h5py

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path: sys.path.append(str(HERE))
import workdir as W   # noqa: E402  (VEC_WORK_DIR write redirection; identity when unset)
AR = HERE.parent
DOCS, DOCS_P3 = AR / "docs", AR / "docs_p3"
INDEX_URL = "https://virtualembryo.ai/challenge/panels/index.json"
PANEL_DIRS = [DOCS, DOCS_P3]
ROWSUM_TARGET, ROWSUM_TOL = 1e4, 0.05


# ---------------------------------------------------------------------------------------------- contract
def genes_sha16(genes):
    return hashlib.sha256("\n".join(map(str, genes)).encode()).hexdigest()[:16]


def read_genes(path):
    return [l for l in open(path, encoding="utf-8").read().split("\n") if l != ""]


def fetch_contract(refresh=True, verbose=True):
    """Return (index_dict, source_description). GET only."""
    snaps = sorted(set(DOCS_P3.glob("index_*.json")) | set(W.out(DOCS_P3).glob("index_*.json")), key=lambda p: (p.name, p.parent == W.out(DOCS_P3)))   # AR/docs_p3 + work-dir snapshots, newest name last
    live = None; err = None
    if refresh:
        try:
            import requests
            r = requests.get(INDEX_URL, timeout=30)
            if r.status_code == 200:
                live = r.json(); raw = r.content
            else:
                err = f"HTTP {r.status_code}"
        except Exception as e:  # network / sandbox
            err = f"{type(e).__name__}: {e}"
    if live is not None:
        today = datetime.date.today().isoformat()
        target = DOCS_P3 / f"index_{today}.json"
        if W.cached(target).exists():
            prev = json.load(open(W.cached(target))); target = W.cached(target)
            if prev != live:
                target = W.mkparent(DOCS_P3 / f"index_{today}T{datetime.datetime.now().strftime('%H%M')}.json")
                target.write_bytes(raw)
                if verbose: print(f"[contract] live index DIFFERS from {DOCS_P3/('index_'+today+'.json')}; saved {target.name}", file=sys.stderr)
            elif verbose:
                print(f"[contract] live index identical to snapshot {target.name}", file=sys.stderr)
        else:
            target = W.out(target); target.parent.mkdir(parents=True, exist_ok=True); target.write_bytes(raw)
            if verbose: print(f"[contract] snapshot saved {target.name}", file=sys.stderr)
        return live, f"live ({INDEX_URL}) == {target.name}"
    if not snaps:
        raise RuntimeError(f"no live contract ({err}) and no snapshot under {DOCS_P3}")
    if verbose: print(f"[contract] live fetch failed ({err}); using snapshot {snaps[-1].name}", file=sys.stderr)
    return json.load(open(snaps[-1])), f"snapshot {snaps[-1].name} (live fetch failed: {err})"


def resolve_panel(board):
    """Find a gene list on disk whose sha16 equals the board's genes_sha256. Returns (genes, path) or (None, None)."""
    want = board["genes_sha256"]
    for d in PANEL_DIRS:
        for p in sorted(d.glob("*.genes.txt")):
            g = read_genes(p)
            if genes_sha16(g) == want:
                return g, p
    return None, None


# ---------------------------------------------------------------------------------------------- h5ad inspection
def _read_X(f):
    X = f["X"]
    if isinstance(X, h5py.Group):
        enc = X.attrs.get("encoding-type", b"")
        enc = enc.decode() if isinstance(enc, bytes) else str(enc)
        shape = tuple(int(s) for s in X.attrs["shape"])
        data = X["data"][...]; indptr = X["indptr"][...]
        return {"storage": enc, "shape": shape, "dtype": str(data.dtype), "data": data, "indptr": indptr, "indices": X["indices"][...]}
    arr = X[...]
    return {"storage": "dense", "shape": tuple(int(s) for s in arr.shape), "dtype": str(arr.dtype), "dense": arr}


def _read_strings(f, key):
    """Read var_names / obs index from an h5ad (anndata >= 0.8 layout)."""
    try:
        from anndata.io import read_elem
    except ImportError:  # older anndata
        from anndata.experimental import read_elem
    g = f[key]
    idx = g.attrs.get("_index", "_index"); idx = idx.decode() if isinstance(idx, bytes) else idx
    v = read_elem(g[idx])                      # handles plain string arrays and categorical (codes+categories) groups
    return [str(x) for x in np.asarray(v)]


def inspect_h5ad(path):
    with h5py.File(path, "r") as f:
        info = {"path": str(path), "bytes": os.path.getsize(path)}
        genes = _read_strings(f, "var"); info["var_names"] = genes; info["n_genes"] = len(genes)
        info["n_obs"] = len(_read_strings(f, "obs"))
        info["obs_cols"] = [k for k in f["obs"].keys() if not k.startswith("_")]
        X = _read_X(f); info["X_storage"], info["X_shape"], info["X_dtype"] = X["storage"], X["shape"], X["dtype"]
        if "dense" in X:
            D = X["dense"]; info["X_ndim"] = D.ndim
            vals = D.ravel()
        else:
            info["X_ndim"] = len(X["shape"]); vals = X["data"]
        info["X_finite"] = bool(np.isfinite(vals).all()); info["X_min"] = float(vals.min()) if vals.size else 0.0
        info["X_max"] = float(vals.max()) if vals.size else 0.0
        # row sums of expm1 (per cell)
        if "dense" in X and X["dense"].ndim == 2:
            rs = np.expm1(np.clip(X["dense"].astype(np.float64), 0, 50)).sum(1)
        elif X["storage"] == "csr_matrix":
            e = np.expm1(np.clip(X["data"].astype(np.float64), 0, 50)); rs = np.add.reduceat(e, X["indptr"][:-1]) if len(e) else np.zeros(X["shape"][0])
            rs[np.diff(X["indptr"]) == 0] = 0.0
        elif X["storage"] == "csc_matrix":
            import scipy.sparse as sp
            M = sp.csc_matrix((X["data"], X["indices"], X["indptr"]), shape=X["shape"]).tocsr()
            M.data = np.expm1(np.clip(M.data.astype(np.float64), 0, 50))
            rs = np.asarray(M.sum(1)).ravel()
        else:
            rs = np.array([np.nan])
        info["rowsum_median"] = float(np.median(rs)); info["rowsum_min"] = float(np.min(rs)); info["rowsum_max"] = float(np.max(rs))
        info["obsm"] = {}
        if "obsm" in f:
            for k in f["obsm"].keys():
                a = f["obsm"][k]
                if isinstance(a, h5py.Dataset):
                    arr = a[...]; info["obsm"][k] = {"shape": tuple(int(s) for s in arr.shape), "dtype": str(arr.dtype),
                                                     "finite": bool(np.isfinite(arr).all()) if arr.dtype.kind == "f" else True}
                else:
                    info["obsm"][k] = {"shape": None, "dtype": "group", "finite": None}
    return info


# ---------------------------------------------------------------------------------------------- gate
# E2 (29-30 Oct 2026): the live scorer rejected a 34,641-cell heart file ("This board accepts 500 to 25,179") although the contract
# says 1,000-34,641. The scorer's real limits are applied as a second gate and a WARN is raised whenever the two disagree.
SCORER_CAPS = {"T2:heart:test_extrap": (500, 25179)}

def gate(info, board, panel=None):
    """Apply one board contract to one inspected file. Returns dict with status and reasons."""
    fails, warns, notes = [], [], []
    genes, panel_path = panel if panel is not None else resolve_panel(board)
    n = info["n_obs"]
    if not (board["min_cells"] <= n <= board["max_cells"]):
        fails.append(f"cells {n} outside [{board['min_cells']}, {board['max_cells']}]")
    if board["key"] in SCORER_CAPS:
        lo_s, hi_s = SCORER_CAPS[board["key"]]
        if (lo_s, hi_s) != (board["min_cells"], board["max_cells"]):
            warns.append(f"contract cells [{board['min_cells']}, {board['max_cells']}] differ from the scorer's real limits [{lo_s}, {hi_s}] (observed rejection 29 Oct)")
        if not (lo_s <= n <= hi_s): fails.append(f"cells {n} outside the scorer's real limits [{lo_s}, {hi_s}]")
    if genes is None:
        status_genes = "panel file missing"
        fails.append(f"panel file missing: no *.genes.txt on disk with sha {board['genes_sha256']} ({board['genes_file']})")
    else:
        if info["var_names"] == genes: status_genes = f"match ({len(genes)} genes, sha {board['genes_sha256']}, {panel_path.name})"
        else:
            same_set = set(info["var_names"]) == set(genes) and len(info["var_names"]) == len(genes)
            status_genes = "same set, different order (allow_reorder=False -> FAIL)" if same_set else f"mismatch (file {info['n_genes']} genes vs panel {len(genes)})"
            fails.append("genes: " + status_genes)
    if info["X_ndim"] != 2: fails.append(f"X ndim {info['X_ndim']} != 2")
    if not info["X_finite"]: fails.append("X contains NaN/inf")
    if info["X_min"] < 0: fails.append(f"X has negative values (min {info['X_min']:.4g})")
    if info["X_dtype"] != "float32": warns.append(f"X dtype {info['X_dtype']} (veckit casts to float32; contract says float32)")
    if board["task"] == "T1":
        dev = abs(info["rowsum_median"] / ROWSUM_TARGET - 1)
        if not np.isfinite(dev) or dev > ROWSUM_TOL:
            warns.append(f"expm1 row-sum median {info['rowsum_median']:.1f} deviates {100*dev:.1f}% from 1e4 (warn only)")
    for k in board.get("obsm_required", []):
        if k not in info["obsm"]: fails.append(f"obsm['{k}'] missing")
        else:
            sh = info["obsm"][k]["shape"]
            if sh is None or len(sh) != 2 or sh[0] != n or sh[1] < 3: fails.append(f"obsm['{k}'] shape {sh} != ({n}, >=3)")
            elif not info["obsm"][k]["finite"]: fails.append(f"obsm['{k}'] contains NaN/inf")
    for c in board.get("obs_required", []):
        if c not in info["obs_cols"]: fails.append(f"obs['{c}'] missing")
    if genes is None: status = "BLOCKED"
    elif fails: status = "FAIL"
    elif warns: status = "WARN"
    else: status = "PASS"
    return {"file": info["path"], "board": board["key"], "status": status, "n_cells": n,
            "cells_range": f"[{board['min_cells']}, {board['max_cells']}]", "genes": status_genes,
            "X": f"{info['X_storage']} {info['X_dtype']} finite={info['X_finite']} min={info['X_min']:.3g}",
            "rowsum_median": round(info["rowsum_median"], 1), "coords": ", ".join(f"{k}{v['shape']}" for k, v in info["obsm"].items() if k in board.get("obsm_required", [])) or "-",
            "fails": fails, "warns": warns}


# ---------------------------------------------------------------------------------------------- sweep
def infer_board(path, info, index):
    p = str(path); name = os.path.basename(p)
    ng = info["n_genes"]
    if ng == 32285: return "T1:val", "T1:test"
    if ng in (498, 497): return "T2:embryo:val_interp", "T2:embryo:test_interp"
    if ng == 500:
        if "submissions_t3" in p or name.startswith("T3_") or name.startswith("G"): return "T3:gata4", "T3:bcatenin"
        if name.startswith("HI") or "interp" in name: return "T2:heart:val_interp", "T2:heart:test_extrap"
        return "T2:heart:val_extrap", "T2:heart:test_extrap"
    return None, None


def sweep(index, verbose=True):
    files = []
    for pat in ("submissions*/*.h5ad", "out_v14/*.h5ad", "uploads_ready/*.h5ad"):
        files += sorted(glob.glob(str(AR / pat)))
    panels = {k: resolve_panel(b) for k, b in index.items()}
    rows_val, rows_test = [], []
    for f in files:
        info = inspect_h5ad(f)
        bv, bt = infer_board(f, info, index)
        if bv is None:
            rows_val.append({"file": f, "board": "?", "status": "FAIL", "fails": [f"cannot infer board: {info['n_genes']} genes"], "warns": [], "n_cells": info["n_obs"]}); continue
        rows_val.append(gate(info, index[bv], panels[bv]))
        rows_test.append(gate(info, index[bt], panels[bt]))
        if verbose: print(f"[gate] {os.path.relpath(f, AR):45s} {bv:22s} {rows_val[-1]['status']:7s} | {bt:22s} {rows_test[-1]['status']}", file=sys.stderr)
    return rows_val, rows_test


def table(rows):
    hdr = "| file | board | status | cells (range) | genes | X | rowsum med | coords | reasons |\n|---|---|---|---|---|---|---|---|---|\n"
    out = hdr
    for r in rows:
        reasons = "; ".join(r.get("fails", []) + r.get("warns", [])) or "-"
        out += f"| {os.path.relpath(r['file'], AR)} | {r['board']} | {r['status']} | {r['n_cells']} {r.get('cells_range','')} | {r.get('genes','')} | {r.get('X','')} | {r.get('rowsum_median','')} | {r.get('coords','')} | {reasons} |\n"
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("files", nargs="*"); ap.add_argument("--board"); ap.add_argument("--sweep", action="store_true")
    ap.add_argument("--refresh", action="store_true", help="fetch the live contract (default: also tries)")
    ap.add_argument("--no-fetch", action="store_true"); ap.add_argument("--json")
    args = ap.parse_args(argv)
    index, src = fetch_contract(refresh=not args.no_fetch)
    print(f"[contract] source: {src}", file=sys.stderr)
    if args.sweep:
        rv, rt = sweep(index)
        print("\n### Against the val boards\n" + table(rv)); print("\n### Against the matching test-board contracts\n" + table(rt))
        out = W.out(args.json or str(AR / "prelock_v15" / "format_gate_v15.json"))
        Path(out).parent.mkdir(parents=True, exist_ok=True)
        json.dump({"contract_source": src, "generated": datetime.datetime.now().isoformat(), "val": rv, "test": rt}, open(out, "w"), indent=1)
        print(f"[gate] wrote {out}", file=sys.stderr); return
    if args.files:
        if not args.board: ap.error("--board required with explicit files")
        rows = [gate(inspect_h5ad(f), index[args.board]) for f in args.files]
        print(table(rows))
        if args.json: json.dump(rows, open(W.mkparent(args.json), "w"), indent=1)
        return
    if args.refresh: return
    ap.print_help()


if __name__ == "__main__":
    main()
