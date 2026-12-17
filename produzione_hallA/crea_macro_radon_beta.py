"""crea_macro_radon_beta.py -- macro GPS degli elettroni del Bi-214 depositato sulle superfici esterne del WC e della
pila dei pannelli (2026-12-17, produzione LNGS con la pila, piano approvato dall'utente: "approvo. procedi").

Il radon dell'aria della sala fa due cose: i gamma dei figli (Pb-214, Bi-214), che sono gia' nei gamma a righe di
gun_gammas_background_righe_pannelli.mac al livello di Haffke (radon dell'aria compreso), e i figli che si depositano
sulle superfici, i cui elettroni (Bi-214, fino a 3.27 MeV) possono entrare nei rivelatori da fuori. Questa macro fa la
seconda parte, come la prova del 2026-11-05 (produzione_hallA/FISICA.md, data/produzione_hallA/radon_beta/): elettroni
sopra 1 MeV (sotto non passano 10 mm di HDPE ne' l'alluminio dell'housing), emissione isotropa dalla superficie di due
scatole, una attorno al serbatoio e una attorno alla pila dei pannelli (housing e cup), con intensita' proporzionali
all'area. Le due scatole sono quelle del 5/11; la loro posizione e' la stessa in single_pan3 e single_estremita_pan3.

Spettro: rami BetaMinus del Bi-214 dai dati di Geant4 (RadioactiveDecay6.1.2/z83.a214, 70 rami), forma permessa con
funzione di Fermi non relativistica (Z = 84), bin da 10 keV sopra EMIN; e' lo spettro_bi214.py del 5/11.

Normalizzazione (riga "# Rate" della macro): elettroni sopra EMIN al secondo per 1 Bq/m^2 di Bi-214 sulle due
superfici = (A_serbatoio + A_pannelli) x frazione dei decadimenti sopra EMIN. In analisi si scala all'attivita' vera.

    python3 crea_macro_radon_beta.py [file_z83.a214] [uscita.mac]
      di serie: $G4RADIOACTIVEDATA/z83.a214 e ../gun_elettroni_radon_superfici.mac
"""
import os
import re
import sys

import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
dati = sys.argv[1] if len(sys.argv) > 1 else os.path.join(os.environ.get("G4RADIOACTIVEDATA", ""), "z83.a214")
uscita = sys.argv[2] if len(sys.argv) > 2 else os.path.join(QUI, "..", "gun_elettroni_radon_superfici.mac")
EMIN = 1.0   # MeV

# scatole (centro e meta' lati in mm) e aree in m^2, come la prova del 5/11 (analisi_beta.py)
SCATOLE = {
    "serbatoio": ((0.0, 0.0, 0.0), (490.01, 190.01, 60.01), 2 * (0.98 * 0.38 + 0.98 * 0.12 + 0.38 * 0.12)),
    "pannelli": ((-201.5925, 14.725, -165.25), (821.6025, 304.735, 95.26),
                 2 * (1.643185 * 0.60945 + 1.643185 * 0.1905 + 0.60945 * 0.1905)),
}

rami = [(float(m.group(2)) / 1e3, float(m.group(1)) / 100) for m in
        re.finditer(r"BetaMinus\s+[0-9.]+\s+-\s+([0-9.eE+-]+)\s+([0-9.]+)", open(dati).read())]
me, a = 0.511, 1 / 137.036
T = np.arange(0.0005, 3.2695, 0.001)
tot = np.zeros_like(T)
for Q, I in rami:
    W = T + me
    p = np.sqrt(W**2 - me**2)
    eta = a * 84 * W / p
    s = np.where(T < Q, 2 * np.pi * eta / (1 - np.exp(-2 * np.pi * eta)) * p * W * (Q - T)**2, 0.0)
    tot += I * s / s.sum()
tot /= tot.sum()
sopra = tot[T > EMIN].sum()
bordi = np.arange(EMIN, 3.27001, 0.01)
spettro = ["/gps/ene/type User", "/gps/hist/type energy", "/gps/hist/point %.4f 0" % bordi[0]]
spettro += ["/gps/hist/point %.4f %.6e" % (hi, tot[(T >= lo) & (T < hi)].sum()) for lo, hi in zip(bordi[:-1], bordi[1:])]
assert len(spettro) - 2 <= 1024, "troppi punti per il GPS"

area_tot = sum(v[2] for v in SCATOLE.values())
rate = area_tot * sopra
righe = [
    "# =======================================================",
    "# ELETTRONI DEL Bi-214 (figli del radon) depositato sulle superfici esterne del serbatoio del WC e della pila dei",
    "# pannelli, sopra %.1f MeV, emissione isotropa; due sorgenti con intensita' proporzionali all'area." % EMIN,
    "# Generata da produzione_hallA/crea_macro_radon_beta.py (2026-12-17). Da includere DOPO /run/initialize.",
    "# Spettro: %d rami BetaMinus di %s; frazione dei decadimenti sopra %.1f MeV %.4f." % (
        len(rami), os.path.basename(os.path.dirname(dati)) + "/" + os.path.basename(dati), EMIN, sopra),
    "# Aree: serbatoio %.4f m^2, pannelli %.4f m^2." % (SCATOLE["serbatoio"][2], SCATOLE["pannelli"][2]),
    "# Rate: (%.4f m^2) x %.4f = %.5f Hz per 1 Bq/m^2 di Bi-214 sulle superfici" % (area_tot, sopra, rate),
    "# =======================================================",
]
for i, (nome, (c, h, A)) in enumerate(SCATOLE.items()):
    righe += ["# --- superficie: %s" % nome,
              "/gps/source/intensity %.6f" % A if i == 0 else "/gps/source/add %.6f" % A,
              "/gps/particle e-", "/gps/pos/type Surface", "/gps/pos/shape Para",
              "/gps/pos/centre %.4f %.4f %.4f mm" % c,
              "/gps/pos/halfx %.4f mm" % h[0], "/gps/pos/halfy %.4f mm" % h[1], "/gps/pos/halfz %.4f mm" % h[2],
              "/gps/ang/type iso"] + spettro
open(uscita, "w").write("\n".join(righe) + "\n")
print("rami %d, frazione sopra %.1f MeV %.4f, rate %.5f Hz per Bq/m^2 -> %s" % (len(rami), EMIN, sopra, rate, uscita))
