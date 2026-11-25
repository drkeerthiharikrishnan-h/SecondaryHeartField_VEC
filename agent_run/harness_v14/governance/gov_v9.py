"""gov_v9 -- register v9 external sources BEFORE any expression is read (prompt v9 Section 2.2). Idempotent.

    python governance/gov_v9.py <step>       step in {wang_raw, wang_subset, mosta, catalogues}
"""
import csv, hashlib, json, os, sys, datetime
G = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.abspath(os.path.join(G, "..", ".."))
RAW = os.path.join(ROOT, "ext_raw")


def sha(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for c in iter(lambda: f.read(1 << 24), b""):
            h.update(c)
    return h.hexdigest()


def add_manifest(entries):
    m = json.load(open(os.path.join(G, "acquisition_manifest.json")))
    have = {e["sha256"] for e in m["files"]}
    for e in entries:
        if e["sha256"] not in have:
            e["registered_utc"] = datetime.datetime.utcnow().isoformat() + "Z"
            m["files"].append(e)
    json.dump(m, open(os.path.join(G, "acquisition_manifest.json"), "w"), indent=1)


def add_rows(fn, rows):
    p = os.path.join(G, fn)
    old = list(csv.DictReader(open(p)))
    cols = list(old[0].keys())
    ids = {r["dataset_id"] for r in old}
    for r in rows:
        if r["dataset_id"] not in ids:
            old.append({c: r.get(c, "") for c in cols})
    w = csv.DictWriter(open(p, "w", newline=""), fieldnames=cols); w.writeheader(); w.writerows(old)


WANG_EVID = ("GEO sample records GSM8902707/GSM8902708: title 'Single-cell RNA-seq of E14.5 mouse ventricular tissue, control "
             "replicate 1/2'; source 'heart (ventricle)'; treatment protocol 'Embryonic day 14.5 ventricles were directly harvested'; "
             "genotype Tie2Cre; Ets1^fl/+ (control); 10x Chromium 3' v3.1. Stage E14.5 >= E14.0 -> eligible. The two eKO samples "
             "(GSM8902709/10, genotype perturbation) were not downloaded.")


def wang_raw():
    d = os.path.join(RAW, "GSE294340")
    ents = []
    for f in sorted(os.listdir(d)):
        if f.startswith("GSM890270"):
            gsm = f.split("_")[0]
            ents.append(dict(file=f, dataset_id="WANG2026_GSE294340_CTRL", role="raw download (control samples only)",
                             local=f"ext_raw/GSE294340/{f}", accession=f"GSE294340/{gsm}",
                             url=f"https://ftp.ncbi.nlm.nih.gov/geo/samples/GSM8902nnn/{gsm}/suppl/{f}",
                             provenance="Wang et al. 2026 Cardiovasc Res 10.1093/cvr/cvaf264 (PMID 41329636)", stage_evidence=WANG_EVID,
                             n_samples_kept=2, n_samples_removed=2, sha256=sha(os.path.join(d, f)), bytes=os.path.getsize(os.path.join(d, f))))
    add_manifest(ents)
    add_rows("external_data_allowlist.csv", [dict(
        dataset_id="WANG2026_GSE294340_CTRL", description="Wang et al. 2026 Cardiovasc Res (GSE294340) E14.5 ventricle scRNA-seq, 10x 3' v3.1, control replicates",
        stages="E14.5", verdict="allow-subset", subset_filter="GSM8902707 + GSM8902708 (controls) only; eKO samples never downloaded",
        reason=WANG_EVID, role="v9 M1 same-platform (10x) late-endpoint cross-check for ventricular lineages; gene vectors only, no cells emitted")])
    print(json.dumps([(e["file"], e["sha256"][:12]) for e in ents]))


def wang_subset(path, n_cells, n_genes):
    add_manifest([dict(file=os.path.basename(path), dataset_id="WANG2026_GSE294340_CTRL", role="harmonised subset actually read by M1/M5",
                       local=os.path.relpath(path, ROOT), accession="GSE294340/GSM8902707+GSM8902708",
                       provenance="built by build_wang_subset.py from the registered raw files (panel genes, marker-based labels)",
                       stage_evidence=WANG_EVID, n_cells=n_cells, n_genes=n_genes, sha256=sha(path), bytes=os.path.getsize(path))])
    print("registered", os.path.basename(path))


MOSTA_EVID = ("MOSTA (Chen et al. 2022 Cell 10.1016/j.cell.2022.04.003; CNGB STOmicsDB STDS0000058). One Stereo-seq section per file; "
              "stage is part of the file/section identifier (E9.5_E1S1, E14.5_E1S3) and of the obs 'timepoint' field. Only E9.5 (exactly "
              "E9.5, allowed) and E14.5 (>= E14.0) files were requested; E10.5-E13.5 section files were never requested.")


def mosta():
    ents = []
    for f in ("E9.5_E1S1.MOSTA.h5ad", "E14.5_E1S3.MOSTA.h5ad"):
        p = os.path.join(RAW, f)
        if not os.path.exists(p):
            print("missing", f); continue
        ents.append(dict(file=f, dataset_id="MOSTA_E95_E145", role="v9 M5 spatial check (heart region bins; never emitted)",
                         local=f"ext_raw/{f}", accession="STDS0000058/" + f.split(".MOSTA")[0],
                         url="https://ftp.cngb.org/pub/SciRAID/stomics/STDS0000058/stomics/" + f,
                         provenance="Chen et al. 2022 Cell 10.1016/j.cell.2022.04.003", stage_evidence=MOSTA_EVID,
                         n_samples_kept=1, n_samples_removed=0, sha256=sha(p), bytes=os.path.getsize(p)))
    add_manifest(ents)
    add_rows("external_data_allowlist.csv", [dict(
        dataset_id="MOSTA_E95_E145", description="MOSTA Stereo-seq sections E9.5_E1S1 and E14.5_E1S3 (bin50)", stages="E9.5; E14.5",
        verdict="allow", subset_filter="files E9.5_E1S1 and E14.5_E1S3 only; heart-annotated bins", reason=MOSTA_EVID,
        role="v9 M5: region consistency / same-platform E9.5->E14.5 direction check; spatial bins never enter a submission")])
    add_rows("external_data_denylist.csv", [dict(
        dataset_id="MOSTA_E10.5-E13.5", description="MOSTA sections E10.5_*, E11.5_*, E12.5_*, E13.5_* (STDS0000058)", stages="E10.5-E13.5",
        verdict="deny", sha256="", reason="protected window; never requested")])
    print(json.dumps([(e["file"], e["sha256"][:12]) for e in ents]))


def catalogues():
    d = os.path.join(ROOT, "gov_raw")
    ents = []
    for f, acc, url in (("cxg_datasets.json", "CELLxGENE curation API", "https://api.cellxgene.cziscience.com/curation/v1/datasets"),
                        ("geo_esummary.json", "GEO gds esummary", "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esummary.fcgi"),
                        ("geo_esearch.json", "GEO gds esearch", "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/esearch.fcgi")):
        p = os.path.join(d, f)
        ents.append(dict(file=f, dataset_id="CATALOGUE_META", role="eligibility screen (metadata only, no expression)", local=f"gov_raw/{f}",
                         accession=acc, url=url, provenance="public catalogue metadata", sha256=sha(p), bytes=os.path.getsize(p)))
    add_manifest(ents)
    add_rows("external_data_allowlist.csv", [dict(dataset_id="CATALOGUE_META", description="CELLxGENE / GEO catalogue metadata",
             stages="-", verdict="allow", subset_filter="metadata only", reason="no expression content", role="eligibility screen")])
    add_rows("external_data_denylist.csv", [
        dict(dataset_id="CXG_JAX_SCIRNASEQ3", description="CELLxGENE sci-RNA-seq3 whole-embryo atlas collection (31 datasets; TS12-TS27)",
             stages="TS12-TS27", verdict="deny", sha256="", reason="every dataset spans TS16-TS21; TS22 overlaps E13.5; not acquired"),
        dict(dataset_id="GSE154715", description="Wt1 lineage EPDC/EC scRNA-seq", stages="E12.5,E14.5,E16.5", verdict="deny", sha256="",
             reason="contains an E12.5 sample (protected); not acquired"),
        dict(dataset_id="GEO_SCREEN_PROTECTED_23", description="23 GEO heart series whose title/summary name a stage in (E9.5, E13.5]",
             stages="window", verdict="deny", sha256="", reason="see gov_raw/geo_screen.csv; not acquired")])
    print(json.dumps([(e["file"], e["sha256"][:12]) for e in ents]))


if __name__ == "__main__":
    step = sys.argv[1]
    if step == "wang_subset":
        wang_subset(sys.argv[2], int(sys.argv[3]), int(sys.argv[4]))
    else:
        globals()[step]()
