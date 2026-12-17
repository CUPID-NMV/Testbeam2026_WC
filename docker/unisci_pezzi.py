#!/usr/bin/env python3
"""unisci_pezzi.py — unisce i pezzi di una produzione (pezzo_NNNN.root) in un
solo file ROOT senza perdere informazioni.

Perche' non basta hadd: in ogni pezzo l'EventID riparte da 0, quindi dopo hadd
non si sa piu' a quale evento di "Eventi" appartiene un fotone di "Fotoni".
Qui ogni riga tiene tutte le colonne originali, EventID compreso, e ne
guadagna due:
  Pezzo            indice del pezzo (dal nome pezzo_NNNN.root)
  EventID_globale  EventID + primari generati nei pezzi precedenti: unico su
                   tutta la produzione, uguale in "Eventi" e "Fotoni"
Nella ntupla "Run": Pezzo e i due semi del pezzo (Seme1, Seme2, dal suo .mac).
Nel file anche il testo di produzione.txt (TObjString "produzione").
Le altre ntuple con la colonna EventID (2026-12-16: "Depositi" e "Catture" dei
neutroni, /wc/output/neutroni) si copiano allo stesso modo, con Pezzo ed
EventID_globale; senza ntuple in piu' l'uscita e' quella di prima.

Uso:  python3 unisci_pezzi.py <cartella_produzione> [file_uscita.root] [--filtro-pannelli MEV] [--emin-depositi-kev KEV]
      (uscita di default: <cartella>/<nome_cartella>_unito.root)

Filtri (2026-12-17, produzione LNGS con la pila: senza, i gamma a righe coi pannelli scrivono ~55 GB; di serie spenti,
e senza filtri l'uscita e' quella di prima):
  --filtro-pannelli MEV    tiene in "Eventi" solo gli eventi con fotoni ai PMT o con piu' di MEV in almeno un pannello
                           (con 0.3 restano ~27% delle righe dei gamma e ~1/5 dei byte: le soglie dei SiPM sono a
                           1.75-1.85 MeV, gli eventi tolti non fanno trigger); "Depositi" solo degli eventi tenuti.
                           Tutti i fotoni restano (stanno negli eventi con fotoni ai PMT). N_generated non cambia.
  --emin-depositi-kev KEV  toglie da "Depositi" i grappoli con energia elettrone-equivalente (Edep - Edep_nuclei +
                           Evis_nuclei) sotto KEV: con 1 sono quelli che dividi_eventi_tempo.py gia' ignora (urti dei
                           neutroni termici da meV nei pannelli, ~200 byte per neutrone generato).
I filtri si scrivono nel testo "produzione" del file unito.
Serve uproot (python3 -m pip install --user uproot). Un pezzo alla volta in
memoria. Alla fine controlla righe, generati, unicita' degli EventID e che
ogni fotone abbia il suo evento.
"""
import glob
import os
import re
import sys

import numpy as np
import uproot

args, FILTRO_PAN, EMIN_DEP = [], None, None
_a = sys.argv[1:]
while _a:
    x = _a.pop(0)
    if x == "--filtro-pannelli":
        FILTRO_PAN = float(_a.pop(0))
    elif x == "--emin-depositi-kev":
        EMIN_DEP = float(_a.pop(0)) * 1e-3          # MeV
    elif x.startswith("--"):
        sys.exit(f"opzione sconosciuta: {x}\n\n" + __doc__)
    else:
        args.append(x)
if not args:
    sys.exit(__doc__)
cartella = os.path.abspath(args[0])
nome = os.path.basename(cartella.rstrip("/"))
uscita = args[1] if len(args) > 1 else os.path.join(cartella, f"{nome}_unito.root")
PANNELLI = ("Edep_panel_top_MeV", "Edep_panel_mid_MeV", "Edep_panel_bot_MeV")

pezzi = sorted(glob.glob(os.path.join(cartella, "pezzo_[0-9][0-9][0-9][0-9].root")))
if not pezzi:
    sys.exit(f"nessun pezzo_NNNN.root in {cartella}")
indici = [int(re.search(r"pezzo_(\d{4})\.root$", p).group(1)) for p in pezzi]

# Pezzi senza .ok (non finiti) e pezzi mancanti rispetto a produzione.txt
senza_ok = [p for p in pezzi if not os.path.exists(p[:-5] + ".ok")]
if senza_ok:
    sys.exit("pezzi senza .ok (non finiti o falliti), da rifare prima di unire:\n  "
             + "\n  ".join(os.path.basename(p) for p in senza_ok))
testo_prod = ""
f_prod = os.path.join(cartella, "produzione.txt")
if os.path.exists(f_prod):
    testo_prod = open(f_prod).read()
    m = re.search(r"^pezzi\s+(\d+)", testo_prod, re.M)
    if m and int(m.group(1)) != len(pezzi):
        mancano = sorted(set(range(int(m.group(1)))) - set(indici))
        sys.exit(f"produzione.txt dice {m.group(1)} pezzi, ne trovo {len(pezzi)}; "
                 f"mancano: {mancano}")


def semi(pezzo_root):
    mac = pezzo_root[:-5] + ".mac"
    if os.path.exists(mac):
        m = re.search(r"^/random/setSeeds\s+(\d+)\s+(\d+)", open(mac).read(), re.M)
        if m:
            return int(m.group(1)), int(m.group(2))
    return -1, -1


def tipi(albero):
    return {k: v.interpretation.to_dtype.newbyteorder("=") for k, v in albero.items()}


with uproot.open(pezzi[0]) as f0:
    tipi_ev, tipi_fo, tipi_run = tipi(f0["Eventi"]), tipi(f0["Fotoni"]), tipi(f0["Run"])
    # altre ntuple con EventID (Depositi, Catture dei neutroni): stesso trattamento
    altre = {k: tipi(f0[k]) for k in f0.keys(filter_classname="TTree", cycle=False)
             if k not in ("Eventi", "Fotoni", "Run") and "EventID" in f0[k].keys()}
nuove = {"Pezzo": np.dtype("i4"), "EventID_globale": np.dtype("i8")}

offset = 0
tot = {"Eventi": 0, "Fotoni": 0, "N_generated": 0, **{k: 0 for k in altre}}
with uproot.recreate(uscita) as out:
    t_ev = out.mktree("Eventi", {**tipi_ev, **nuove})
    t_fo = out.mktree("Fotoni", {**tipi_fo, **nuove})
    t_run = out.mktree("Run", {**tipi_run, "Pezzo": np.dtype("i4"),
                               "Seme1": np.dtype("i8"), "Seme2": np.dtype("i8")})
    t_altre = {k: out.mktree(k, {**v, **nuove}) for k, v in altre.items()}
    for k, p in zip(indici, pezzi):
        with uproot.open(p) as f:
            if tipi(f["Eventi"]) != tipi_ev or tipi(f["Fotoni"]) != tipi_fo:
                sys.exit(f"{os.path.basename(p)}: colonne diverse dal primo pezzo")
            run = f["Run"].arrays(library="np")
            ngen = int(run["N_generated"].sum())
            ev = f["Eventi"].arrays(library="np")
            fo = f["Fotoni"].arrays(library="np")
            if {k for k in altre} != {k for k in f.keys(filter_classname="TTree", cycle=False)
                                      if k not in ("Eventi", "Fotoni", "Run") and "EventID" in f[k].keys()}:
                sys.exit(f"{os.path.basename(p)}: ntuple diverse dal primo pezzo")
            al = {k: f[k].arrays(library="np") for k in altre}
        if len(ev["EventID"]) and ev["EventID"].max() >= ngen:
            sys.exit(f"{os.path.basename(p)}: EventID oltre i generati ({ngen})")
        if FILTRO_PAN is not None:
            tieni = (ev["Hits_PMT_L"] + ev["Hits_PMT_R"] > 0) | \
                    (np.max(np.column_stack([ev[c] for c in PANNELLI]), axis=1) > FILTRO_PAN)
            ev = {c: v[tieni] for c, v in ev.items()}
            fo = {c: v[np.isin(fo["EventID"], ev["EventID"])] for c, v in fo.items()}
            if "Depositi" in al:
                d = al["Depositi"]
                al["Depositi"] = {c: v[np.isin(d["EventID"], ev["EventID"])] for c, v in d.items()}
        if EMIN_DEP is not None and "Depositi" in al:
            d = al["Depositi"]
            eq = d["Edep_MeV"] - d["Edep_nuclei_MeV"] + d["Evis_nuclei_MeV"]
            al["Depositi"] = {c: v[eq >= EMIN_DEP] for c, v in d.items()}
        for dati in (ev, fo, *al.values()):
            n = len(dati["EventID"])
            dati["Pezzo"] = np.full(n, k, dtype="i4")
            dati["EventID_globale"] = dati["EventID"].astype("i8") + offset
        s1, s2 = semi(p)
        nrun = len(run["N_generated"])
        run["Pezzo"] = np.full(nrun, k, dtype="i4")
        run["Seme1"] = np.full(nrun, s1, dtype="i8")
        run["Seme2"] = np.full(nrun, s2, dtype="i8")
        for t_, dati in ((t_ev, ev), (t_fo, fo), (t_run, run), *((t_altre[k], al[k]) for k in altre)):
            if len(next(iter(dati.values()))):          # un pezzo senza righe non si aggiunge
                t_.extend(dati)
        for k in altre:
            tot[k] += len(al[k]["EventID"])
        tot["Eventi"] += len(ev["EventID"])
        tot["Fotoni"] += len(fo["EventID"])
        tot["N_generated"] += ngen
        offset += ngen
        print(f"{os.path.basename(p)}: {ngen} generati, {len(ev['EventID'])} eventi, "
              f"{len(fo['EventID'])} fotoni")
    if FILTRO_PAN is not None or EMIN_DEP is not None:
        testo_prod += ("filtro_unione   " + (f"Eventi: fotoni ai PMT o un pannello > {FILTRO_PAN} MeV (Depositi degli "
                                             f"stessi eventi); " if FILTRO_PAN is not None else "")
                       + (f"Depositi: energia elettrone-equivalente >= {EMIN_DEP * 1e3:g} keV; "
                          if EMIN_DEP is not None else "") + "N_generated invariato\n")
    if testo_prod:
        out["produzione"] = testo_prod

# Controlli sul file scritto
with uproot.open(uscita) as u:
    eg = u["Eventi"]["EventID_globale"].array(library="np")
    fg = u["Fotoni"]["EventID_globale"].array(library="np")
    ngen = int(u["Run"]["N_generated"].array(library="np").sum())
    assert u["Eventi"].num_entries == tot["Eventi"], "righe di Eventi"
    assert u["Fotoni"].num_entries == tot["Fotoni"], "righe di Fotoni"
    assert ngen == tot["N_generated"], "N_generated"
    assert len(np.unique(eg)) == len(eg), "EventID_globale ripetuti in Eventi"
    for k in altre:
        assert u[k].num_entries == tot[k], "righe di " + k
    orfani = np.setdiff1d(np.unique(fg), eg).size
    assert orfani == 0, f"{orfani} eventi di Fotoni senza riga in Eventi"
print(f"\n{len(pezzi)} pezzi -> {uscita}")
print(f"  N_generated {tot['N_generated']}, Eventi {tot['Eventi']}, Fotoni {tot['Fotoni']}"
      + "".join(f", {k} {tot[k]}" for k in altre))
print("  controlli OK: righe, generati, EventID_globale unici, ogni fotone ha il suo evento")
