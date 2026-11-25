#!/usr/bin/env python3
"""Virtual Embryo Challenge task dashboard (stdlib only).

Reads vec_tasks.csv and prompts/<ID>.md next to this file, plus (optionally) the
public challenge endpoints, and writes one self-contained page, vec_dashboard.html.

  python3 vec_dashboard.py                  build the page once
  python3 vec_dashboard.py --list           print what can run now and what remains
  python3 vec_dashboard.py --set S1 done    change a task's status (todo|running|done|blocked|skipped)
  python3 vec_dashboard.py --no-live        build without reading the challenge site

Only GET requests are made (phase and public overall standings). Nothing is uploaded.
The watcher (watch_vec.py) imports this file once: restart it after changing this script.
"""
import argparse, csv, datetime as dt, glob, html, json, os, subprocess, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
FIELDS = ["id", "who", "title", "status", "depends_on", "due_ist", "done_file", "notes", "updated"]
STATUSES = ("todo", "running", "done", "blocked", "skipped")
WHO = {"CS": "Claude Science", "CC": "Claude Code", "YOU": "You"}
IST = dt.timezone(dt.timedelta(hours=5, minutes=30))
TEAM = "Second Heart Field"
DEFAULT_CLOSE = "2026-11-26T12:00:00Z"   # 25 Nov 2026 23:59 AoE, read from /challenge/phase on 21 Nov
PHASE_URL = "https://kg.virtualembryo.ai/challenge/phase"
OVERALL_URL = "https://api.virtualembryo.ai/challenge/overall"


def now_ist():
    return dt.datetime.now(IST)


def read_tasks(path):
    with open(path, newline="", encoding="utf-8") as f:
        rows = [{k: (r.get(k) or "").strip() for k in FIELDS} for r in csv.DictReader(f)]
    ids = [r["id"] for r in rows]
    if len(ids) != len(set(ids)):
        raise ValueError("duplicate task id in " + path)
    for r in rows:
        if r["status"] not in STATUSES:
            raise ValueError("task %s: status %r is not one of %s" % (r["id"], r["status"], ", ".join(STATUSES)))
        for d in deps(r):
            if d not in ids:
                raise ValueError("task %s depends on unknown task %s" % (r["id"], d))
    return rows


def write_tasks(path, rows):
    fd, tmp = tempfile.mkstemp(dir=os.path.dirname(path) or ".", suffix=".tmp")
    with os.fdopen(fd, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows)
    os.replace(tmp, path)


def deps(row):
    return [d for d in row["depends_on"].replace(",", ";").split(";") if d.strip()]


def set_status(path, task_id, status, note=None):
    if status not in STATUSES:
        raise ValueError("status must be one of " + ", ".join(STATUSES))
    rows = read_tasks(path)
    hit = [r for r in rows if r["id"] == task_id]
    if not hit:
        raise KeyError("no task " + task_id)
    hit[0]["status"] = status
    hit[0]["updated"] = now_ist().strftime("%Y-%m-%d %H:%M")
    if note:
        hit[0]["notes"] = (hit[0]["notes"] + " | " if hit[0]["notes"] else "") + note
    write_tasks(path, rows)
    return hit[0]


def parse_due(s):
    if not s:
        return None
    return dt.datetime.strptime(s, "%Y-%m-%d %H:%M").replace(tzinfo=IST)


def output_found(row, root):
    """A task whose done_file pattern (relative to the challenge folder) matches a file counts as done."""
    pat = row["done_file"]
    return bool(pat) and bool(glob.glob(os.path.join(root, pat)))


def derive(rows, root, now=None):
    """Add 'state' (done|running|ready|waiting|blocked), 'overdue', 'waits_on' and 'auto_done' to each task."""
    now = now or now_ist()
    out, done = [], set()
    for r in rows:
        auto = r["status"] not in ("done", "skipped") and output_found(r, root)
        if r["status"] in ("done", "skipped") or auto:
            done.add(r["id"])
        out.append(dict(r, auto_done=auto))
    for r in out:
        waits = [d for d in deps(r) if d not in done]
        if r["id"] in done:
            state = "done"
        elif r["status"] == "blocked":
            state = "blocked"
        elif r["status"] == "running":
            state = "running"
        else:
            state = "waiting" if waits else "ready"
        due = parse_due(r["due_ist"])
        r.update(state=state, waits_on=waits, overdue=bool(due and state != "done" and now > due))
    return out


def read_prompt(prompts_dir, task_id):
    p = os.path.join(prompts_dir, task_id + ".md")
    if not os.path.exists(p):
        return ""
    with open(p, encoding="utf-8") as f:
        return f.read().strip()


def board_line(tasks, now=None):
    """One line of board state that is appended to every prompt, so a new session starts from the same facts."""
    now = now or now_ist()
    g = lambda s: ", ".join(t["id"] for t in tasks if t["state"] == s) or "none"
    return ("Board state from the dashboard at %s IST: done %s; running %s; ready %s; waiting %s; blocked %s."
            % (now.strftime("%a %d %b %H:%M"), g("done"), g("running"), g("ready"), g("waiting"), g("blocked")))


def get_json(url, timeout=25):
    """GET with curl (urllib is answered with HTTP 400 by the challenge API). Returns None on any failure."""
    try:
        r = subprocess.run(["curl", "-sS", "-m", str(timeout), url], capture_output=True, text=True, timeout=timeout + 5)
        return json.loads(r.stdout) if r.returncode == 0 else None
    except Exception:
        return None


def live_state(get=get_json):
    """Deadline and agent-track standing from the public endpoints. Every field may be None."""
    live = {"read_at": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ"), "close_at": None,
            "phase": None, "accepts": None, "our_total": None, "our_rank": None, "agent_teams": None,
            "fifth": None, "sixth": None, "first": None, "boards": {}}
    ph = get(PHASE_URL)
    if isinstance(ph, dict):
        live.update(close_at=ph.get("scheduled_close_at"), phase=ph.get("label"), accepts=ph.get("accepts_submissions"))
    ov = get(OVERALL_URL)
    if isinstance(ov, dict) and isinstance(ov.get("rows"), list):
        ag = sorted([r for r in ov["rows"] if r.get("track") == "agent" and r.get("total") is not None],
                    key=lambda r: -r["total"])
        live["agent_teams"] = len(ag)
        tot = [r["total"] for r in ag]
        if tot:
            live["first"] = tot[0]
        if len(tot) >= 5:
            live["fifth"] = tot[4]
        if len(tot) >= 6:
            live["sixth"] = tot[5]
        for i, r in enumerate(ag):
            if r.get("team") == TEAM:
                live.update(our_total=r["total"], our_rank=i + 1, boards=r.get("boards") or {})
    return live


def payload(root, live=None, now=None):
    now = now or now_ist()
    here = os.path.join(root, "dashboard")
    tasks = derive(read_tasks(os.path.join(here, "vec_tasks.csv")), root, now)
    line = board_line(tasks, now)
    for t in tasks:
        p = read_prompt(os.path.join(here, "prompts"), t["id"])
        t["prompt"] = (p + "\n\n" + line) if p and t["who"] in ("CS", "CC") else p
        t["who_name"] = WHO.get(t["who"], t["who"])
    live = live or {}
    return {"built_ist": now.strftime("%a %d %b %Y %H:%M"), "close_at": live.get("close_at") or DEFAULT_CLOSE,
            "close_is_live": bool(live.get("close_at")), "live": live, "tasks": tasks, "team": TEAM}


PAGE = r"""<!doctype html><html lang="en"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1"><title>Virtual Embryo Challenge: task board</title>
<style>
:root{--ink:#1c2430;--mut:#667085;--line:#e3e7ee;--bg:#f6f7f9;--card:#fff;--cs:#2f6fde;--cc:#8a4fd3;--you:#c2571a;--ok:#1f8a4c;--warn:#b54708;--bad:#b42318}
*{box-sizing:border-box}body{margin:0;font:15px/1.45 -apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;color:var(--ink);background:var(--bg)}
header{background:var(--card);border-bottom:1px solid var(--line);padding:16px 24px;position:sticky;top:0;z-index:5}
h1{font-size:18px;margin:0 0 2px}h2{font-size:15px;margin:26px 0 10px;text-transform:uppercase;letter-spacing:.04em;color:var(--mut)}
main{max-width:1180px;margin:0 auto;padding:8px 24px 60px}.sub{color:var(--mut);font-size:13px}
.kpis{display:grid;grid-template-columns:repeat(auto-fit,minmax(170px,1fr));gap:10px;margin-top:12px}
.kpi{background:var(--bg);border:1px solid var(--line);border-radius:8px;padding:8px 12px}.kpi b{display:block;font-size:19px}.kpi span{font-size:12px;color:var(--mut)}
.bar{height:8px;background:var(--line);border-radius:4px;overflow:hidden;margin-top:6px}.bar i{display:block;height:100%;background:var(--ok)}
.card{background:var(--card);border:1px solid var(--line);border-radius:10px;padding:14px 16px;margin-bottom:10px}
.card.ready{border-left:5px solid var(--ok)}.card.running{border-left:5px solid var(--cs)}.card.blocked{border-left:5px solid var(--bad)}
.row{display:flex;gap:10px;align-items:baseline;flex-wrap:wrap}.title{font-weight:600}.grow{flex:1}
.chip{font-size:12px;border-radius:10px;padding:1px 9px;border:1px solid var(--line);white-space:nowrap}
.who-CS{color:var(--cs);border-color:var(--cs)}.who-CC{color:var(--cc);border-color:var(--cc)}.who-YOU{color:var(--you);border-color:var(--you)}
.st-done{color:var(--ok)}.st-ready{color:var(--ok);font-weight:600}.st-running{color:var(--cs);font-weight:600}.st-waiting{color:var(--mut)}.st-blocked{color:var(--bad);font-weight:600}
.over{color:var(--bad);font-weight:600}.notes{color:var(--mut);font-size:13px;margin-top:4px}
button{font:inherit;font-size:13px;border:1px solid var(--line);background:var(--card);border-radius:7px;padding:4px 10px;cursor:pointer}
button:hover{border-color:var(--ink)}button.pri{background:var(--ink);color:#fff;border-color:var(--ink)}button.on{background:var(--ink);color:#fff}
pre{white-space:pre-wrap;word-break:break-word;background:#0f1722;color:#e6edf3;border-radius:8px;padding:12px 14px;font:12.5px/1.5 ui-monospace,Menlo,Consolas,monospace;margin:10px 0 0;max-height:420px;overflow:auto}
table{width:100%;border-collapse:collapse;background:var(--card);border:1px solid var(--line);border-radius:10px;overflow:hidden}
th,td{text-align:left;padding:8px 10px;border-bottom:1px solid var(--line);vertical-align:top;font-size:14px}th{font-size:12px;color:var(--mut);text-transform:uppercase;letter-spacing:.04em}
tr:last-child td{border-bottom:0}tr.click{cursor:pointer}tr.click:hover td{background:#fafbfc}
.filters{display:flex;gap:6px;flex-wrap:wrap;align-items:center;margin-bottom:10px}input[type=search]{font:inherit;padding:4px 10px;border:1px solid var(--line);border-radius:7px;min-width:220px}
.empty{color:var(--mut);padding:10px 0}.toast{position:fixed;bottom:18px;left:50%;transform:translateX(-50%);background:var(--ink);color:#fff;padding:8px 14px;border-radius:8px;font-size:13px;opacity:0;transition:opacity .2s}
.toast.show{opacity:1}details summary{cursor:pointer;color:var(--mut)}
</style></head><body>
<header><h1>Virtual Embryo Challenge: task board</h1><div class="sub" id="sub"></div><div class="kpis" id="kpis"></div></header>
<main>
<h2>Run now</h2><div id="now"></div>
<h2>Running</h2><div id="running"></div>
<h2>Remaining</h2>
<div class="filters" id="filters"></div>
<table><thead><tr><th>Task</th><th>Who</th><th>State</th><th>Due (IST)</th><th>Waits on</th></tr></thead><tbody id="rest"></tbody></table>
<details style="margin-top:22px"><summary id="donesum"></summary><table style="margin-top:10px"><tbody id="done"></tbody></table></details>
</main><div class="toast" id="toast"></div>
<script id="data" type="application/json">__DATA__</script>
<script>
var D=JSON.parse(document.getElementById('data').textContent);
var served=location.protocol.indexOf('http')===0;
var ui={who:'ALL',q:'',open:{}};try{ui=Object.assign(ui,JSON.parse(localStorage.getItem('vec_ui')||'{}'))}catch(e){}
function save(){try{localStorage.setItem('vec_ui',JSON.stringify(ui))}catch(e){}}
function el(t,a,k){var e=document.createElement(t);if(a)for(var x in a){if(x==='text')e.textContent=a[x];else if(x==='on')e.addEventListener(a.on[0],a.on[1]);else e.setAttribute(x,a[x])}(k||[]).forEach(function(c){if(c)e.appendChild(c)});return e}
function toast(m){var t=document.getElementById('toast');t.textContent=m;t.classList.add('show');setTimeout(function(){t.classList.remove('show')},1600)}
function copy(txt){function fb(){var a=el('textarea');a.value=txt;document.body.appendChild(a);a.select();try{document.execCommand('copy');toast('Prompt copied')}catch(e){toast('Copy failed: select the text by hand')}a.remove()}
 if(navigator.clipboard&&navigator.clipboard.writeText){navigator.clipboard.writeText(txt).then(function(){toast('Prompt copied')},fb)}else fb()}
function fmtDue(t){if(!t.due_ist)return el('span',{text:'\u2014'});var s=el('span',{text:t.due_ist.slice(5)});if(t.overdue){s.className='over';s.textContent+=' overdue'}return s}
function setStatus(id,st){fetch('set?id='+encodeURIComponent(id)+'&status='+st,{method:'POST'}).then(function(r){return r.json()}).then(function(j){if(j.error){toast(j.error)}else{D=j;render();toast(id+' marked '+st)}}).catch(function(){toast('Could not reach the watcher')})}
function card(t){var kids=[el('div',{class:'row'},[el('span',{class:'chip who-'+t.who,text:t.who_name}),el('span',{class:'title grow',text:t.id+'  '+t.title}),fmtDue(t)])];
 if(t.notes)kids.push(el('div',{class:'notes',text:t.notes}));
 if(t.auto_done)kids.push(el('div',{class:'notes',text:'Counted as done because its output file exists.'}));
 var btns=[];
 if(t.prompt){btns.push(el('button',{class:'pri',text:t.who==='YOU'?'Copy steps':'Copy prompt',on:['click',function(){copy(t.prompt)}]}));
  btns.push(el('button',{text:ui.open[t.id]?'Hide':'Show',on:['click',function(){ui.open[t.id]=!ui.open[t.id];save();render()}]}))}
 if(served&&t.state!=='done'){if(t.state!=='running')btns.push(el('button',{text:'Mark running',on:['click',function(){setStatus(t.id,'running')}]}));btns.push(el('button',{text:'Mark done',on:['click',function(){setStatus(t.id,'done')}]}))}
 if(btns.length)kids.push(el('div',{class:'row',style:'margin-top:8px'},btns));
 if(t.prompt&&ui.open[t.id])kids.push(el('pre',{text:t.prompt}));
 return el('div',{class:'card '+t.state},kids)}
function fill(id,items,empty){var n=document.getElementById(id);n.innerHTML='';if(!items.length){n.appendChild(el('div',{class:'empty',text:empty}))}items.forEach(function(x){n.appendChild(x)})}
function countdown(){var ms=new Date(D.close_at)-new Date();if(ms<=0)return 'closed';var h=Math.floor(ms/36e5),d=Math.floor(h/24);return d+' d '+(h%24)+' h '+Math.floor(ms%36e5/6e4)+' min'}
function kpi(v,l){return el('div',{class:'kpi'},[el('b',{text:v}),el('span',{text:l})])}
function f1(x){return (x===null||x===undefined)?'\u2014':Number(x).toFixed(2)}
function render(){var T=D.tasks,done=T.filter(function(t){return t.state==='done'}),L=D.live||{};
 var close=new Date(D.close_at);
 document.getElementById('sub').textContent='Team '+D.team+' \u00b7 Agent track \u00b7 built '+D.built_ist+' IST'+(served?' \u00b7 live from the watcher':' \u00b7 reloads every 2 min');
 var k=document.getElementById('kpis');k.innerHTML='';
 var c=kpi(countdown(),'to the deadline: '+close.toLocaleString('en-IN',{timeZone:'Asia/Kolkata',day:'numeric',month:'short',hour:'2-digit',minute:'2-digit'})+' IST'+(D.close_is_live?' (read from the site)':' (stored value)'));c.firstChild.id='cd';k.appendChild(c);
 var p=kpi(done.length+' of '+T.length,'tasks done');p.appendChild(el('div',{class:'bar'},[el('i',{style:'width:'+Math.round(100*done.length/Math.max(1,T.length))+'%'})]));k.appendChild(p);
 k.appendChild(kpi(L.our_rank?('rank '+L.our_rank+' of '+L.agent_teams):'\u2014','agent track, total '+f1(L.our_total)));
 k.appendChild(kpi(f1(L.fifth)+' / '+f1(L.sixth),'5th / 6th place total (6 prizes)'));
 k.appendChild(kpi((L.sixth&&L.our_total)?f1(L.sixth-L.our_total):'\u2014','points to 6th place'+(L.read_at?' \u00b7 site read '+L.read_at.replace('T',' ').replace('Z',' UTC'):'')));
 fill('now',T.filter(function(t){return t.state==='ready'}).sort(function(a,b){return (a.due_ist||'9').localeCompare(b.due_ist||'9')}).map(card),'Nothing can start right now. See what each remaining task waits on below.');
 fill('running',T.filter(function(t){return t.state==='running'}).map(card),'Nothing is marked as running.');
 var F=document.getElementById('filters');F.innerHTML='';
 [['ALL','All'],['YOU','You'],['CS','Claude Science'],['CC','Claude Code']].forEach(function(w){F.appendChild(el('button',{class:ui.who===w[0]?'on':'',text:w[1],on:['click',function(){ui.who=w[0];save();render()}]}))});
 var q=el('input',{type:'search',placeholder:'Search tasks',value:ui.q});q.addEventListener('input',function(){ui.q=q.value;save();rows()});F.appendChild(q);
 rows();
 document.getElementById('donesum').textContent='Done ('+done.length+')';
 fill('done',done.map(function(t){return el('tr',{},[el('td',{text:t.id+'  '+t.title}),el('td',{},[el('span',{class:'chip who-'+t.who,text:t.who_name})]),el('td',{class:'st-done',text:t.status==='skipped'?'skipped':(t.auto_done?'done (output found)':'done')}),el('td',{text:t.updated||''})])}),'');
}
function rows(){var T=D.tasks.filter(function(t){return t.state!=='done'&&(ui.who==='ALL'||t.who===ui.who)&&(!ui.q||(t.id+' '+t.title+' '+t.notes).toLowerCase().indexOf(ui.q.toLowerCase())>=0)});
 var out=[];T.forEach(function(t){var tr=el('tr',{class:'click',on:['click',function(){ui.open[t.id]=!ui.open[t.id];save();rows()}]},[el('td',{},[el('div',{class:'title',text:t.id+'  '+t.title}),t.notes?el('div',{class:'notes',text:t.notes}):null]),el('td',{},[el('span',{class:'chip who-'+t.who,text:t.who_name})]),el('td',{class:'st-'+t.state,text:t.state}),el('td',{},[fmtDue(t)]),el('td',{text:t.waits_on.join(', ')||'\u2014'})]);out.push(tr);
  if(ui.open[t.id]&&t.prompt){out.push(el('tr',{},[el('td',{colspan:'5'},[el('button',{class:'pri',text:t.who==='YOU'?'Copy steps':'Copy prompt',on:['click',function(e){e.stopPropagation();copy(t.prompt)}]}),el('pre',{text:t.prompt})])]))}});
 fill('rest',out.length?out:[el('tr',{},[el('td',{colspan:'5',class:'empty',text:'No open task matches.'})])],'')}
render();setInterval(function(){var c=document.getElementById('cd');if(c)c.textContent=countdown()},30000);
if(served){setInterval(function(){fetch('data').then(function(r){return r.json()}).then(function(j){D=j;render()}).catch(function(){})},30000)}else{setTimeout(function(){location.reload()},120000)}
</script></body></html>
"""


def render(data):
    return PAGE.replace("__DATA__", json.dumps(data).replace("</", "<\\/"))


def build(root, out=None, live=None):
    data = payload(root, live)
    out = out or os.path.join(root, "dashboard", "vec_dashboard.html")
    tmp = out + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        f.write(render(data))
    os.replace(tmp, out)
    return data


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--root", default=os.path.dirname(HERE), help="the challenge folder (holds dashboard/ and agent_run/)")
    ap.add_argument("--out", help="where to write the page (default: <root>/dashboard/vec_dashboard.html)")
    ap.add_argument("--no-live", action="store_true", help="do not read the challenge site")
    ap.add_argument("--list", action="store_true")
    ap.add_argument("--set", nargs=2, metavar=("ID", "STATUS"))
    ap.add_argument("--note")
    a = ap.parse_args(argv)
    board = os.path.join(a.root, "dashboard", "vec_tasks.csv")
    if a.set:
        r = set_status(board, a.set[0], a.set[1], a.note)
        print("%s is now %s" % (r["id"], r["status"]))
    if a.list:
        for t in derive(read_tasks(board), a.root):
            print("%-8s %-4s %-4s %s%s" % (t["state"], t["id"], t["who"], t["title"],
                                         ("  [waits on " + ", ".join(t["waits_on"]) + "]") if t["waits_on"] and t["state"] == "waiting" else ""))
        return 0
    data = build(a.root, a.out, None if a.no_live else live_state())
    n = sum(t["state"] == "done" for t in data["tasks"])
    print("page written: %d of %d tasks done; ready: %s" % (n, len(data["tasks"]),
          ", ".join(t["id"] for t in data["tasks"] if t["state"] == "ready") or "none"))
    return 0


if __name__ == "__main__":
    sys.exit(main())
