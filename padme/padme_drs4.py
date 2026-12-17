#!/usr/bin/env python3
"""padme_drs4.py -- correzione del piedistallo per cella del DRS4 (metodo PADME) per i file del V1742 del LNGS
(.h5.gz del DAQ del WC e dei pannelli, 750 MS/s). Autonomo: servono solo numpy e h5py, e il file grezzo della run.

Il problema. Il V1742 (chip DRS4) ha 1024 celle per canale, in un buffer circolare. Il piedistallo di ogni campione
dipende dalla cella fisica che l'ha registrato: per il campione t la cella e' (t + SIC) mod 1024, con SIC la cella
d'inizio dell'evento, salvata nel file in /events/start_index_cell (4 colonne, una per gruppo di 8 canali: il canale c
usa la colonna c // 8; i canali 16-23 la colonna 2).
Rif.: Georgiev et al., J. Phys. Conf. Ser. 2255 (2022) 012008 (PADME).

Il metodo (lo stesso dell'analisi del LNGS a Frascati, cariche "v2", 2026-11-30):
1. tabella della run, per canale e per cella: in ogni evento (al piu' i primi 20000) si toglie la mediana della traccia,
   si tengono i campioni entro +-MASCHERA conteggi da quella mediana (cosi' gli impulsi restano fuori) e si fa la media
   per cella. Le ultime 20 celle della traccia non si usano;
2. correzione: a ogni campione si toglie il valore della tabella per la sua cella, prima di tutto il resto (base,
   carica, ampiezza).
La tabella e' stabile fra le run (0.06 conteggi), ma farla run per run dal file stesso e' la cosa piu' semplice.

Uso da riga di comando (calcola le tabelle, le salva, e fa il controllo prima/dopo):
    python3 padme_drs4.py RUN.h5.gz [--canali 16 17 18] [--salva tabella.npz] [--controllo] [--tabella altra.npz]
Uso dentro un'analisi:
    import padme_drs4 as P
    tracce, sic, info = P.leggi_h5("RUN.h5.gz")                 # tracce[c]: (eventi, campioni) int16
    tab = P.tabelle(tracce, sic)                                # tab[c]: (1024,) in conteggi ADC
    # (run con pochi eventi: tab = P.carica_tabelle("tabella_di_una_run_grande.npz"))
    y16 = P.correggi(tracce[16], sic[16], tab[16])              # float32, stessa forma: poi l'analisi di sempre
"""
import argparse
import gzip
import io

import h5py
import numpy as np

N_CELLE = 1024
CODA = 20                                         # ultime celle della traccia da non usare
MASCHERA = {16: 10, 17: 10, 18: 10, 20: 15, 21: 15}   # conteggi ADC; per gli altri canali 10
# solo per --controllo: cancello della carica [ns] e ampiezza massima di un evento "vuoto" [conteggi]
CANCELLO = {16: (250, 1330), 17: (250, 1330), 18: (250, 1330), 20: (241, 361), 21: (241, 361)}
VUOTO = {16: 20, 17: 20, 18: 20, 20: 73, 21: 73}


def leggi_h5(f, canali=None):
    """tracce per canale (int16), SIC per canale e qualche dato del file. Memoria: ~2-3 volte il file scompattato."""
    apri = gzip.open if f.endswith(".gz") else open
    with apri(f, "rb") as g, h5py.File(io.BytesIO(g.read()), "r") as h:
        lista = [int(c) for c in h["/config"].attrs["ChannelList"]]
        if "start_index_cell" not in h["/events"]:
            raise SystemExit("%s: manca /events/start_index_cell: la correzione non si puo' fare" % f)
        W = np.asarray(h["/events/waveforms"])
        S = np.asarray(h["/events/start_index_cell"]).astype(np.int64)
        dt = float(h["/config"].attrs["SamplingTime"]) * 1e9
    ns = W.shape[1] // len(lista)
    canali = lista if canali is None else [int(c) for c in canali]
    tracce = {c: W[:, lista.index(c) * ns:(lista.index(c) + 1) * ns] for c in canali}
    sic = {c: S[:, c // 8] for c in canali}
    return tracce, sic, {"dt_ns": dt, "campioni": ns, "eventi": W.shape[0], "canali": canali}


def celle(sic, ns):
    """cella fisica di ogni campione: (eventi, ns)"""
    return (np.arange(ns)[None, :] + np.asarray(sic)[:, None]) % N_CELLE


def tabella_celle(x, sic, maschera=10, nmax=20000):
    """piedistallo per cella di un canale, dai campioni senza segnale; ritorna (tabella, campioni usati per cella)"""
    x = x[:nmax, :x.shape[1] - CODA].astype(np.float64)
    cl = celle(sic[:nmax], x.shape[1])
    x -= np.median(x, 1, keepdims=True)
    ok = np.abs(x) < maschera
    som = np.bincount(cl[ok], weights=x[ok], minlength=N_CELLE)
    cnt = np.bincount(cl[ok], minlength=N_CELLE)
    return som / np.maximum(cnt, 1), cnt


def tabelle(tracce, sic, nmax=20000):
    out = {}
    for c in tracce:
        tab, cnt = tabella_celle(tracce[c], sic[c], MASCHERA.get(c, 10), nmax)
        if cnt.min() < 100:
            print("attenzione: ch%d ha celle con meno di 100 campioni (%d): pochi eventi nella run; meglio la tabella di "
                  "una run grande vicina (carica_tabelle)" % (c, cnt.min()))
        out[c] = tab
    return out


def carica_tabelle(npz):
    """tabelle salvate con --salva (per le run con pochi eventi: la tabella e' stabile fra le run)"""
    z = np.load(npz)
    return {int(k[3:]): z[k] for k in z.files if k.startswith("tab")}


def correggi(x, sic, tab):
    """toglie la tabella campione per campione; le ultime CODA celle vanno a zero"""
    y = x.astype(np.float32) - tab[celle(sic, x.shape[1])].astype(np.float32)
    y[:, -CODA:] = 0
    return y


def base_evento(y, dt_ns, maschera=10, t0=10.0, t1=150.0):
    """base evento per evento (come al LNGS a Frascati): media dei campioni fra t0 e t1 ns entro +-maschera dalla loro
    mediana, tolta alla traccia. Facoltativa: se l'analisi ha gia' la sua base, si usa quella."""
    t = np.arange(y.shape[1]) * dt_ns
    b = y[:, (t >= t0) & (t < t1)]
    ok = np.abs(b - np.median(b, 1, keepdims=True)) < maschera
    return y - (np.where(ok, b, 0).sum(1) / np.maximum(ok.sum(1), 1))[:, None]


def controllo(tracce, sic, tab, info):
    """per ogni canale: piedistallo della carica negli eventi senza impulso, contro la SIC (bin di 16 celle), prima e
    dopo. Dopo la correzione la dipendenza dalla SIC deve calare molto (PMT: quasi piatta)."""
    dt = info["dt_ns"]
    t = np.arange(info["campioni"]) * dt
    for c in tracce:
        g0, g1 = CANCELLO.get(c, (250, 1330))
        m = MASCHERA.get(c, 10)
        r = []
        for tb in (np.zeros(N_CELLE), tab[c]):
            y = base_evento(correggi(tracce[c], sic[c], tb), dt, m)
            q = y[:, (t >= g0) & (t < g1)].sum(1) * dt
            a = y[:, (t >= 200) & (t < g1 + 100)].max(1)
            v = a < VUOTO.get(c, 20)
            b = sic[c] // 16
            med = [np.median(q[v & (b == k)]) for k in range(64) if (v & (b == k)).sum() > 200]
            lo, hi = np.percentile(q[v], [16, 84])
            r.append((np.std(med), 0.5 * (hi - lo), v.sum()))
        print("ch%d  cancello %d-%d ns, eventi vuoti %d:  picco del piedistallo contro la SIC, rms %.0f -> %.0f ADC*ns;"
              "  larghezza del piedistallo %.0f -> %.0f ADC*ns" % (c, g0, g1, r[1][2], r[0][0], r[1][0], r[0][1], r[1][1]))


def main():
    p = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    p.add_argument("file")
    p.add_argument("--canali", type=int, nargs="*")
    p.add_argument("--salva", help="file .npz dove scrivere le tabelle (chiavi tab<canale>)")
    p.add_argument("--controllo", action="store_true", help="piedistallo contro la SIC prima e dopo")
    p.add_argument("--tabella", help="usa le tabelle di questo .npz (di un'altra run) invece di calcolarle")
    a = p.parse_args()
    tracce, sic, info = leggi_h5(a.file, a.canali)
    print("%s: %d eventi, %d campioni, dt %.4g ns, canali %s" % (a.file, info["eventi"], info["campioni"], info["dt_ns"],
                                                                info["canali"]))
    if info["eventi"] == 0:
        raise SystemExit("nessun evento nel file")
    tab = carica_tabelle(a.tabella) if a.tabella else tabelle(tracce, sic)
    for c in tab:
        print("ch%d: tabella rms %.2f, picco-picco %.1f conteggi" % (c, tab[c].std(), np.ptp(tab[c])))
    if a.salva:
        np.savez(a.salva, **{"tab%d" % c: tab[c] for c in tab}, sorgente=a.file)
        print("tabelle in", a.salva)
    if a.controllo:
        controllo(tracce, sic, tab, info)


if __name__ == "__main__":
    main()
