"""dividi_eventi_tempo.py -- un evento di Geant4 coi neutroni diventa piu' eventi del DAQ, separati nel tempo
(2026-12-16, neutroni con l'ottica del WC accesa, mc_neutroni_wc.sh).

Perche'. digit_daq.py tratta un evento di Geant4 come UNA finestra del DAQ: i fotoni dei PMT hanno il loro tempo, ma la
luce dei pannelli (ottica spenta, mappa) viene messa a t = 0 e l'energia e' quella di tutto l'evento. Con i neutroni la
cattura arriva ~200 us dopo l'ingresso (i rinculi subito): luce del WC e del pannello della stessa cattura finirebbero
in finestre diverse, e l'energia del rinculo si sommerebbe a quella della cattura. Qui ogni evento si divide in gruppi
di segnali (fotoni dei PMT del WC e grappoli di energia nei pannelli della ntupla "Depositi") separati da piu' di GAP ns,
e ogni gruppo diventa una riga a se'. digit_daq.py non cambia.

Cosa si scrive (stessa cartella d'uscita, un .root per pezzo, gli stessi nomi):
  Eventi   una riga per gruppo. EventID = EventID_di_Geant4 x NSUB + gruppo. Le colonne dei pannelli
           (Edep_panel_*_MeV, Pos_panel_*_{X,Y,Z}_mm) sono quelle del gruppo: energia elettrone-equivalente
           (Edep - Edep_nuclei + Evis_nuclei, Birks solo sui nuclei: i rinculi dei neutroni, Evis/Edep ~0.2-0.3) e
           baricentro nel sistema dello scintillatore. Le altre colonne (energia nell'acqua, nelle fibre, sorgente, ...)
           restano quelle di tutto l'evento di Geant4. In piu': EventID_g4, Gruppo, T_rif_ns.
  Fotoni   gli stessi fotoni, con l'EventID del loro gruppo e Arrival_Time_ns - T_rif del gruppo.
  Run      N_generated x NSUB: in digit_daq.py campione si passa --rate NSUB x rate della sorgente, cosi' i tempi
           restano quelli giusti (un gruppo cade al tempo del suo neutrone, a meno di 1/rate).
T_rif: 0 per il gruppo che comincia prima di GAP ns (come gli eventi di sempre: la mappa mette il deposito a t = 0);
per un gruppo dopo, il primo grappolo di un pannello del gruppo, o il primo fotone se il gruppo non tocca i pannelli.
Grappoli dei pannelli sotto EMIN (1 keV elettrone-equivalente: <0.1 PE; sono quasi tutti urti di neutroni termici da
meV) non contano ne' come segnale ne' come energia. I fotoni dei SiPM non ci devono essere (ottica dei pannelli spenta).

    ~/venvs/jupyter-global/bin/python -I dividi_eventi_tempo.py ENTRATA USCITA [--gap 2000] [--nsub 16] [--emin-kev 1]
ENTRATA: una cartella di pezzo_*.root, o un file solo; un file unito da docker/unisci_pezzi.py (colonna EventID_globale)
va bene dal 17/12: si usa EventID_globale, e l'EventID d'uscita e' EventID_globale x NSUB + gruppo.
"""
import argparse, glob, os, sys
import numpy as np
import uproot

PANNELLI = ("top", "mid", "bot")
# sistema del mondo -> sistema dello scintillatore di single_pan3 (solo traslazione: verificato il 2026-12-16 su
# neutroni_veloci/pezzo_0000, scarto < 1e-13 mm fra "Depositi" e Pos_panel_* degli eventi con un grappolo solo)
SPOSTA = {"top": (-31.925, 15.69, -104.3725), "mid": (-31.925, 15.69, -167.8725), "bot": (-31.925, 15.69, -231.3725)}


def dividi(entrata, uscita, gap, nsub, emin):
    with uproot.open(entrata) as f:
        e = f["Eventi"].arrays(library="np")
        ph = f["Fotoni"].arrays(library="np")
        d = f["Depositi"].arrays(library="np")
        ngen = f["Run"].arrays(library="np")["N_generated"]
    if "EventID_globale" in e:          # file unito da docker/unisci_pezzi.py: EventID riparte in ogni pezzo (17/12)
        for x in (e, ph, d):
            x["EventID"] = x["EventID_globale"]
        if e["EventID"].max(initial=0) >= np.iinfo(np.int32).max // nsub:
            sys.exit("%s: EventID_globale x --nsub non sta in int32" % entrata)
    if (ph["PMT_ID"] >= 2).any():
        sys.exit("%s: ci sono fotoni dei SiPM (ottica dei pannelli accesa): non e' il caso di questo script" % entrata)
    eid = e["EventID"].astype(np.int64)
    if not np.all(np.diff(eid) > 0):
        o = np.argsort(eid, kind="stable"); e = {k: v[o] for k, v in e.items()}; eid = eid[o]
    # grappoli dei pannelli, energia elettrone-equivalente
    ee = d["Edep_MeV"] - d["Edep_nuclei_MeV"] + d["Evis_nuclei_MeV"]
    pan = d["Volume"] < 3
    m = pan & (ee >= emin)
    scarto = ee[pan & ~m].sum()
    c_ev, c_t, c_e, c_v = d["EventID"][m].astype(np.int64), d["T_ns"][m], ee[m], d["Volume"][m].astype(int)
    c_x, c_y, c_z = d["X_mm"][m], d["Y_mm"][m], d["Z_mm"][m]
    # segnali: fotoni (tipo 0) e grappoli (tipo 1), ordinati per evento e tempo
    s_ev = np.r_[ph["EventID"].astype(np.int64), c_ev]
    s_t = np.r_[ph["Arrival_Time_ns"], c_t]
    s_tipo = np.r_[np.zeros(len(ph["EventID"]), int), np.ones(len(c_ev), int)]
    s_i = np.r_[np.arange(len(ph["EventID"])), np.arange(len(c_ev))]
    o = np.lexsort((s_t, s_ev))
    s_ev, s_t, s_tipo, s_i = s_ev[o], s_t[o], s_tipo[o], s_i[o]
    nuovo_ev = np.r_[True, s_ev[1:] != s_ev[:-1]]
    salto = np.r_[True, (s_ev[1:] != s_ev[:-1]) | (np.diff(s_t) > gap)]
    gid = np.cumsum(salto) - 1                                  # gruppo globale di ogni segnale
    inizio_ev = np.maximum.accumulate(np.where(nuovo_ev, np.arange(len(s_ev)), 0))
    g_in_ev = gid - gid[inizio_ev]                              # numero del gruppo dentro l'evento
    if len(g_in_ev) and g_in_ev.max() >= nsub:
        sys.exit("%s: un evento ha %d gruppi, piu' di --nsub %d" % (entrata, g_in_ev.max() + 1, nsub))
    ng = int(gid.max()) + 1 if len(gid) else 0
    g_ev = np.zeros(ng, np.int64); g_ev[gid] = s_ev
    g_n = np.zeros(ng, np.int64); g_n[gid] = g_in_ev
    g_t0 = np.full(ng, np.inf); np.minimum.at(g_t0, gid, s_t)
    g_tpan = np.full(ng, np.inf); mp = s_tipo == 1; np.minimum.at(g_tpan, gid[mp], s_t[mp])
    g_rif = np.where(g_t0 < gap, 0.0, np.where(np.isfinite(g_tpan), g_tpan, g_t0))
    # righe di Eventi
    r = np.searchsorted(eid, g_ev)
    if ng and (np.any(r >= len(eid)) or np.any(eid[np.minimum(r, len(eid) - 1)] != g_ev)):
        sys.exit("%s: segnali di eventi che non stanno in Eventi" % entrata)
    E = {k: v[r] for k, v in e.items()}
    E["EventID"] = (g_ev * nsub + g_n).astype(np.int32)
    E["EventID_g4"] = g_ev.astype(np.int32)
    E["Gruppo"] = g_n.astype(np.int32)
    E["T_rif_ns"] = g_rif
    gc = np.empty(len(c_ev), np.int64); gc[s_i[mp]] = gid[mp]          # gruppo di ogni grappolo
    for k, p in enumerate(PANNELLI):
        q = c_v == k
        en = np.bincount(gc[q], c_e[q], ng)
        E["Edep_panel_%s_MeV" % p] = en
        for a, x, off in zip("XYZ", (c_x, c_y, c_z), SPOSTA[p]):
            num = np.bincount(gc[q], c_e[q] * (x[q] - off), ng)
            E["Pos_panel_%s_%s_mm" % (p, a)] = np.where(en > 0, num / np.where(en > 0, en, 1), 0.0)
    # fotoni
    gf = np.empty(len(ph["EventID"]), np.int64); mf = s_tipo == 0; gf[s_i[mf]] = gid[mf]
    F = dict(ph)
    F["EventID"] = (g_ev[gf] * nsub + g_n[gf]).astype(np.int32)
    F["Arrival_Time_ns"] = ph["Arrival_Time_ns"] - g_rif[gf]
    with uproot.recreate(uscita) as g:
        g["Eventi"] = E
        g["Fotoni"] = F
        g["Run"] = {"N_generated": (ngen * nsub).astype(ngen.dtype)}
    ritardati = int((g_rif > 0).sum())
    return len(eid), ng, ritardati, int((g_n > 0).sum()), scarto


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("entrata"); p.add_argument("uscita")
    p.add_argument("--gap", type=float, default=2000.0, help="ns fra due gruppi (di serie 2000: oltre la finestra di 1.35 us)")
    p.add_argument("--nsub", type=int, default=16)
    p.add_argument("--emin-kev", type=float, default=1.0)
    a = p.parse_args()
    os.makedirs(a.uscita, exist_ok=True)
    # una cartella di pezzi, o un file solo (anche unito da docker/unisci_pezzi.py)
    files = [a.entrata] if os.path.isfile(a.entrata) else sorted(glob.glob(os.path.join(a.entrata, "pezzo_*.root")))
    if not files:
        sys.exit("nessun pezzo in " + a.entrata)
    tot = np.zeros(4); scarto = 0.0
    for f in files:
        n = dividi(f, os.path.join(a.uscita, os.path.basename(f)), a.gap, a.nsub, a.emin_kev * 1e-3)
        tot += n[:4]; scarto += n[4]
        print("%s: %d righe di Geant4 -> %d gruppi (%d con T_rif > 0, %d secondi o oltre nel loro evento)" % (
            os.path.basename(f), *n[:4]), flush=True)
    print("TOTALE %s: %d righe -> %d gruppi, %d ritardati, %d secondi o oltre; energia dei grappoli sotto soglia nei "
          "pannelli %.3g MeV" % (
        a.entrata, *tot, scarto))
    open(os.path.join(a.uscita, "diviso.txt"), "w").write(
        "da %s\ngap_ns %g\nnsub %d\nemin_kev %g\nrate: moltiplicare per %d\n" % (os.path.abspath(a.entrata), a.gap, a.nsub, a.emin_kev, a.nsub))


if __name__ == "__main__":
    main()
