# DATA_SOURCES (v6 run, 2026-09-25)

Every file that entered any computation, with its role. SHA-256 hashes: `checksums.sha256`; provenance: `acquisition_manifest.json`;
eligibility: `external_data_allowlist.csv` / `external_data_denylist.csv`; gate: `preflight.py` (run before every generation, test in `preflight_test.json`).

| dataset | stages used | role | enters a submission? |
|---|---|---|---|
| Challenge E8.5 / E9.5 (Chi lab, UCSD; credit Dr Qingquan Zhang and Dr Neil Chi; unpublished, never redistributed) | E8.5, E9.5 | model training; E9.5 cells are the only emitted cells | yes (transformed/resampled E9.5 cells only) |
| Imaz-Rosshandler et al. 2024 extended mouse organogenesis atlas (cached subset) | E7.5-E9.5 | six extrapolation proxy boards | no |
| de Soysa et al. 2019, GSE126128 (WT) | E7.75, E8.25, E9.25 | one extrapolation proxy board (h = 2) | no |
| Feng et al. 2022, GSE193346 (HeartMat, CELLxGENE) | E14.5 only | family-level composition endpoint for E12.5 | no (shares only) |
| atlas_CM_permitted.h5ad | - | DENIED (contains TS16-TS21) | no |

Rule basis: Data page p8 (protected window after E9.5 up to and including E13.5; > E13.5 allowed if disclosed; exactly E9.5 permitted).
No pretrained models or embeddings were used. Public documentation used as information: index.json (anchors, cell limits),
the Data page (scorer 10% subsampling; listed target file sizes), veckit source (commit 46d41e63f42a).
