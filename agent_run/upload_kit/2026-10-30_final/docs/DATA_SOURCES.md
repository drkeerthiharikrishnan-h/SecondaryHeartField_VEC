# Data sources (disclosure, Official Rules 2026-08-26 s10)

Challenge data credit: Dr Qingquan Zhang and Dr Neil Chi (UCSD), Virtual Embryo Challenge release.

| Source | Stages used | Tasks | Role | Why it is permitted |
|---|---|---|---|---|
| T1 Multiome RNA E8.5, E9.5 | E8.5, E9.5 | T1 | donor cells, within-type change | released training stages |
| T2 3D MERFISH heart E8.25, E8.75, E9.5 | E8.25, E8.75, E9.5 | T1, T2 | T1: shared state vocabulary (classifier on E9.5 labels transferred to T1 cells over the 500 shared genes) and E8.75 -> E9.5 heart composition ladder; T2: donors, positions | released; all stages <= E9.5, outside T1's protected window (E9.5, E13.5] and not between E8.25-E8.75 |
| T2 3D MERFISH embryo E7.25, E8.0 | E7.25, E8.0 | T2 | donors, positions | released bracketing stages |
| T3 Mab21l2 KO E9.5 and matched WT E9.5 | E9.5 | T3 | sparsity / magnitude template of a specific knockout (direction not used) | released training knockout |
| T3 matched WT E8.75 (= T2 E8.75) | E8.75 | T3 | donor cells, positions, Gata4 within-state co-variation | released reference |
| Feng W. et al. 2022, mouse heart maturation, Drop-seq; CELLxGENE 731e0ae7-e600-470f-a6dc-8c35c28d6c3d | **E14.5 only read**; subset file holds E14.5, E16.5, E18.5; P0, P4, P7 removed by sample before any expression was read | T1, T2 heart extrapolation | per-lineage late maturation direction, platform-corrected; late cells never enter a prediction | after E13.5, stage stated (sample-level donor ids HeartMat_E14.5_r1-r3) |
| OMG atlas cardiomyocytes (Qiu C. et al. 2024 Nature; CELLxGENE 57b15e23) | E8.5-E9.5 and E14.0-E19.5 kept; 18,734 cells at E9.75-E13.75 removed by sample before expression was read | T1 | cross-dataset myocyte ladder, late myocyte direction | outside (E9.5, E13.5] with a margin |
| Qualitative developmental biology: R.R. Markwald (cushion EndoMT, periostin), C.B. Kern (cushion ECM, versican/ADAMTS), A. Wessels (dorsal mesenchymal protrusion from dorsal mesocardium / pSHF), classic proepicardium and cardiac neural crest literature | none (no measured data) | T1 | the SIGN (+) of emergent-state tilts on states already present at <= E9.5 | no gene list, figure or value measured E10.5-E12.5 is used |

Not used, by rule: anything staged in (E9.5, E13.5] (e.g. Spateo E11.5 heart); T1 E8.5 scRNA for T2 (E8.5 is a
held-out heart stage for T2); any Gata4, Gata6 or beta-catenin mutant data, other alleles or phenocopies;
pretrained foundation models whose corpus may include protected stages.


## Mechanism-only literature priors (direction only; no window-stage findings, values or text)

| State / programme | Sign | Mechanism | Literature |
|---|---|---|---|
| Cush-EndoMT-Endo | + | endocardium undergoes EndoMT into cushion mesenchyme, later remodelled into valves | Markwald RR; Kern CB (cushion ECM, versican/ADAMTS); Yutzey KE (valve progenitors) |
| DMP | + | dorsal mesocardium / posterior SHF mesenchyme protrudes into the atria and drives AV septation | Wessels A; Black BL (SHF enhancers) |
| Proepi | + | proepicardium spreads into the epicardium, which gives rise to EPDC fibroblasts and smooth muscle | Evans SM; Zhou B; Wessels A (epicardially derived fibroblasts) |
| A-CM | + | inflow / atrial chamber myocardium balloons from the primary tube | Christoffels VM; Moorman AF |
| V-CM | + | ventricular chamber myocardium proliferates and splits into trabecular and compact layers | Olson EN (Hand2, Mef2c, Nkx2-5 programmes); Pu WT |
| OFT-CM | + | anterior SHF adds myocardium to the outflow tract and right ventricle | Black BL; Evans SM; Kelly RG |
| Branch Arch | + | cardiac neural crest migrates into the outflow tract for septation and smooth muscle | Kirby ML; Srivastava D (Hand2 in crest) |
| Great Artery Endoth | + | pharyngeal arch artery endothelium remodels into the great arteries | Srivastava D |
| Dorsal-PAM | - | SHF progenitor pools deplete as they are deployed into the heart | Black BL; Evans SM |
| Lateral-PAM | - | SHF progenitor pools deplete as they are deployed into the heart | Black BL; Evans SM |
| myocyte genes up | + | cardiomyocytes shift from glycolysis to oxidative metabolism and mature sarcomere / Ca2+ handling | Molkentin JD; Olson EN; Kelly DP (PGC-1a) |
| myocyte genes down | - | embryonic glycolytic and heterochronic (Lin28/Let-7) programmes decline with maturation | Daley GQ (Lin28); Molkentin JD |

