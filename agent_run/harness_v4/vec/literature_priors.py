"""Mechanism-level priors from the cardiac developmental biology literature (direction only).

Rules s10 forbid measured data from the protected window (E9.5, E13.5] by any route, and published findings
reported at those stages are such measurements. So nothing here is a stage-specific finding, value, gene list or
figure from E9.75-E13.5. Each entry is a lineage relationship or a direction of maturation that is textbook
knowledge independent of any one window-stage measurement. Each is applied only as a SIGN on a state or gene
programme that already exists in <= E9.5 data, and each is a knob that the local loop keeps only if it helps on
the test boards. No publication text is reproduced.
"""

# state -> (sign, mechanism, literature)   states are MERFISH E9.5 classes transferred onto T1 cells
STATE_PRIORS = {
    "Cush-EndoMT-Endo": (+1, "endocardium undergoes EndoMT into cushion mesenchyme, later remodelled into valves",
                         "Markwald RR; Kern CB (cushion ECM, versican/ADAMTS); Yutzey KE (valve progenitors)"),
    "DMP": (+1, "dorsal mesocardium / posterior SHF mesenchyme protrudes into the atria and drives AV septation",
            "Wessels A; Black BL (SHF enhancers)"),
    "Proepi": (+1, "proepicardium spreads into the epicardium, which gives rise to EPDC fibroblasts and smooth muscle",
               "Evans SM; Zhou B; Wessels A (epicardially derived fibroblasts)"),
    "A-CM": (+1, "inflow / atrial chamber myocardium balloons from the primary tube", "Christoffels VM; Moorman AF"),
    "V-CM": (+1, "ventricular chamber myocardium proliferates and splits into trabecular and compact layers",
             "Olson EN (Hand2, Mef2c, Nkx2-5 programmes); Pu WT"),
    "OFT-CM": (+1, "anterior SHF adds myocardium to the outflow tract and right ventricle", "Black BL; Evans SM; Kelly RG"),
    "Branch Arch": (+1, "cardiac neural crest migrates into the outflow tract for septation and smooth muscle",
                    "Kirby ML; Srivastava D (Hand2 in crest)"),
    "Great Artery Endoth": (+1, "pharyngeal arch artery endothelium remodels into the great arteries", "Srivastava D"),
    "Dorsal-PAM": (-1, "SHF progenitor pools deplete as they are deployed into the heart", "Black BL; Evans SM"),
    "Lateral-PAM": (-1, "SHF progenitor pools deplete as they are deployed into the heart", "Black BL; Evans SM"),
}

# gene programme -> (sign, mechanism, literature)   embryonic -> fetal maturation direction in myocardium
MYOCYTE_MATURATION = {
    "up": (["Ndufa4", "Cox7c", "Cox6c", "Atp5a1", "Atp5b", "Cycs", "Ckmt2", "Ldhb", "Acadm", "Cpt1b", "Ppargc1a",
            "Myl2", "Myl3", "Gja1", "Ryr2", "Atp2a2", "Pln"],
           "cardiomyocytes shift from glycolysis to oxidative metabolism and mature sarcomere / Ca2+ handling",
           "Molkentin JD; Olson EN; Kelly DP (PGC-1a)"),
    "down": (["Ldha", "Pkm", "Pgk1", "Slc2a1", "Hk2", "Lin28a", "Igf2bp1", "Hmga2", "Ccnd1"],
             "embryonic glycolytic and heterochronic (Lin28/Let-7) programmes decline with maturation",
             "Daley GQ (Lin28); Molkentin JD"),
}


def state_programs(enabled=True):
    """STATE_PROGRAMS-compatible dict {state: sign} for vec.model.Model.set_states."""
    return {s: v[0] for s, v in STATE_PRIORS.items()} if enabled else {}


def citation_table():
    rows = [(s, "+" if v[0] > 0 else "-", v[1], v[2]) for s, v in STATE_PRIORS.items()]
    rows += [(f"myocyte genes {k}", "+" if k == "up" else "-", v[1], v[2]) for k, v in MYOCYTE_MATURATION.items()]
    return rows
