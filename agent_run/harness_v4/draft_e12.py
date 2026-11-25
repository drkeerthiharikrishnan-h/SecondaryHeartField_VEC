"""Draft E12.5 prediction (NOT uploaded): best current T1 configuration carried 3 days forward from E9.5 donors.

Late maturation strength phi = 3/5: by E12.5, three of the five days from E9.5 to the eligible E14.5 endpoint
have elapsed. Rebuilt from released E10.5 donors once P3 opens; this file only proves the pipeline end to end.
"""
from __future__ import annotations
import json, sys
from pathlib import Path
HERE = Path(__file__).resolve().parent; ROOT = HERE.parent
sys.path.insert(0, str(HERE))
import anndata as ad
from scipy import sparse as sp
from vec.io import load_stage, write_submission
from vec.model import Model
from vec.states import transfer, MERFISH_FAMILY
from vec.literature_priors import state_programs

C8, ct8, _, G = load_stage("E8.5"); C9, ct9, _, _ = load_stage("E9.5")
M = Model(C8, ct8, C9, ct9, G)
L = ad.read_h5ad(ROOT / "external/feng2022_heart_E14.5-E18.5.h5ad"); L = L[L.obs["donor_stage"] == "E14.5"]
M.set_late(sp.csr_matrix(L.X), L.obs["cell_type"].astype(str).values, L.var_names)
m95 = ad.read_h5ad(ROOT / "data_t2/E9.5.h5ad"); m875 = ad.read_h5ad(ROOT / "data_t2/E8.75.h5ad")
gi = [list(G).index(g) for g in m95.var_names]
P, cls, acc = transfer(sp.csr_matrix(m95.layers["counts"]), m95.obs["celltype"], C9[:, gi])
M.set_states(P, cls, state_programs())
fam = lambda a: a.obs["celltype"].astype(str).map(MERFISH_FAMILY).dropna().value_counts(normalize=True).to_dict()
M.set_ladder(fam(m875), fam(m95), days=0.75)
cfg = {"a": 0.0, "kappa": 0.63, "prog_beta": 0.75, "mat_beta": 0.5, "c": 2.0 * 2.19, "phi": 0.6,
       "state_beta": 0.5, "m_sp": 0.0, "steps": 3}
X, ct, donors, sh = M.generate(cfg, n=5000, seed=0)
out = ROOT / "final_v4" / "draft_E12.5.h5ad"
h = write_submission(X, out, donor=donors)
(ROOT / "final_v4" / "draft_E12.5.json").write_text(json.dumps({"file": str(out), "sha256": h, "cfg": cfg, "state_transfer_acc": acc,
    "note": "draft only, not uploaded; final E12.5 is rebuilt from released E10.5 donors in P3"}, indent=1))
print(h, X.shape)
