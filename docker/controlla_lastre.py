#!/usr/bin/env python3
"""Controllo delle prove (e delle produzioni) delle lastre su Bouchet, contro i numeri delle produzioni sul Mac.

    python3 controlla_lastre.py <cartella> [<cartella> ...]

Ogni cartella e' una produzione di bouchet_lastre.sh (prova_lastra_<nome> o lastra_<nome>, anche coi nomi della pila
pila_muoni_1mm e pila_gamma_1mm e con quelli delle catture, catture_{fe,si}_{1,2}mm e pila_catture_{fe,si}_1mm): legge i
pezzo_*.root che hanno il loro .ok e stampa
- muoni: generati, frazione con traccia nell'acqua, fotoni arrivati a ciascun PMT per muone nell'acqua (tutti, e senza
  quelli di scintillazione della lastra, Origine 5), frazione di Origine 5;
- gamma e gamma di cattura: eventi scritti (con almeno un fotone ai PMT) e fotoni ai PMT per milione di gamma generati,
  frazione di Origine 5.
Riferimenti: produzioni sul Mac con la stessa configurazione (2026-12-05/08, Analysis_lastra/mc_fase1; pila e
catture: Analysis_lastra/mc_pila_bouchet_rif e mc_catture_bouchet_rif). I fotoni sono
quelli che arrivano al vetro dei PMT, prima della QE. Con le prove (pochi eventi) ci si aspetta l'accordo entro ~20-30% per
i muoni, ~5% per i gamma, ~10% (eventi e fotoni) per le catture; un fattore 2 o zeri vogliono dire che qualcosa non
va (macro, lastra, geometria).
Serve uproot (python3 -m pip install --user uproot).
"""
import glob
import os
import re
import sys

import numpy as np
import uproot

# Mac: muoni 1 mm 20224 generati (3265 nell'acqua), muoni 2 mm 3000 (486) senza scintillazione;
# gamma 1 mm 4.995e7 generati con scintillazione 1000/MeV, gamma 2 mm 1e6 senza scintillazione
RIF = {
    "muoni_1mm": "acqua 0.161; fotoni/PMT per muone nell'acqua 153 (senza Origine 5: 127); Origine 5 0.17",
    "muoni_2mm": "acqua 0.162; fotoni/PMT per muone nell'acqua senza Origine 5: 111 (con: non misurato, ~150-180)",
    "gamma_1mm": "eventi 14190 e fotoni 102900 per 1e6 gamma; Origine 5 0.50",
    "gamma_2mm": "senza scintillazione: eventi 11560 e fotoni 44780 per 1e6 gamma (con: di piu', non misurato)",
    # pila (10/12): lastra 1 mm, pila col ventaglio su tutta l'altezza, specchio 98% con velo d'acqua; Mac con le stesse
    # macro di bouchet_lastre.sh (Analysis_lastra/mc_pila_bouchet_rif)
    "pila_muoni_1mm": "acqua 0.162; fotoni/PMT per muone nell'acqua 188 (senza Origine 5: 162); Origine 5 0.14 (3000 generati, 485 nell'acqua)",
    "pila_gamma_1mm": "eventi 14803 e fotoni 120126 per 1e6 gamma; Origine 5 0.47 (1e6 generati)",
    # catture (16/12): prova di bouchet_lastre.sh sul Mac col codice di oggi (72bb53a, apptainer e sbatch finti, 21341
    # gamma per produzione; Analysis_lastra/mc_catture_bouchet_rif). Statistica della prova: eventi ±3%, fotoni ±3-4%.
    # La notte del 4-5/12 (caramella 1 mm, 2e5, codice di allora) dava Fe 58140 / 3150550 / 0.19 e Si 67080 / 1723265 /
    # 0.24: gli eventi tornano, i fotoni del Si sono il 10% sotto (2.8 sigma), come i fotoni dei gamma a righe fra la
    # notte e la prova delle lastre su Bouchet (-8%).
    "catture_fe_1mm": "eventi 56136 e fotoni 3058760 per 1e6 gamma; Origine 5 0.19",
    "catture_si_1mm": "eventi 64992 e fotoni 1549318 per 1e6 gamma; Origine 5 0.20",
    "catture_fe_2mm": "eventi 57823 e fotoni 3105337 per 1e6 gamma; Origine 5 0.28",
    "catture_si_2mm": "eventi 66960 e fotoni 1714212 per 1e6 gamma; Origine 5 0.33",
    "pila_catture_fe_1mm": "eventi 56511 e fotoni 3518626 per 1e6 gamma; Origine 5 0.14",
    "pila_catture_si_1mm": "eventi 67054 e fotoni 1911063 per 1e6 gamma; Origine 5 0.20",
}


def controlla(cartella):
    m = re.search(r"(pila_)?(muoni|gamma|catture_fe|catture_si)_[12]mm", os.path.basename(os.path.normpath(cartella)))
    nome = m.group(0) if m else "?"
    files = [f for f in sorted(glob.glob(os.path.join(cartella, "pezzo_*.root"))) if os.path.exists(f[:-5] + ".ok")]
    if not files:
        print("%s: nessun pezzo finito" % cartella)
        return
    gen = nfot = nfot5 = nev = muw = 0
    per, per_no5 = [], []
    for f in files:
        u = uproot.open(f)
        gen += int(u["Run"].arrays(library="np")["N_generated"].sum())
        fo = u["Fotoni"].arrays(["EventID", "PMT_ID", "Origine"], library="np")
        e = u["Eventi"].arrays(["EventID", "TrackL_water_mm"], library="np")
        nfot += len(fo["EventID"]); nfot5 += int((fo["Origine"] == 5).sum()); nev += len(e["EventID"])
        if "muoni" in nome and len(e["EventID"]):
            w = e["EventID"][e["TrackL_water_mm"] > 0].astype(int); muw += len(w)
            n = int(e["EventID"].max()) + 2
            for pm in (0, 1):
                s = fo["PMT_ID"] == pm
                per += list(np.bincount(fo["EventID"][s].astype(int), minlength=n)[w])
                per_no5 += list(np.bincount(fo["EventID"][s & (fo["Origine"] != 5)].astype(int), minlength=n)[w])
    f5 = nfot5 / max(nfot, 1)
    print("%s (%s): %d pezzi finiti, %d generati" % (cartella, nome, len(files), gen))
    if "muoni" in nome:
        print("   acqua %.3f (%d muoni); fotoni/PMT per muone nell'acqua %.0f (senza Origine 5: %.0f); Origine 5 %.2f" % (
            muw / max(gen, 1), muw, np.mean(per) if per else 0, np.mean(per_no5) if per_no5 else 0, f5))
    else:
        print("   eventi %.0f e fotoni %.0f per 1e6 gamma; Origine 5 %.2f" % (nev / max(gen, 1) * 1e6, nfot / max(gen, 1) * 1e6, f5))
    print("   Mac:  %s" % RIF.get(nome, "?"))


if __name__ == "__main__":
    for c in sys.argv[1:]:
        controlla(c)
