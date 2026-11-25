"""Tests for vec_dashboard.py and watch_vec.py (stdlib unittest; no network, no port).
Run:  python3 test_vec_dashboard.py   (from the dashboard folder)"""
import datetime as dt, io, json, os, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import vec_dashboard as vd
import watch_vec as wv

ROWS = [
    dict(id="A", who="YOU", title="first", status="done", depends_on="", due_ist="", done_file="", notes="", updated=""),
    dict(id="B", who="CS", title="second", status="todo", depends_on="A", due_ist="2026-11-22 21:00", done_file="", notes="", updated=""),
    dict(id="C", who="CC", title="third", status="todo", depends_on="A;B", due_ist="", done_file="agent_run/runC/C_REPORT*.md", notes="", updated=""),
    dict(id="D", who="CS", title="fourth </script><b>x", status="todo", depends_on="C", due_ist="", done_file="", notes="", updated=""),
]


def make_root(rows=ROWS):
    root = tempfile.mkdtemp()
    os.makedirs(os.path.join(root, "dashboard", "prompts"))
    os.makedirs(os.path.join(root, "agent_run", "runC"))
    vd.write_tasks(os.path.join(root, "dashboard", "vec_tasks.csv"), [dict(r) for r in rows])
    with open(os.path.join(root, "dashboard", "prompts", "B.md"), "w") as f:
        f.write("Do the second thing.")
    return root


class Board(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.csv = os.path.join(self.root, "dashboard", "vec_tasks.csv")
        self.now = dt.datetime(2026, 11, 22, 12, 0, tzinfo=vd.IST)

    def states(self, now=None):
        return {t["id"]: t for t in vd.derive(vd.read_tasks(self.csv), self.root, now or self.now)}

    def test_ready_waiting_and_waits_on(self):
        s = self.states()
        self.assertEqual([s[i]["state"] for i in "ABCD"], ["done", "ready", "waiting", "waiting"])
        self.assertEqual(s["C"]["waits_on"], ["B"])

    def test_overdue_only_after_due_and_not_done(self):
        self.assertFalse(self.states()["B"]["overdue"])
        late = dt.datetime(2026, 11, 22, 21, 1, tzinfo=vd.IST)
        self.assertTrue(self.states(late)["B"]["overdue"])
        vd.set_status(self.csv, "B", "done")
        self.assertFalse(self.states(late)["B"]["overdue"])

    def test_output_file_counts_as_done_and_unblocks(self):
        open(os.path.join(self.root, "agent_run", "runC", "C_REPORT_2026-11-22.md"), "w").close()
        s = self.states()
        self.assertEqual(s["C"]["state"], "done")
        self.assertTrue(s["C"]["auto_done"])
        self.assertEqual(s["D"]["state"], "ready")

    def test_set_status_writes_csv_and_rejects_bad_input(self):
        vd.set_status(self.csv, "B", "running", note="started by hand")
        r = [x for x in vd.read_tasks(self.csv) if x["id"] == "B"][0]
        self.assertEqual(r["status"], "running")
        self.assertIn("started by hand", r["notes"])
        self.assertTrue(r["updated"])
        self.assertRaises(ValueError, vd.set_status, self.csv, "B", "finished")
        self.assertRaises(KeyError, vd.set_status, self.csv, "Z", "done")

    def test_unknown_dependency_and_duplicate_id_are_errors(self):
        bad = [dict(ROWS[0]), dict(ROWS[1], depends_on="NOPE")]
        vd.write_tasks(self.csv, bad)
        self.assertRaises(ValueError, vd.read_tasks, self.csv)
        vd.write_tasks(self.csv, [dict(ROWS[0]), dict(ROWS[0])])
        self.assertRaises(ValueError, vd.read_tasks, self.csv)

    def test_payload_adds_board_line_to_agent_prompts_and_page_is_safe(self):
        d = vd.payload(self.root, None, self.now)
        b = [t for t in d["tasks"] if t["id"] == "B"][0]
        self.assertTrue(b["prompt"].startswith("Do the second thing."))
        self.assertIn("Board state from the dashboard", b["prompt"])
        self.assertIn("ready B", b["prompt"])
        self.assertEqual(d["close_at"], vd.DEFAULT_CLOSE)
        self.assertFalse(d["close_is_live"])
        page = vd.render(d)
        self.assertEqual(page.count("</script>"), 2)          # the two real closing tags only
        back = json.loads(page.split('type="application/json">')[1].split("</script>")[0])
        self.assertEqual(back["tasks"][3]["title"], "fourth </script><b>x")

    def test_build_writes_page(self):
        out = os.path.join(self.root, "page.html")
        vd.build(self.root, out, {"close_at": "2026-11-26T12:00:00Z", "our_rank": 32, "agent_teams": 56})
        with open(out) as f:
            self.assertIn("task board", f.read())

    def test_live_state_parses_agent_track(self):
        rows = [{"team": "T%d" % i, "track": "agent", "total": 220 - i, "boards": {}} for i in range(7)]
        rows.insert(3, {"team": vd.TEAM, "track": "agent", "total": 216.5, "boards": {"T1:test": 70}})
        rows.append({"team": "H", "track": "human", "total": 999, "boards": {}})
        fake = lambda url: ({"scheduled_close_at": "2026-11-26T12:00:00Z", "label": "P3"} if "phase" in url else {"rows": rows})
        L = vd.live_state(fake)
        self.assertEqual((L["our_rank"], L["agent_teams"], L["first"], L["fifth"], L["sixth"]), (5, 8, 220, 216.5, 216))
        self.assertEqual(vd.live_state(lambda url: None)["our_rank"], None)


class Watcher(unittest.TestCase):
    def setUp(self):
        self.root = make_root()
        self.now = dt.datetime(2026, 11, 22, 6, 30, tzinfo=dt.timezone.utc)

    def data(self, live=None):
        return vd.payload(self.root, live, dt.datetime(2026, 11, 22, 12, 0, tzinfo=vd.IST))

    def test_first_cycle_reports_ready_only(self):
        msgs, new = wv.changes({}, self.data(), self.now)
        self.assertEqual([m[0] for m in msgs], ["Ready to start"])
        self.assertEqual(new["ready"], ["B"])

    def test_newly_ready_done_deadline_and_rank_changes(self):
        _, prev = wv.changes({}, self.data({"close_at": "2026-12-03T12:00:00Z", "our_rank": 32, "agent_teams": 56}), self.now)
        vd.set_status(os.path.join(self.root, "dashboard", "vec_tasks.csv"), "B", "done")
        msgs, new = wv.changes(prev, self.data({"close_at": "2026-11-26T12:00:00Z", "our_rank": 30, "agent_teams": 56}), self.now)
        titles = [m[0] for m in msgs]
        self.assertEqual(titles, ["Can start now", "Done", "DEADLINE CHANGED on the site", "Agent-track rank"])
        self.assertIn("C third", msgs[0][1])
        msgs2, _ = wv.changes(new, self.data({"close_at": "2026-11-26T12:00:00Z", "our_rank": 30, "agent_teams": 56}), self.now)
        self.assertEqual(msgs2, [])

    def test_24h_warning_once(self):
        late = dt.datetime(2026, 11, 25, 13, 0, tzinfo=dt.timezone.utc)
        _, prev = wv.changes({}, self.data(), self.now)
        msgs, new = wv.changes(prev, self.data(), late)
        self.assertIn("Less than 24 h to the deadline", [m[0] for m in msgs])
        msgs2, _ = wv.changes(new, self.data(), late)
        self.assertNotIn("Less than 24 h to the deadline", [m[0] for m in msgs2])

    def test_cycle_writes_page_and_state_and_api_set(self):
        sent, st = [], os.path.join(self.root, "state.json")
        wv.cycle(self.root, read_live=False, state_path=st, send=lambda a, b: sent.append(a))
        self.assertTrue(os.path.exists(os.path.join(self.root, "dashboard", "vec_dashboard.html")))
        with open(st) as f:
            self.assertEqual(json.load(f)["ready"], ["B"])
        self.assertEqual(sent, ["Ready to start"])
        res = wv.api_set(self.root, "B", "running")
        self.assertEqual([t["state"] for t in res["tasks"] if t["id"] == "B"], ["running"])
        self.assertIn("error", wv.api_set(self.root, "B", "nonsense"))
        self.assertIn("error", wv.api_set(self.root, "ZZ", "done"))

    def test_http_handler_without_a_port(self):
        H = wv.make_handler(self.root)

        def call(raw):
            h = H.__new__(H)
            h.rfile, h.wfile = io.BytesIO(raw), io.BytesIO()
            h.client_address, h.server = ("127.0.0.1", 0), None
            h.handle_one_request()
            head, _, body = h.wfile.getvalue().partition(b"\r\n\r\n")
            return head.split(b"\r\n")[0].decode(), body.decode()

        s, b = call(b"GET /data HTTP/1.1\r\nHost: 127.0.0.1:8765\r\n\r\n")
        self.assertIn("200", s)
        self.assertEqual(len(json.loads(b)["tasks"]), 4)
        s, b = call(b"GET / HTTP/1.1\r\nHost: 127.0.0.1:8765\r\n\r\n")
        self.assertIn("task board", b)
        s, b = call(b"POST /set?id=B&status=done HTTP/1.1\r\nHost: 127.0.0.1:8765\r\nContent-Length: 0\r\n\r\n")
        self.assertIn("200", s)
        self.assertEqual([t["state"] for t in json.loads(b)["tasks"] if t["id"] == "C"], ["ready"])
        s, b = call(b"POST /set?id=B&status=done HTTP/1.1\r\nHost: evil.example\r\nContent-Length: 0\r\n\r\n")
        self.assertIn("403", s)
        s, b = call(b"GET /nope HTTP/1.1\r\nHost: 127.0.0.1\r\n\r\n")
        self.assertIn("404", s)


if __name__ == "__main__":
    unittest.main()
