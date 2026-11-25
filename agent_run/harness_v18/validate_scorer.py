"""validate_scorer -- Step-2 validation of the anchor machinery on released-only replicas.

For each board in --boards (default R0 H2): 5-seed local anchors; the floor model and the truth's other half
re-scored as if they were submissions, with (a) each seed's own anchors (must give exactly 50 / 100 up to the
clip) and (b) the mean anchors over seeds (the noise of a single-draw board); wall time and peak RSS.
Then the historical T1 files are scored on R0 (smoke test: they are E10.5 predictions).
Writes AR/prelock_v15/scorer_validation_v15.json.

    python validate_scorer.py --boards R0 H2 --preds AR/final_v14/best_T1_E10.5.h5ad AR/out_v14/S1_tfix.h5ad
"""
from __future__ import annotations
import argparse, json, os, resource, sys, time
from pathlib import Path
import numpy as np
sys.path.insert(0, str(Path(__file__).resolve().parent))
import scorer as S

OUT = S.AR / "prelock_v15" / "scorer_validation_v15.json"


def rss_gb():
    return round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1e9, 2)


def validate_board(name, seeds):
    spec = S.resolve_board(name); task = spec["task"]; W = spec["weights"]
    t0 = time.time()
    anch = S.make_anchors(spec, seeds)
    t_anchors = time.time() - t0
    per = anch["per_seed"]; mean = anch["mean"]
    own, meanA = {"floor": [], "ceiling": []}, {"floor": [], "ceiling": []}
    for p in per:
        for which, raw in (("floor", p["floor_raw"]), ("ceiling", p["ceiling_raw"])):
            own[which].append(S.skills_and_headline(raw, p["anchors"], W)["headline"])
            meanA[which].append(S.skills_and_headline(raw, mean, W)["headline"])
    rows = []
    for k in W:
        rows.append({"metric": k, "weight": round(W[k], 4),
                     "floor_mean": mean[k]["floor"], "floor_sd": mean[k]["floor_sd"],
                     "ceiling_mean": mean[k]["ceiling"], "ceiling_sd": mean[k]["ceiling_sd"],
                     "floor_per_seed": [p["anchors"][k]["floor"] for p in per],
                     "ceiling_per_seed": [p["anchors"][k]["ceiling"] for p in per]})
    return {"board": anch["board"], "name": name, "task": task, "label": spec.get("label"), "seeds": list(seeds),
            "emulation": [p["emulation"] for p in per], "wall_s_per_seed": [p.get("wall_s") for p in per],
            "wall_s_anchors_total": round(t_anchors, 1),
            "headline_floor_own_anchors": own["floor"], "headline_ceiling_own_anchors": own["ceiling"],
            "headline_floor_mean_anchors": meanA["floor"], "headline_ceiling_mean_anchors": meanA["ceiling"],
            "anchor_table": rows, "all_anchors_mean": mean}


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--boards", nargs="+", default=["R0", "H2"])
    ap.add_argument("--seeds", type=int, nargs="+", default=[0, 1, 2, 3, 4])
    ap.add_argument("--preds", nargs="*", default=[str(S.AR / "final_v14" / "best_T1_E10.5.h5ad"), str(S.AR / "out_v14" / "S1_tfix.h5ad")])
    ap.add_argument("--pred-board", default="R0")
    ap.add_argument("--t2-preds", nargs="*", default=[])
    ap.add_argument("--t2-board", default="H2")
    ap.add_argument("--full-panel", action="store_true")
    args = ap.parse_args(argv)
    seeds = tuple(args.seeds)
    res = {"veckit_commit": S.VECKIT_COMMIT, "veckit_version": S.VECKIT_VERSION, "weights": S.WEIGHTS, "boards": {}, "smoke": []}
    for b in args.boards:
        print(f"== board {b}", file=sys.stderr)
        res["boards"][b] = validate_board(b, seeds); res["boards"][b]["maxrss_gb_after"] = rss_gb()
        for k in ("headline_floor_own_anchors", "headline_ceiling_own_anchors", "headline_floor_mean_anchors", "headline_ceiling_mean_anchors"):
            v = res["boards"][b][k]; print(f"   {k}: mean {np.mean(v):.3f} sd {np.std(v, ddof=1):.3f}  {np.round(v, 3).tolist()}", file=sys.stderr)
    for board, preds in ((args.pred_board, args.preds), (args.t2_board, args.t2_preds)):
        for p in preds:
            t0 = time.time(); r = S.score_file(p, board, seeds, full_panel=args.full_panel); wall = time.time() - t0
            rec = {"pred": os.path.relpath(p, S.AR), "board": r["board"], "sha256": r["pred_sha256"],
                   "wall_s_total_5_seeds": round(wall, 1), "wall_s_per_seed": r["wall_s_per_seed"], "maxrss_gb_after": rss_gb(),
                   "headline_local": r["headline_local"], "headline_meananchor": r["headline_meananchor"],
                   "skill_local_mean": r["skill_local_mean"], "raw_summary": {k: v for k, v in r["raw_summary"].items() if k in S.WEIGHTS[r["task"]] or k in ("energy_distance", "pb_rel_err", "library_size_ratio", "variance_ratio", "pseudobulk_pearson", "n_pred_cells")}}
            if "headline_published" in r: rec["headline_published"] = r["headline_published"]
            res["smoke"].append(rec)
            print(f"   {rec['pred']}: headline(local) {rec['headline_local']['mean']:.3f} +- {rec['headline_local']['sd']:.3f}  wall {rec['wall_s_total_5_seeds']} s", file=sys.stderr)
    S.W.out(OUT).parent.mkdir(parents=True, exist_ok=True); json.dump(res, open(S.W.out(OUT), "w"), indent=1, default=float)
    print(f"wrote {S.W.out(OUT)}", file=sys.stderr)


if __name__ == "__main__":
    main()
