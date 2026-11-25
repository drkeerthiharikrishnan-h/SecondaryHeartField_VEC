# SPRINT heart — file preparation for T2:heart:test_extrap (format gate only)
Team Second Heart Field, P3, 21 Nov 2026. Nothing was uploaded. No local score of any kind was computed. `scorer.score_file` was not called. No leaderboard, board_client, AR/.secrets, harness_v17, harness_v18 or harness_v17.zip was opened. The only network call was the contract GET made by `validate_submission.py` (2 runs, 2 GETs).

## Deviations
1. **docs_p3 fix.** I applied the lead's post-dispatch fix. I removed the `ar_ws/docs_p3` symlink and copied `AR/docs_p3` into the workspace. The gate then wrote its snapshot `index_2026-11-21.json` into the workspace copy, not into AR. The gate code itself was not changed.
2. **Panel file resolved by the gate.** The gate resolves the panel by sha and picks the first match on disk. That is `docs/T2__heart__val_extrap.genes.txt`. It is byte-identical to `docs_p3/T2__heart__test_extrap.genes.txt` (both sha256 `bf40079bfb50c78d9360905156bd7fd8b39e711ad0cc44866e6dac3f7e9999fa`). Its gene-list sha16 is `a9a553108e19acb6`, which equals the contract `genes_sha256`. The content is not substituted.
3. **Own builder.** The builder is my own script, `sprint/heart_prep.py`. I did not use `lanes.t2_heart.build_H`, because `build_H` has no restriction argument. I also did not import the lanes, to avoid importing `scorer`. The script copies the `build_H` conventions: csr float32 X, var = panel order with no columns, obs `celltype` and `cm_celltype`, float32 `spatial_3D`, and a `uns['t2_heart_build']` record. One difference: the scaling centroid is the centroid of the full restricted set. (`build_H` uses the full-donor centroid.)
4. **Subsampling.** Both restrictions exceed 25,179 cells. Both were subsampled uniformly with seed 0 to 20,000, as the brief requires. Strict: 46,285 → 20,000 (43.2 %). Inclusive: 59,510 → 20,000 (33.6 %).
5. **Tool holds.** The sandbox held four calls with "safety check could not run". Three of them were re-raised unchanged and ran. These were the docs_p3 fix, the hashing and the marker table. One optional diagnostic was not run: 2.5–97.5 % percentile spatial extents. Spatial extent is therefore given as min–max only.
6. **When the rule was fixed.** I fixed the heart rule after seeing the cell-type vocabulary and the per-type marker table. I fixed it before computing any restricted count, size, contiguity or build. No score was involved at any point.
7. **Atlas ratio source.** The ratio 1.53–1.77 is taken as quoted in the D1 note. I did not re-read the atlas paper or `prelock_v15/t2_heart_sizes.json`. The lane source comment quotes a window of 1.48–1.77; I did not use it.
8. **Markers missing from the panel.** Tnnt2, Nkx2-5 and Actc1 are not in the panel. I also used Ttn, Myl4 and Myh7 for myocardium. The full list of absent markers is in §B2.
9. **sha checks.** All sha256 values named in the brief match. There is no mismatch to report.

## A. File (a): E9.5 heart × 2.0, 20,000 cells (exists; not re-saved)
### A1. sha256
| file (AR/cache_v15/t2_heart_runB/) | sha256 | first 16 | brief |
|---|---|---|---|
| T2_heart_E12.5_fromE9.5_s2.00_n20000_seed0.h5ad | b2f5c4a41f9f07e867e4a7eb771299794a82d9bb46f5d8e5648742f65214cfb0 | b2f5c4a41f9f07e8 | ✓ |
| T2_heart_E12.5_fromE9.5_s2.00_n20000_seed0_v17.h5ad | 68c3eff7c0891e2b38669b5d85530f1e2c217cca532c982c357f30691eb18efc | 68c3eff7c0891e2b | ✓ |

### A2. The two copies compared
| item | result |
|---|---|
| X | identical: csr float32, same data, indices and indptr |
| var_names order | identical; equals the 500-gene panel order |
| obs | identical index; `celltype` and `cm_celltype` identical, including category lists |
| obsm['spatial_3D'] | identical (float32, 20000 × 3) |
| uns | one difference: `uns/t2_heart_build/donor` |
| HDF5 objects compared | 29; only the one above differs |

- The donor string is `/Users/keerthi/Desktop/Virtual Embryo Challenge/agent_run/data_t2/E9.5.h5ad` in seed0.
- It is `data_t2/E9.5.h5ad` in seed0_v17.
- This is the relative-path change of lane edit E3.
- The scored content (X, genes, coordinates) is identical in the two files.

### A3. Format gate (live contract), both copies
Contract source: `live (https://virtualembryo.ai/challenge/panels/index.json) == index_2026-11-21.json`. The board entry reads:
`{'key': 'T2:heart:test_extrap', 'task': 'T2', 'n_genes': 500, 'genes_file': 'T2__heart__test_extrap.genes.txt', 'genes_sha256': 'a9a553108e19acb6', 'needs_coords': True, 'obs_required': [], 'obsm_required': ['spatial_3D'], 'min_cells': 1000, 'max_cells': 34641}`.

| file | status | cells (contract range) | genes | X | rowsum median | coords | fails | warning |
|---|---|---|---|---|---|---|---|---|
| ..._seed0.h5ad | WARN | 20000 [1000, 34641] | match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt) | csr_matrix float32 finite=True min=2.51 | 10000.0 | spatial_3D(20000, 3) | none | contract cells [1000, 34641] differ from the scorer's real limits [500, 25179] (observed rejection 29 Oct) |
| ..._seed0_v17.h5ad | WARN | same | same | same | 10000.0 | spatial_3D(20000, 3) | none | same |

- Both files are inside both caps: the contract range 1,000–34,641 and the scorer cap 500–25,179.
- The only warning is the standing disagreement between those two caps. It is not a fault of either file.
- X min is the smallest stored non-zero value.

### A4. Source verification (from the file itself)
| check | result |
|---|---|
| obs_names found in AR/data_t2/E9.5.h5ad | 20,000 / 20,000, unique |
| rows = `default_rng(0).choice(53742, 20000, replace=False)`, sorted | yes, identical |
| X equals the E9.5 X rows (E9.5 X = its log1p layer) | exactly equal |
| coords = (C − c₀)·2.0 + c₀, c₀ = full E9.5 centroid, float32 | exactly equal (max abs diff 0.0) |
| fitted isotropic factor | 2.0000000000 |
| RMS radius: full E9.5 / source subset / file (a) | 334.97 / 335.49 / 670.97 µm (ratio 2.0000) |

**Finding:** the E9.5 source is not heart-only either.
- Pharyngeal mesoderm (Dorsal-PAM, Lateral-PAM, aPHM, pPHM) is 19.5 % of its 53,742 cells.
- It also contains Foregut, SE, NCC, BEC, Hepatocytes, ST and Branch Arch.
- The heart-only subset of E9.5 has an RMS radius of 277.0 µm. That subset uses the same rule as below (V-CM, A-CM, SV-CM, OFT-CM, Chamber-Endo, Cush-EndoMT-Endo, Proepi; 21,342 cells).
- So the 335 µm baseline in the D1 note is also dissection-biased.
- File (a) at ×2.0 has an RMS radius of 671 µm. A heart-only E9.5 set at ×2.0 would be about 554 µm.

## B. File (b): E10.5 cells restricted to the heart
### B1. The E10.5 file
| item | value |
|---|---|
| path | AR/data_p3/E10.5.h5ad, sha256 d6b37967f9cf3533091964cd07421c48a5c7c04628e9321123a426cb2a9c7e8b (d6b37967f9cf3533) |
| cells × genes | 167,864 × 500; var order = panel |
| X | csc float32, equals the `log1p` layer; layers `counts`, `log1p` |
| obs | `celltype` (23 types), `cm_celltype` (9: aCM3/4/5, vCM3/4/5, OFT-CM, SV-CM, Unknown) |
| obsm | `spatial_2D`, `spatial_3D` (float64) |
| spatial extent (min–max, µm) | x −626 to 679, y −767 to 798, z −433 to 347; RMS radius 441.55 µm |
| pharyngeal mesoderm | Dorsal-PAM 26,634 + Late-a-PHM 22,490 = 29.3 % (matches the D1 note's 29 %) |

celltype counts: Dorsal-PAM 26,634; Late-a-PHM 22,490; Peri 15,816; V-CM 9,782; Branch Arch 9,742; DMP 9,595; A-CM 9,502; Epi 7,563; BW 7,475; Chamber-Endo 6,972; Hepatocytes 5,533; BEC 5,308; NCC 4,444; Cush-EndoMT-Endo 4,093; Great Artery Endoth 3,630; Unknown 3,299; SV-CM 3,098; OFT-CM 2,654; Bronchus 2,654; Valve-EndoMT-Endo 2,621; early-VEC 2,392; SE 1,842; HEM-Endoth 725.

Non-heart tissue present:
- pharyngeal mesoderm and pharyngeal arch (Dorsal-PAM, Late-a-PHM, Branch Arch);
- body wall (BW);
- liver (Hepatocytes) and foregut/lung endoderm (Bronchus);
- neural crest (NCC);
- surface ectoderm (SE);
- vascular and hemogenic endothelium (BEC, early-VEC, HEM-Endoth);
- pericardium (Peri);
- Unknown.

### B2. Heart rule (written into `sprint/heart_prep.py` as constants; it covers the 23 types exactly)
| set | types | anatomical reason |
|---|---|---|
| strict | V-CM, A-CM, SV-CM, OFT-CM | myocardium of ventricle, atrium, sinus venosus (inflow) and outflow tract |
| strict | Chamber-Endo | endocardium |
| strict | Cush-EndoMT-Endo, Valve-EndoMT-Endo | cushion and valve mesenchyme (EndoMT) |
| strict | Epi | epicardium |
| inclusive adds | DMP | dorsal mesenchymal protrusion: posterior SHF at the venous pole, forms the atrial septum |
| inclusive adds | Great Artery Endoth | endothelium of the great arteries at the arterial pole (OFT-adjacent) |
| excluded | Dorsal-PAM, Late-a-PHM, Branch Arch | pharyngeal mesoderm and arch |
| excluded | Peri | pericardium (the sac, not the heart); ambiguous, see below |
| excluded | BW, Hepatocytes, Bronchus, NCC, SE, Unknown | body wall, endoderm, neural crest, ectoderm, unannotated |
| excluded | BEC, early-VEC, HEM-Endoth | non-cardiac vascular or hemogenic endothelium |

Blood:
- There is no erythroid type in the vocabulary.
- Gata1 is detected in ≤ 3 % of cells of every type.
- BEC is endothelial: Pecam1 78 %, Cdh5 63 %, Gata1 0 %.
- So the "blood unless intracardiac" clause does not apply to any type.

Marker check: fraction of cells expressing at least one panel marker of the class (full table in `E105_marker_check.csv`). The marker classes are:
- myocardium: Myl7, Ttn, Myl4, Myh7, Nppa;
- endocardium: Pecam1, Cdh5, Nfatc1, Npr3;
- cushion: Twist1, Postn;
- epicardium: Tbx18, Upk3b, Aldh1a2, Wt1, Tcf21.

Absent from the panel: Tnnt2, Nkx2-5, Actc1, Myh6, Myl2, Kdr, Tie1, Tek, Tbx20, Sox9, Hba-x, Hbb-y.

| type | set | myocardium | endocardium | cushion | epicardium | own class ≥ 0.5 |
|---|---|---|---|---|---|---|
| V-CM | strict | 0.996 | 0.345 | 0.157 | 0.268 | pass |
| A-CM | strict | 0.975 | 0.228 | 0.163 | 0.337 | pass |
| SV-CM | strict | 0.925 | 0.268 | 0.344 | 0.743 | pass |
| OFT-CM | strict | 0.980 | 0.203 | 0.294 | 0.211 | pass |
| Chamber-Endo | strict | 0.715 | 0.908 | 0.203 | 0.135 | pass |
| Cush-EndoMT-Endo | strict | 0.360 | 0.497 | 1.000 | 0.176 | pass |
| Valve-EndoMT-Endo | strict | 0.431 | 0.568 | 0.926 | 0.132 | pass |
| Epi | strict | 0.559 | 0.167 | 0.431 | 0.980 | pass |
| DMP | incl. | 0.140 | 0.243 | 0.428 | 0.471 | — |
| Great Artery Endoth | incl. | 0.089 | 0.928 | 0.221 | 0.443 | — |
| Dorsal-PAM | excl. | 0.046 | 0.201 | 0.904 | 0.243 | — |
| Late-a-PHM | excl. | 0.062 | 0.196 | 0.342 | 0.784 | — |
| Peri | excl. | 0.143 | 0.160 | 0.894 | 0.342 | — |
| BEC | excl. | 0.095 | 0.897 | 0.692 | 0.289 | — |
| early-VEC | excl. | 0.274 | 0.906 | 0.678 | 0.098 | — |

How much the marker check can show:
- All 8 strict types pass.
- The myocardium class discriminates well: ≥ 0.925 in the four CM types and ≤ 0.274 in every excluded type.
- The endocardium and cushion classes do not discriminate. Vascular endothelium (BEC, early-VEC, HEM-Endoth) reaches 0.90–0.93 for endocardium. Pharyngeal and body-wall mesenchyme reaches up to 0.90 for cushion.
- So for those types the boundary rests on the annotation and the anatomy, not on the markers.
- Chamber-Endo shows 0.715 for myocardium markers. This is probably signal from adjacent myocardium (not tested).
- Per-gene marker details for DMP: Tbx5 47 %, Osr1 25 %, Hcn4 21 %. For Epi: Tbx18 95 %, Upk3b 42 %, Aldh1a2 56 %, Wt1 1 %.

The ambiguous boundary is Peri (15,816 cells).
- It is mesenchymal: Twist1 89 %, Col1a1 80 %, Tbx5 40 %, Hcn4 25 %.
- 26.5 % of Peri cells lie within 20 µm of a strict cell.
- I excluded it from both sets, because the pericardium is not heart tissue and not an OFT/SHF type.

Spatial contiguity: kNN graph (k = 15) with edges ≤ r, then connected components. Median nearest-neighbour distance is 8.96 µm (strict) and 8.81 µm (inclusive).

| restriction | n | r = 20 µm: outside largest comp. | r = 30 µm | r = 50 µm | second-largest comp. at 50 µm |
|---|---|---|---|---|---|
| strict | 46,285 | 9.2 % (1,921 comps) | 7.4 % (1,071) | 1.25 % (274) | 48 cells |
| inclusive | 59,510 | 11.6 % (2,938) | 8.8 % (1,418) | 0.73 % (193) | 26 cells |

- At 50 µm (about 5.6 nearest-neighbour spacings), 98.75 % of strict cells and 99.27 % of inclusive cells form one component.
- The remainder is many small fragments, none larger than 48 cells.
- Min–max extents of the restricted sets are nearly as large as the whole sample:
  - strict: x −598 to 605, y −758 to 678, z −433 to 347;
  - inclusive: x −615 to 650, y −758 to 779.
- The percentile extents that would show whether this comes from scattered outliers were not computed (Deviation 5).

### B3. Growth scale
RMS radius (µm) from released data, computed in this session:

| set | E9.5 | E10.5 | step E9.5→E10.5 |
|---|---|---|---|
| full file (dissection-biased) | 334.97 | 441.55 | ×1.318 |
| strict heart (E9.5 equivalent uses Proepi) | 277.01 | 352.68 | ×1.273 |
| inclusive heart | 290.12 | 372.22 | ×1.283 |

Derivation by the D1 method for the E10.5 → E12.5 horizon:
- The D1 chain is (measured E9.5→E10.5 step) × (atlas E10.5→E12.5 cube-root volume ratio, 1.53–1.77).
- With an E10.5 donor the first factor is 1.
- So **the derived scale s1 = ×1.65**, the geometric midpoint, with a **range of ×1.53–1.77**.
- Cross-checks:
  - continuing the heart-restricted E9.5→E10.5 log step for 2 days gives ×1.62 (strict) and ×1.65 (inclusive);
  - continuing the biased full-file step gives ×1.74;
  - the D1 ladder fits (×1.8–1.9 over 3 days), rescaled to 2 days, give ×1.48–1.53.

Implied E12.5 RMS radius (µm), from the full restricted set:

| restriction | ×1.53 | ×1.65 | ×1.77 | ×2.0 |
|---|---|---|---|---|
| strict (352.68) | 539.6 | 581.9 | 624.2 | 705.4 |
| inclusive (372.22) | 569.5 | 614.2 | 658.8 | 744.4 |

**×1.65 is the scale consistent with the D1 derivation.** D1's ×2.0 is a 3-day factor (E9.5→E12.5). Applied to E10.5 cells over a 2-day horizon, it exceeds the atlas upper bound of 1.77. ×2.0 was built verbatim only so the owner can choose.

### B4–B5. Built files (all in this workspace; read back and verified)
| file | restriction | n restricted → n in file | scale | RMS before → after (µm) | fitted factor | X = source | var = panel | coords = formula |
|---|---|---|---|---|---|---|---|---|
| T2_heart_E12.5_fromE10.5heart_strict_s1.65_n20000.h5ad | strict | 46,285 → 20,000 (uniform, seed 0) | 1.65 | 352.40 → 581.46 | 1.6500 | ✓ | ✓ | ✓ |
| T2_heart_E12.5_fromE10.5heart_strict_s2.00_n20000.h5ad | strict | 46,285 → 20,000 (uniform, seed 0) | 2.00 | 352.40 → 704.80 | 2.0000 | ✓ | ✓ | ✓ |
| T2_heart_E12.5_fromE10.5heart_inclusive_s1.65_n20000.h5ad | inclusive | 59,510 → 20,000 (uniform, seed 0) | 1.65 | 372.99 → 615.44 | 1.6500 | ✓ | ✓ | ✓ |
| T2_heart_E12.5_fromE10.5heart_inclusive_s2.00_n20000.h5ad | inclusive | 59,510 → 20,000 (uniform, seed 0) | 2.00 | 372.99 → 745.99 | 2.0000 | ✓ | ✓ | ✓ |

All four files share these properties:
- X is csr float32, read back equal to the E10.5 X rows.
- obs has `celltype` and `cm_celltype`, and obs_names equal the source rows.
- `spatial_3D` is float32 and equals (C − c₀)·s + c₀, with c₀ = centroid of the full restricted set.
- `uns['t2_heart_build']` records the donor, scale, n, seed, restriction types and "expression_edits: none".
- The strict files contain exactly the 8 strict types. The inclusive files contain those 8 plus DMP and Great Artery Endoth.

Format gate (live contract, identical to the `index_2026-11-21.json` snapshot) for board T2:heart:test_extrap:
- All four are WARN. Fails: none.
- Cells: 20000, inside [1000, 34641] and inside the scorer cap [500, 25179].
- Genes: match (500 genes, sha a9a553108e19acb6, T2__heart__val_extrap.genes.txt).
- X: csr_matrix float32 finite=True. The minimum stored value is 3.32 for strict and 3.35 for inclusive.
- rowsum median 10000.0; coords spatial_3D(20000, 3).
- The only warning: "contract cells [1000, 34641] differ from the scorer's real limits [500, 25179] (observed rejection 29 Oct)".

## C. Owner table
| file | source stage | restriction | n cells | scale | RMS after (µm) | gate | sha256 (first 16) | what we do not know |
|---|---|---|---|---|---|---|---|---|
| (a) AR/cache_v15/t2_heart_runB/T2_heart_E12.5_fromE9.5_s2.00_n20000_seed0.h5ad | E9.5 (train) | none (whole dissection; 19.5 % pharyngeal mesoderm in source) | 20,000 | 2.00 | 670.97 | WARN (cap note only), no fails | b2f5c4a41f9f07e867e4a7eb771299794a82d9bb46f5d8e5648742f65214cfb0 (b2f5c4a41f9f07e8) | Whether the E12.5 target includes non-heart tissue. The ×2.0 rationale used a dissection-biased 335 µm baseline (heart-only E9.5 is 277 µm). The earlier "no E10.5 cells (MMD floor)" judgment cannot be checked from permitted evidence. |
| (a′) same, _seed0_v17.h5ad | E9.5 | none | 20,000 | 2.00 | 670.97 | WARN, no fails | 68c3eff7c0891e2b38669b5d85530f1e2c217cca532c982c357f30691eb18efc (68c3eff7c0891e2b) | Same as (a). Scored content identical to (a); only the uns donor string differs. |
| T2_heart_E12.5_fromE10.5heart_strict_s1.65_n20000.h5ad | E10.5 (val) | strict | 20,000 | 1.65 | 581.46 | WARN, no fails | 29d5275cb9eb1c4fd16ef2a8b648d828662d141f1b0e11e1079cead763d8c1fc (29d5275cb9eb1c4f) | Target dissection and composition at E12.5. A heart-only donor removes adjacent tissue the target may contain. Scale range 1.53–1.77. |
| T2_heart_E12.5_fromE10.5heart_strict_s2.00_n20000.h5ad | E10.5 | strict | 20,000 | 2.00 | 704.80 | WARN, no fails | aa9e4541214e5ac670057bd94a6f832ce3c13032cec22170c259a521ee71dc9d (aa9e4541214e5ac6) | As above. ×2.0 lies above the atlas range for a 2-day horizon. |
| T2_heart_E12.5_fromE10.5heart_inclusive_s1.65_n20000.h5ad | E10.5 | inclusive (+DMP, +Great Artery Endoth) | 20,000 | 1.65 | 615.44 | WARN, no fails | 5b475f969d40317631e7ccd9d0d33e0cf74f66f82d345a4ab472e4b609751384 (5b475f969d403176) | As strict. Whether the pole tissues belong in the target. Peri is excluded although 26.5 % of it lies within 20 µm of heart cells. |
| T2_heart_E12.5_fromE10.5heart_inclusive_s2.00_n20000.h5ad | E10.5 | inclusive | 20,000 | 2.00 | 745.99 | WARN, no fails | 2a6bfdc2555bb3cabf4f5e520294e7f3c2c12e0d43c4e9ef3e9d1bfd0e166a86 (2a6bfdc2555bb3ca) | As above, plus ×2.0 is above the atlas range. |

Plain statements:
- None of these files has a local score.
- No local score was computed in this sprint, because the local heart replica is invalid for an E12.5 target.
- An expected live score cannot be given from local evidence for any of them.
- File (a)'s earlier estimate rested on reasoning that is now under question: the ×2.0 baseline and the case against E10.5 cells.
- All six files pass the format gate with no fails. The choice between them cannot be made from the evidence here.

## D. Leaderboard
No leaderboard entry was looked at, used or mentioned.

## Artifacts
`sprint/heart_prep.py` (builder and checks), `heart_prep_results.json` (all numbers above), `E105_marker_check.csv`, `gate_fileA.json`, `gate_fileB.json`, and the four .h5ad files.
