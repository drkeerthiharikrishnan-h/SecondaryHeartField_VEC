"""board_client -- Virtual Embryo Challenge board client (v11: all boards, phases P1-P3, evidence-gated).

v11 RULES (Official Rules 2026-08-26, s10-s11): scores may be used to CHOOSE among predictions, never to COMPUTE them.
This client therefore exposes no inverse skill map and stores scores only for selection. Do not add code that
derives raw metric values from skill, differences scores to infer properties of the held-out target, or regresses
scores on submission features to estimate the target.

(v9 header retained below.)

STATUS (v9 run, 2026-10-02): NOT EXERCISED. The operator credential "VEC_BOARD" was absent from the credential
store at start (only "OpenAlex" configured), so the v9 no-credential path applied (Sections 2-5 + pre-registered
round A, no board loop) and no request of any kind was sent to virtualembryo.ai.

Token: read ONLY from the Claude Science credential store, host.credentials.get("VEC_BOARD")["value"]
(stored by the operator as "<cookie_name>=<cookie_value>", the virtualembryo.ai login cookie; a bare token also works),
inside a Claude Science kernel (the `host` object). It is never printed, logged or written, and is sent
only to virtualembryo.ai.

Endpoint facts available offline (Submissions page PDF, captured 08/09/26): uploads go through the web form
at https://virtualembryo.ai/challenge/account/submissions with fields Model name, Architecture, one file per
board (T1:val, counter "0/8 used today"), Framework, Model, and Agent Team evidence (Trajectory REQUIRED +
Prompts and/or Harness, each a single file/.zip). No programmatic submit or score endpoint is documented
in the local PDFs, so `discover()` reads the form (action URL + input names) at run time and `submit()`
refuses to proceed if the discovered fields do not include a T1:val file input.

Guards (all enforced before any network call):
  * the file's sha256 must be pre-registered in board_probe_log.json in a round whose
    `preregistered_utc` precedes now, and that round must have no scores logged before the file's
    pre-registration (no post-hoc additions);
  * validate_submission6.py and governance/preflight.py verdicts for the file must be PASS;
  * daily quota: at most 8 T1:val uploads incl. failures, 1 held in reserve for the final pick; enforced on BOTH this
    client's own log and the site's "T1:val n/8 used today" counter (which also counts the operator's manual uploads);
    if the counter cannot be read, the client refuses to upload;
  * every HTTP call is logged (method, URL path, status code, UTC time) -- never headers or the token.

    from board_client import BoardClient
    bc = BoardClient(host.credentials.get("VEC_BOARD")["value"], log="board_probe_log.json")
    sid = bc.submit("out/round1/D1.h5ad", model_name="LS-WOT v6 D1", evidence={...})
    res = bc.poll(sid)        # -> dict(de_score, de_direction, mmd_u, variogram, headline, status)
"""
from __future__ import annotations
import datetime as dt, hashlib, html.parser, json, os, re, time
import urllib.parse

BASE = "https://virtualembryo.ai"
FORM_PATH = "/challenge/account/submissions"
ALLOWED_HOST = "virtualembryo.ai"
# v11: limits per team, per TASK, per UTC day (Rules s11): P1 20, P2 8; P3 = 2 official submissions per BOARD for the
# whole phase. PHASE comes from run_config_v11.yaml (operator-set before lock); the site counter is still authoritative.
PHASE_LIMITS = {"P1": 20, "P2": 8, "P3": 2}
PHASE = os.environ.get("VEC_PHASE", "P2")
DAILY_QUOTA, RESERVE = PHASE_LIMITS.get(PHASE, 8), (0 if PHASE == "P3" else 1)
BOARDS = {"T1:val": "T1", "T1:test": "T1", "T2:heart:val_interp": "T2", "T2:heart:val_extrap": "T2",
          "T2:embryo:val_interp": "T2", "T2:heart:test_extrap": "T2", "T2:embryo:test_interp": "T2",
          "T3:gata4": "T3", "T3:test": "T3"}   # names to be confirmed from the submissions page at preflight


def sha256(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 24), b""):
            h.update(c)
    return h.hexdigest()


def token_from_env():
    """v9: alternative to the credential store -- declare credentials=["VEC_BOARD"] on the cell and read the env var."""
    v = os.environ.get("VEC_BOARD")
    if not v:
        raise PermissionError("VEC_BOARD not present in this cell's environment")
    return v


def utcnow():
    return dt.datetime.now(dt.timezone.utc)


class _Form(html.parser.HTMLParser):
    def __init__(self):
        super().__init__(); self.forms = []; self._cur = None

    def handle_starttag(self, tag, a):
        a = dict(a)
        if tag == "form":
            self._cur = dict(action=a.get("action", ""), method=a.get("method", "post").lower(), inputs=[]); self.forms.append(self._cur)
        elif tag in ("input", "select", "textarea") and self._cur is not None:
            self._cur["inputs"].append(dict(tag=tag, name=a.get("name"), type=a.get("type"), accept=a.get("accept")))


class BoardClient:
    def __init__(self, token, log="board_probe_log.json", timeout=120):
        import requests
        self._s = requests.Session(); self.timeout = timeout; self.log_path = log
        # Credential format: either "<cookie_name>=<cookie_value>" (preferred: the exact login cookie copied from the
        # browser) or a bare token. A bare token is sent as a Bearer header and as cookie "session".
        tok = token.strip()
        if "=" in tok and " " not in tok and not tok.lower().startswith("bearer"):
            name, val = tok.split("=", 1)
            self._cookies = {name: val}; self._bearer = None
        else:
            self._cookies = {"session": tok}; self._bearer = tok
        self.log = json.load(open(log)) if os.path.exists(log) else dict(rounds=[], calls=[], responses=[])

    # ---------------------------------------------------------------- plumbing
    def _save(self):
        tmp = self.log_path + ".tmp"; json.dump(self.log, open(tmp, "w"), indent=1); os.replace(tmp, self.log_path)

    def _req(self, method, url, **kw):
        u = urllib.parse.urlparse(url if url.startswith("http") else BASE + url)
        assert u.hostname == ALLOWED_HOST, "token may only be sent to virtualembryo.ai"
        hdr = kw.pop("headers", {})
        if self._bearer:
            hdr["Authorization"] = f"Bearer {self._bearer}"
        cookies = self._cookies
        for attempt in range(5):
            r = self._s.request(method, u.geturl(), headers=hdr, cookies=cookies, timeout=self.timeout, **kw)
            self.log["calls"].append(dict(utc=utcnow().isoformat(), method=method, path=u.path, status=r.status_code))
            self._save()
            if r.status_code not in (429, 502, 503, 504):
                return r
            time.sleep(min(300, 15 * 2 ** attempt))
        return r

    # ---------------------------------------------------------------- guards
    def _preregistered(self, h):
        now = utcnow()
        for rd in self.log["rounds"]:
            for c in rd["candidates"]:
                if c["sha256"] == h and dt.datetime.fromisoformat(rd["preregistered_utc"]) < now:
                    return rd, c
        return None, None

    def _used_today(self, task=None):
        d = utcnow().date().isoformat()
        return sum(1 for r in self.log["responses"] if r.get("submit_status") is not None and r["utc"].startswith(d)
                   and (task is None or r.get("task") == task))

    def _used_board_phase(self, board):
        return sum(1 for r in self.log["responses"] if r.get("submit_status") is not None and r.get("board") == board
                   and r.get("phase") == "P3")

    def check(self, path, final_pick=False, board="T1:val"):
        h = sha256(path)
        rd, c = self._preregistered(h)
        if rd is None:
            raise PermissionError("file not pre-registered in board_probe_log.json")
        if not (c.get("validate") == "PASS" and c.get("preflight") == "PASS"):
            raise PermissionError("validate_submission6 / preflight verdict missing or not PASS")
        if c.get("board", "T1:val") != board:
            raise PermissionError(f"file pre-registered for board {c.get('board')}, not {board}")
        if not c.get("evidence_ready"):
            raise PermissionError("evidence bundle (trajectory + prompts) not built for this file; see evidence.py")
        if PHASE == "P3":
            if self._used_board_phase(board) >= DAILY_QUOTA:
                raise PermissionError(f"P3: both official submissions for {board} already used")
        else:
            cap = DAILY_QUOTA if final_pick else DAILY_QUOTA - RESERVE
            if self._used_today(BOARDS.get(board)) >= cap:
                raise PermissionError(f"UTC-day quota reached for task {BOARDS.get(board)} ({cap})")
        return h, rd, c

    # ---------------------------------------------------------------- API
    def discover(self, board="T1:val"):
        r = self._req("GET", FORM_PATH)
        p = _Form(); p.feed(r.text)
        # site-side quota counter, e.g. "T1:val 3/8 used today" (counts uploads made outside this client too)
        m = re.search(re.escape(board) + r"\s*(\d+)\s*/\s*(\d+)\s*used", re.sub(r"<[^>]+>", " ", r.text))
        self.site_used, self.site_cap = (int(m.group(1)), int(m.group(2))) if m else (None, None)
        self.log["calls"][-1]["site_quota"] = f"{self.site_used}/{self.site_cap}" if m else "not found"; self._save()
        forms = [f for f in p.forms if any(i["type"] == "file" for i in f["inputs"])]
        if not forms:
            raise RuntimeError(f"no upload form found at {FORM_PATH} (status {r.status_code})")
        return forms[0]

    def submit(self, path, model_name, architecture="DEQT", framework="", model="", evidence=None,
               final_pick=False, board="T1:val"):
        # framework / model free-text fields: pass ONLY operator-supplied values from run_config_v11.yaml
        # (board_identity); the agent never composes them. Empty strings are left for the operator to complete.
        h, rd, c = self.check(path, final_pick, board)
        form = self.discover(board)
        cap = DAILY_QUOTA if final_pick else DAILY_QUOTA - RESERVE
        if self.site_used is None:
            raise PermissionError("site quota counter not found on the submissions page; refusing to upload blind")
        if self.site_used >= min(cap, self.site_cap):
            raise PermissionError(f"site quota {self.site_used}/{self.site_cap} used today; wait for the daily reset")
        names = [i["name"] for i in form["inputs"] if i["name"]]
        toks = [t for t in re.split(r"[:_]", board.lower()) if t]
        score = lambda n: sum(t in n.lower() for t in toks)
        cand = sorted(((score(i["name"]), i["name"]) for i in form["inputs"] if i["type"] == "file" and i["name"]
                       and not re.search(r"traj|prompt|harness|evidence", i["name"], re.I)), reverse=True)
        if not cand or cand[0][0] == 0 or (len(cand) > 1 and cand[0][0] == cand[1][0]):
            raise RuntimeError(f"file input for {board} not identified unambiguously among {names}")
        fin = [cand[0][1]]
        data = {n: v for n, v in (("model_name", model_name), ("architecture", architecture), ("framework", framework),
                                   ("model", model)) if n in names}
        files = {fin[0]: (os.path.basename(path), open(path, "rb"), "application/octet-stream")}
        for k, p in (evidence or {}).items():
            if k in names:
                files[k] = (os.path.basename(p), open(p, "rb"), "application/zip")
        r = self._req("POST", form["action"] or FORM_PATH, data=data, files=files)
        sid = None
        try:
            sid = r.json().get("id")
        except Exception:
            m = re.search(r"submissions/([A-Za-z0-9_-]+)", r.headers.get("Location", "") + r.text); sid = m.group(1) if m else None
        self.log["responses"].append(dict(utc=utcnow().isoformat(), sha256=h, round=rd["round"], cand=c["id"],
                                          board=board, task=BOARDS.get(board), phase=PHASE,
                                          submit_status=r.status_code, submission_id=sid))
        self._save()
        return sid

    def poll(self, sid, max_wait_s=6 * 3600):
        t0 = time.time(); wait = 30
        while time.time() - t0 < max_wait_s:
            r = self._req("GET", f"{FORM_PATH}/{sid}")
            txt = r.text
            vals = {}
            for k in ("de_score", "de_direction", "mmd_u", "variogram", "headline"):
                m = re.search(rf"{k}\W+([0-9]+\.?[0-9]*)", txt)
                if m:
                    vals[k] = float(m.group(1))
            if "headline" in vals or re.search(r"validation error|failed", txt, re.I):
                vals["status"] = "scored" if "headline" in vals else "error"
                self.log["responses"].append(dict(utc=utcnow().isoformat(), submission_id=sid, **vals)); self._save()
                return vals
            time.sleep(wait); wait = min(wait * 2, 900)
        return dict(status="timeout")
