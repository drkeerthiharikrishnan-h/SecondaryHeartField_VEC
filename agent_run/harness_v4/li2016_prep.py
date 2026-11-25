"""Li G. et al. 2016 (Wu lab), GEO GSE76118: extract ONLY the E8.5 and E9.5 samples from the RAW tar.

The series matrix maps every GSM to its stage. E10.5 and "day 10" samples are inside the T1 protected window
(E9.5, E13.5]; their tar members are never extracted or read. Output: per-(stage, anatomical zone) pseudobulks.

    uv run python -I harness_v4/li2016_prep.py
"""
from __future__ import annotations

import gzip
import io
import json
import re
import tarfile
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
RAW = ROOT / "external/li2016/raw/GSE76118_RAW.tar"
SM = ROOT / "external/li2016/raw/GSE76118_series_matrix.txt.gz"
OUT = ROOT / "external/omg_pb/li2016.npz"
MAN = ROOT / "external/acquisition_manifest.json"


def sample_table():
    rows = {}
    with gzip.open(SM, "rt") as f:
        for line in f:
            if line.startswith(("!Sample_geo_accession", "!Sample_characteristics_ch1")):
                k, *v = line.rstrip("\n").split("\t")
                rows.setdefault(k, []).append([x.strip('"') for x in v])
    gsm = rows["!Sample_geo_accession"][0]
    ch = list(zip(*rows["!Sample_characteristics_ch1"]))
    stage = [next((c.split(": ")[1] for c in cs if c.startswith("developmental stage")), "") for cs in ch]
    zone = [next((c.split(": ")[1] for c in cs if c.startswith("tissue")), "") for cs in ch]
    return pd.DataFrame({"gsm": gsm, "stage": stage, "zone": zone})


def main():
    t = sample_table()
    ok = t[t["stage"].isin(["e8.5", "e9.5"])]
    print("samples by stage", t["stage"].value_counts().to_dict(), "-> kept", len(ok))
    keep = set(ok["gsm"]); stage_of = dict(zip(ok["gsm"], ok["stage"])); zone_of = dict(zip(ok["gsm"], ok["zone"]))
    sums, n, genes = {}, {}, None
    with tarfile.open(RAW) as tf:
        for m in tf:
            g = re.match(r"(GSM\d+)", Path(m.name).name)
            if not g or g.group(1) not in keep: continue          # window samples are skipped unread
            raw = tf.extractfile(m).read()
            if m.name.endswith(".gz"): raw = gzip.decompress(raw)
            df = pd.read_csv(io.BytesIO(raw), sep=None, engine="python", index_col=0)
            v = df.iloc[:, 0].astype(float)
            if genes is None: genes = v.index.astype(str)
            v = v.reindex(genes).fillna(0).to_numpy()
            x = np.log1p(v / max(v.sum(), 1) * 1e4)
            key = (stage_of[g.group(1)], zone_of[g.group(1)])
            sums[key] = sums.get(key, 0) + x; n[key] = n.get(key, 0) + 1
    keys = sorted(sums)
    OUT.parent.mkdir(parents=True, exist_ok=True)
    np.savez_compressed(OUT, pb=np.vstack([sums[k] / n[k] for k in keys]).astype(np.float32), n=np.array([n[k] for k in keys]),
                        eday=np.array([float(k[0][1:]) for k in keys]), cell_type=np.array([k[1] for k in keys]), genes=np.asarray(genes))
    man = json.loads(MAN.read_text())
    man.setdefault("additional_sources", []).append({
        "source": "Li G. et al. 2016 Dev Cell (Wu lab), GEO GSE76118 single heart cells by anatomical zone",
        "kept_samples_by_stage": ok["stage"].value_counts().to_dict(),
        "removed_samples_by_stage": t[~t["gsm"].isin(keep)]["stage"].value_counts().to_dict(),
        "rule": "only E8.5 and E9.5 GSM files extracted from the RAW tar; E10.5 / day 10 members never read",
        "use": "anatomical-zone ladder E8.5 -> E9.5 (clock signal)"})
    MAN.write_text(json.dumps(man, indent=1))
    print("li2016 groups", len(keys))


if __name__ == "__main__":
    main()
