"""Shared heart state vocabulary across tasks.

A classifier is trained on the same-lab 3D MERFISH E9.5 heart labels (500-gene panel), which resolve states
the T1 scRNA annotation lumps together (Cush-EndoMT-Endo, DMP, Proepi, Great Artery Endoth, early-VEC, A-CM vs
V-CM), and is transferred onto T1 E9.5 cells over the same 500 genes. To bridge the two assays, each cell is
renormalised over the shared panel only, log1p, and each gene is z-scored within its own dataset.
"""
from __future__ import annotations

import numpy as np
from scipy import sparse

# MERFISH heart labels -> lineage family, shared with T1 (vec.model.FAMILY) and T3
MERFISH_FAMILY = {
    "V-CM": "CM", "A-CM": "CM", "SV-CM": "CM", "OFT-CM": "CM", "IFT-CM": "CM",
    "Chamber-Endo": "ENDO", "Cush-EndoMT-Endo": "ENDO", "BEC": "ENDO", "early-VEC": "ENDO",
    "Great Artery Endoth": "ENDO", "Endo": "ENDO", "Intra-Endoth-1": "ENDO", "Intra-Endoth-2": "ENDO",
    "Dorsal-PAM": "SHF", "Lateral-PAM": "SHF", "pPHM": "SHF", "aPHM": "SHF", "DMP": "SHF",
    "PAM-1": "SHF", "PAM-2": "SHF", "PAM-3": "SHF", "PAM-4": "SHF",
    "Proepi": "EPI", "ST": "EPI", "JCF": "EPI", "Peri": "PERI",
    "Foregut": "ENDODERM", "Hepatocytes": "ENDODERM", "D-FG": "ENDODERM", "a-FG": "ENDODERM", "Lateral FG": "ENDODERM",
    "SE": "ECTO", "Neural Tube": "ECTO", "pSE": "ECTO", "Branch Arch": "NCC", "NCC": "NCC",
}

# emergent programs as transferred MERFISH states; signs from qualitative literature only (no measured
# window data): AV cushion EndoMT then OFT cushions (Markwald; Kern on cushion ECM), the dorsal mesenchymal
# protrusion from dorsal mesocardium / pSHF (Wessels), proepicardium spreading into epicardium, cardiac
# neural crest entering the outflow tract, chamber (atrial and ventricular) myocardium ballooning.
STATE_PROGRAMS = {"Cush-EndoMT-Endo": +1, "DMP": +1, "Proepi": +1, "Branch Arch": +1, "A-CM": +1, "V-CM": +1,
                  "Great Artery Endoth": +1}


def _panel_z(C):
    C = sparse.csr_matrix(C, dtype=np.float64)
    rs = np.asarray(C.sum(1)).ravel(); rs[rs == 0] = 1
    X = np.log1p(np.asarray(C.multiply(1e3 / rs[:, None]).todense()))
    mu, sd = X.mean(0), X.std(0); sd[sd == 0] = 1
    return (X - mu) / sd


def transfer(merfish_counts, merfish_labels, target_counts, seed=0, min_cells=200):
    """Fit on MERFISH, report held-out accuracy, return (P [n_target x n_states], classes, accuracy)."""
    from sklearn.linear_model import LogisticRegression
    from sklearn.model_selection import train_test_split
    lab = np.asarray(merfish_labels).astype(str)
    keep = np.isin(lab, [c for c, n in zip(*np.unique(lab, return_counts=True)) if n >= min_cells])
    Xm = _panel_z(merfish_counts[keep]); y = lab[keep]
    Xtr, Xte, ytr, yte = train_test_split(Xm, y, test_size=0.2, random_state=seed, stratify=y)
    clf = LogisticRegression(max_iter=400, C=0.5)
    clf.fit(Xtr, ytr)
    acc = float((clf.predict(Xte) == yte).mean())
    clf.fit(Xm, y)
    P = clf.predict_proba(_panel_z(target_counts))
    return P, clf.classes_, acc
