"""roundA -- v9 round A (pre-registered; prompt v9 Section 6). One fit, one emission seed; every candidate differs
from BASE in ONE mechanism.

    python roundA.py --out out/v9/roundA --r1 <R1 h5ad>   (gene_filter consensus = Feng 2022 + Wang 2026, xplat mask)

BASE  v6 LS-WOT rebuild, lambda 1, 56.46 per-family rates, K4 kappa 0.63, emission seed 7 (= round-3 R1 recipe)
A2    BASE + M1 phi 0.2, all families with a late counterpart (CM, endocardium/endothelium, proepicardium)
A3    BASE + M1 phi 0.1, same scope
A4    BASE + M1 phi 0.2, cardiomyocyte labels only
A5    BASE + M3 emergent cushion mesenchyme (endocardium -> valve interstitial axis), rho 0.02, phi_e 0.5
Only real E9.5 cells are emitted (obs.donor_cell). No K3. External data enter only as per-label gene vectors.
"""
import os, sys, json, time, argparse, hashlib
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
os.environ.setdefault("NUMBA_CACHE_DIR", os.path.join(HERE, ".numba"))
import numpy as np, pandas as pd, scipy.sparse as sp, anndata as ad
from scipy.stats import spearmanr
import data6, t1v6, vemodel, late, late_data, model

KAPPA = 0.63; SEED = 7


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 24), b""):
            h.update(c)
    return h.hexdigest()


def changed_rows(A, B):
    D = (sp.csr_matrix(A) != sp.csr_matrix(B)).tocsr()
    return np.diff(D.indptr) > 0


def thin_paired(Ce_base, Ce_new, kappa, seed):
    """K4 on the BASE emission with the BASE rng; rows a mechanism changed are thinned with a separate rng, so
    every unchanged cell is bit-identical to BASE (paired comparison, no thinning-noise confound)."""
    Cd = t1v6.depth_transform(Ce_base, kappa, np.random.default_rng(seed + 1000))
    if Ce_new is None:
        return Cd, np.zeros(Ce_base.shape[0], bool)
    ch = changed_rows(Ce_base, Ce_new)
    if not ch.any():
        return Cd, ch
    Cr = t1v6.depth_transform(sp.csr_matrix(Ce_new)[np.where(ch)[0]], kappa, np.random.default_rng(seed + 2000))
    keep = sp.diags((~ch).astype(float)) @ Cd
    rows = np.where(ch)[0]
    P = sp.csr_matrix((np.ones(len(rows)), (rows, np.arange(len(rows)))), shape=(Cd.shape[0], len(rows)))
    out = (keep + P @ Cr).tocsr(); out.eliminate_zeros()
    return out, ch


def write(name, X, me, fit, CH, panel, out, method, knobs, pb95, pb85, extra=None):
    d01 = pb95 - pb85
    obs = pd.DataFrame(dict(celltype=pd.Categorical(CH["E9.5"]["lab"][me["donor"]]), state=me["state"], donor_state=me["donor_state"],
                            family=fit.st_fam[me["state"]], donor_cell=CH["E9.5"]["obs_names"][me["donor"]],
                            emergent=me.get("emergent", np.array([""] * len(me["donor"]), dtype=object)).astype(str)))
    obs.index = [f"E10.5_v9A_{i:06d}" for i in range(len(obs))]
    o = ad.AnnData(X=sp.csr_matrix(X, dtype=np.float32), obs=obs, var=pd.DataFrame(index=pd.Index(panel)))
    o.uns["method"] = method; o.uns["knobs"] = json.dumps(knobs)
    fp = os.path.join(out, f"{name}_submission_E10.5.h5ad"); o.write_h5ad(fp)
    pb = np.asarray(X.mean(0), dtype=np.float64).ravel(); d = pb - pb95; e = pb95 > 0
    rep = dict(name=name, file=fp, sha256=sha(fp), method=method, knobs=knobs,
               F2_spearman=float(spearmanr(d[e], pb95[e]).correlation), F2_n25=int((np.abs(d) >= .25).sum()),
               fwd_slope=float(d @ d01 / (d01 @ d01)), genes_per_cell=float(np.diff(sp.csr_matrix(X).indptr).mean()),
               family_share=obs.family.value_counts(normalize=True).round(4).to_dict(), **(extra or {}))
    rep["F2_pass"] = bool(abs(rep["F2_spearman"]) < 0.3 and rep["F2_n25"] >= 30)
    print(json.dumps({k: (round(v, 4) if isinstance(v, float) else v) for k, v in rep.items() if k in
                      ("name", "sha256", "F2_spearman", "F2_n25", "fwd_slope", "genes_per_cell", "F2_pass")}), flush=True)
    return rep, pb


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", default=os.path.join(HERE, "out/v9/roundA"))
    ap.add_argument("--gene_filter", default="consensus", help="consensus (Feng+Wang, xplat mask) | feng (Feng only, v9 draft)"); ap.add_argument("--r1", default=None, help="R1 h5ad to verify BASE")
    a = ap.parse_args(); os.makedirs(a.out, exist_ok=True); t0 = time.time()
    P = data6.PATHS
    inputs = [P["E85"], P["E95"], P["genes"], P["feng2022"], P["wang2026"]]
    pf = model.preflight(inputs)
    CH = data6.load_challenge(); panel = list(CH["E9.5"]["genes"]); G = len(panel)
    lab1 = CH["E9.5"]["lab"]; C1 = CH["E9.5"]["C"]
    fit = t1v6.Fit(CH["E8.5"]["C"], C1, CH["E8.5"]["lab"], lab1, np.array(panel), family_map=vemodel.FAMILY,
                   rate=t1v6.RATE_CHALLENGE, seed=0)
    share = fit.compose("lswot", h=1.0)
    pb95 = np.asarray(data6.to_log(C1).mean(0)).ravel(); pb85 = np.asarray(data6.to_log(CH["E8.5"]["C"]).mean(0)).ravel()
    FC, flab, f2p, frep = late_data.load_feng_e145(panel, log=os.path.join(a.out, "feng_subset_report.json"))
    tech = late.technical_mask(panel, cross_platform=True)
    cons = None
    if a.gene_filter == "consensus":
        W = ad.read_h5ad(P["wang2026"]); w2p = pd.Index(panel).get_indexer(W.var_names.astype(str))
        keep = np.load(os.path.join(HERE, "out/v9/xplat/xplat_keep_mask.npy"))
        cons = late.Consensus(G, (FC, flab, f2p), (sp.csr_matrix(W.X), W.obs["cell_type"].astype(str).values, w2p), keep=keep, tech=tech)
        dQ_all, lfc_all, app_all = late.build_dq_late_consensus(fit, lab1, C1, cons)
        dQ_cm, _, app_cm = late.build_dq_late_consensus(fit, lab1, C1, cons, scope_labels=late.CM_LABELS)
        inf_all = cons.log
    else:
        dQ_all, lfc_all, inf_all, app_all = late.build_dq_late(fit, lab1, C1, FC, flab, f2p, late.M1_COUNTERPART, tech=tech)
        dQ_cm, _, _, app_cm = late.build_dq_late(fit, lab1, C1, FC, flab, f2p, late.M1_COUNTERPART, scope_labels=late.CM_LABELS, tech=tech)
    np.savez_compressed(os.path.join(a.out, "m1_lfc_E10.npz"), names=np.array(list(lfc_all)), lfc=np.vstack(list(lfc_all.values())).astype(np.float32))
    print("fit+M1", round(time.time() - t0), "s; M1 states all", len(app_all), "cm", len(app_cm), flush=True)
    reps = []
    base_kn = dict(lam=1.0, rate="56.46", K1="lswot", kappa=KAPPA, seed=SEED, K3="none")
    Ce, me = late.emit_x(fit, share, lam=1.0, h=1.0, n=5000, seed=SEED)
    Xb = data6.to_log(thin_paired(Ce, None, KAPPA, SEED)[0])
    r, pbB = write("BASE", Xb, me, fit, CH, panel, a.out, "v9 BASE = LS-WOT v6 rebuild lambda 1, rates 56.46, kappa 0.63, seed 7 (R1 recipe)", base_kn, pb95, pb85)
    if a.r1:
        R1 = ad.read_h5ad(a.r1); r["identical_X_to_R1"] = bool((abs(sp.csr_matrix(R1.X) - sp.csr_matrix(Xb)) > 0).nnz == 0)
        r["identical_donors_to_R1"] = bool((R1.obs["donor_cell"].astype(str).values == CH["E9.5"]["obs_names"][me["donor"]]).all())
        print("BASE == R1:", r["identical_X_to_R1"], r["identical_donors_to_R1"], flush=True)
    reps.append(r)
    for name, phi, D, scope in (("A2", 0.2, dQ_all, "all"), ("A3", 0.1, dQ_all, "all"), ("A4", 0.2, dQ_cm, "CM")):
        Cm, mm = late.emit_x(fit, share, lam=1.0, h=1.0, n=5000, seed=SEED, extra=phi * D)
        assert (mm["donor"] == me["donor"]).all()
        Cd, ch = thin_paired(Ce, Cm, KAPPA, SEED); X = data6.to_log(Cd)
        rr, pb = write(name, X, mm, fit, CH, panel, a.out, f"v9 {name} = BASE + M1 phi {phi} scope {scope} (Feng 2022 E14.5 rank-space direction)",
                       dict(base_kn, M1_phi=phi, M1_scope=scope, gene_filter=a.gene_filter), pb95, pb85,
                       dict(n_states_M1=len(app_all if scope == "all" else app_cm), n_cells_changed=int(ch.sum())))
        rr["pb_shift_vs_BASE_sd"] = float(np.std(pb - pbB)); rr["pb_shift_vs_BASE_maxabs"] = float(np.abs(pb - pbB).max())
        reps.append(rr)
    Cn, mn, m3rep, used = late.seed_emergent(fit, lab1, C1, Ce, me, FC, flab, f2p, ["cushion_mesenchyme"], rho=0.02, phi_e=0.5,
                                             seed=SEED, tech=tech, cons=cons)
    Cd, ch = thin_paired(Ce, Cn, KAPPA, SEED); X = data6.to_log(Cd); assert (ch <= used).all()
    same = np.where(~used)[0]
    rr, pb = write("A5", X, mn, fit, CH, panel, a.out, "v9 A5 = BASE + M3 cushion mesenchyme rho 0.02 phi_e 0.5", dict(base_kn, M3_states=["cushion_mesenchyme"], rho=0.02, phi_e=0.5),
                   pb95, pb85, dict(M3=m3rep, n_replaced=int(used.sum()),
                                    nonreplaced_bit_identical=bool((abs(sp.csr_matrix(X)[same] - sp.csr_matrix(Xb)[same]) > 0).nnz == 0)))
    reps.append(rr)
    json.dump(dict(candidates=reps, preflight=pf, feng=frep, M1_groups=inf_all, M1_states=app_all, gene_filter=a.gene_filter,
                   runtime_s=round(time.time() - t0)), open(os.path.join(a.out, "roundA_report.json"), "w"), indent=1, default=str)


if __name__ == "__main__":
    main()
