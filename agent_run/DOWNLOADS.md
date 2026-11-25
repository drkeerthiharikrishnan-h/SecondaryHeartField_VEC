# External downloads (started 25 Oct 2026, ~22:00 IST, by the operator in Terminal tabs)

**Governance rule:** nothing under `*/raw/` is read for expression until a governance step has run with a reviewer.
That step keeps only cells/samples at <= E9.5 or >= E14.0 (T1 window (E9.5, E13.5] removed, with a margin),
records the kept/removed counts in `external/acquisition_manifest.json`, and then deletes the raw file.

| Folder | File | Source | Size | Contains window stages? | Governance step | Status |
|---|---|---|---|---|---|---|
| `desoysa2019/raw` | GSE126128_AllTimePoints_WT_10X.csv.gz | GEO GSE126128 (de Soysa 2019) | 1.3 GB | no (E7.75/E8.25/E9.25 WT only) | `harness_v4/desoysa_prep.py` (gem-group to stage map; log values to counts) | downloading; then the overnight script runs it |
| `omg2024/` | omg_cardiomyocytes_allowed.h5ad | CELLxGENE 57b15e23 (OMG, Qiu 2024) | 0.3 GB | **removed** (18,734 cells at E9.75-E13.75) | `harness_v4/omg_prep.py` (fixed parser) | done; raw deleted |
| `omg2024_endo/raw` | omg_endothelium.h5ad | CELLxGENE 361eef7c (OMG Endothelium) | 3.9 GB | **yes** | omg_prep pattern | downloading (Terminal) |
| `omg2024_more/raw` | omg_hepatocytes.h5ad, omg_primitive_erythroid.h5ad, omg_lung_airway.h5ad, omg_mesoderm.h5ad (in this order) | CELLxGENE OMG subsets | 3.5 + 0.9 + 0.8 + 40 GB | **yes** | omg_prep pattern; Mesoderm read from disk in chunks (backed mode) | downloading (Terminal) |
| `omg2024_more/raw` | omg_epithelial.h5ad | CELLxGENE OMG Epithelial cells | 6.9 GB | **yes** | omg_prep pattern | downloading (Terminal) |
| `li2016/raw` | GSE76118_RAW.tar | GEO GSE76118 (Li 2016, Wu lab) | 426 MB | **yes**: E10.5 (1,536 samples) and "day 10" (274) | extract ONLY the E8.5 (143) and E9.5 (1,288) GSM files by ID from the series matrix; never untar wholesale | downloading (Terminal) |

**Not downloaded:** DeLaughter 2016 (accession to be verified), OMG Definitive erythroid / White blood cells / PNS glia
(not cardiac), Spateo E11.5 heart (in the window).

Resume any interrupted download by re-running the same command (`curl -C -`).

## After-downloads automation (25 Oct ~22:10 IST)
`run_after_downloads.sh` (Terminal tab "After downloads") waits for every download above and for pass 1, verifies each file (resuming incomplete ones), then:
- runs governance (`harness_v4/omg_pseudobulk.py` per OMG file: only <= E9.5 / >= E14.0 pseudobulks kept, raw deleted after success; `harness_v4/li2016_prep.py`: e8.5/e9.5 GSMs only);
- runs local learning pass 2 (`T1LOOP_TAG=_v2`), with results in `final_t1loop_v2/REPORT.md`.

Reviewer agent at 09:00 IST, 26 Oct, writes `final_t1loop_v2/REVIEW.md`. No uploads and no API calls anywhere.
