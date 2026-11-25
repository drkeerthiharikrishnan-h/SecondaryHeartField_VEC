# DATA_SOURCES (v9 run, 2026-10-02)

Provenance: `governance/acquisition_manifest.json`; eligibility: `governance/external_data_allowlist.csv` / `external_data_denylist.csv`.
Registration code: `governance/gov_v9.py`. Every file was registered before its expression was read. `governance/preflight.py` PASS on every input read.

| dataset | citation / accession | stages used | role | enters a submission? |
|---|---|---|---|---|
| Challenge E8.5 / E9.5 (Chi lab, UCSD). Credit: **Dr Qingquan Zhang and Dr Neil Chi**. Unpublished; not redistributed. | virtualembryo.ai release | E8.5, E9.5 | training; E9.5 is the only emission source | yes: transformed real E9.5 cells only |
| T1 gene panel | release | – | var order | format |
| Feng et al. 2022 Nat Commun, HeartMat (Drop-seq), CELLxGENE harmonised | GEO GSE193346 / GSE150817; artifact 40d1999c | **E14.5 only** (donor_id `HeartMat_E14.5_r1-r6`, stage_day E14, TS22; 8,889 cells); 40,880 later-stage cells never read | M1/M3 late direction (consensus); E12.5 composition endpoint | no (gene vectors and family shares only) |
| Wang et al. 2026 Cardiovasc Res 10.1093/cvr/cvaf264 (PMID 41329636), 10x 3′ v3.1 | GEO GSE294340: GSM8902707, GSM8902708 (controls) | E14.5 ventricles; 18,969 QC cells; eKO samples never downloaded | same-platform cross-check; consensus M1/M3 | no |
| Imaz-Rosshandler et al. 2024 Development 10.1242/dev.201867 (subset ccb82afd) | – | E7.5-E9.5 (Pooled, EP, Anterior, Medial) | M1/M2/M3/M4 bracket proxies only | no |
| de Soysa et al. 2019 Nature 10.1038/s41586-019-1414-x (GSE126128; 90b7c72e) | – | ≤ E9.25 | (v8 proxies; not used in v9) | no |
| MOSTA, Chen et al. 2022 Cell 10.1016/j.cell.2022.04.003 (CNGB STDS0000058) | E9.5_E1S1 (sha 2e1745c7…) | downloaded, **never read** | M5 not run (E14.5_E1S3 download failed) | no |
| literature priors (`lit/literature_priors.tsv`, `lit/prior_E12.5.json`) | family-level only | – | E12.5 composition β 0.4 | no |
| CELLxGENE / GEO catalogue metadata | `gov_raw/` | – | eligibility screen | no |
| **DENIED:** atlas_CM_permitted (d2dc07a9); the CELLxGENE sci-RNA-seq3 embryo collection (TS12-TS27); GSE154715 (contains E12.5); 23 GEO series naming window stages; MOSTA E10.5-E13.5 sections; pretrained foundation models | – | – | never read or acquired | no |

Protected window: no measured data from after E9.5 up to and including E13.5 (including somite and Theiler aliases) entered anything in this run.
