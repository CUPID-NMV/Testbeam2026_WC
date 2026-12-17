#!/usr/bin/env python3
"""controlla_lngs_pila.py — controllo veloce delle prove e delle produzioni di bouchet_lngs_pila.sh (setup del LNGS
col WC a pila, 2026-12-17), da lanciare su Bouchet sulle cartelle prova_lngs_pila_* o lngs_pila_*.

Per ogni cartella legge i pezzi finiti (.ok) e stampa, per 1e6 eventi generati:
  eventi scritti, eventi con fotoni ai PMT, fotoni ai PMT, eventi con un pannello sopra 1.75 MeV (~ la soglia dei SiPM),
  catture di neutroni (ntupla Catture, se c'e'); per i muoni la frazione che attraversa l'acqua e i fotoni per PMT per
  muone nell'acqua; la frazione di fotoni della scintillazione della lastra (Origine 5); il tempo per evento dai log di
  SLURM e la durata prevista di un pezzo della produzione.
Accanto, gli stessi numeri della prova sul Mac (stessi script e stesso codice, Analysis_lastra/mc_lngs_pila_rif), con
il loro errore statistico. Accordo atteso: entro 3 errori statistici (combinati). Zeri, un fattore 2, o un pezzo della
produzione previsto oltre ~8 ore: fermarsi e mandare a Luigi l'uscita e un log.

Uso:  python3 controlla_lngs_pila.py <cartella> [<cartella> ...]      (serve uproot)
"""
import glob
import os
import re
import sys

import numpy as np
import uproot

PANNELLI = ("Edep_panel_top_MeV", "Edep_panel_mid_MeV", "Edep_panel_bot_MeV")
SOGLIA_MEV = 1.75
# eventi per pezzo della produzione (bouchet_lngs_pila.sh), per prevedere la durata di un pezzo
PEZZO = {"muoni": 50000, "gamma": 10000000, "catture_calcestruzzo": 200000, "catture_acciaio": 200000,
         "catture_banco": 100000, "neutroni_termici": 1000000, "neutroni_epitermici": 1000000,
         "neutroni_veloci": 1000000, "neutroni_muoni": 50000, "radon_beta": 1000000, "pmt_k40": 1000000,
         "pmt_th232": 1000000, "pmt_u238": 1000000}
# Prova sul Mac del 2026-12-17 (Analysis_lastra/mc_lngs_pila_rif/lancia_prova.sh: bouchet_lngs_pila.sh prova con
# apptainer e sbatch finti, build-arm64-neutroni, Geant4 11.4.2 e G4NDL 4.7.1 come nell'immagine): nome -> grandezza ->
# (valore, errore statistico) per 1e6 generati
RIF = {
    'catture_acciaio': {'scritti': (156157.1, 1861.4), 'con_pmt': (37941.0, 917.5), 'fotoni': (1471799.4, 52248.0), 'pannello': (71866.0, 1262.8), 'catture': (0.0, 22.2)},
    'catture_banco': {'scritti': (169082.1, 16500.7), 'con_pmt': (32206.1, 7201.5), 'fotoni': (1375201.3, 398575.9), 'pannello': (93397.7, 12263.7), 'catture': (0.0, 1610.3)},
    'catture_calcestruzzo': {'scritti': (170750.7, 2139.6), 'con_pmt': (38874.0, 1020.9), 'fotoni': (966863.3, 44704.8), 'pannello': (56407.5, 1229.7), 'catture': (0.0, 26.8)},
    'gamma': {'scritti': (154168.1, 322.3), 'con_pmt': (7431.7, 70.8), 'fotoni': (55175.4, 1338.1), 'pannello': (1072.9, 26.9), 'catture': (0.0, 0.7)},
    'muoni': {'scritti': (1000000.0, 9657.0), 'con_pmt': (74419.5, 2634.4), 'fotoni': (28327054.0, 1167051.2), 'pannello': (149212.0, 3730.3), 'catture': (0.0, 93.3), 'acqua': 0.0748, 'per_pmt_acqua': 189.4},
    'neutroni_epitermici': {'scritti': (211542.2, 1552.5), 'con_pmt': (8750.6, 315.8), 'fotoni': (123329.3, 8265.1), 'pannello': (10847.1, 351.6), 'catture': (79952.1, 954.5)},
    'neutroni_muoni': {'scritti': (167990.6, 3634.8), 'con_pmt': (17066.5, 1158.5), 'fotoni': (2149508.5, 526228.9), 'pannello': (113094.8, 2982.4), 'catture': (37121.5, 1758.6)},
    'neutroni_termici': {'scritti': (194435.3, 1943.0), 'con_pmt': (6388.0, 352.2), 'fotoni': (93683.9, 9610.5), 'pannello': (10213.0, 445.3), 'catture': (75782.0, 1213.0)},
    'neutroni_veloci': {'scritti': (221777.8, 2325.6), 'con_pmt': (14120.2, 586.8), 'fotoni': (227825.9, 21451.7), 'pannello': (79917.1, 1396.1), 'catture': (80380.4, 1400.1)},
    'pmt_k40': {'scritti': (238210.0, 771.7), 'con_pmt': (136667.5, 584.5), 'fotoni': (2428515.0, 38533.5), 'pannello': (0.0, 2.5), 'catture': (0.0, 2.5)},
    'pmt_th232': {'scritti': (178535.0, 668.1), 'con_pmt': (59645.0, 386.2), 'fotoni': (1396602.5, 30653.9), 'pannello': (5837.5, 120.8), 'catture': (0.0, 2.5)},
    'pmt_u238': {'scritti': (181845.0, 674.2), 'con_pmt': (61557.5, 392.3), 'fotoni': (1267515.0, 27255.3), 'pannello': (1015.0, 50.4), 'catture': (0.0, 2.5)},
    'radon_beta': {'scritti': (49550.0, 352.0), 'con_pmt': (1480.0, 60.8), 'fotoni': (41497.5, 3747.5), 'pannello': (1440.0, 60.0), 'catture': (0.0, 2.5)},
}
CHIAVI = (("scritti", "eventi scritti"), ("con_pmt", "eventi con fotoni ai PMT"), ("fotoni", "fotoni ai PMT"),
          ("pannello", "eventi con un pannello > %.2f MeV" % SOGLIA_MEV), ("catture", "catture"))


def tempi(cartella):
    # "pezzo_NNNN: N eventi in S s" nei log di SLURM (bouchet_produci.sh) o della prova sul Mac
    s = n = 0
    for f in glob.glob(os.path.join(cartella, "*.slurm.log")) + glob.glob(os.path.join(cartella, "slurm_finto_*.log")):
        for m in re.finditer(r"pezzo_\d+: (\d+) eventi in (\d+) s", open(f, errors="replace").read()):
            n += int(m.group(1)); s += int(m.group(2))
    return s / n if n else None


def misura(cartella, nome):
    files = [f for f in sorted(glob.glob(os.path.join(cartella, "pezzo_*.root"))) if os.path.exists(f[:-5] + ".ok")]
    if not files:
        return None, 0
    # fotoni2, catture2: somme dei quadrati per evento (i fotoni, e le catture di un muone, non sono indipendenti)
    c = dict(gen=0, scritti=0, con_pmt=0, fotoni=0, fotoni2=0, pannello=0, catture=0, catture2=0, orig5=0, acqua=0)
    per = []
    for f in files:
        u = uproot.open(f)
        c["gen"] += int(u["Run"].arrays(library="np")["N_generated"].sum())
        e = u["Eventi"].arrays(["EventID", "Hits_PMT_L", "Hits_PMT_R", "TrackL_water_mm", *PANNELLI], library="np")
        fo = u["Fotoni"].arrays(["EventID", "PMT_ID", "Origine"], library="np")
        c["scritti"] += len(e["EventID"])
        c["con_pmt"] += int(((e["Hits_PMT_L"] + e["Hits_PMT_R"]) > 0).sum())
        c["fotoni"] += len(fo["EventID"])
        if len(fo["EventID"]):
            c["fotoni2"] += int((np.unique(fo["EventID"], return_counts=True)[1].astype(np.int64) ** 2).sum())
        c["orig5"] += int((fo["Origine"] == 5).sum())
        c["pannello"] += int((np.column_stack([e[k] for k in PANNELLI]).max(axis=1) > SOGLIA_MEV).sum())
        if "Catture" in u:
            ce = u["Catture"].arrays(["EventID"], library="np")["EventID"]
            c["catture"] += len(ce)
            if len(ce):
                c["catture2"] += int((np.unique(ce, return_counts=True)[1].astype(np.int64) ** 2).sum())
        if nome != "muoni":
            continue
        w = e["EventID"][e["TrackL_water_mm"] > 0].astype(int)
        c["acqua"] += len(w)
        if len(w):
            n = int(max(e["EventID"].max(), fo["EventID"].max() if len(fo["EventID"]) else 0)) + 2
            for pm in (0, 1):
                per += list(np.bincount(fo["EventID"][fo["PMT_ID"] == pm].astype(int), minlength=n)[w])
    c["per_pmt_acqua"] = float(np.mean(per)) if per else 0.0
    return c, len(files)


def riga(c):
    g = max(c["gen"], 1)
    q = {k: c.get(k + "2", c[k]) for k, _ in CHIAVI}     # varianza: somma dei quadrati per evento, o N
    return {k: (c[k] / g * 1e6, np.sqrt(max(q[k], 1)) / g * 1e6) for k, _ in CHIAVI}


def controlla(cartella):
    m = re.search(r"lngs_pila_(\w+?)/?$", os.path.normpath(cartella))
    nome = m.group(1) if m else "?"
    c, npz = misura(cartella, nome)
    if c is None:
        print("%s: nessun pezzo finito" % cartella)
        return
    r = riga(c)
    rif = RIF.get(nome)
    print("%s (%s): %d pezzi finiti, %d generati" % (cartella, nome, npz, c["gen"]))
    for k, testo in CHIAVI:
        if k == "catture" and not c["catture"] and not (rif and rif.get("catture", (0,))[0]):
            continue
        v, s = r[k]
        x = "   %-42s %12.1f +- %-9.1f per 1e6" % (testo, v, s)
        if rif and k in rif:
            vr, sr = rif[k]
            dev = (v - vr) / np.hypot(s, sr) if np.hypot(s, sr) > 0 else 0.0
            x += "   Mac %12.1f +- %-9.1f  (%+.1f sigma)" % (vr, sr, dev)
        print(x)
    if c["acqua"]:
        print("   muoni nell'acqua %.4f dei generati; fotoni per PMT per muone nell'acqua %.1f%s" % (
            c["acqua"] / c["gen"], c["per_pmt_acqua"],
            ("   Mac %.4f e %.1f" % (rif["acqua"], rif["per_pmt_acqua"])) if rif and "acqua" in rif else ""))
    print("   fotoni della scintillazione della lastra (Origine 5) %.3f" % (c["orig5"] / max(c["fotoni"], 1)))
    t = tempi(cartella)
    if t is not None:
        ore = t * PEZZO.get(nome, 0) / 3600
        print("   %.3g s per evento; un pezzo della produzione (%d eventi) ~%.1f ore%s" % (
            t, PEZZO.get(nome, 0), ore, "   <-- TROPPO: fermarsi" if ore > 8 else ""))
    if not rif:
        print("   Mac: nessun riferimento per '%s'" % nome)


if __name__ == "__main__":
    if len(sys.argv) < 2:
        sys.exit(__doc__)
    if sys.argv[1] == "--rif":
        # stampa i numeri in forma di dizionario per RIF (si usa sulla prova del Mac)
        for cart in sys.argv[2:]:
            m = re.search(r"lngs_pila_(\w+?)/?$", os.path.normpath(cart))
            c, _ = misura(cart, m.group(1))
            if c is None:
                continue
            r = riga(c)
            d = {k: (round(float(r[k][0]), 1), round(float(r[k][1]), 1)) for k, _ in CHIAVI}
            if c["acqua"]:
                d["acqua"] = round(c["acqua"] / c["gen"], 4)
                d["per_pmt_acqua"] = round(c["per_pmt_acqua"], 1)
            print("    %r: %r," % (m.group(1), d))
        sys.exit(0)
    for cart in sys.argv[1:]:
        controlla(cart)
