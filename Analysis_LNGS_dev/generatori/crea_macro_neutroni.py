"""Macro GPS dei neutroni di Sala A (2026-12-16, passo B dello studio dell'eccesso dei pannelli, ok dell'utente: "Procedi
con il passo B"). Vanno con la fisica adronica del MC: /wc/physics/neutroni true PRIMA di /run/initialize (PhysicsList.hh),
e di solito con /wc/output/neutroni true (UscitaNeutroni.hh).

Flusso isotropo che entra dalla scatola dei gamma della sala per single_pan3 (2000 x 1000 x 560 mm centrata in
(-200, 15, -100) mm, A = 73600 cm^2, la stessa di gun_gammas_background_righe_pannelli.mac e delle catture del passo A),
legge del coseno verso l'interno: per un campo isotropo la corrente entrante e' J = phi/4 per cm^2, quindi
RATE = phi/4 x A.

Flussi e spettri:
- **Radiogenici** (fissione e (alfa,n) in roccia e calcestruzzo, moderati dalla sala): misura di Belli et al., Nuovo Cim.
  101A (1989) 959, in Sala A, ipotesi "flat", come la riporta Wulandari et al., Astropart. Phys. 22 (2004) 313
  (hep-ex/0312050), Tab. 8, in 1e-6 n/cm^2/s:
      0 - 0.05 eV        1.08 +- 0.02   -> "termici":   spettro di flusso maxwelliano E exp(-E/kT), kT = 25.3 meV,
                                                        tagliato a 0.05 eV
      0.05 eV - 1 keV    1.84 +- 0.20   -> "epitermici": 1/E
      1 keV - 2.5 MeV    0.54 +- 0.01   -> "veloci", con dentro 1 - 2.5 MeV 0.38 +- 0.01 (dato ICARUS, stessa tabella):
                                           1 keV - 1 MeV 0.16 come 1/E, 1 - 2.5 MeV 0.38 piatto
      2.5 - 5 MeV        0.27 +- 0.14   -> "veloci", piatto
      5 - 10 MeV         0.05 +- 0.01   -> "veloci", piatto
  Dentro i gruppi veloci lo spettro e' piatto come nell'ipotesi "flat" di Belli. Con l'ipotesi "flat + Watt" il gruppo
  2.5 - 5 MeV vale 0.18 +- 0.04: e' l'incertezza grande sui neutroni piu' energetici.
- **Da muoni nella roccia** ("muoni"): Mei & Hime, Phys. Rev. D 73, 053004 (2006) (astro-ph/0512125), neutroni che
  escono dalla roccia nella sala, eq. 14-15 e Tab. 7 (Gran Sasso):
      dN/dE = exp(-a0 E)/E + B(E_mu) exp(-a1 E)   (E in GeV; il termine a2 E^-a3 e' trascurabile, a2 = -7.5e-15)
      a0 = 7.828, a1 = 2.23, B = 0.324 - 0.641 exp(-0.014 E_mu), E_mu = 270 GeV (misura MACRO) -> B = 0.309
  valida sopra 10 MeV; flusso sopra 10 MeV 0.73e-9 n/cm^2/s (Tab. 5). Generati 10 MeV - 3 GeV (sopra: 1e-4 del totale).
  Isotropi, anche se nella realta' seguono i muoni (verso il basso) e arrivano con sciami: e' un'approssimazione.
  I neutroni prodotti dai muoni nell'APPARATO (acqua, plastica, alluminio) non sono qui: si ottengono rigirando i
  muoni di AGATA con la fisica adronica accesa.

Istogramma GPS (User): il primo punto ha peso 0 (se no e' una delta, vedi gps-hist-first-point-spike), ogni punto
successivo e' il peso del bin fra il punto prima e lui, e dentro il bin l'energia e' uniforme. Bin logaritmici fitti
(~60 per decade) per gli spettri ripidi.

    python crea_macro_neutroni.py   ->   gun_neutroni_{termici,epitermici,veloci,muoni}.mac (nella radice del progetto),
                                         Analysis_LNGS_dev/neutroni/sorgenti_neutroni.json (rate e spettri)
"""
import json
import numpy as np
from scipy.integrate import quad

RADICE = "/Users/benussi/Testbeam2026_WC_pannelli"
SCATOLA = """/gps/pos/type Surface
/gps/pos/shape Para
/gps/pos/centre -200 15 -100 mm
/gps/pos/halfx 1000 mm
/gps/pos/halfy 500 mm
/gps/pos/halfz 280 mm
/gps/ang/type cos"""
AREA_CM2 = 8 * (100 * 50 + 100 * 28 + 50 * 28)   # 73600 cm^2
KT_MEV = 25.3e-9
MEI_HIME = dict(a0=7.828, a1=2.23, Emu=270.0)
MEI_HIME["B"] = 0.324 - 0.641 * np.exp(-0.014 * MEI_HIME["Emu"])


def log_bordi(e0, e1, per_decade=60):
    n = max(2, int(np.ceil(np.log10(e1 / e0) * per_decade)))
    return np.geomspace(e0, e1, n + 1)


def pesi(f, bordi):
    return np.array([quad(f, a, b, limit=200)[0] for a, b in zip(bordi[:-1], bordi[1:])])


def termici():
    b = log_bordi(1e-4 * 1e-6, 0.05e-6, 60)                  # 1e-4 eV .. 0.05 eV
    return b, pesi(lambda e: e * np.exp(-e / KT_MEV), b)


def epitermici():
    b = log_bordi(0.05e-6, 1e-3, 30)                         # 0.05 eV .. 1 keV
    return b, pesi(lambda e: 1.0 / e, b)


def veloci():
    b = log_bordi(1e-3, 1.0, 30)                             # 1 keV .. 1 MeV, 1/E, 0.16
    w = pesi(lambda e: 1.0 / e, b)
    w = w / w.sum() * 0.16
    b = np.concatenate([b, [2.5, 5.0, 10.0]])
    w = np.concatenate([w, [0.38, 0.27, 0.05]])
    return b, w


def muoni():
    a0, a1, B = MEI_HIME["a0"], MEI_HIME["a1"], MEI_HIME["B"]
    b = log_bordi(10.0, 3000.0, 60)                          # MeV
    return b, pesi(lambda e: np.exp(-a0 * e / 1e3) / (e / 1e3) + B * np.exp(-a1 * e / 1e3), b)


SORGENTI = {
    "termici": (termici, 1.08e-6, "termici di Sala A (Belli 1989): maxwelliana kT = 25.3 meV, sotto 0.05 eV"),
    "epitermici": (epitermici, 1.84e-6, "epitermici di Sala A (Belli 1989): 1/E, 0.05 eV - 1 keV"),
    "veloci": (veloci, 0.86e-6, "veloci di Sala A (Belli 1989, ipotesi flat): 1 keV - 10 MeV"),
    "muoni": (muoni, 0.73e-9, "da muoni nella roccia (Mei & Hime 2006, Gran Sasso): 10 MeV - 3 GeV"),
}

if __name__ == "__main__":
    info = {"area_cm2": AREA_CM2, "scatola": "2000 x 1000 x 560 mm centrata in (-200, 15, -100) mm", "sorgenti": {}}
    for nome, (fun, phi, descr) in SORGENTI.items():
        b, w = fun()
        assert len(b) <= 1024, nome
        rate = phi / 4 * AREA_CM2
        righe = ["/gps/hist/point %.6e %.6e" % (b[0], 0.0)] + ["/gps/hist/point %.6e %.6e" % (e, x / w.sum()) for e, x in zip(b[1:], w)]
        testa = ("# =======================================================\n"
                 "# NEUTRONI %s\n"
                 "# flusso phi = %.3g n/cm2/s, isotropo, entrante dalla scatola della sala (A = %d cm2): RATE = phi/4 x A = %.4g Hz\n"
                 "# Generata da Analysis_LNGS_dev/generatori/crea_macro_neutroni.py (2026-12-16, passo B). Da includere DOPO\n"
                 "# /run/initialize, con /wc/physics/neutroni true PRIMA di /run/initialize.\n"
                 "# =======================================================\n") % (descr.upper(), phi, AREA_CM2, rate)
        corpo = "/gps/particle neutron\n%s\n/gps/ene/type User\n/gps/hist/type energy\n%s\n" % (SCATOLA, "\n".join(righe))
        open(RADICE + "/gun_neutroni_%s.mac" % nome, "w").write(testa + corpo)
        centri = 0.5 * (b[:-1] + b[1:])
        info["sorgenti"][nome] = {"descrizione": descr, "phi_cm2_s": phi, "rate_Hz": rate, "punti": len(b),
                                  "E_min_MeV": b[0], "E_max_MeV": b[-1], "E_media_MeV": float((centri * w).sum() / w.sum())}
        print("%-10s phi %.3g  rate %.4g Hz = %.0f al giorno, %d punti, %.3g - %.3g MeV, media %.3g MeV"
              % (nome, phi, rate, rate * 86400, len(b), b[0], b[-1], info["sorgenti"][nome]["E_media_MeV"]))
    info["mei_hime"] = MEI_HIME
    json.dump(info, open(RADICE + "/Analysis_LNGS_dev/neutroni/sorgenti_neutroni.json", "w"), indent=1)
