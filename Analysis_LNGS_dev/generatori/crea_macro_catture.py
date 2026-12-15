"""Macro GPS dei gamma da cattura di neutroni termici (2026-12-03, passo A dello studio "dove si mettono", ok dell'utente:
"procedi con A"). Nessuna modifica al codice del MC: il MC non ha la fisica adronica, quindi i neutroni non si simulano;
si simulano i gamma che la cattura emette.

Sorgenti:
- **alluminio dell'housing dei pannelli** (27Al(n,g)28Al): gamma generati dentro i volumi di alluminio del MC (ScintPanel):
  pAl_sheet (lamiere da 1.587 mm sopra e sotto), pAl_long_uchannel_web e pAl_long_uchannel_flange (profili laterali da
  3.175 mm), intensita' proporzionali al volume; tralasciati i pezzi piccoli (short U-channel, staffe, cup, piastra delle
  fibre, ~10%). Isotropi. Righe: ENSDF, Basunia NDS 114, 1189 (2013), intensita' per 100 catture, piu' il 1779 keV del
  decadimento del 28Al (2.24 min, 100 per 100 catture);
- **silicio delle pareti** (28Si(n,g)29Si): ENSDF, Basunia NDS 113, 909 (2012), intensita' relative (per 100 catture
  x 0.59314); flusso isotropo dalla scatola dei gamma della sala (gun_gammas_background_righe_pannelli.mac);
- **ferro delle pareti/strutture**: solo le due righe principali del 56Fe(n,g), 7631.136 keV (0.653 b) e 7645.545 keV
  (0.549 b), sezioni d'urto parziali della tabella IAEA PGAA (le valutazioni ENSDF del ferro e il database IAEA non sono
  stati raggiungibili); stessa scatola.
Testi delle valutazioni ENSDF in Analysis_LNGS_dev/neutroni/ensdf_*.txt (estratti dai PDF del NNDC).
Ogni riga e' un bin di 0.5 keV (come gun_gammas_background_righe.mac); il primo punto ha peso 0.

    python crea_macro_catture.py   ->   gun_gammas_cattura_al_housing.mac, gun_gammas_cattura_pareti_si.mac,
                                        gun_gammas_cattura_pareti_fe.mac (nella radice del progetto)
"""
import json, os, re

RADICE = "/Users/benussi/Testbeam2026_WC_pannelli"
NEUT = RADICE + "/Analysis_LNGS_dev/neutroni"


def leggi(f, titolo, fine):
    t = open(f).read()
    i = t.index(titolo); j = t.index(fine, i)
    out = []
    for l in t[i:j].split("\n"):
        m = re.match(r"^x?(\d+\.\d*)\s+(\d+)\s+(\d+\.?\d*)\s+(\d+)\s", l)
        if m:
            out.append((float(m.group(1)), float(m.group(3))))
    return out


RIGHE = {
    "al": leggi(NEUT + "/ensdf_27Al_ng_thermal.txt", "γ(28Al)", "d Intensity per 100 neutron captures") + [(1778.987, 100.0)],
    "si": [(e, w * 0.59314) for e, w in leggi(NEUT + "/ensdf_28Si_ng_thermal.txt", "γ(29Si)", "For intensity per 100 neutron captures")],
    "fe": [(7631.136, 0.653), (7645.545, 0.549)],
}


def istogramma(righe):
    """righe (keV, peso) -> /gps/hist/point a bin di 0.5 keV, energie in MeV"""
    out, ultimo = [], -1.0
    for e, w in sorted(righe):
        lo, hi = (e - 0.25) / 1e3, (e + 0.25) / 1e3
        if lo <= ultimo:                       # righe a meno di 0.5 keV: si sommano nel bin precedente
            p = out.pop(); out.append((p[0], p[1] + w)); continue
        out += [(lo, 0.0), (hi, w)]
        ultimo = hi
    return "\n".join("/gps/hist/point %.6f %.6e" % (x, w) for x, w in out)


SCATOLA_GAMMA = """/gps/pos/type Surface
/gps/pos/shape Para
/gps/pos/centre -200 15 -100 mm
/gps/pos/halfx 1000 mm
/gps/pos/halfy 500 mm
/gps/pos/halfz 280 mm
/gps/ang/type cos"""
# housing dei tre pannelli: x -1023..+620, y -290..+319, z -260.5..-70 mm (gun_gammas_background_righe_pannelli.mac)
SCATOLA_HOUSING = """/gps/pos/type Volume
/gps/pos/shape Para
/gps/pos/centre -201.5 14.5 -165.25 mm
/gps/pos/halfx 825 mm
/gps/pos/halfy 308 mm
/gps/pos/halfz 98 mm"""
# volumi di alluminio per pannello (mm^3, dalle quote CAD di ScintPanel.cc)
VOL_AL = {"pAl_sheet": 2 * 1500.45 * 609.45 * 1.587,
          "pAl_long_uchannel_web": 2 * 1500.45 * 3.175 * 50.8,
          "pAl_long_uchannel_flange": 4 * 1500.45 * 22.225 * 3.175}
TESTA = "# =======================================================\n# %s\n# Generata da Analysis_LNGS_dev/generatori/crea_macro_catture.py (2026-12-03). Da includere DOPO /run/initialize.\n# =======================================================\n"

if __name__ == "__main__":
    h_al = istogramma(RIGHE["al"])
    parti = [TESTA % "GAMMA DA CATTURA DI NEUTRONI TERMICI NELL'ALLUMINIO DELL'HOUSING DEI PANNELLI (27Al(n,g)28Al)"]
    for k, (pv, v) in enumerate(VOL_AL.items()):
        if k:
            parti.append("/gps/source/add %.6f" % v)
        else:
            parti.append("/gps/source/intensity %.6f" % v)
        parti.append("/gps/particle gamma\n%s\n/gps/pos/confine %s\n/gps/ang/type iso\n/gps/ene/type User\n/gps/hist/type energy\n%s"
                     % (SCATOLA_HOUSING, pv, h_al))
    parti.append("/gps/source/multiplevertex false")
    open(RADICE + "/gun_gammas_cattura_al_housing.mac", "w").write("\n".join(parti) + "\n")
    for el, tit in (("si", "SILICIO DELLE PARETI (28Si(n,g)29Si)"), ("fe", "FERRO DELLE PARETI/STRUTTURE (56Fe(n,g)57Fe, solo le due righe principali)")):
        open(RADICE + "/gun_gammas_cattura_pareti_%s.mac" % el, "w").write(
            TESTA % ("GAMMA DA CATTURA DI NEUTRONI TERMICI NEL " + tit + ", flusso isotropo dalla scatola dei gamma della sala")
            + "/gps/particle gamma\n%s\n/gps/ene/type User\n/gps/hist/type energy\n%s\n" % (SCATOLA_GAMMA, istogramma(RIGHE[el])))
    json.dump({k: v for k, v in RIGHE.items()}, open(NEUT + "/righe_catture.json", "w"), indent=0)
    for k, v in RIGHE.items():
        print("%s: %d righe, intensita' totale %.1f" % (k, len(v), sum(w for _, w in v)))
