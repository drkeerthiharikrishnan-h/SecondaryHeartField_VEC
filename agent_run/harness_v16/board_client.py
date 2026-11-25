"""Board client (harness_v16) -- documented endpoints only, https://kg.virtualembryo.ai. Key read inside Python from
AR/.secrets/vec_api_key or env VE_CHALLENGE_API_KEY; sent only to this host; never printed or logged.
P3 rules: 2 official submissions per board for the whole phase; format_only=True spends nothing and returns the board
the file WOULD be scored on (read `bundle_key`) -- always do that before a real POST and abort if it is not the intended board."""
from __future__ import annotations
import os, time, json, hashlib, requests
from pathlib import Path
BASE = "https://kg.virtualembryo.ai"; PUBLIC = "https://api.virtualembryo.ai"
KEYFILE = Path(__file__).resolve().parents[1] / ".secrets" / "vec_api_key"
def _key():
    k = os.environ.get("VE_CHALLENGE_API_KEY") or (KEYFILE.read_text().strip() if KEYFILE.exists() else "")
    if not k: raise RuntimeError("no API key")
    return k
def _h(extra=None):
    h = {"Authorization": f"Bearer {_key()}"}; h.update(extra or {}); return h
def _req(method, path, retries=5, base=BASE, **kw):
    for i in range(retries):
        try: r = requests.request(method, base + path, timeout=600, **kw)
        except requests.RequestException:
            if i == retries - 1: raise
            time.sleep(10 * 2 ** i); continue
        if r.status_code >= 500 and i < retries - 1: time.sleep(10 * 2 ** i); continue
        return r
    return r
def _safe(r):
    try: return r.json()
    except Exception: return {"text": r.text[:500]}
def sha256(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for b in iter(lambda: f.read(1 << 24), b""): h.update(b)
    return h.hexdigest()
def phase():   return _safe(_req("GET", "/challenge/phase"))
def overall(): return _safe(_req("GET", "/challenge/overall", base=PUBLIC))
def me():      r = _req("GET", "/challenge/me", headers=_h()); return r.status_code, _safe(r)
def quota():   r = _req("GET", "/challenge/integration/quota", headers=_h()); return r.status_code, _safe(r)
def submit(path, task, identity, setting=None, mode=None, target=None, format_only=False, confirm_final=False):
    """identity = dict(model, architecture, agent_framework, agent_model) copied verbatim from run_config.board_identity.
    P3 (E1, 29-30 Oct 2026): T2 needs BOTH setting (heart|embryo) AND mode (extrap|interp); T3 needs target (bcatenin);
    a real P3 POST needs confirm_final=True (sent as 'true'); format_only probes never spend quota and return bundle_key."""
    data = {"task": task, "model": identity.get("model", ""), "architecture": identity.get("architecture", ""),
            "agent_framework": identity.get("agent_framework", ""), "agent_model": identity.get("agent_model", "")}
    if setting: data["setting"] = setting
    if mode: data["mode"] = mode
    if target: data["target"] = target
    if format_only: data["format_only"] = "true"
    elif confirm_final: data["confirm_final"] = "true"
    extra = {} if format_only else {"Idempotency-Key": sha256(path)}
    with open(path, "rb") as f:
        r = _req("POST", "/challenge/submissions", headers=_h(extra), data=data, files={"file": (Path(path).name, f, "application/octet-stream")})
    return r.status_code, _safe(r)
def probe(path, task, identity, setting=None, mode=None, target=None, expect_board=None):
    """Free format_only probe. Returns (ok, bundle_key, response). ok is False when the server reports problems or the
    bundle_key differs from expect_board (never POST for real after a failed probe)."""
    sc, d = submit(path, task, identity, setting=setting, mode=mode, target=target, format_only=True)
    key = d.get("bundle_key") if isinstance(d, dict) else None
    ok = sc == 200 and isinstance(d, dict) and d.get("ok", False) and not d.get("problems") and (expect_board is None or key == expect_board)
    return ok, key, d
def evidence(sub_id, kind, path, note=None):
    data = {"kind": kind}
    if note: data["note"] = note
    with open(path, "rb") as f:
        r = _req("POST", f"/challenge/teams/evidence/{sub_id}", headers=_h(), data=data, files={"file": (Path(path).name, f, "application/octet-stream")})
    return r.status_code, _safe(r)
def detail(sub_id): r = _req("GET", f"/challenge/submissions/{sub_id}", headers=_h()); return r.status_code, _safe(r)
def list_submissions(): r = _req("GET", "/challenge/submissions", headers=_h()); return r.status_code, _safe(r)
def poll(sub_id, timeout=3600, every=60):
    """Poll until scored / rejected / failed. A rejected record carries reject_reason (e.g. the heart cell cap); it spends nothing."""
    t0 = time.time()
    while time.time() - t0 < timeout:
        sc, d = detail(sub_id)
        if sc == 200 and d.get("status") in ("scored", "rejected", "failed"):
            if d.get("status") == "rejected": d.setdefault("reject_reason", d.get("detail") or d.get("note"))
            return d
        time.sleep(every)
    return {"status": "timeout", "id": sub_id}
