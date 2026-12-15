"""Gamma da cattura di neutroni termici con le righe COMPLETE (CapGam del NNDC, dalle valutazioni ENSDF) e i materiali
veri attorno al setup al LNGS (2026-12-03, prove 1-2 della discussione sul passo B, ok dell'utente "va bene procedi").
Nessuna modifica al codice del MC: solo macro GPS.

Sorgenti (tutte dalla scatola dei gamma delle pareti, superficie con legge del coseno, come gun_gammas_cattura_pareti_*):
- **calcestruzzo del LNGS** "secco" (Wulandari et al., Astropart. Phys. 22 (2004) 313, hep-ex/0312050, Tab. 4): parete
  semi-infinita, catture termiche uniformi, gamma non diffusi che escono J = Σ_l Σ_a,el (I_l/100) / (4 μ(E_l)) per φ = 1;
- **acciaio al carbonio** (lamiere di pavimento e soffitto): lastra di spessore t, J per faccia =
  Σ_l Σ_a,el (I_l/100) (1 - 2 E3(μ_l t)) / (4 μ_l) (forma della macro con t = 5 mm; la normalizzazione per t nel JSON);
- **inox 304** (il banco): lastra da 5 mm, stessa formula.
Righe sotto 1 MeV tolte (nei pannelli non arrivano sopra soglia: le righe di una cattura sono emesse una alla volta).
Intensita' per 100 catture sull'elemento = Σ_isotopi (abbondanza σ_iso / σ_el) I_iso. μ/ρ: tabelle NIST (calcestruzzo
ordinario, ferro), a memoria, ±3%.

    python crea_macro_catture_capgam.py   ->   gun_gammas_cattura_{calcestruzzo_lngs,acciaio,inox}.mac (radice del progetto)
                                               Analysis_LNGS_dev/neutroni/catture_capgam.json (normalizzazioni, frazioni)
"""
import json, os, sys
import numpy as np
from scipy.special import expn
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from crea_macro_catture import SCATOLA_GAMMA, TESTA

RADICE = "/Users/benussi/Testbeam2026_WC_pannelli"
CAPGAM = RADICE + "/Analysis_LNGS_dev/neutroni/capgam"
N_A = 0.6022                                   # N_A * 1e-24 (sigma in barn -> cm^2)
ABB = {"H": {1: 0.99988}, "Na": {23: 1.0}, "Al": {27: 1.0}, "Si": {28: 0.92223, 29: 0.04685, 30: 0.03092},
       "K": {39: 0.932581, 40: 0.000117, 41: 0.067302},
       "Ca": {40: 0.96941, 42: 0.00647, 43: 0.00135, 44: 0.02086, 46: 0.00004, 48: 0.00187},
       "Ti": {46: 0.0825, 47: 0.0744, 48: 0.7372, 49: 0.0541, 50: 0.0518},
       "Cr": {50: 0.04345, 52: 0.83789, 53: 0.09501, 54: 0.02365}, "Mn": {55: 1.0},
       "Fe": {54: 0.05845, 56: 0.91754, 57: 0.02119, 58: 0.00282},
       "Ni": {58: 0.68077, 60: 0.26223, 61: 0.011399, 62: 0.036346, 64: 0.009255}}
MASSA = {"H": 1.008, "C": 12.011, "O": 15.999, "Na": 22.99, "Mg": 24.305, "Al": 26.98, "Si": 28.086, "P": 30.974,
         "S": 32.06, "K": 39.098, "Ca": 40.078, "Ti": 47.867, "Cr": 51.996, "Mn": 54.938, "Fe": 55.845, "Ni": 58.693}
SIGMA_SENZA_RIGHE = {"C": 0.0035, "O": 0.00019, "Mg": 0.063, "P": 0.172, "S": 0.53}   # barn: catture senza righe qui
MATERIALI = {   # % in peso, densita' g/cm^3
    "calcestruzzo_lngs": ({"H": 0.89, "C": 7.99, "O": 48.43, "Na": 0.6, "Mg": 0.85, "Al": 0.9, "Si": 3.86, "P": 0.04,
                           "S": 0.16, "K": 0.54, "Ca": 34.06, "Ti": 0.04, "Fe": 0.43}, 2.4),
    "acciaio": ({"Fe": 98.6, "Mn": 1.0, "Si": 0.25, "C": 0.15}, 7.85),
    "inox": ({"Fe": 70.5, "Cr": 18.5, "Ni": 9.0, "Mn": 1.5, "Si": 0.5}, 7.9),
    "alluminio": ({"Al": 100.0}, 2.70),          # il banco vero (collega in sala, 2026-12-03): alluminio da 8 mm
}
MU_RHO = {      # cm^2/g, NIST XCOM (con la coerente)
    "calcestruzzo_lngs": ([1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0],
                          [0.06372, 0.05197, 0.04483, 0.03659, 0.03196, 0.02908, 0.02714, 0.02479, 0.02346]),
    "ferro": ([1.0, 1.5, 2.0, 3.0, 4.0, 5.0, 6.0, 8.0, 10.0],
              [0.05995, 0.04883, 0.04265, 0.03621, 0.03312, 0.03146, 0.03057, 0.02991, 0.02994]),
}
SPESSORI = (0.3, 0.5, 0.8)      # cm, per la normalizzazione delle lamiere
T_MACRO = 0.5                   # cm, forma delle macro delle lamiere
E_MIN = 1000.0                  # keV
E_MAX = 11200.0                 # keV (righe fino a 10.64 MeV: 29Si(n,γ) nel calcestruzzo); 1021 punti
DE = 10.0                       # keV: bin contigui. La GPS tiene al massimo 1024 punti per istogramma (G4SPSEneDistribution,
                                # warning Event0302 "Maxbin>1024": il resto si perde in silenzio); 10 keV sono
                                # nulla rispetto alla risoluzione dei pannelli (~700 keV a 6 MeV)


def istogramma_bin(righe):
    """righe (keV, peso) -> /gps/hist/point a bin contigui di DE keV fra E_MIN ed E_MAX (energie in MeV)"""
    ed = np.arange(E_MIN, E_MAX + DE / 2, DE)
    e, w = np.array([r[0] for r in righe]), np.array([r[1] for r in righe])
    assert e.max() < E_MAX, e.max()
    h = np.histogram(e, ed, weights=w)[0]
    return "\n".join(["/gps/hist/point %.6f 0" % (ed[0] / 1e3)] + ["/gps/hist/point %.6f %.6e" % (x / 1e3, y) for x, y in zip(ed[1:], h)])


def elemento(el):
    """righe (keV, gamma per 100 catture sull'elemento) e σ dell'elemento (barn)"""
    sig, righe = 0.0, []
    for a, ab in ABB[el].items():
        j = json.load(open("%s/%s%d.json" % (CAPGAM, el.lower(), a)))
        s = j["crossSection"]["value"] * ab; sig += s
        righe.append((s, [(g["energy"]["value"], g["absoluteIntensity"]["value"]) for g in j["gammaRecords"]
                          if "absoluteIntensity" in g and isinstance(g["energy"].get("value"), (int, float))]))
    return [(e, i * s / sig) for s, rr in righe for e, i in rr], sig


def mu(mat, e_kev, rho):
    x, y = MU_RHO["ferro" if mat in ("acciaio", "inox") else "calcestruzzo_lngs"]     # Al: come il calcestruzzo (±3%)
    return np.exp(np.interp(np.log(e_kev / 1e3), np.log(x), np.log(y))) * rho


def sorgente(mat, t=None):
    """righe (keV, J/φ) del materiale: parete semi-infinita (t None) o lastra di spessore t (cm), per faccia"""
    comp, rho = MATERIALI[mat]
    out, frazioni, sig_tot = [], {}, 0.0
    for el, w in comp.items():
        if el in ABB:
            rr, s = elemento(el)
        else:
            rr, s = [], SIGMA_SENZA_RIGHE[el]
        Sa = rho * w / 100 / MASSA[el] * N_A * s; frazioni[el] = Sa; sig_tot += Sa
        for e, i in rr:
            m = mu(mat, e, rho)
            f = 1.0 if t is None else 1.0 - 2.0 * expn(3, m * t)
            out.append((e, Sa * i / 100 * f / (4 * m)))
    return out, {k: v / sig_tot for k, v in frazioni.items()}, sig_tot


if __name__ == "__main__":
    INFO = {}
    for mat, t, tit in (("calcestruzzo_lngs", None, "CALCESTRUZZO DEL LNGS (Wulandari 2004, Tab. 4), parete semi-infinita"),
                        ("acciaio", T_MACRO, "ACCIAIO AL CARBONIO (lamiere di pavimento e soffitto), lastra da 5 mm"),
                        ("inox", T_MACRO, "INOX 304 (il banco), lastra da 5 mm")):
        rr, fr, Sa = sorgente(mat, t)
        rr = [(e, w) for e, w in rr if e >= E_MIN and w > 0]
        open(RADICE + "/gun_gammas_cattura_%s.mac" % mat, "w").write(
            TESTA % ("GAMMA DA CATTURA DI NEUTRONI TERMICI: " + tit + ", righe CapGam; flusso isotropo dalla scatola delle pareti")
            + "/gps/particle gamma\n%s\n/gps/ene/type User\n/gps/hist/type energy\n%s\n" % (SCATOLA_GAMMA, istogramma_bin(rr)))
        norm = {"parete": sum(w for _, w in rr)} if t is None else {
            "%.1f cm" % tt: sum(w for e, w in sorgente(mat, tt)[0] if e >= E_MIN) for tt in SPESSORI}
        e4 = sum(w for e, w in rr if e >= 4000) / sum(w for _, w in rr)
        INFO[mat] = {"J_su_phi_sopra_1MeV": norm, "frazioni_catture": fr, "Sigma_a_cm": Sa, "frazione_J_sopra_4MeV": e4}
        print("%-18s Σ_a = %.4f cm-1; J/φ (gamma >1 MeV che escono per faccia) %s; >4 MeV %.0f%% dei gamma" % (
            mat, Sa, ", ".join("%s %.4f" % kv for kv in norm.items()), 100 * e4))
        print("    catture: " + ", ".join("%s %.1f%%" % (k, 100 * v) for k, v in sorted(fr.items(), key=lambda kv: -kv[1]) if v > 0.002))
    rr, fr, Sa = sorgente("alluminio", 0.8)      # banco d'alluminio da 8 mm: solo la normalizzazione (niente macro)
    INFO["alluminio"] = {"J_su_phi_sopra_1MeV": {"0.8 cm": sum(w for e, w in rr if e >= E_MIN)}, "frazioni_catture": fr, "Sigma_a_cm": Sa,
                         "frazione_J_sopra_4MeV": sum(w for e, w in rr if e >= 4000) / sum(w for e, w in rr if e >= E_MIN)}
    print("%-18s Σ_a = %.4f cm-1; J/φ lastra da 8 mm %.4f; >4 MeV %.0f%%" % ("alluminio", Sa, INFO["alluminio"]["J_su_phi_sopra_1MeV"]["0.8 cm"],
          100 * INFO["alluminio"]["frazione_J_sopra_4MeV"]))
    for el in ("Fe", "Ca", "Si", "Cr", "Ni", "Mn", "K", "Na", "Al"):
        rr, s = elemento(el)
        print("  %-2s σ %.3f b: gamma per cattura sopra 1 MeV %.2f, sopra 4 MeV %.2f; Σ E·I %.0f keV" % (
            el, s, sum(i for e, i in rr if e >= 1000) / 100, sum(i for e, i in rr if e >= 4000) / 100, sum(e * i for e, i in rr) / 100))
    json.dump(INFO, open(RADICE + "/Analysis_LNGS_dev/neutroni/catture_capgam.json", "w"), indent=1)
