"""workdir -- single switch for every write location of harness_v18.

VEC_WORK_DIR unset/empty -> every function returns its argument unchanged (behaviour identical to harness_v16).
VEC_WORK_DIR=/some/dir   -> writes that would land under AR (agent_run/) or at a relative path land under /some/dir
                            with the same relative layout (AR/cache_v15/scores/x.json -> /some/dir/cache_v15/scores/x.json).
                            Absolute paths outside AR (explicit --out/--json given by the caller) are left alone.
The variable is read at call time, never cached at import.
"""
from __future__ import annotations
import os
from pathlib import Path
ENV = "VEC_WORK_DIR"
AR = Path(__file__).resolve().parent.parent

def work_root():
    v = os.environ.get(ENV, "").strip()
    return Path(v).expanduser().resolve() if v else None

def active(): return work_root() is not None

def out(path):
    """Where a WRITE to `path` must go. Returns the same type it was given (str -> str, Path -> Path)."""
    w = work_root()
    if w is None: return path
    p = Path(path)
    if not p.is_absolute(): q = w / p
    else:
        r = p.resolve()
        try: r.relative_to(w); return path          # already inside the work dir: unchanged (idempotent; matters if w lies under AR)
        except ValueError: pass
        try: q = w / r.relative_to(AR)
        except ValueError: return path
    return str(q) if isinstance(path, str) else q

def mkparent(path):
    """out(path), after creating its parent directory -- but only when VEC_WORK_DIR is set (the mirrored directory may not exist yet).
    Unset -> returns `path` itself and creates nothing."""
    q = out(path)
    if q is not path: Path(q).parent.mkdir(parents=True, exist_ok=True)
    return q

def cached(path):
    """Where to READ a read-through cache entry: the work-dir copy if it exists, else the original if it exists, else the work-dir path."""
    w = out(path)
    if w is path: return path
    return w if os.path.exists(w) else (path if os.path.exists(path) else w)

def numba_cache_dir():
    """Value for NUMBA_CACHE_DIR: AR/.numba, redirected when VEC_WORK_DIR is set."""
    return str(out(AR / ".numba"))
