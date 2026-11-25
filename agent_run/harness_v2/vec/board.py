"""Virtual Embryo Challenge board client (documented endpoints only, https://kg.virtualembryo.ai).

The API key is read from $VE_CHALLENGE_API_KEY or agent_run/.secrets/vec_api_key. It is never printed,
logged or written anywhere, and it is sent only to the challenge API host.
"""
from __future__ import annotations

import os
import time
from pathlib import Path

import requests

BASE = "https://kg.virtualembryo.ai"
KEYFILE = Path(__file__).resolve().parents[2] / ".secrets" / "vec_api_key"


def _key() -> str:
    k = os.environ.get("VE_CHALLENGE_API_KEY") or (KEYFILE.read_text().strip() if KEYFILE.exists() else "")
    if not k:
        raise RuntimeError("no API key: set VE_CHALLENGE_API_KEY or write agent_run/.secrets/vec_api_key")
    return k


def has_key() -> bool:
    try:
        _key(); return True
    except RuntimeError:
        return False


def _h(extra=None):
    h = {"Authorization": f"Bearer {_key()}"}
    h.update(extra or {})
    return h


def _req(method, path, retries=5, **kw):
    for i in range(retries):
        try:
            r = requests.request(method, BASE + path, timeout=600, **kw)
        except requests.RequestException as e:
            if i == retries - 1: raise
            time.sleep(10 * 2 ** i); continue
        if r.status_code >= 500 and i < retries - 1:
            time.sleep(10 * 2 ** i); continue
        return r
    return r


def public(path):
    return _req("GET", path).json()


def me():
    r = _req("GET", "/challenge/me", headers=_h()); return r.status_code, _safe(r)


def team():
    r = _req("GET", "/challenge/teams/me", headers=_h()); return r.status_code, _safe(r)


def quota():
    r = _req("GET", "/challenge/integration/quota", headers=_h()); return r.status_code, _safe(r)


def submit(path, idem, model, architecture, framework, agent_model, format_only=False):
    data = {"task": "T1", "model": model, "architecture": architecture, "agent_framework": framework,
            "agent_model": agent_model}
    if format_only: data["format_only"] = "true"
    extra = {} if format_only else {"Idempotency-Key": idem}
    with open(path, "rb") as f:
        r = _req("POST", "/challenge/submissions", headers=_h(extra), data=data,
                 files={"file": (Path(path).name, f, "application/octet-stream")})
    return r.status_code, _safe(r)


def evidence(sub_id, kind, path, note=None):
    data = {"kind": kind}
    if note: data["note"] = note
    with open(path, "rb") as f:
        r = _req("POST", f"/challenge/teams/evidence/{sub_id}", headers=_h(), data=data,
                 files={"file": (Path(path).name, f, "application/octet-stream")})
    return r.status_code, _safe(r)


def detail(sub_id):
    r = _req("GET", f"/challenge/submissions/{sub_id}", headers=_h()); return r.status_code, _safe(r)


def list_submissions():
    r = _req("GET", "/challenge/submissions", headers=_h()); return r.status_code, _safe(r)


def poll(sub_id, timeout=3 * 3600, every=60):
    t0 = time.time()
    while True:
        code, d = detail(sub_id)
        st = d.get("status") if isinstance(d, dict) else None
        if st in ("scored", "rejected", "cancelled", "eligibility_review"):
            return d
        if time.time() - t0 > timeout:
            return d
        time.sleep(every)


def _safe(r):
    try:
        return r.json()
    except ValueError:
        return {"text": r.text[:500]}
