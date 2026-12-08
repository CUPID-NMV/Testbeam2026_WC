"""Scrive gun_muons_lnf_mare.mac: muoni cosmici al livello del mare, per il WC sui pannelli a LNF (2026-12-03, piano
proposto all'utente e approvato: "procedi con il tuo piano e con la produzione"; a LNF il setup era esattamente quello
del LNGS, quindi la geometria e' single_pan3).

- Spettro: parametrizzazione di Reyna (hep-ph/0604145, eq. 2-3), fit ai dati di intensita' verticale al livello del mare:
    I_V(p) = c1 p^-(c2 + c3 x + c4 x^2 + c5 x^3),  x = log10(p / GeV/c),
    c1 = 0.00253 cm^-2 s^-1 sr^-1 (GeV/c)^-1, c2 = 0.2455, c3 = 1.288, c4 = -0.2555, c5 = 0.0209,
  valida da 1 a 2000 GeV/c; qui da 0.2 a 1000 GeV/c (sotto 1 GeV/c estrapolata: e' la parte meno sicura, e conta per i
  muoni che si fermano nel setup). Reyna: I(p, theta) = cos^3(theta) I_V(p cos theta), quindi l'intensita' integrata
  in p va come cos^2(theta). Qui energia e angolo sono indipendenti (lo spettro verticale a tutti gli angoli): la luce
  Cherenkov di un muone con beta ~ 1 non dipende dall'energia.
- Angoli: I(theta) per area perpendicolare ~ cos^2(theta); per il piano orizzontale dN/dtheta ~ cos^3(theta) sin(theta),
  bin di 1 grado fino a TH_MAX = 65 gradi (oltre c'e' cos^4(65) = 3% del flusso sul piano, e quasi nessuno attraversa
  i tre pannelli impilati e il WC). Azimut uniforme. Primo peso zero in theta e in phi (il primo punto di un istogramma
  GPS diventa una delta sul bordo).
- Energia per GPS: energia cinetica (MeV), dN/dE_k = I_V(p) dp/dE_k = I_V(p) E / p, su una griglia logaritmica di
  121 punti (sotto il limite di 1024 punti per istogramma).
- Piano: come gun_muons_hallA.mac (z = +100 mm, ingombro di housing e serbatoio piu' il margine per TH_MAX).
- Normalizzazione: flusso sul piano = integrale di I_V x 2 pi (1 - cos^4 TH_MAX) / 4 (stampato nella macro). LNF e' a
  ~300 m di quota e il setup era dentro un edificio: il rate assoluto e' indicativo (decine di %).
- Solo mu-: per i segnali la carica non conta (i mu+ che si fermano decadono, i mu- in parte sono catturati: effetto
  piccolo sui muoni che si fermano).

Uso: python3 muoni_mare_macro.py
"""
import math
import os

import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
USCITA = os.path.normpath(os.path.join(QUI, "..", "gun_muons_lnf_mare.mac"))
M_MU = 0.1056584                                   # GeV
C = (0.00253, 0.2455, 1.288, -0.2555, 0.0209)
P_MIN, P_MAX = 0.2, 1000.0                         # GeV/c
Z_PIANO, Z_FONDO, TH_MAX = 100.0, -260.5, 65.0
MARGINE = (Z_PIANO - Z_FONDO) * math.tan(math.radians(TH_MAX))
X0, X1 = -1023.0 - MARGINE, 620.0 + MARGINE
Y0, Y1 = -290.0 - MARGINE, 319.0 + MARGINE
AREA = (X1 - X0) * (Y1 - Y0) / 1e6                 # m^2


def I_V(p):
    x = np.log10(p)
    return C[0] * p ** -(C[1] + C[2] * x + C[3] * x ** 2 + C[4] * x ** 3)


# spettro in energia cinetica
p = np.logspace(math.log10(P_MIN), math.log10(P_MAX), 121)
E = np.sqrt(p ** 2 + M_MU ** 2); Ek = E - M_MU
dnde = I_V(p) * E / p
pf = np.logspace(math.log10(P_MIN), math.log10(P_MAX), 20001)
Jv = np.trapezoid(I_V(pf), pf)                     # cm^-2 s^-1 sr^-1, verticale integrata
Jv1 = np.trapezoid(I_V(pf[pf >= 1]), pf[pf >= 1])
Ekf = np.sqrt(pf ** 2 + M_MU ** 2) - M_MU
Ek_media = np.trapezoid(I_V(pf) * Ekf, pf) / Jv
flusso_piano = Jv * 2 * math.pi * (1 - math.cos(math.radians(TH_MAX)) ** 4) / 4 * 1e4    # m^-2 s^-1
rate = flusso_piano * AREA

# theta: bin di 1 grado, contenuto = integrale di cos^3 sin
bordi_th = np.arange(0, TH_MAX + 0.5, 1.0)
w_th = [float(np.trapezoid(np.cos(t) ** 3 * np.sin(t), t)) for t in
        (np.radians(np.linspace(a, b, 21)) for a, b in zip(bordi_th[:-1], bordi_th[1:]))]
th_f = np.radians(np.arange(0.05, TH_MAX, 0.1))
th_medio = math.degrees((th_f * np.cos(th_f) ** 3 * np.sin(th_f)).sum() / (np.cos(th_f) ** 3 * np.sin(th_f)).sum())

r = []
r.append("# =======================================================")
r.append("# SORGENTE: muoni cosmici al livello del mare (WC sui pannelli a LNF, 2026-12-03).")
r.append("# Generata da produzione_hallA/muoni_mare_macro.py: non modificarla a mano.")
r.append("#")
r.append("# Spettro: Reyna (hep-ph/0604145), intensita' verticale al livello del mare, p da")
r.append(f"#   {P_MIN} a {P_MAX:.0f} GeV/c (sotto 1 GeV/c estrapolata), energia cinetica media {Ek_media:.2f} GeV;")
r.append(f"#   integrale verticale {Jv*1e4:.1f} m^-2 s^-1 sr^-1 ({Jv1*1e4:.1f} sopra 1 GeV/c)")
r.append(f"# Angoli: I ~ cos^2(theta), sul piano dN/dtheta ~ cos^3 sin, bin di 1 grado fino a {TH_MAX:.0f};")
r.append(f"#   theta medio {th_medio:.1f} gradi; azimut uniforme; primo peso zero")
r.append(f"# Piano: z = {Z_PIANO:.0f} mm, x {X0:.1f}..{X1:.1f}, y {Y0:.1f}..{Y1:.1f} mm, {AREA:.3f} m^2")
r.append(f"# Rate: {flusso_piano:.1f} m^-2 s^-1 sul piano x area = {rate:.1f} Hz (indicativo: quota e tetto di LNF)")
r.append("# Solo mu-. Da includere DOPO /run/initialize.")
r.append("# =======================================================")
r.append("/gps/particle mu-")
r.append("/gps/pos/type Plane")
r.append("/gps/pos/shape Rectangle")
r.append(f"/gps/pos/centre {0.5*(X0+X1):.2f} {0.5*(Y0+Y1):.2f} {Z_PIANO:.1f} mm")
r.append(f"/gps/pos/halfx {0.5*(X1-X0):.2f} mm")
r.append(f"/gps/pos/halfy {0.5*(Y1-Y0):.2f} mm")
r.append("/gps/ang/type user")
r.append("/gps/hist/type theta")
r.append("/gps/hist/point 0 0")
r += [f"/gps/hist/point {b:.6f} {w:.6g}" for b, w in zip(np.radians(bordi_th[1:]), w_th)]
r.append("/gps/hist/type phi")
r.append("/gps/hist/point 0 0")
r.append(f"/gps/hist/point {2*math.pi:.6f} 1")
r.append("/gps/ene/type Arb")
r.append("/gps/hist/type arb")
r += [f"/gps/hist/point {e*1000:.6g} {v:.6g}" for e, v in zip(Ek, dnde / dnde.max())]
r.append("/gps/hist/inter Lin")
open(USCITA, "w").write("\n".join(r) + "\n")
print(f"{USCITA}: Jv {Jv*1e4:.1f} m^-2 s^-1 sr^-1 ({Jv1*1e4:.1f} sopra 1 GeV/c), Ek media {Ek_media:.2f} GeV, theta medio "
      f"{th_medio:.1f}, piano {AREA:.3f} m^2, flusso sul piano {flusso_piano:.1f} m^-2 s^-1, rate {rate:.1f} Hz, punti "
      f"theta {len(w_th)+1}, energia {len(Ek)}")
