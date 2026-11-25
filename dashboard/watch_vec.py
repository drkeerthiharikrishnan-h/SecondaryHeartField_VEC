#!/usr/bin/env python3
"""Watcher for the Virtual Embryo Challenge task board (stdlib only). Run it in your own Terminal.

  python3 watch_vec.py --open        rebuild the page every 5 minutes, notify, and serve it at http://127.0.0.1:8765/
  python3 watch_vec.py --no-serve    only rebuild vec_dashboard.html and notify (open the file in a browser)
  python3 watch_vec.py --once        one cycle, then stop

Each cycle reads vec_tasks.csv, the prompts and the public challenge endpoints (GET only), rewrites
vec_dashboard.html and sends a macOS notification when: a task becomes ready to start, a task becomes
overdue, the deadline on the site changes, our agent-track rank changes, or fewer than 24 h remain.
Served page: tasks can be marked running or done with a click (this rewrites vec_tasks.csv).
It imports vec_dashboard.py once: restart the watcher after changing either script.
"""
import argparse, datetime as dt, json, os, subprocess, sys, threading, time, urllib.parse
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import vec_dashboard as vd  # noqa: E402

STATE_FILE = os.path.join(HERE, "watch_state.json")
LOCK = threading.Lock()
LIVE = {}


def notify(title, text):
    """macOS notification; silent no-op elsewhere."""
    print("[%s] %s: %s" % (vd.now_ist().strftime("%H:%M"), title, text), flush=True)
    try:
        script = "display notification %s with title %s" % (json.dumps(text), json.dumps(title))
        subprocess.run(["osascript", "-e", script], capture_output=True, timeout=10)
    except Exception:
        pass


def load_state(path=STATE_FILE):
    try:
        with open(path, encoding="utf-8") as f:
            return json.load(f)
    except Exception:
        return {}


def save_state(state, path=STATE_FILE):
    tmp = path + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(state, f, indent=1)
    os.replace(tmp, path)


def changes(prev, data, now=None):
    """Messages to send, comparing the previous cycle's state with the new page data. Pure function."""
    now = now or dt.datetime.now(dt.timezone.utc)
    msgs, tasks, live = [], data["tasks"], data.get("live") or {}
    first = not prev
    ready = sorted(t["id"] for t in tasks if t["state"] == "ready")
    names = {t["id"]: "%s %s (%s)" % (t["id"], t["title"], t["who_name"]) for t in tasks}
    new_ready = [i for i in ready if i not in prev.get("ready", [])]
    if new_ready:
        msgs.append(("Can start now" if not first else "Ready to start", "; ".join(names[i] for i in new_ready)))
    overdue = sorted(t["id"] for t in tasks if t["overdue"])
    new_over = [i for i in overdue if i not in prev.get("overdue", [])]
    if new_over and not first:
        msgs.append(("Overdue", "; ".join(names[i] for i in new_over)))
    done = sorted(t["id"] for t in tasks if t["state"] == "done")
    new_done = [i for i in done if i not in prev.get("done", [])]
    if new_done and not first:
        msgs.append(("Done", ", ".join(new_done) + " (%d of %d)" % (len(done), len(tasks))))
    close = live.get("close_at")
    if close and prev.get("close_at") and close != prev["close_at"]:
        msgs.append(("DEADLINE CHANGED on the site", "%s -> %s (UTC)" % (prev["close_at"], close)))
    rank = live.get("our_rank")
    if rank and prev.get("our_rank") and rank != prev["our_rank"]:
        msgs.append(("Agent-track rank", "%s -> %s of %s; 6th place total %s" % (prev["our_rank"], rank, live.get("agent_teams"), live.get("sixth"))))
    try:
        left = (dt.datetime.strptime(data["close_at"], "%Y-%m-%dT%H:%M:%SZ").replace(tzinfo=dt.timezone.utc) - now).total_seconds() / 3600
    except Exception:
        left = None
    warned = prev.get("warned_24h", False)
    if left is not None and 0 < left < 24 and not warned:
        msgs.append(("Less than 24 h to the deadline", "%d task(s) still open" % (len(tasks) - len(done))))
        warned = True
    new = {"ready": ready, "overdue": overdue, "done": done, "close_at": close or prev.get("close_at"),
           "our_rank": rank or prev.get("our_rank"), "warned_24h": warned,
           "cycle_at": now.strftime("%Y-%m-%dT%H:%M:%SZ")}
    return msgs, new


def cycle(root, read_live=True, state_path=STATE_FILE, send=notify):
    global LIVE
    with LOCK:
        if read_live:
            LIVE = vd.live_state()
        data = vd.build(root, live=LIVE)
        msgs, new = changes(load_state(state_path), data)
        save_state(new, state_path)
    for title, text in msgs:
        send(title, text)
    return data


def api_data(root):
    with LOCK:
        return vd.payload(root, LIVE)


def api_set(root, task_id, status):
    """Change one task's status from the served page; returns fresh page data or {'error': ...}."""
    try:
        with LOCK:
            vd.set_status(os.path.join(root, "dashboard", "vec_tasks.csv"), task_id, status)
            return vd.build(root, live=LIVE)
    except (KeyError, ValueError) as e:
        return {"error": str(e).strip("'\"")}


def make_handler(root):
    class H(BaseHTTPRequestHandler):
        def _send(self, body, ctype, code=200):
            b = body.encode("utf-8")
            self.send_response(code)
            self.send_header("Content-Type", ctype + "; charset=utf-8")
            self.send_header("Content-Length", str(len(b)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(b)

        def do_GET(self):
            path = urllib.parse.urlparse(self.path).path
            if path in ("/", "/index.html"):
                self._send(vd.render(api_data(root)), "text/html")
            elif path == "/data":
                self._send(json.dumps(api_data(root)), "application/json")
            else:
                self._send("not found", "text/plain", 404)

        def do_POST(self):
            u = urllib.parse.urlparse(self.path)
            q = urllib.parse.parse_qs(u.query)
            if u.path != "/set" or self.headers.get("Host", "").split(":")[0] not in ("127.0.0.1", "localhost"):
                return self._send(json.dumps({"error": "not allowed"}), "application/json", 403)
            res = api_set(root, (q.get("id") or [""])[0], (q.get("status") or [""])[0])
            self._send(json.dumps(res), "application/json", 400 if "error" in res else 200)

        def log_message(self, *a):
            pass
    return H


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=os.path.dirname(HERE))
    ap.add_argument("--every", type=int, default=300, help="seconds between cycles")
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--no-serve", action="store_true")
    ap.add_argument("--no-live", action="store_true", help="do not read the challenge site")
    ap.add_argument("--once", action="store_true")
    ap.add_argument("--open", action="store_true", help="open the page in the browser at start")
    a = ap.parse_args(argv)
    cycle(a.root, not a.no_live)
    if a.once:
        return 0
    url = "file://" + os.path.join(a.root, "dashboard", "vec_dashboard.html")
    if not a.no_serve:
        try:
            srv = ThreadingHTTPServer(("127.0.0.1", a.port), make_handler(a.root))
            threading.Thread(target=srv.serve_forever, daemon=True).start()
            url = "http://127.0.0.1:%d/" % a.port
        except OSError as e:
            print("could not serve on port %d (%s); the page file is still rebuilt" % (a.port, e), flush=True)
    print("dashboard: %s   (Ctrl-C stops the watcher)" % url, flush=True)
    if a.open:
        subprocess.run(["open", url], capture_output=True)
    try:
        while True:
            time.sleep(a.every)
            try:
                cycle(a.root, not a.no_live)
            except Exception as e:  # a bad CSV line must not stop the watcher
                notify("Dashboard could not be rebuilt", str(e)[:180])
    except KeyboardInterrupt:
        print("stopped")
    return 0


if __name__ == "__main__":
    sys.exit(main())
