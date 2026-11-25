"""evidence_check -- pre-upload check of ONE Agent-track submission's evidence set (pure stdlib, no side effects on import).

Challenge Rules (Agent track): a submission is held unscored until at least two KINDS of evidence are attached, one of them the
trajectory; evidence limit 200 MiB per file and 2 GiB per submission.

Kinds are inferred from the file NAME only (evidence_kind): name starts with "trajectory" / "prompts" / "harness" -> that kind;
otherwise name contains "supplement" -> "supplement"; otherwise "other".  Judgement calls (we cannot see the website's kind list):
  - every one of the five kinds counts toward the two-kinds minimum, "supplement" and "other" included;
  - two files of the same kind count as one kind;
  - only files that exist and are non-empty contribute a kind (a missing or 0-byte file is an error and is not evidence);
  - limits are inclusive: exactly 200 MiB per file and exactly 2 GiB in total pass.
"""
from __future__ import annotations
import os
PER_FILE_MAX = 200 * 2**20
PER_SUBMISSION_MAX = 2 * 2**30
MIN_KINDS = 2
REQUIRED_KIND = "trajectory"
KINDS = ("trajectory", "prompts", "harness", "supplement", "other")

class EvidenceError(ValueError): pass

def evidence_kind(path):
    n = os.path.basename(str(path)).lower()
    for k in ("trajectory", "prompts", "harness"):
        if n.startswith(k): return k
    return "supplement" if "supplement" in n else "other"

def file_size(path): return os.path.getsize(path)

def check_evidence(paths, sizes=None):
    """Check one submission's evidence set. `sizes` = optional {path: bytes} override of the on-disk size (keys str or Path; the file must still exist).
    Returns dict(ok, errors, kinds, files=[{file, kind, bytes}], total_bytes); all errors are collected, none stops the check."""
    sizes = {str(k): v for k, v in (sizes or {}).items()}; errors, files, kinds, total = [], [], set(), 0
    for p in paths:
        k = evidence_kind(p)
        if not os.path.isfile(p): errors.append(f"missing evidence file: {p}"); continue
        b = sizes[str(p)] if str(p) in sizes else file_size(p)
        files.append(dict(file=str(p), kind=k, bytes=b)); total += b
        if b == 0: errors.append(f"empty (0-byte) evidence file: {p}"); continue
        if b > PER_FILE_MAX: errors.append(f"evidence file over the 200 MiB per-file limit: {p} ({b} bytes > {PER_FILE_MAX})")
        kinds.add(k)
    if len(kinds) < MIN_KINDS: errors.append(f"fewer than {MIN_KINDS} distinct evidence kinds: {sorted(kinds)}")
    if REQUIRED_KIND not in kinds: errors.append(f"no {REQUIRED_KIND} evidence (the Rules require the trajectory)")
    if total > PER_SUBMISSION_MAX: errors.append(f"evidence total over the 2 GiB per-submission limit: {total} bytes > {PER_SUBMISSION_MAX}")
    return dict(ok=not errors, errors=errors, kinds=sorted(kinds), files=files, total_bytes=total)

def require_evidence(paths, sizes=None, label=""):
    """check_evidence, raising EvidenceError (a ValueError) with every error joined when the set is not ok."""
    r = check_evidence(paths, sizes)
    if not r["ok"]: raise EvidenceError((f"{label}: " if label else "") + "evidence check FAILED: " + "; ".join(r["errors"]))
    return r
