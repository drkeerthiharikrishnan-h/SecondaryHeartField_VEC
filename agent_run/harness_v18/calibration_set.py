"""Build the Gate-0 calibration set: pair every on-disk submission file with its board score.

Inputs (read-only, all under AR = agent_run/):
  candidate files : submissions/*.h5ad, submissions_v3/*.h5ad, out_v14/*.h5ad, out_v14/R1/R1.h5ad,
                    out_v14/verify/S1.h5ad, final_v14/best_T1_E10.5.h5ad, uploads_ready/*.h5ad,
                    submissions_t2*/*.h5ad, submissions_t3*/*.h5ad, final_v4/draft_E12.5.h5ad,
                    final_t1loop_v5/{c25_m075_k3_s0,c2_m075_phi02,c2_m075_phi02_k3_s0}_E10.5.h5ad
                    (the last five are extra paths whose byte size matches a board record)
  board records   : logs_v14/board_t1_records.json (42 T1:val rows), logs_v14/board_R1_detail.json,
                    logs/state.json + logs/trajectory.jsonl (R1_01..05 per-metric),
                    logs_t2/state.json, logs_t3/state.json (+ trajectory SCORED/SUBMIT events),
                    logs_t2v2/state.json, logs_t3r2/state.json (built, never scored),
                    logs_v3/state.json (pending, never scored),
                    per-metric tables hard-coded from logs_v14/trajectory.jsonl (S1, S2) and the
                    Oct-25 operator transcript (R1_06..08) -- sources are cited in each record.
Outputs (written under AR/calibration/):
  board_scores.json   list of {file_path, sha256, bytes, board, headline, metrics, submission_id,
                               scored_at, match_confidence, ...} + unmatched board records
  <board>/            symlinks <headline>_<origfilename> -> matched file
  MANIFEST.md         counts per board and the unmatched list
Usage:  python -m calibration_set   (run from AR/harness_v15) or  python harness_v15/calibration_set.py
"""
import glob, hashlib, json, os, re, sys
from collections import defaultdict
sys.path.append(os.path.dirname(os.path.abspath(__file__))) if os.path.dirname(os.path.abspath(__file__)) not in sys.path else None
import workdir as W   # VEC_WORK_DIR write redirection; identity when unset

AR = os.path.abspath(os.path.join(os.path.dirname(os.path.abspath(__file__)), '..'))
CAL = os.path.join(AR, 'calibration')

CANDIDATE_GLOBS = [
    'submissions/*.h5ad', 'submissions_v3/*.h5ad', 'out_v14/*.h5ad', 'final_v14/best_T1_E10.5.h5ad',
    'uploads_ready/*.h5ad', 'submissions_t2*/*.h5ad', 'submissions_t3*/*.h5ad', 'final_v4/draft_E12.5.h5ad',
]
EXTRA_PATHS = [  # byte-size matches to board rows found by a size scan of ROOT (raw/ excluded)
    'out_v14/R1/R1.h5ad', 'out_v14/verify/S1.h5ad',
    'final_t1loop_v5/c25_m075_k3_s0_E10.5.h5ad', 'final_t1loop_v5/c2_m075_phi02_E10.5.h5ad',
    'final_t1loop_v5/c2_m075_phi02_k3_s0_E10.5.h5ad',
]
BOARD_KEY = {'heart_extrap': 'T2:heart:val_extrap', 'heart_interp': 'T2:heart:val_interp',
             'embryo_interp': 'T2:embryo:val_interp', 'gata4': 'T3:gata4'}

# Per-metric skills recorded outside the JSON logs (DES/DCS/MMD/CSS = de_score/de_direction/mmd_u/variogram)
T1_EXTRA_METRICS = {
    # logs_v14/trajectory.jsonl events s1_scored / s2_scored
    'de194a61743646f686ed71a1cb969740': ({'de_score': 44.6649, 'de_direction': 59.4462, 'mmd_u': 54.8029, 'variogram': 68.633},
                                         'logs_v14/trajectory.jsonl'),
    '4bf1ac013f9f48fdaabf9566096df26c': ({'de_score': 47.6791, 'de_direction': 59.4328, 'mmd_u': 56.6251, 'variogram': 67.9785},
                                         'logs_v14/trajectory.jsonl'),
    # Oct-25 operator transcript (evidence_t2/transcripts/*.jsonl, board GET replies for R1_06..08)
    'ebccbd6ad3d5470887eb842d3a6a685a': ({'de_score': 44.2261, 'de_direction': 55.7626, 'mmd_u': 54.0029, 'variogram': 57.8929},
                                         'evidence_t2/transcripts (board GET reply, 25 Oct)'),
    '023738f17d76435abab4050463c8cb23': ({'de_score': 45.6576, 'de_direction': 58.4264, 'mmd_u': 57.8148, 'variogram': 58.4884},
                                         'evidence_t2/transcripts (board GET reply, 25 Oct)'),
    'ad9d3a37b21140f58262b5b91e89d642': ({'de_score': 45.9351, 'de_direction': 57.3284, 'mmd_u': 60.7563, 'variogram': 61.4796},
                                         'evidence_t2/transcripts (board GET reply, 25 Oct)'),
}


def sha256(path, bufsize=1 << 24):
    h = hashlib.sha256()
    with open(path, 'rb') as f:
        while True:
            b = f.read(bufsize)
            if not b:
                break
            h.update(b)
    return h.hexdigest()


def load_json(rel):
    with open(os.path.join(AR, rel)) as f:
        return json.load(f)


def iter_jsonl(rel):
    with open(os.path.join(AR, rel)) as f:
        for line in f:
            line = line.strip()
            if line:
                try:
                    yield json.loads(line)
                except json.JSONDecodeError:
                    continue


def collect_files():
    paths = []
    for g in CANDIDATE_GLOBS:
        paths += glob.glob(os.path.join(AR, g))
    paths += [os.path.join(AR, p) for p in EXTRA_PATHS]
    paths = sorted({os.path.realpath(p) for p in paths if os.path.isfile(p)})
    cache_path = os.path.join(CAL, 'file_hashes.json')
    cache = json.load(open(W.cached(cache_path))) if os.path.exists(W.cached(cache_path)) else {}
    out = []
    for p in paths:
        st = os.stat(p); key = f'{p}|{st.st_size}|{int(st.st_mtime)}'
        if key not in cache:
            cache[key] = sha256(p)
        out.append({'file_path': p, 'rel': os.path.relpath(p, AR), 'bytes': st.st_size, 'sha256': cache[key]})
        print(f'hashed {out[-1]["rel"]:55s} {out[-1]["bytes"]:>11d} {out[-1]["sha256"][:12]}', flush=True)
    with open(W.mkparent(cache_path), 'w') as f:
        json.dump(cache, f, indent=1)
    return out


def t1_board_records():
    rows = load_json('logs_v14/board_t1_records.json')
    detail = load_json('logs_v14/board_R1_detail.json')
    # per-metric from logs/trajectory.jsonl (R1_01..05) keyed by local id -> sub_id via logs/state.json
    st = load_json('logs/state.json')
    id2sub = {c['id']: c.get('sub_id') for r in st['rounds'] for c in r['candidates']}
    traj_metrics = {}
    for ev in iter_jsonl('logs/trajectory.jsonl'):
        if ev.get('event') == 'SCORED' and ev.get('reply', {}).get('metrics'):
            traj_metrics[id2sub.get(ev['id'])] = (ev['reply']['metrics'], 'logs/trajectory.jsonl', ev['reply'].get('scored_at'))
    recs = []
    for r in rows:
        rec = {'board': r['bundle_key'], 'record_filename': r['filename'], 'bytes': r['bytes'], 'headline': r['headline'],
               'status': r['status'], 'submission_id': r['id'], 'created_at': r['created_at'], 'scored_at': r.get('scored_at'),
               'board_sha256': None, 'metrics': None, 'metrics_source': None}
        if r['id'] == detail['id']:
            rec['metrics'] = detail['metrics']; rec['metrics_source'] = 'logs_v14/board_R1_detail.json'
            rec['board_sha256'] = detail['sha256']
        elif r['id'] in traj_metrics:
            rec['metrics'], rec['metrics_source'], _ = traj_metrics[r['id']]
        elif r['id'] in T1_EXTRA_METRICS:
            rec['metrics'], rec['metrics_source'] = T1_EXTRA_METRICS[r['id']]
        recs.append(rec)
    return recs


def t2t3_board_records():
    recs = []
    for logdir in ['logs_t2', 'logs_t3']:
        st = load_json(f'{logdir}/state.json')
        scored_at = {ev['id']: ev['t'] for ev in iter_jsonl(f'{logdir}/trajectory.jsonl') if ev.get('event') == 'SCORED'}
        submitted = {ev['id']: ev['resp'].get('bundle_key') for ev in iter_jsonl(f'{logdir}/trajectory.jsonl') if ev.get('event') == 'SUBMIT'}
        for c in st['candidates']:
            if c.get('status') != 'scored':
                continue
            recs.append({'board': submitted.get(c['id']) or BOARD_KEY[c['board']], 'record_filename': os.path.basename(c['file']),
                         'bytes': None, 'headline': c['headline'], 'status': c['status'], 'submission_id': c['sub_id'],
                         'created_at': None, 'scored_at': scored_at.get(c['id']), 'board_sha256': c['sha256'],
                         'metrics': c['metrics'], 'metrics_source': f'{logdir}/state.json', 'local_id': c['id'],
                         'config': {k: v for k, v in c.items() if k not in ('id', 'board', 'kind', 'file', 'sha256', 'n_cells', 'rms', 'status', 'sub_id', 'headline', 'metrics', 'reject_reason')}})
    return recs


def never_scored_shas():
    """sha256 of files that were built/pending but never submitted (so no board score exists)."""
    out = {}
    for logdir in ['logs_t2v2', 'logs_t3r2']:
        for c in load_json(f'{logdir}/state.json')['candidates']:
            out[c['sha256']] = f'{logdir}/state.json status={c["status"]}'
    for r in load_json('logs_v3/state.json')['rounds']:
        for c in r['candidates']:
            out[c['sha256']] = f'logs_v3/state.json status={c["status"]} (never submitted)'
    return out


def match(files, records):
    by_sha = defaultdict(list); by_bytes = defaultdict(list)
    for f in files:
        by_sha[f['sha256']].append(f); by_bytes[f['bytes']].append(f)
    matched, unmatched = [], []
    used_record_idx = set()
    for i, r in enumerate(records):
        cands, conf = [], None
        if r['board_sha256'] and r['board_sha256'] in by_sha:
            cands, conf = by_sha[r['board_sha256']], 'exact-sha256'
        elif r['bytes'] and r['bytes'] in by_bytes:
            cands = by_bytes[r['bytes']]
            same_name = [f for f in cands if os.path.basename(f['rel']) == r['record_filename']]
            conf = 'exact-bytes+name' if same_name else 'exact-bytes'
            cands = same_name or cands
        if not cands:
            unmatched.append(r); continue
        used_record_idx.add(i)
        for f in cands:
            m = dict(f); m.update({k: v for k, v in r.items() if k != 'bytes'})
            m['match_confidence'] = conf
            matched.append(m)
    return matched, unmatched


def main():
    os.makedirs(W.out(CAL), exist_ok=True)
    files = collect_files()
    records = t1_board_records() + t2t3_board_records()
    matched, unmatched = match(files, records)
    ns = never_scored_shas()
    matched_shas = {m['sha256'] for m in matched}
    unscored_files = []
    for f in files:
        if f['sha256'] in matched_shas:
            continue
        g = dict(f); g['why'] = ns.get(f['sha256'], 'no board record with this sha256 or byte size')
        unscored_files.append(g)
    # ---- board_scores.json
    out = {'generated_by': 'harness_v15/calibration_set.py', 'n_files_hashed': len(files),
           'n_board_records': len(records), 'n_t1_board_rows': sum(r['board'] == 'T1:val' for r in records),
           'scored': [{k: m.get(k) for k in ('file_path', 'rel', 'sha256', 'bytes', 'board', 'headline', 'metrics', 'metrics_source',
                                               'submission_id', 'record_filename', 'local_id', 'config', 'created_at', 'scored_at',
                                               'board_sha256', 'match_confidence')} for m in matched],
           'board_records_without_file': unmatched,
           'note': 'scored[] has one row per (board record x on-disk file); identical files (same sha256) that were scored under several submission ids are one calibration point -- see MANIFEST.md links, which are deduplicated by sha256.',
           'files_without_board_score': unscored_files}
    with open(os.path.join(W.out(CAL), 'board_scores.json'), 'w') as f:
        json.dump(out, f, indent=1)
    # ---- symlink directories: one link per distinct (board, sha256) -- identical files are one calibration point.
    # Preferred path order: submissions*/ > final_v14/ > out_v14/ > uploads_ready/ > others.
    def pref(m):
        r = m['rel']; return (0 if r.startswith('submissions') else 1 if r.startswith('final_v14') else 2 if r.startswith('out_v14') else 3 if r.startswith('uploads_ready') else 4, r)
    counts = defaultdict(int); linked = set(); links = []
    for m in sorted(matched, key=lambda m: (m['board'], pref(m))):
        key = (m['board'], m['sha256'])
        if key in linked or m['headline'] is None:
            continue
        linked.add(key)
        d = os.path.join(W.out(CAL), m['board'].replace(':', '_')); os.makedirs(d, exist_ok=True)
        name = f"{m['headline']:.4f}_{os.path.basename(m['rel'])}"
        if os.path.lexists(os.path.join(d, name)):
            name = f"{m['headline']:.4f}_{m['submission_id'][:8]}_{os.path.basename(m['rel'])}"
        os.symlink(m['file_path'], os.path.join(d, name))
        counts[m['board']] += 1; links.append((m['board'], name, m['rel'], m['match_confidence']))
    # ---- MANIFEST.md
    L = ['# Calibration set manifest (Gate 0)', '', f'Generated by `harness_v15/calibration_set.py`. Files hashed: {len(files)}. Board records: {len(records)} '
         f'({out["n_t1_board_rows"]} T1:val rows + {len(records)-out["n_t1_board_rows"]} T2/T3 scored candidates).', '',
         '## Linked files per board (distinct scored submissions with a file on disk)', '', '| board | n files |', '|---|---|']
    for b in sorted(counts): L.append(f'| {b} | {counts[b]} |')
    L += ['', '## Links', '', '| board | link name | target (relative to AR) | match |', '|---|---|---|---|']
    for b, n, rel, c in links: L.append(f'| {b} | `{n}` | `{rel}` | {c} |')
    L += ['', f'## Board records with no file on disk ({len(unmatched)})', '', '| board | record filename | bytes | headline | created_at | submission id |', '|---|---|---|---|---|---|']
    for r in unmatched: L.append(f"| {r['board']} | {r['record_filename']} | {r['bytes']} | {r['headline']} | {r['created_at']} | {r['submission_id']} |")
    L += ['', f'## Hashed files with no board score ({len(unscored_files)})', '', '| file | bytes | sha256[:12] | why |', '|---|---|---|---|']
    for g in unscored_files: L.append(f"| `{g['rel']}` | {g['bytes']} | {g['sha256'][:12]} | {g['why']} |")
    with open(os.path.join(W.out(CAL), 'MANIFEST.md'), 'w') as f:
        f.write('\n'.join(L) + '\n')
    print(json.dumps({'files_hashed': len(files), 'records': len(records), 'matched_rows': len(matched),
                      'unmatched_records': len(unmatched), 'links': dict(counts), 'unscored_files': len(unscored_files)}, indent=1))


if __name__ == '__main__':
    main()
