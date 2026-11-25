"""Step C (scoring): every build in out/manifest_main.csv and out/manifest_controls.csv on its boards, scorer seeds 0-4, plus the
reproduction rows (out/repro.csv). Anchors/DE for K1, K1b, K2 were computed once by run_A_repro.py in the fresh cache; workers only
write score files (unique per sha x board x seed; shas checked for duplicates first). Writes out/nv_grid.csv."""
import time
from concurrent.futures import ProcessPoolExecutor
from nv_common import *

def work(jobs):
    sc = scorer_fresh(); rows = []
    for label, path, b, meta in jobs: rows += score_rows(sc, label, path, b, meta)
    return rows

if __name__ == "__main__":
    t0 = time.time()
    man = pd.concat([pd.read_csv(os.path.join(OUT, f)) for f in ("manifest_main.csv", "manifest_controls.csv")], ignore_index=True)
    assert man["sha256"].is_unique, "duplicate build sha256"
    jobs = []
    for _, r in man.iterrows():
        meta = dict(gene=r["gene"], role=r["role"], variant=r["variant"], scale=r["scale"], realised_norm=r["realised_norm"])
        for b in r["boards"].split(";"): jobs.append((r["build"], r["path"], b, meta))
    nw = 8; chunks = [jobs[i::nw] for i in range(nw)]
    with ProcessPoolExecutor(nw) as ex: res = list(ex.map(work, chunks))
    rows = [x for rr in res for x in rr]
    rep = pd.read_csv(os.path.join(OUT, "repro.csv")); rep["role"] = "reference"; rep["variant"] = rep["build"]
    rep["gene"] = np.where(rep["board"] == "K2", "Mab21l2", "Gata4")
    grid = pd.concat([rep, pd.DataFrame(rows)], ignore_index=True)
    grid.to_csv(os.path.join(OUT, "nv_grid.csv"), index=False)
    print("scored", len(jobs), "file-boards;", len(grid), "rows;", round(time.time() - t0), "s")
