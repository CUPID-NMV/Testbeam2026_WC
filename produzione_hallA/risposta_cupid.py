"""risposta_cupid.py -- dai depositi di energia del MC di CUPID ai segnali dei PMT e dei SiPM (2026-11-16).

Il MC ufficiale di CUPID simula i muoni senza fibre ne' ottica e da', per ogni modulo WC e ogni pannello, l'energia
depositata dal SOLO muone, senza i raggi delta (richiesta dell'utente). Da li' si ottengono i segnali con un metodo a
donatori, usando la nostra produzione di muoni di Hall A (muoni_2400h_s7000, geometria single_pan3, 100 giorni) e la
stessa catena di digitalizzazione delle sovrapposizioni (digit_daq.py, parametri di
daq_muoni_2400h_s7000_S043P15t70_luceLNF_bolle):

- WC: per un deposito E nell'acqua si sceglie a caso un muone del nostro MC con energia depositata dal primario
  (Edep_water_MeV, la stessa grandezza: solo il muone, raggi delta sopra la soglia di produzione esclusi) entro il 10% di
  E, e si prendono i suoi fotoni arrivati ai PMT, riscalati di E / E_donatore (tolti a caso o ripescati). Poi come
  digit_daq: QE, scintillazione delle fibre riscalata, TTS, guadagno del singolo PE, forma d'onda della libreria dei PMT.
- Pannelli: l'energia del solo muone e' in pratica un percorso, L = E / (dE/dx ristretto), con dE/dx ristretto = 0.1757
  MeV/mm nell'EJ-200 (Bethe ristretta, soglia dei delta 357 keV; verificata sull'acqua del nostro MC). Si sceglie un
  muone del nostro MC con percorso nel pannello entro il 10% di L; i suoi PE sono quelli della digitalizzazione, cioe'
  Poisson(mappa di luce(x, y) x energia TOTALE depositata, raggi delta compresi) riscalati di L / L_donatore, con la luce
  di LNF e le bolle; poi crosstalk, saturazione dei pixel, buio, forma di 1 p.e. della libreria dei SiPM.
- Rumore: tracce vere di solo piedistallo, come digit_daq. Nessun trigger: ogni evento da' le cinque forme d'onda, con
  il primo PE a POSIZIONE_NS nella finestra (dove cade nei dati).

Si perde la correlazione con la posizione del muone nel modulo (ripartizione fra PMT A e B, mappa dei pannelli): entra in
media, attraverso i donatori. I donatori del WC e dei pannelli sono scelti indipendentemente.

Valgono per il prototipo del LNGS (serbatoio 980 x 360 x 120 mm, 37 fibre, PMT e catene misurate al LNGS) e per i
pannelli di Yale come sono al LNGS: per moduli di altre dimensioni la risposta del WC va ricalcolata.
"""
import glob
import json
import os
import sys

import numpy as np

QUI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, QUI)
import digit_daq as D  # noqa: E402

MUONI = os.path.join(D.RADICE, "data", "produzione_hallA", "muoni_2400h_s7000")
DIGIT = os.path.join(D.RADICE, "data", "produzione_hallA", "daq_muoni_2400h_s7000_S043P15t70_luceLNF_bolle")
PANNELLO = D.PANNELLO                       # ("top", "mid", "bot") letti da ch16, ch17, ch18
PE_ADCNS = (1719.0, 1709.0)                 # ADC*ns per PE dei PMT (ch20, ch21), come nei dati
POSIZIONE_NS = 250.0                        # dove cade il primo PE nella finestra
CANCELLO_PMT, PIEDISTALLO_PMT, BASE_SIPM = (180.0, 500.0), 150.0, (10.0, 150.0)   # carica dei PMT: il taglio a 1 PE (2026-11-12)

# dE/dx ristretto del muone (MeV/mm), Bethe ristretta al plateau di Fermi con le soglie dei delta di Geant4 del nostro
# MC (range cut 1 mm: e- 351.4 keV nell'acqua, 356.8 keV nell'EJ-200); il valore dell'acqua si confronta con
# Edep_water / TrackL_water del MC nel notebook risposta_cupid.ipynb
DEDX = {"acqua": 0.1745, "pannello": 0.1757}


def bethe_ristretta(T_cut_eV, I_eV, ZA, C, rho):
    """dE/dx ristretto al plateau di Fermi, MeV/mm: K Z/A [1/2 ln(2 m c^2 T_cut / I^2) + C/2 - 1/2] rho (beta = 1,
    delta = 2 ln(beta gamma) - C, T_cut << T_max). PDG, eq. 34.12."""
    K, me = 0.307075, 0.51099895e6
    return K * ZA * (0.5 * np.log(2 * me * T_cut_eV / I_eV ** 2) + C / 2 - 0.5) * rho / 10.0


def costruisci_libreria(uscita, cartella=MUONI):
    """I donatori: per ogni muone del nostro MC che attraversa l'acqua, la sua energia (solo primario), il percorso e i
    fotoni arrivati ai PMT; per ogni pannello, percorso, energia totale e punto medio del deposito."""
    import uproot
    col_e = (["EventID", "SourceType", "Edep_water_MeV", "TrackL_water_mm"]
             + ["Edep_panel_%s_MeV" % p for p in PANNELLO] + ["TrackL_panel_%s_mm" % p for p in PANNELLO]
             + ["Pos_panel_%s_%s_mm" % (p, a) for p in PANNELLO for a in "XY"])
    col_f = ["EventID", "PMT_ID", "E_Hit_eV", "Arrival_Time_ns", "Origine", "Ritardo_scint_ns"]
    W = {k: [] for k in ("E", "L", "pezzo", "evento", "n")}
    F = {k: [] for k in ("pmt", "eV", "t", "org", "rit")}
    P = {p: {k: [] for k in ("L", "E", "x", "y", "pezzo", "evento")} for p in PANNELLO}
    n_muoni = 0
    for i, fn in enumerate(sorted(glob.glob(os.path.join(cartella, "pezzo_*.root")))):
        with uproot.open(fn) as f:
            e = f["Eventi"].arrays(col_e, library="np")
            ph = f["Fotoni"].arrays(col_f, library="np")
        mu = e["SourceType"] == 2
        e = {k: v[mu] for k, v in e.items()}
        n_muoni += int(mu.sum())
        ph = {k: v[ph["PMT_ID"] < 2] for k, v in ph.items()}          # solo i PMT del WC
        o = np.argsort(ph["EventID"], kind="stable")
        ph = {k: v[o] for k, v in ph.items()}
        acqua = e["TrackL_water_mm"] > 0
        for r in np.flatnonzero(acqua):
            a, b = np.searchsorted(ph["EventID"], e["EventID"][r]), np.searchsorted(ph["EventID"], e["EventID"][r], "right")
            W["E"].append(e["Edep_water_MeV"][r]); W["L"].append(e["TrackL_water_mm"][r])
            W["pezzo"].append(i); W["evento"].append(e["EventID"][r]); W["n"].append(b - a)
            for k, c in (("pmt", "PMT_ID"), ("eV", "E_Hit_eV"), ("t", "Arrival_Time_ns"), ("org", "Origine"),
                         ("rit", "Ritardo_scint_ns")):
                F[k].append(ph[c][a:b])
        for p in PANNELLO:
            m = e["TrackL_panel_%s_mm" % p] > 0
            for k, c in (("L", "TrackL_panel_%s_mm"), ("E", "Edep_panel_%s_MeV"), ("x", "Pos_panel_%s_X_mm"),
                         ("y", "Pos_panel_%s_Y_mm")):
                P[p][k].append(e[c % p][m])
            P[p]["pezzo"].append(np.full(m.sum(), i)); P[p]["evento"].append(e["EventID"][m])
    R = {"n_muoni": n_muoni, "durata_giorni": 100.0}
    R.update({"wc_" + k: np.asarray(v) for k, v in W.items()})
    R["wc_off"] = np.r_[0, np.cumsum(R["wc_n"])]
    R.update({"wc_f_" + k: np.concatenate(v) for k, v in F.items()})
    for p in PANNELLO:
        R.update({"pan_%s_%s" % (p, k): np.concatenate(v) for k, v in P[p].items()})
    np.savez_compressed(uscita, **R)
    return uscita


class Risposta:
    """Segnali dei cinque canali dai depositi del solo muone. lib: la libreria di costruisci_libreria."""

    def __init__(self, lib, seme=0, digit=DIGIT, frazione=0.10, k_min=10):
        P = json.load(open(os.path.join(digit, "parametri.json")))
        tx = np.load(os.path.join(digit, "tempi_trigger.npz"))
        self.cat = D.Catena(P, tx)
        self.rng = np.random.default_rng(seme)
        self.cat.usa(self.rng)
        self.P, self.frazione, self.k_min = P, frazione, k_min
        self.L = dict(np.load(lib))
        self.scint = P.get("scintillazione")
        self.f_pan = P.get("scala_luce_sipm") or [1.0, 1.0, 1.0]
        S = np.load(D.LIB_SIPM)
        self.pe_sipm = np.array([float(S["pe_conteggi_ch%d" % c]) for c in D.CANALI[:3]])
        t = np.arange(D.NS) * D.DT
        self.cancello = (t >= CANCELLO_PMT[0]) & (t < CANCELLO_PMT[1])
        self.ped_pmt, self.base_sipm = t < PIEDISTALLO_PMT, (t >= BASE_SIPM[0]) & (t < BASE_SIPM[1])

    # --- scelta del donatore ---
    def donatore(self, valori, x, escludi=None):
        d = np.abs(valori - x)
        if escludi is not None:
            d = d.copy(); d[escludi] = np.inf
        ok = np.flatnonzero(d <= self.frazione * x)
        if len(ok) < self.k_min:
            ok = np.argsort(d)[:self.k_min]
        return int(self.rng.choice(ok))

    # --- PMT ---
    def pe_pmt(self, i, f):
        """I fotoelettroni dei due PMT dal donatore i, coi fotoni riscalati di f, poi come digit_daq.digitalizza."""
        rng, L = self.rng, self.L
        a, b = L["wc_off"][i], L["wc_off"][i + 1]
        idx = np.arange(a, b)
        if f <= 1:
            idx = idx[rng.random(len(idx)) < f]
        elif len(idx):
            idx = np.concatenate([idx, rng.choice(idx, rng.poisson((f - 1) * len(idx)))])
        eV, pid, t = L["wc_f_eV"][idx], L["wc_f_pmt"][idx], L["wc_f_t"][idx]
        org, rit = L["wc_f_org"][idx], L["wc_f_rit"][idx]
        acc = rng.random(len(idx)) < np.interp(1240.0 / eV, D.QE_WL, D.QE, left=0, right=0)
        pid, t, org, rit = pid[acc], t[acc] + rng.normal(0, D.TTS_SIGMA, acc.sum()), org[acc], rit[acc]
        g = np.maximum(0.0, rng.normal(1.0, D.SPE_RES, acc.sum()))
        if self.scint:
            s1 = org == 1
            tieni = ~s1 | (rng.random(len(org)) < float(self.scint["scala"]))
            if self.scint.get("tempi"):
                w, tau = np.asarray(self.scint["tempi"][0], float), np.asarray(self.scint["tempi"][1], float)
                t = t.copy()
                t[s1] += rng.exponential(tau[rng.choice(len(w), s1.sum(), p=w / w.sum())]) - rit[s1]
            pid, t, g = pid[tieni], t[tieni], g[tieni]
        return {jj: (t[pid == jj], g[pid == jj]) for jj in (0, 1) if (pid == jj).any()}

    # --- SiPM ---
    def pe_pannello(self, k, i, f):
        """Numero di PE e colonna della mappa del pannello k dal donatore i, riscalati di f."""
        p = PANNELLO[k]
        mu, ix = self.cat.mappa.attesi(np.array([self.L["pan_%s_x" % p][i]]), np.array([self.L["pan_%s_y" % p][i]]),
                                       np.array([self.L["pan_%s_E" % p][i]]))
        return int(self.rng.poisson(mu[0] * f * self.f_pan[k])), int(ix[0])

    # --- un evento ---
    def evento(self, e_wc, e_pan, L_pan=None, escludi=None, forma=False):
        """e_wc: energia del solo muone nell'acqua (MeV); e_pan: le tre dei pannelli (MeV), oppure L_pan i percorsi
        (mm). escludi: indici dei donatori da non usare ({"wc": i, "top": j, ...}, per la prova sul nostro MC).
        Ritorna le grandezze dei cinque canali e, con forma=True, le forme d'onda (5, NS)."""
        cat, rng, esc = self.cat, self.rng, escludi or {}
        segnale, npe, don = {}, np.zeros(5, int), {}
        if e_wc > 0:
            i = self.donatore(self.L["wc_E"], e_wc, esc.get("wc"))
            don["wc"] = i
            for jj, (t, g) in self.pe_pmt(i, e_wc / max(self.L["wc_E"][i], 1e-9)).items():
                j = D.PMT[jj]
                segnale[j] = (t + cat.rit[j], g); npe[j] = len(t)
        for k, p in enumerate(PANNELLO):
            L = (L_pan[k] if L_pan is not None else e_pan[k] / DEDX["pannello"])
            if not L > 0:
                continue
            i = self.donatore(self.L["pan_%s_L" % p], L, esc.get(p))
            don[p] = i
            n, ix = self.pe_pannello(k, i, L / self.L["pan_%s_L" % p][i])
            npe[k] = n
            if n:
                t = cat.mappa.tempi(ix, n, rng) + cat.rit[k]
                segnale[k] = cat.cat.pixel_k(t, k)
        out = self._forma(segnale, npe, forma)
        out["donatori"] = don
        return out

    def vero(self, i_wc, i_pan):
        """Lo stesso evento del nostro MC con la sua luce (fotoni propri, punto proprio nella mappa): il riferimento
        per la prova. i_wc: indice nella libreria del WC (o None); i_pan: indici nei pannelli (None se non attraversa)."""
        cat, rng = self.cat, self.rng
        segnale, npe = {}, np.zeros(5, int)
        if i_wc is not None:
            for jj, (t, g) in self.pe_pmt(i_wc, 1.0).items():
                j = D.PMT[jj]
                segnale[j] = (t + cat.rit[j], g); npe[j] = len(t)
        for k, p in enumerate(PANNELLO):
            if i_pan[k] is None:
                continue
            n, ix = self.pe_pannello(k, i_pan[k], 1.0)
            npe[k] = n
            if n:
                segnale[k] = cat.cat.pixel_k(cat.mappa.tempi(ix, n, rng) + cat.rit[k], k)
        return self._forma(segnale, npe)

    def _forma(self, segnale, npe, forma=False):
        """Forme d'onda dei cinque canali col rumore e il buio, e le grandezze misurate come nei dati: carica dei PMT in
        180-500 ns meno la media prima di 150 ns (in PE, il cancello del taglio a 1 PE), ampiezze sopra la mediana fra 10 e 150 ns (SiPM in p.e.)."""
        cat, rng = self.cat, self.rng
        tutti = [v[0] for v in segnale.values() if len(v[0])]
        t0 = min(x.min() for x in tutti) if tutti else 0.0
        w0 = t0 - POSIZIONE_NS + rng.random() * D.DT
        gw = w0 + D.DT * np.arange(D.NS)
        w = np.stack([cat.rumore[j][rng.integers(len(cat.rumore[j]))] for j in range(5)]).astype(float)
        vera = np.zeros(5)
        for j, (t, a) in segnale.items():
            v = cat.onda_pmt(D.PMT.index(j), t, a, gw) if j in D.PMT else cat.onda_sipm(j, t, a, gw)
            vera[j] = v.max(); w[j] += v
        for k in D.SIPM:
            lo, hi = w0 - cat.cat.c[k]["pre_ns"], w0 + D.FINESTRA_NS
            tb, ab = cat.buio(k, lo, hi)
            if len(tb):
                w[k] += cat.onda_sipm(k, tb, ab, gw)
        w = np.clip(np.round(w), 0, D.FONDO)
        q = [((w[j][self.cancello] - w[j][self.ped_pmt].mean()).sum() * D.DT) / PE_ADCNS[jj] for jj, j in enumerate(D.PMT)]
        a_pmt = [(w[j] - np.median(w[j][self.base_sipm]))[:-20].max() for j in D.PMT]
        a_sipm = [(w[k] - np.median(w[k][self.base_sipm]))[:-20].max() / self.pe_sipm[k] for k in D.SIPM]
        out = {"q_pmt_pe": np.array(q), "amp_pmt": np.array(a_pmt), "amp_sipm_pe": np.array(a_sipm), "amp_vera": vera,
               "amp_sipm_vera_pe": vera[list(D.SIPM)] / self.pe_sipm, "npe": npe,
               "saturo": (w[list(D.SIPM), :-20] >= D.FONDO).any(axis=1)}
        if forma:
            out["forma"] = w.astype(np.int16)
        return out
