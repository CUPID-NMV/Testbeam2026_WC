"""Produzione delle lastre a caramella su Bouchet (Yale), commit f3dc099, 9-10/12/2026: lastra di EJ-286 da 1 e 2 mm sul
fondo con le fettine a caramella, PMT H13543. 100 anni di muoni AGATA di Hall A e 24 ore di gamma a righe di Hall A per
spessore, scintillazione della lastra prodotta a 1000 fotoni/MeV (Origine 5) e riscalata qui. E' l'analisi della
produzione della notte 4-5/12 (crea_nb_produzione_notte.py) portata sui file uniti (EventID_globale) e sul 2 mm.

File: ~/Downloads/lastra_{muoni,gamma}_{1,2}mm_unito.root (gli originali sul cloud in nmv-data/WC/MC_LNGS/).
Sezione 10 (15/12): la pila da 1 mm, ~/Downloads/lastra_pila_{muoni,gamma}_1mm_unito.root (commit 72bb53a).
Il primo giro legge i ROOT (~13 GB) e scrive i conteggi per evento in produzione_bouchet/cache/; poi si rilegge da li'.

    python crea_nb_produzione_bouchet.py   ->   produzione_bouchet.ipynb
"""
import nbformat as nbf

QUI = "/Users/benussi/Testbeam2026_WC_pannelli/Analysis_lastra"
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []
C.append(md(r"""# Lastre a caramella da 1 e 2 mm: 100 anni di muoni e 24 ore di gamma (produzione su Bouchet, 9-10/12/2026)

**Configurazione** (`single_estremita`, commit `f3dc099`, la stessa della produzione della notte 4-5/12): lastra di EJ-286
da 1 o 2 mm sul fondo della tanica, curva 15 mm alle estremita', fettine da 4.5 mm a caramella (72 per lato con 1 mm, 36
con 2 mm, raggi 10 mm) fino al PMT H13543 (18 × 18 mm) sul coperchio, specchio di alluminio (R 90%) con velo d'aria su
bordi e fettine, fodera in Teflon.

**Scintillazione della lastra e delle fettine:** prodotta a 1000 fotoni/MeV con l'etichetta d'origine 5. Qui ogni fotone
di scintillazione si tiene con probabilita' S / 1000. **S = 100 fotoni/MeV** e' il caso chiesto (100 volte meno di un
PVT normale); si mostrano anche S = 0 e S = 1000 (pessimistico).

**Sorgenti, per spessore** (la scheda `produzione` dentro ogni file):
- muoni AGATA di Hall A (`gun_muons_hallA.mac`) sul piano del WC da solo, 1920 × 1300 mm a z = 200 mm, 6.4057·10⁻⁴ Hz:
  2021485 muoni = **100 anni**;
- gamma a righe di Hall A (`gun_gammas_background_righe.mac`), limite superiore, 13832 Hz sulla scatola del WC:
  1.195·10⁹ gamma = **24 ore**. Il limite al 68% con 0 eventi e' 1.3·10⁻⁵ Hz (la notte: 3.2·10⁻⁴ Hz).

**Non in questa produzione:** i gamma di cattura delle pareti. Si prendono dalla notte (solo 1 mm, 94 giorni per Fe e per
Si) e si mostrano a parte, alla stessa soglia.

**Riferimenti:** la produzione della notte (1 mm, 1 anno di muoni, 1 ora di gamma) per il controllo di coerenza; le fibre
di oggi della fase 0 (PMT H10721, 361 giorni di muoni, solo 72 s di gamma), scintillanti (3000 fotoni/MeV) e non.

**MC ideale:** luce dell'acqua non scalata, niente buio dei PMT, PE = fotoni × QE dell'H10721-210 (= H13543-200), tirata
qui. In fondo lo scenario ε = 23%."""))
C.append(code(r'''# ===================== CONFIGURAZIONE =====================
import glob, os
import numpy as np
import pandas as pd
import uproot
%matplotlib inline
import matplotlib.pyplot as plt

QUI = "@@QUI@@"
DIR_UNITI = os.path.expanduser("~/Downloads")   # copie locali; originali sul cloud in nmv-data/WC/MC_LNGS/
OUT = QUI + "/produzione_bouchet"
CACHE = OUT + "/cache"
os.makedirs(CACHE, exist_ok=True)
SPESSORI = [1, 2]
SCI_PROD = 1000.0                  # fotoni/MeV della scintillazione della lastra nella produzione
S_LASTRA = [0.0, 100.0, 1000.0]    # fotoni/MeV da mostrare (100 = il caso chiesto)
RATE_MUONI_HZ = 6.4057e-4          # muoni generati al secondo sul piano del WC (anche per la notte e le fibre)
RATE_RIGHE_HZ = 13832.0            # gamma a righe generati al secondo sulla scatola del WC
RATE_CATTURE_HZ = 0.0247           # gamma di cattura generati al secondo sulla scatola (flusso del fit dei pannelli)
EPS = 0.23
SEME = 20261211
SOGLIE = np.arange(1, 121)         # A∩B ≥ n PE
SOGLIE_S = np.arange(1, 401)       # A + B ≥ n PE
FALSI_HZ = [0.1, 0.01, 0.001]      # punti di lavoro: prima soglia con falsi sotto questi valori
TAU_S = [0.2e-3, 1e-3]             # tempo di veto per il tempo morto
_WL = [230, 250, 275, 300, 350, 400, 450, 475, 500, 520, 550, 600, 650, 700]
_S  = [1.6, 17, 43.5, 83, 121, 130, 125, 106, 97.7, 90, 58, 30.6, 9.5, 1.12]   # mA/W, H10721-210 = H13543-200
QE = (np.array(_WL), np.array([s * 1e-3 * 1239.84 / w for s, w in zip(_S, _WL)]))
CFG_NOTTE = "s1mm_fondo_rifl_ej286_fettine_w4p5_rb15_h0_rf10_sc1000"
FILE_NOTTE = {"muoni": QUI + "/mc_fase1/muoni_%s_notte_*.root" % CFG_NOTTE,
              "righe": QUI + "/mc_fase1/gamma_%s_notte_*.root" % CFG_NOTTE,
              "catture Fe": QUI + "/mc_fase1/cattfe_%s_notte_*.root" % CFG_NOTTE,
              "catture Si": QUI + "/mc_fase1/cattsi_%s_notte_*.root" % CFG_NOTTE}
FILE_FIBRE = {"muoni": QUI + "/mc_fase0/muoni_f0c_*.root", "righe": QUI + "/mc_fase0/gamma_f0c_*.root"}
# buio dei PMT: il modello misurato sui PMT del WC al LNGS (ch20, ch21), tabella della carica G di un impulso di buio
# (Analysis_LNGS_dev/parametri_digit.ipynb, 25/11). Ipotesi dell'utente (11/12): il rumore del readout nuovo e' lo stesso,
# ma (12/12) "il PMT quadrato ha una superficie maggiore di quello ai LNGS": il buio si scala con l'area del fotocatodo.
DIR_LNGS = QUI.replace("Analysis_lastra", "Analysis_LNGS_dev")
BUIO_JSON = DIR_LNGS + "/parametri_digit_acqua/buio_pmt_20261125acq.json"       # quello del MC acq023 (luce dell'acqua 23%)
BUIO_JSON_ALT = DIR_LNGS + "/parametri_digit_solido/buio_pmt_20261125sol.json"  # variante (luce dell'acqua 100%)
CANALE_BUIO = {"A": "20", "B": "21"}
W_COINC_S = 120e-9   # cancello della carica dei PMT (241-361 ns): un impulso di buio conta se cade li' dentro
AREA_PMT_LNGS_MM2 = np.pi * 4.0 ** 2   # H14600-103 del prototipo: area efficace di 8 mm di diametro (datasheet TPMO1097E)
AREA_PMT_NUOVO_MM2 = 18.0 * 18.0       # H13543: area efficace 18 x 18 mm (datasheet TPMO1083E, H13543_TPMO1083E.pdf)
SCALA_BUIO = AREA_PMT_NUOVO_MM2 / AREA_PMT_LNGS_MM2   # buio del PMT nuovo / buio dei PMT di oggi (6.4)
# controllo dai datasheet, a guadagno ~1e6 per tutti e due: corrente di buio dell'anodo tipica H13543-200 2 nA,
# H14600-103 0.5 nA (massime 20 e 5 nA): rapporto 4, un po' sotto le aree. Si tiene 6.4, la scelta prudente.
SCALA_BUIO_DATASHEET = 2.0 / 0.5
# neutroni di Sala A con la lastra (16/12, generatori/mc_neutroni_lastra.sh): sorgenti gun_neutroni_*.mac del 16/12, eventi
# di Geant4 divisi nel tempo (dividi_eventi_tempo.py: la cattura arriva ~200 us dopo l'ingresso)
DIR_NEU = QUI + "/neutroni"
RATE_NEU_HZ = {"termici": 0.01987, "epitermici": 0.03386, "veloci": 0.01582, "muoni": 1.343e-5}
NSUB_NEU = 16   # nei file divisi N_generated = generati x 16
plt.rcParams.update({"font.size": 11})
pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400); pd.set_option("display.max_columns", 60)


def scheda(f):
    """la scheda 'produzione' scritta dentro il file unito"""
    return dict(l.split(None, 1) for l in str(uproot.open(f)["produzione"]).strip().splitlines() if l.strip())


def conta(tag, sorgenti, muoni, scint_org):
    """Fotoelettroni per evento, divisi per PMT e per origine: N[:, 0] A non scintillazione, N[:, 1] A scintillazione,
    N[:, 2] B non scintillazione, N[:, 3] B scintillazione. La QE si tira qui, fotone per fotone (seme fisso).
    sorgenti: lista di (file ROOT, scarto da sommare all'ID dell'evento, colonna dell'ID). Muoni: solo quelli con traccia
    nell'acqua (TrackL_water_mm > 0), anche se non danno luce. Gamma: solo gli eventi con almeno un PE.
    Il risultato va in CACHE/<tag>.npz; se c'e' gia', si rilegge."""
    cache = CACHE + "/" + tag + ".npz"
    if os.path.exists(cache):
        z = np.load(cache)
        return {k: z[k] for k in z.files}
    rng = np.random.default_rng(SEME)
    pezzi, acqua, gen = [], [], 0
    for f, scarto, col in sorgenti:
        u = uproot.open(f)
        gen += int(u["Run"]["N_generated"].array(library="np").sum())
        for fo in u["Fotoni"].iterate([col, "E_Hit_eV", "PMT_ID", "Origine"], step_size="400 MB", library="np"):
            ok = rng.random(len(fo["E_Hit_eV"])) < np.interp(1239.84 / fo["E_Hit_eV"], *QE, left=0, right=0)
            k = ((fo[col][ok].astype(np.int64) + scarto) * 4 + fo["PMT_ID"][ok].astype(np.int64) * 2
                 + (fo["Origine"][ok] == scint_org).astype(np.int64))
            pezzi.append(np.unique(k, return_counts=True))
        if muoni:
            e = u["Eventi"].arrays([col, "TrackL_water_mm"], library="np")
            acqua.append(e[col][e["TrackL_water_mm"] > 0].astype(np.int64) + scarto)
    u_ = np.concatenate([p[0] for p in pezzi]); c_ = np.concatenate([p[1] for p in pezzi])
    uu, inv = np.unique(u_, return_inverse=True)        # un evento puo' stare a cavallo di due blocchi
    cc = np.bincount(inv, weights=c_).astype(np.int64)
    ev, iev = np.unique(uu // 4, return_inverse=True)
    N = np.zeros((len(ev), 4), np.int64); N[iev, uu % 4] = cc
    if muoni:
        acq = np.unique(np.concatenate(acqua))
        M = np.zeros((len(acq), 4), np.int64)
        i = np.clip(np.searchsorted(ev, acq), 0, max(len(ev) - 1, 0)); trov = ev[i] == acq
        M[trov] = N[i[trov]]
        ev, N = acq, M
    np.savez(cache, ev=ev, N=N, gen=np.array(gen))
    return {"ev": ev, "N": N, "gen": np.array(gen)}


def finiti(schema):
    """solo i processi finiti (marcatore .ok): un processo fermato lascia un ROOT senza chiavi"""
    return [x for x in sorted(glob.glob(schema)) if os.path.exists(x[:-5] + ".ok")]


RAW, T = {}, {}
for t in SPESSORI:
    for src in ("muoni", "gamma"):
        f = DIR_UNITI + "/lastra_%s_%dmm_unito.root" % (src, t)
        sc = scheda(f)
        RAW[(t, src)] = conta("bouchet_%s_%dmm" % (src, t), [(f, 0, "EventID_globale")], src == "muoni", 5)
        T[(t, src)] = float(RAW[(t, src)]["gen"]) / float(sc["rate_Hz"].split()[0])
        print("%d mm %-5s: %s generati = %s, codice %s, semi %s, %d eventi letti" % (
            t, src, sc["eventi_totali"], "%.1f anni" % (T[(t, src)] / 86400 / 365.25) if src == "muoni" else "%.1f ore" % (T[(t, src)] / 3600),
            sc["codice"].split()[0], sc["semi"], len(RAW[(t, src)]["ev"])))
RATE_GEN = {"muoni": RATE_MUONI_HZ, "righe": RATE_RIGHE_HZ, "catture Fe": RATE_CATTURE_HZ, "catture Si": RATE_CATTURE_HZ}
for k, s in FILE_NOTTE.items():
    RAW[("notte", k)] = conta("notte_" + k.replace(" ", "_"), [(f, i * 10**9, "EventID") for i, f in enumerate(finiti(s))], k == "muoni", 5)
    T[("notte", k)] = float(RAW[("notte", k)]["gen"]) / RATE_GEN[k]
for k, s in FILE_FIBRE.items():
    RAW[("fibre", k)] = conta("fibre_" + k, [(f, i * 10**9, "EventID") for i, f in enumerate(finiti(s))], k == "muoni", 1)
    T[("fibre", k)] = float(RAW[("fibre", k)]["gen"]) / RATE_GEN[k]
print("notte: muoni %.0f giorni, righe %.0f s, catture Fe %.1f giorni, Si %.1f giorni; fibre: muoni %.0f giorni, righe %.1f s" % (
    T[("notte", "muoni")] / 86400, T[("notte", "righe")], T[("notte", "catture Fe")] / 86400, T[("notte", "catture Si")] / 86400,
    T[("fibre", "muoni")] / 86400, T[("fibre", "righe")]))'''.replace("@@QUI@@", QUI)))
C.append(md(r"""## 0. Le configurazioni

Per ogni spessore e ogni S: PE di A e di B per i muoni nell'acqua e per i gamma a righe. La scintillazione si riscala per
evento: PE = non scintillazione + Binomiale(scintillazione, S / 1000), che e' lo stesso che tenere ogni fotone con
probabilita' S / 1000. Le fibre: scintillazione del nucleo prodotta a 7000 fotoni/MeV (Origine 1), tenuta a 3000 o a 0."""))
C.append(code(r'''rng = np.random.default_rng(SEME + 1)


def pe(raw, keep):
    N = raw["N"]
    if keep >= 1:
        return N[:, 0] + N[:, 1], N[:, 2] + N[:, 3]
    return N[:, 0] + rng.binomial(N[:, 1], keep), N[:, 2] + rng.binomial(N[:, 3], keep)


CONF = {}
for t in SPESSORI:
    for s in S_LASTRA:
        keep = s / SCI_PROD
        d = dict(mu=pe(RAW[(t, "muoni")], keep), g=pe(RAW[(t, "gamma")], keep), Tmu=T[(t, "muoni")], Tg=T[(t, "gamma")],
                 spessore=t, S=s, cat={})
        if t == 1:   # catture della notte (solo 1 mm), alla stessa S
            d["cat"] = {k: (pe(RAW[("notte", k)], keep), T[("notte", k)]) for k in ("catture Fe", "catture Si")}
        CONF["lastra %d mm, S = %g /MeV" % (t, s)] = d
for nome, keep in (("fibre non scintillanti", 0.0), ("fibre scintillanti (3000 /MeV)", 3000 / 7000)):
    CONF[nome] = dict(mu=pe(RAW[("fibre", "muoni")], keep), g=pe(RAW[("fibre", "righe")], keep), Tmu=T[("fibre", "muoni")],
                      Tg=T[("fibre", "righe")], spessore=None, S=None, cat={})
NOTTE = {s: dict(mu=pe(RAW[("notte", "muoni")], s / SCI_PROD), g=pe(RAW[("notte", "righe")], s / SCI_PROD),
                 Tmu=T[("notte", "muoni")], Tg=T[("notte", "righe")], cat={}) for s in S_LASTRA}


def sopra(x, soglie):
    """quanti valori di x sono >= n, per ogni n di soglie"""
    m = int(soglie.max())
    h = np.bincount(np.minimum(x, m), minlength=m + 1)
    return h[::-1].cumsum()[::-1][soglie]


VAR = {"A∩B": lambda p: np.minimum(p[0], p[1]), "A+B": lambda p: p[0] + p[1]}


def curva(d, var="A∩B", soglie=SOGLIE):
    """efficienza sui muoni e falsi (gamma a righe) per ogni soglia; con 0 gamma il limite al 68% (1.14 / T)"""
    f = VAR[var]
    eff = 100 * sopra(f(d["mu"]), soglie) / len(d["mu"][0])
    k = sopra(f(d["g"]), soglie)
    out = pd.DataFrame({"n": soglie, "eff": eff, "k": k, "rate": np.where(k > 0, k / d["Tg"], 1.14 / d["Tg"]), "zero": k == 0})
    for kk, (p, Tc) in d["cat"].items():
        out[kk] = sopra(f(p), soglie) / Tc
    return out


def punti(conf, var="A∩B", soglie=SOGLIE):
    righe = []
    for nome, d in conf.items():
        c = curva(d, var, soglie)
        for fh in FALSI_HZ:
            r = {"configurazione": nome, "falsi <": "%g Hz" % fh}
            p = c[c.rate < fh]
            if len(p) == 0:
                r["n [PE]"] = "non raggiunto"
            else:
                p = p.iloc[0]
                r.update({"n [PE]": int(p["n"]), "efficienza muoni [%]": round(p["eff"], 1),
                          "falsi [Hz]": ("< %.2g" % p["rate"]) if p["zero"] else "%.3g" % p["rate"], "gamma contati": int(p["k"])})
                r.update({"tempo morto τ=%g ms [%%]" % (tau * 1e3): "%.2g" % (100 * p["rate"] * tau) for tau in TAU_S})
                if d["cat"]:
                    r["catture Fe / Si, notte [Hz]"] = "%.2g / %.2g" % (p["catture Fe"], p["catture Si"])
            righe.append(r)
    out = pd.DataFrame(righe)
    out["gamma contati"] = out["gamma contati"].astype("Int64")
    return out.set_index(["configurazione", "falsi <"])


print("muoni nell'acqua al giorno:", {k: round(len(d["mu"][0]) / d["Tmu"] * 86400, 2) for k, d in CONF.items() if "S = 100" in k or "fibre" in k})'''))
C.append(md(r"""## 1. Controllo di coerenza con la produzione della notte (1 mm)

Stessa configurazione e stesso codice dei campioni brevi della notte, semi diversi: i numeri devono tornare entro la
statistica della notte (1 anno di muoni, 1 ora di gamma)."""))
C.append(code(r'''righe = []
for s in S_LASTRA:
    for nome, d in (("notte (1 anno, 1 ora)", NOTTE[s]), ("Bouchet (100 anni, 24 ore)", CONF["lastra 1 mm, S = %g /MeV" % s])):
        a, b = d["mu"]; m = np.minimum(a, b)
        r = {"S [fotoni/MeV]": s, "produzione": nome, "muoni nell'acqua": len(a), "al giorno": round(len(a) / d["Tmu"] * 86400, 2),
             "PE per PMT": round(0.5 * (a.mean() + b.mean()), 1), "mediana PMT meno illuminato": np.median(m),
             "A∩B ≥ 1 [%]": round(100 * (m >= 1).mean(), 2), "A∩B ≥ 7 [%]": round(100 * (m >= 7).mean(), 2),
             "A∩B ≥ 11 [%]": round(100 * (m >= 11).mean(), 2)}
        g = np.minimum(*d["g"])
        for n in (1, 7, 11):
            k = int((g >= n).sum())
            r["gamma A∩B ≥ %d [Hz]" % n] = "%.3g ± %.2g (%d)" % (k / d["Tg"], np.sqrt(k) / d["Tg"], k) if k else "< %.2g" % (1.14 / d["Tg"])
        righe.append(r)
COER = pd.DataFrame(righe).set_index(["S [fotoni/MeV]", "produzione"])
COER.T'''))
C.append(md(r"""## 2. Efficienza sui muoni e falsi contro la soglia A∩B ≥ n PE

Falsi = gamma a righe, in Hz; "< x" = 0 gamma, limite al 68%."""))
C.append(code(r'''SOGLIE_TAB = [1, 2, 3, 4, 5, 6, 7, 8, 10, 12, 15, 20, 25, 30, 40, 50]
righe = []
for nome, d in CONF.items():
    c = curva(d).set_index("n")
    r = {"configurazione": nome, "PE per PMT": round(0.5 * (d["mu"][0].mean() + d["mu"][1].mean()), 1)}
    for n in SOGLIE_TAB:
        r["muoni ≥%d [%%]" % n] = round(c["eff"][n], 1)
    for n in SOGLIE_TAB:
        r["falsi ≥%d [Hz]" % n] = ("< %.2g" % c["rate"][n]) if c["zero"][n] else "%.3g" % c["rate"][n]
    righe.append(r)
TAB = pd.DataFrame(righe).set_index("configurazione")
TAB.to_csv(OUT + "/efficienza_e_falsi_AeB.csv")
TAB.T'''))
C.append(md(r"""## 3. Punti di lavoro e tempo morto (A∩B)

Prima soglia con i falsi (gamma a righe) sotto 0.1, 0.01 e 0.001 Hz. Tempo morto = falsi × τ_veto (i muoni veri, ~9 al
giorno nell'acqua, sono trascurabili). Per 1 mm, a destra, i gamma di cattura della notte alla stessa soglia, ognuno come
se tutto il flusso di cattura (0.0247 Hz) fosse suo: non sono sommati ai falsi."""))
C.append(code(r'''PL = punti(CONF)
PL.to_csv(OUT + "/punti_di_lavoro_AeB.csv")
PL'''))
C.append(md(r"""## 4. Efficienza sui muoni contro falsi

Ogni punto e' una soglia A∩B ≥ n PE (etichette = n per S = 100). Punto vuoto: prima soglia senza gamma a righe, al limite
del 68%. Le fibre hanno solo 72 s di gamma: sotto ~0.02 Hz non si vedono piu'."""))
C.append(code(r'''STILE = {0.0: ("#d62728", "D", "S = 0"), 100.0: ("#9467bd", "^", "S = 100 /MeV"), 1000.0: ("#ff7f0e", "v", "S = 1000 /MeV")}
STILE_F = {"fibre non scintillanti": ("#2ca02c", "s", "non-scint. fibres (H10721)"),
           "fibre scintillanti (3000 /MeV)": ("#1f77b4", "o", "scint. fibres of today (H10721)")}


def traccia(ax, d, col, mk, lab, var, soglie, etichette):
    c = curva(d, var, soglie)
    x, y, z = c["rate"].values, c["eff"].values, c["zero"].values
    i0 = int(np.argmax(z)) if z.any() else len(z)
    ax.plot(x[:i0], y[:i0], marker=mk, ms=4, color=col, lw=1.3, label=lab)
    if i0 < len(z):
        ax.plot([x[i0]], [y[i0]], marker=mk, ms=8, mfc="white", color=col, ls="none")
        ax.annotate("", (x[i0] * 0.55, y[i0]), (x[i0], y[i0]), arrowprops=dict(arrowstyle="->", color=col))
    for n in etichette:
        if n - 1 < i0 and y[n - 1] > 50:
            ax.annotate(str(n), (x[n - 1], y[n - 1]), textcoords="offset points", xytext=(4, 4), fontsize=8, color="#333333")


def figura_eff(conf, var, soglie, etichette, titolo, nomefile):
    fig, ax = plt.subplots(1, 2, figsize=(15, 6.5), sharey=True, gridspec_kw={"wspace": 0.05})
    for j, t in enumerate(SPESSORI):
        for s in S_LASTRA:
            col, mk, lab = STILE[s]
            traccia(ax[j], conf["lastra %d mm, S = %g /MeV" % (t, s)], col, mk, "plate %d mm, %s" % (t, lab), var, soglie,
                    etichette if s == 100 else ())
        for nome, (col, mk, lab) in STILE_F.items():
            traccia(ax[j], conf[nome], col, mk, lab, var, soglie, ())
        ax[j].set(xscale="log", xlim=(5e-6, 300), ylim=(0, 102), title="EJ-286 plate %d mm, candy strips, H13543" % t,
                  xlabel="fake rate, Hall A gamma lines [Hz]")
        ax[j].grid(alpha=0.3); ax[j].legend(fontsize=8.5, loc="lower right")
        for fh in FALSI_HZ:
            ax[j].axvline(fh, color="#999999", lw=0.8)
    ax[0].set_ylabel("muon efficiency, %s ≥ n PE [%%]" % var)
    fig.suptitle(titolo, fontsize=11)
    fig.savefig(OUT + "/" + nomefile, dpi=110, bbox_inches="tight"); plt.show()


figura_eff(CONF, "A∩B", SOGLIE, (1, 3, 5, 7, 10, 15, 20, 30), "Ideal MC, 100 years of muons and 24 h of gammas; "
           "open marker + arrow: first n with 0 gammas (68% limit)", "efficienza_contro_falsi.png")'''))
C.append(md(r"""## 5. Muoni e gamma sulla stessa scala, in Hz (PMT meno illuminato)

Rate per PE in Hz: muoni nell'acqua (conteggi / esposizione dei muoni) e gamma a righe con almeno 1 PE in tutti e due i
PMT. Sopra 1 mm, in mezzo 2 mm (S = 100 fotoni/MeV), sotto le fibre di oggi. Istogrammi separati, non impilati."""))
C.append(code(r'''def disegna(a_, d, col_mu, col_g, etichetta, var, bins):
    c = 0.5 * (bins[1:] + bins[:-1])
    m = VAR[var](d["mu"]); h, _ = np.histogram(m, bins); r = h / d["Tmu"]
    a_.step(c, np.where(h > 0, r, np.nan), where="mid", color=col_mu, lw=1.8,
            label="%s: muons (%.1f per day in the water, median %.0f PE)" % (etichetta, len(m) / d["Tmu"] * 86400, np.median(m)))
    a_.fill_between(c, np.where(h > 0, r, 0), step="mid", color=col_mu, alpha=0.12)
    g = VAR[var](d["g"]); g = g[(np.minimum(*d["g"]) >= 1) if var == "A∩B" else (g >= 1)]
    hg, _ = np.histogram(g, bins)
    a_.step(c, np.where(hg > 0, hg / d["Tg"], np.nan), where="mid", color=col_g, lw=1.8,
            label="%s: gamma lines, %s (%.3g Hz)" % (etichetta, "both PMTs ≥ 1 PE" if var == "A∩B" else "A+B ≥ 1 PE", len(g) / d["Tg"]))


def figura_hz(var, bins, xmax, nomefile):
    fig, ax = plt.subplots(3, 1, figsize=(13, 14), sharex=True, gridspec_kw={"hspace": 0.12})
    for j, t in enumerate(SPESSORI):
        disegna(ax[j], CONF["lastra %d mm, S = 100 /MeV" % t], "#e69f00", "#009e73", "plate %d mm" % t, var, bins)
        ax[j].set_title("EJ-286 plate %d mm on the bottom, candy strips, H13543 (scintillation 100 photons/MeV)" % t)
    disegna(ax[2], CONF["fibre scintillanti (3000 /MeV)"], "#9467bd", "#1f77b4", "scint. fibres", var, bins)
    disegna(ax[2], CONF["fibre non scintillanti"], "#e69f00", "#009e73", "non-scint. fibres", var, bins)   # sopra: si vede il verde
    ax[2].set_title("Fibres of today, H10721 (only 72 s of gammas)")
    for a_ in ax:
        a_.set(yscale="log", ylabel="rate per PE [Hz]", ylim=(1e-10, 1e2)); a_.grid(alpha=0.3); a_.legend(fontsize=8.5, loc="upper right")
    ax[2].set(xlabel="PE in the less illuminated PMT" if var == "A∩B" else "PE of A + PE of B (no condition on each PMT)", xlim=(-1, xmax))
    fig.savefig(OUT + "/" + nomefile, dpi=110, bbox_inches="tight"); plt.show()


figura_hz("A∩B", np.arange(-0.5, 200.5, 1), 200, "muoni_e_gamma_in_hz.png")'''))
C.append(md(r"""## 6. Somma delle cariche A + B, senza condizioni

Variabile: PE di A + PE di B, nessuna richiesta su ciascun PMT (come nella sezione 4c della notte). I gamma che non danno
nessun fotoelettrone non sono nei file: le distribuzioni dei gamma partono da 1 PE."""))
C.append(code(r'''figura_hz("A+B", np.arange(-0.5, 400.5, 2), 400, "muoni_e_gamma_in_hz_somma.png")
figura_eff(CONF, "A+B", SOGLIE_S, (2, 5, 10, 20, 40, 80), "Ideal MC, threshold on the sum A + B; "
           "open marker + arrow: first n with 0 gammas (68% limit)", "efficienza_contro_falsi_somma.png")
PL_S = punti(CONF, "A+B", SOGLIE_S)
PL_S.to_csv(OUT + "/punti_di_lavoro_somma.csv")
PL_S'''))
C.append(md(r"""## 7. Scenario con la luce dell'acqua dei dati (ε = 23%)

Ogni PE sopravvive con probabilita' 23% (muoni del WC al LNGS col prototipo di oggi, MC "acq023"); applicata a tutto,
anche alla lastra e alla sua scintillazione: e' un'ipotesi. Stesse soglie A∩B. Il buio dei PMT non c'e' qui: la
sezione 8c mostra che nella coincidenza e' trascurabile anche a 1-3 PE."""))
C.append(code(r'''rng2 = np.random.default_rng(SEME + 7)
th = lambda x: rng2.binomial(x, EPS)
CONF_EPS = {nome: dict(d, mu=tuple(th(x) for x in d["mu"]), g=tuple(th(x) for x in d["g"]),
                       cat={k: (tuple(th(x) for x in p), Tc) for k, (p, Tc) in d["cat"].items()})
            for nome, d in CONF.items()}
figura_eff(CONF_EPS, "A∩B", SOGLIE[:30], (1, 2, 3, 4, 5, 6, 8), "ε = 23% on every PE; open marker + arrow: first n with 0 gammas",
           "efficienza_contro_falsi_eps23.png")
PL_EPS = punti(CONF_EPS, "A∩B", SOGLIE[:30])
PL_EPS.to_csv(OUT + "/punti_di_lavoro_AeB_eps23.csv")
PL_EPS'''))
C.append(md(r'''## 7b. Neutroni di Sala A con la lastra

Utente, 16/12: "si, simula i neutroni anche con la lastra". Le sorgenti dei neutroni del 16/12 (Belli 1989: termici,
epitermici, veloci; Mei & Hime 2006: neutroni dei muoni nella roccia), con la fisica adronica QGSP_BIC_HP, girate sul Mac
con la geometria delle produzioni di Bouchet (WC da solo, `single_estremita`): caramella 1 mm, pila 1 mm, caramella 2 mm
(`generatori/mc_neutroni_lastra.sh`). Circa un anno per sorgente (236 anni per i neutroni dei muoni). Ogni evento di
Geant4 e' diviso in gruppi di fotoni separati da piu' di 2 µs (la cattura arriva ~200 µs dopo l'ingresso, i rinculi
subito): ogni gruppo e' un evento. PE con la QE dell'H13543 e la scintillazione della lastra riscalata a S = 100, come
sopra; MC ideale. I neutroni entrano anche nelle sovrapposizioni (sezioni 8, 8b, 10g, in rosa e nel totale) e il
confronto coi gamma e' nella sezione 11.'''))
C.append(code(r'''rng_n = np.random.default_rng(SEME + 90)
NEU, righe = {}, []
for conf, (guida, t) in (("caramella_1mm", ("caramella", 1)), ("pila_1mm", ("pila", 1)), ("caramella_2mm", ("caramella", 2))):
    parti = []
    for src, rate in RATE_NEU_HZ.items():
        fs = sorted(glob.glob(DIR_NEU + "/%s_%s_divisi/pezzo_*.root" % (conf, src)))
        if not fs:
            continue
        raw = conta("neu_%s_%s" % (conf, src), [(f, k * 10**9, "EventID") for k, f in enumerate(fs)], False, 5)
        Tn = float(raw["gen"]) / NSUB_NEU / rate
        N = raw["N"]; keep = 100 / SCI_PROD
        a = N[:, 0] + rng_n.binomial(N[:, 1], keep); b = N[:, 2] + rng_n.binomial(N[:, 3], keep)
        parti.append((src, a, b, Tn))
        m = np.minimum(a, b)
        righe.append({"configurazione": conf, "sorgente": src, "esposizione [anni]": round(Tn / 86400 / 365.25, 2),
                      "eventi con PE al giorno": round(((a + b) >= 1).sum() / Tn * 86400, 2),
                      "A ≥ 1 PE [Hz]": "%.2g" % ((a >= 1).sum() / Tn),
                      **{"A∩B ≥ %d PE [Hz]" % n: ("%.2g" % ((m >= n).sum() / Tn)) if (m >= n).any() else "< %.1g" % (1.14 / Tn)
                         for n in (1, 3, 5, 7, 10)}})
    if parti:
        NEU[(guida, t)] = dict(a=np.concatenate([q[1] for q in parti]), b=np.concatenate([q[2] for q in parti]),
                               w=np.concatenate([np.full(len(q[1]), 1 / q[3]) for q in parti]), parti=parti)
NEU_TAB = pd.DataFrame(righe).set_index(["configurazione", "sorgente"])
NEU_TAB.to_csv(OUT + "/neutroni_rate.csv")
NEU_TAB'''))
C.append(md(r"""## 8. Sovrapposizioni: spettri dei singoli PMT e della somma (solo lastra)

Utente, 11/12: "aggiungi al notebook i plot sovrapposizione (singoli PMT e somma) solo per i MC lastra". Come le
sovrapposizioni del WC al LNGS, ma solo MC (ideale) e con la lastra: spettro in PE del PMT A, del PMT B e della somma
A + B, **senza nessuna condizione sull'altro PMT**, in rate per PE (Hz). S = 100 fotoni/MeV.
- muoni AGATA (arancio): tutti i muoni che danno almeno un PE, anche i ~600 su ~324 mila (0.2%) senza traccia nell'acqua;
- gamma a righe di Hall A (verde), 24 ore;
- buio dei PMT (blu): il modello misurato sui PMT del WC al LNGS (ch20 per A, ch21 per B; sotto 2 PE gli impulsi fuori
  dalla regione del segnale, sopra la coda fittata sugli eventi con un PMT solo), **moltiplicato per il rapporto delle
  aree dei fotocatodi**, 324 mm² dell'H13543 contro 50 mm² dell'H14600 del prototipo (× 6.4). La carica del buio e'
  continua, i PE del MC ideale sono interi: e' un'approssimazione, buona sopra ~1 PE;
- neutroni di Sala A (rosa, linea sola, sezione 7b);
- totale = muoni + gamma a righe + buio + neutroni (linea nera);
- per 1 mm, i gamma di cattura del ferro della notte (marrone, linea sola, **non nel totale**: flusso incerto, come
  nelle tabelle).

I gamma che non danno nessun PE non sono nei file: lo spettro parte da 1 PE (asse logaritmico, bin di 1 PE fino a 10,
poi 0.1 decadi). Campioni separati, ognuno da zero, non impilati."""))
C.append(code(r'''# ---- buio dei PMT (modello del LNGS) ----
import json


def carica_buio(path, scala=SCALA_BUIO):
    d = json.load(open(path))
    return {v: (np.array(d[ch]["spettro_G"]["bordi"]), scala * np.array(d[ch]["spettro_G"]["rate_hz"]))
            for v, ch in CANALE_BUIO.items()}


BUIO, BUIO_ALT = carica_buio(BUIO_JSON), carica_buio(BUIO_JSON_ALT)   # scalati con l'area
BUIO_OGGI = carica_buio(BUIO_JSON, 1.0)                                # i PMT di oggi, senza scala
print("buio scalato con l'area del fotocatodo: %.0f / %.0f mm2 = x %.2f" % (AREA_PMT_NUOVO_MM2, AREA_PMT_LNGS_MM2, SCALA_BUIO))


def _cum(v, buio):
    b, r = (buio if buio is not None else BUIO)[v]
    return b, np.concatenate([[0.0], np.cumsum(r)])   # densita' costante dentro ogni bin della tabella


def buio_sopra(v, g, buio=None):
    # rate (Hz) degli impulsi di buio del PMT v con carica >= g
    b, c = _cum(v, buio)
    return c[-1] - np.interp(g, b, c, left=0.0, right=c[-1])


def buio_nei_bin(v, bordi, buio=None):
    b, c = _cum(v, buio)
    return np.diff(np.interp(bordi, b, c, left=0.0, right=c[-1]))


def estrai_buio(v, gmin, rng_):
    # carica di un impulso di buio del PMT v, estratta dalla tabella con la condizione >= gmin
    b, c = _cum(v, None)
    lo = np.interp(gmin, b, c, left=0.0, right=c[-1])
    return np.interp(lo + rng_.random(len(gmin)) * (c[-1] - lo), c, b)


for v, ch in CANALE_BUIO.items():
    print("PMT %s col buio di ch%s: %.1f Hz in tutto; >= 1 PE %.2f Hz, >= 2 PE %.2f Hz, >= 5 PE %.3f Hz, >= 10 PE %.4f Hz"
          " (variante: %.1f Hz in tutto, >= 5 PE %.3f Hz)" % (
              v, ch, buio_sopra(v, 0.0), buio_sopra(v, 1.0), buio_sopra(v, 2.0), buio_sopra(v, 5.0), buio_sopra(v, 10.0),
              buio_sopra(v, 0.0, BUIO_ALT), buio_sopra(v, 5.0, BUIO_ALT)))'''))
C.append(code(r"""S_SOVR = 100.0
for t in SPESSORI:   # muoni con almeno un PE, anche quelli senza traccia nell'acqua
    f = DIR_UNITI + "/lastra_muoni_%dmm_unito.root" % t
    RAW[(t, "muoni con luce")] = conta("bouchet_muoni_%dmm_con_luce" % t, [(f, 0, "EventID_globale")], False, 5)
    print("%d mm: muoni con almeno un PE %d, di cui nell'acqua %d" % (t, len(RAW[(t, "muoni con luce")]["ev"]),
          np.isin(RAW[(t, "muoni con luce")]["ev"], RAW[(t, "muoni")]["ev"]).sum()))
SOVR = {}
for t in SPESSORI:
    keep = S_SOVR / SCI_PROD
    dc = CONF["lastra %d mm, S = %g /MeV" % (t, S_SOVR)]   # gamma e catture: le stesse estrazioni delle tabelle
    SOVR[t] = dict(mu=pe(RAW[(t, "muoni con luce")], keep), Tmu=T[(t, "muoni")], g=dc["g"], Tg=dc["Tg"])
    if ("caramella", t) in NEU:
        SOVR[t]["neu"] = NEU[("caramella", t)]   # neutroni (sezione 7b)
    if t == 1:
        SOVR[t]["fe"], SOVR[t]["Tfe"] = dc["cat"]["catture Fe"]
BORDI = np.concatenate([np.arange(0.5, 10.6, 1.0), 10.5 * 10 ** (0.1 * np.arange(1, 25))])
LARGH = np.diff(BORDI)
VARS = {"A": lambda p: p[0], "B": lambda p: p[1], "A+B": lambda p: p[0] + p[1]}
COL = {"mu": "#ff7f0e", "g": "#2ca02c", "fe": "#8c564b"}


def spettro(x, Tx):
    h, _ = np.histogram(x, BORDI)
    return h / Tx / LARGH


def scala(a_, r, col, lab, riempi=True, lw=1.6, z=3):
    a_.stairs(np.where(r > 0, r, np.nan), BORDI, color=col, lw=lw, label=lab, zorder=z)
    if riempi:
        a_.fill_between(BORDI, np.append(np.where(r > 0, r, 1e-30), 1e-30), step="post", color=col, alpha=0.3, lw=0, zorder=z - 1)


COL["buio"] = "#1f77b4"
COL["neu"] = "#e377c2"
_ACC = {}


def accidentali_toy(t, s):
    # eventi gamma che passano A >= s e B >= s solo grazie a un impulso di buio nel cancello dell'altro PMT: un
    # evento per ognuno, col peso W x rate del buio che basta (Hz); la carica del buio estratta dalla tabella
    if (t, s) not in _ACC:
        d = SOVR[t]; a, b = d["g"]; rng_b = np.random.default_rng(SEME + 31 + (t if isinstance(t, int) else 7))
        m1 = (b >= s) & (a < s); g1 = estrai_buio("A", s - a[m1], rng_b); w1 = W_COINC_S * buio_sopra("A", s - a[m1]) / d["Tg"]
        m2 = (a >= s) & (b < s); g2 = estrai_buio("B", s - b[m2], rng_b); w2 = W_COINC_S * buio_sopra("B", s - b[m2]) / d["Tg"]
        _ACC[(t, s)] = (np.concatenate([a[m1] + g1, a[m2]]), np.concatenate([b[m1], b[m2] + g2]), np.concatenate([w1, w2]))
    return _ACC[(t, s)]


def pannello(a_, t, var, soglia=None):
    # spettro di var (A, B, A+B); con soglia: solo gli eventi con A >= soglia e B >= soglia
    d = SOVR[t]; f = VARS[var]
    sel = (lambda p: (p[0] >= soglia) & (p[1] >= soglia)) if soglia else (lambda p: np.ones(len(p[0]), bool))
    cond = "A and B ≥ %d PE" % soglia if soglia else "≥ 1 PE"
    xm, xg = f(d["mu"])[sel(d["mu"])], f(d["g"])[sel(d["g"])]
    rm, rg = spettro(xm, d["Tmu"]), spettro(xg, d["Tg"])
    if soglia:   # buio: coincidenze casuali gamma + impulso di buio nell'altro PMT (buio + buio ~1e-9 Hz, sezione 8c)
        xa, xb, w = accidentali_toy(t, soglia)
        rd = np.histogram(f((xa, xb)), BORDI, weights=w)[0] / LARGH
        lab_d = "gamma + PMT dark pulse in the other PMT (%.0f ns gate): %.2g Hz %s" % (W_COINC_S * 1e9, w.sum(), cond)
    else:        # buio: gli impulsi di buio di quel PMT (sulla somma, dei due PMT)
        pmt = ("A", "B") if var == "A+B" else (var,)
        rd = sum(buio_nei_bin(v, BORDI) for v in pmt) / LARGH
        lab_d = "PMT dark noise (LNGS model x %.1f, photocathode area): %.0f Hz ≥ 1 PE" % (
            SCALA_BUIO, sum(buio_sopra(v, 1.0) for v in pmt))
    rn, lab_n = np.zeros(len(LARGH)), None
    if "neu" in d:   # neutroni di Sala A (sezione 7b)
        nn = d["neu"]; mn = sel((nn["a"], nn["b"])); xn = f((nn["a"], nn["b"]))[mn]; wn = nn["w"][mn]
        rn = np.histogram(xn, BORDI, weights=wn)[0] / LARGH
        lab_n = "%s: %.2g Hz %s" % (d.get("nome_neu", "Hall A neutrons (thermal, epithermal, fast, from muons)"), wn[xn >= 1].sum(), cond)
    tot = rm + rg + rd + rn
    a_.stairs(np.where(tot > 0, tot, np.nan), BORDI, color="black", lw=2.8,
              label="total (muons + gamma lines + dark%s)" % (" + neutrons" if lab_n else ""), zorder=1)
    scala(a_, rg, COL["g"], "Hall A gamma lines: %.3g Hz %s" % ((xg >= 1).sum() / d["Tg"], cond))
    scala(a_, rm, COL["mu"], "AGATA muons: %.2e Hz %s (%.1f per day), median %.0f PE" % (
        (xm >= 1).sum() / d["Tmu"], cond, (xm >= 1).sum() / d["Tmu"] * 86400, np.median(xm[xm >= 1])))
    scala(a_, rd, COL["buio"], lab_d)
    if lab_n:
        scala(a_, rn, COL["neu"], lab_n, riempi=False, lw=2.0, z=4)
    if "fe" in d:
        xf = f(d["fe"])[sel(d["fe"])]
        scala(a_, spettro(xf, d["Tfe"]), COL["fe"], "Fe capture gammas (night run; not in total): %.2g Hz %s" % (
            (xf >= 1).sum() / d["Tfe"], cond), riempi=False, lw=1.6, z=4)
    if soglia:
        a_.axvline(soglia if var != "A+B" else 2 * soglia, color="#555555", lw=1, ls=":", zorder=5)
    a_.set(xscale="log", yscale="log", xlim=(0.5, 1000), ylim=(1e-10, 1e2))
    a_.grid(alpha=0.3); a_.legend(fontsize=8.5, loc="upper right")


NOMI_PMT = {"A": "PMT A (L)", "B": "PMT B (R)"}
fig, ax = plt.subplots(2, 2, figsize=(16, 11), sharex=True, sharey=True, gridspec_kw={"hspace": 0.12, "wspace": 0.04})
for i, t in enumerate(SPESSORI):
    for j, v in enumerate(("A", "B")):
        pannello(ax[i, j], t, v)
        ax[i, j].set_title("plate %d mm, %s, no condition on the other PMT" % (t, NOMI_PMT[v]), fontsize=11)
    ax[i, 0].set_ylabel("rate per PE [Hz]")
for j, v in enumerate(("A", "B")):
    ax[1, j].set_xlabel("PE in %s" % NOMI_PMT[v])
fig.suptitle("Ideal MC, EJ-286 plate on the bottom, candy strips, H13543, scintillation %g photons/MeV" % S_SOVR, fontsize=11)
fig.savefig(OUT + "/sovrapposizione_singoli_pmt.png", dpi=110, bbox_inches="tight"); plt.show()

fig, ax = plt.subplots(2, 1, figsize=(13, 11), sharex=True, sharey=True, gridspec_kw={"hspace": 0.12})
for i, t in enumerate(SPESSORI):
    pannello(ax[i], t, "A+B")
    ax[i].set(title="plate %d mm, sum A + B, no condition on each PMT" % t, ylabel="rate per PE [Hz]")
ax[1].set_xlabel("PE of A + PE of B")
fig.suptitle("Ideal MC, EJ-286 plate on the bottom, candy strips, H13543, scintillation %g photons/MeV" % S_SOVR, fontsize=11)
fig.savefig(OUT + "/sovrapposizione_somma.png", dpi=110, bbox_inches="tight"); plt.show()

# dove i muoni superano i gamma a righe, e rate sopra alcune soglie
righe = []
for t in SPESSORI:
    d = SOVR[t]
    for v, f in VARS.items():
        xm, xg = f(d["mu"]), f(d["g"])
        r = {"lastra": "%d mm" % t, "spettro": v}
        rm, rg = spettro(xm, d["Tmu"]), spettro(xg, d["Tg"])
        k = np.nonzero((rm > rg) & (BORDI[:-1] >= 1))[0]
        r["muoni > gamma da [PE]"] = "%.0f" % BORDI[k[0]] if len(k) else "-"
        for n in (5, 10, 20, 50, 100):
            kg = int((xg >= n).sum())
            r["gamma ≥%d [Hz]" % n] = "%.3g" % (kg / d["Tg"]) if kg else "< %.2g" % (1.14 / d["Tg"])
            r["muoni ≥%d [Hz]" % n] = "%.2g" % ((xm >= n).sum() / d["Tmu"])
            if "fe" in d:
                r["Fe ≥%d [Hz]" % n] = "%.2g" % ((f(d["fe"]) >= n).sum() / d["Tfe"])
        righe.append(r)
SOV = pd.DataFrame(righe).set_index(["lastra", "spettro"])
SOV.to_csv(OUT + "/sovrapposizione_rate_sopra_soglia.csv")
SOV.T"""))
C.append(md(r"""## 8b. Sovrapposizioni con tutti e due i PMT sopra 5 PE

Utente, 11/12: "facciamo i plot sovrapposizione con la condizione che entrambi i PMT siano sopra 5PE". Le stesse figure
della sezione 8 (stessi assi, per confrontarle), ma con i soli eventi con A ≥ 5 PE **e** B ≥ 5 PE, per tutti i campioni
(muoni, gamma a righe, catture del ferro). Riga punteggiata: la soglia (5 PE sul singolo PMT, 10 PE sulla somma, il minimo
possibile)."""))
C.append(code(r"""SOGLIA_SOVR = 5
fig, ax = plt.subplots(2, 2, figsize=(16, 11), sharex=True, sharey=True, gridspec_kw={"hspace": 0.12, "wspace": 0.04})
for i, t in enumerate(SPESSORI):
    for j, v in enumerate(("A", "B")):
        pannello(ax[i, j], t, v, SOGLIA_SOVR)
        ax[i, j].set_title("plate %d mm, %s, both PMTs ≥ %d PE" % (t, NOMI_PMT[v], SOGLIA_SOVR), fontsize=11)
    ax[i, 0].set_ylabel("rate per PE [Hz]")
for j, v in enumerate(("A", "B")):
    ax[1, j].set_xlabel("PE in %s" % NOMI_PMT[v])
fig.suptitle("Ideal MC, EJ-286 plate on the bottom, candy strips, H13543, scintillation %g photons/MeV, A and B ≥ %d PE" % (
    S_SOVR, SOGLIA_SOVR), fontsize=11)
fig.savefig(OUT + "/sovrapposizione_singoli_pmt_AeB_5pe.png", dpi=110, bbox_inches="tight"); plt.show()

fig, ax = plt.subplots(2, 1, figsize=(13, 11), sharex=True, sharey=True, gridspec_kw={"hspace": 0.12})
for i, t in enumerate(SPESSORI):
    pannello(ax[i], t, "A+B", SOGLIA_SOVR)
    ax[i].set(title="plate %d mm, sum A + B, both PMTs ≥ %d PE" % (t, SOGLIA_SOVR), ylabel="rate per PE [Hz]")
ax[1].set_xlabel("PE of A + PE of B")
fig.suptitle("Ideal MC, EJ-286 plate on the bottom, candy strips, H13543, scintillation %g photons/MeV, A and B ≥ %d PE" % (
    S_SOVR, SOGLIA_SOVR), fontsize=11)
fig.savefig(OUT + "/sovrapposizione_somma_AeB_5pe.png", dpi=110, bbox_inches="tight"); plt.show()

# con la condizione: dove i muoni superano i gamma a righe, e rate sopra alcune soglie
righe = []
for t in SPESSORI:
    d = SOVR[t]
    sm = (d["mu"][0] >= SOGLIA_SOVR) & (d["mu"][1] >= SOGLIA_SOVR); sg = (d["g"][0] >= SOGLIA_SOVR) & (d["g"][1] >= SOGLIA_SOVR)
    for v, f in VARS.items():
        xm, xg = f(d["mu"])[sm], f(d["g"])[sg]
        r = {"lastra": "%d mm" % t, "spettro": v, "muoni [% di quelli con luce]": round(100 * sm.mean(), 1),
             "gamma [Hz]": "%.3g" % (sg.sum() / d["Tg"])}
        rm, rg = spettro(xm, d["Tmu"]), spettro(xg, d["Tg"])
        k = np.nonzero((rm > rg) & (BORDI[:-1] >= 1))[0]
        r["muoni > gamma da [PE]"] = "%.0f" % BORDI[k[0]] if len(k) else "-"
        for n in (10, 20, 30, 50):
            kg = int((xg >= n).sum())
            r["gamma ≥%d [Hz]" % n] = "%.3g" % (kg / d["Tg"]) if kg else "< %.2g" % (1.14 / d["Tg"])
            r["muoni ≥%d [Hz]" % n] = "%.2g" % ((xm >= n).sum() / d["Tmu"])
        righe.append(r)
SOV5 = pd.DataFrame(righe).set_index(["lastra", "spettro"])
SOV5.to_csv(OUT + "/sovrapposizione_AeB_5pe_rate_sopra_soglia.csv")
SOV5.T"""))
C.append(md(r'''## 8c. Quanto conta il buio dei PMT

Utente, 11/12: "vorrei poter stimare il buio piu' che il ped". Il buio entra nella coincidenza A∩B ≥ n solo per caso, con
un impulso che cade nel cancello di 120 ns dell'altro PMT:
- **gamma + buio:** un gamma con un PMT ≥ n e l'altro con a < n PE, piu' un impulso di buio di almeno n − a PE
  nell'altro PMT, con probabilita' W × R_buio(≥ n − a);
- **buio + buio:** due impulsi di buio ≥ n PE nei due PMT entro W: 2 W R_A(≥ n) R_B(≥ n);
- due impulsi di buio sullo stesso gamma (W² R²): trascurabile, non contato.

Si confrontano con i gamma a righe che passano da soli, col MC ideale e con ε = 23%. Sul singolo PMT (OR) invece il buio
conta per intero: ultima tabella. Il modello e' quello dei PMT di oggi moltiplicato per il rapporto delle aree dei
fotocatodi (`SCALA_BUIO` = 6.4: gamma + buio va come la scala, buio + buio come il suo quadrato); accanto, il rapporto col
buio dei PMT di oggi. I datasheet danno un rapporto un po' piu' basso: corrente di buio tipica 2 nA per l'H13543-200 contro
0.5 nA per l'H14600-103, a guadagno ~10⁶ tutti e due, cioe' 4.'''))
C.append(code(r'''def buio_coinc(p, Tx, n, buio=None):
    a, b = p
    m1 = (b >= n) & (a < n); m2 = (a >= n) & (b < n)
    return W_COINC_S * (buio_sopra("A", n - a[m1], buio).sum() + buio_sopra("B", n - b[m2], buio).sum()) / Tx


righe = []
for scen, conf in (("MC ideale", CONF), ("ε = 23%", CONF_EPS)):
    for t in SPESSORI:
        d = conf["lastra %d mm, S = 100 /MeV" % t]
        for n in (1, 2, 3, 4, 5, 6, 8, 10, 15):
            kg = int(((d["g"][0] >= n) & (d["g"][1] >= n)).sum())
            gb = buio_coinc(d["g"], d["Tg"], n); bb = 2 * W_COINC_S * buio_sopra("A", n) * buio_sopra("B", n)
            righe.append({"scenario": scen, "lastra": "%d mm" % t, "n [PE]": n,
                          "gamma A∩B ≥ n [Hz]": "%.3g" % (kg / d["Tg"]) if kg else "< %.2g" % (1.14 / d["Tg"]),
                          "gamma + buio [Hz]": "%.2g" % gb, "buio + buio [Hz]": "%.1e" % bb,
                          "buio / gamma [%]": "%.2g" % (100 * (gb + bb) / (kg / d["Tg"])) if kg else "-",
                          "buio / gamma, PMT di oggi [%]": "%.2g" % (100 * (buio_coinc(d["g"], d["Tg"], n, BUIO_OGGI) + 2 * W_COINC_S
                              * buio_sopra("A", n, BUIO_OGGI) * buio_sopra("B", n, BUIO_OGGI)) / (kg / d["Tg"])) if kg else "-",
                          "muoni A∩B ≥ n [%]": round(100 * ((d["mu"][0] >= n) & (d["mu"][1] >= n)).mean(), 1)})
BUIO_TAB = pd.DataFrame(righe).set_index(["scenario", "lastra", "n [PE]"])
BUIO_TAB.to_csv(OUT + "/buio_coincidenze.csv")
BUIO_TAB'''))
C.append(code(r'''# sul singolo PMT (OR, senza condizioni): buio contro gamma a righe e muoni, MC ideale, S = 100, PMT A
righe = []
for t in SPESSORI:
    d = SOVR[t]
    for n in (1, 2, 3, 5, 10, 20):
        bA, gA = buio_sopra("A", float(n)), (d["g"][0] >= n).sum() / d["Tg"]
        righe.append({"lastra": "%d mm" % t, "n [PE]": n, "buio A ≥ n [Hz]": "%.3g" % bA,
                      "buio A di oggi ≥ n [Hz]": "%.3g" % buio_sopra("A", float(n), BUIO_OGGI), "gamma A ≥ n [Hz]": "%.3g" % gA,
                      "muoni A ≥ n [Hz]": "%.2g" % ((d["mu"][0] >= n).sum() / d["Tmu"]),
                      "buio / (gamma + buio) [%]": "%.2g" % (100 * bA / (bA + gA))})
BUIO_OR = pd.DataFrame(righe).set_index(["lastra", "n [PE]"])
BUIO_OR.to_csv(OUT + "/buio_singolo_pmt.csv")
BUIO_OR'''))
C.append(md(r'''## 8d. Punti di lavoro col buio dei PMT

Utente, 12/12: "rifai la tabella dei punti di lavoro con il buio". Come la sezione 3 (e la 7 e la 6), ma i falsi sono
gamma a righe **+ buio**:
- **A∩B ≥ n:** gamma + impulso di buio nel cancello dell'altro PMT, piu' buio + buio (sezione 8c);
- **A + B ≥ n:** gli impulsi di buio da soli (R_A(≥ n) + R_B(≥ n): sulla somma un impulso di buio basta), piu' i gamma
  con A + B < n e un impulso di buio che porta la somma sopra n.

Buio: per le lastre quello dei PMT di oggi × 6.4 (area dell'H13543), per le fibre quello dei PMT di oggi. Il buio non passa
per ε (e' del PMT, non della luce). Accanto, soglia ed efficienza senza buio (sezioni 3, 6, 7). Se i gamma sono 0, il loro
rate e' il limite al 68% (1.14 / T) e si somma al buio. In piu' la soglia fissa a 5 PE (utente, 12/12: "aggiungi 5PE nella
tabella"): A ≥ 5 e B ≥ 5 PE per A∩B, A + B ≥ 5 PE per la somma.'''))
C.append(code(r'''def falsi_buio(d, var, soglie, buio):
    # rate (Hz) dei falsi dovuti al buio per ogni soglia n (vedi il testo sopra)
    m = int(soglie.max()); a, b = d["g"]; out = []
    if var == "A∩B":
        H = np.bincount(np.minimum(a, m) * (m + 1) + np.minimum(b, m), minlength=(m + 1) ** 2).reshape(m + 1, m + 1)
        for n in soglie:
            ca = H[:n, n:].sum(axis=1); cb = H[n:, :n].sum(axis=0); k = np.arange(n)
            gb = W_COINC_S * ((ca * buio_sopra("A", n - k, buio)).sum() + (cb * buio_sopra("B", n - k, buio)).sum()) / d["Tg"]
            out.append(gb + 2 * W_COINC_S * buio_sopra("A", n, buio) * buio_sopra("B", n, buio))
    else:
        hs = np.bincount(np.minimum(a + b, m), minlength=m + 1)
        for n in soglie:
            k = np.arange(1, n)   # gamma con 1 <= A + B < n (quelli a 0 sono gia' nel buio da solo)
            gb = W_COINC_S * (hs[k] * (buio_sopra("A", n - k, buio) + buio_sopra("B", n - k, buio))).sum() / d["Tg"]
            out.append(buio_sopra("A", n, buio) + buio_sopra("B", n, buio) + gb)
    return np.array(out)


def punti_buio(conf, var, soglie, scen, fisse=(5,)):
    # punti di lavoro: prima soglia con falsi (gamma + buio) sotto FALSI_HZ, piu' le soglie fisse (5 PE)
    righe = []
    for nome, d in conf.items():
        buio = BUIO_OGGI if nome.startswith("fibre") else BUIO
        c = curva(d, var, soglie)
        fb = falsi_buio(d, var, soglie, buio)
        tot = c["rate"].values + fb
        casi = [("falsi < %g Hz" % fh, np.nonzero(tot < fh)[0], np.nonzero(c["rate"].values < fh)[0]) for fh in FALSI_HZ]
        casi += [("soglia %d PE" % n, np.nonzero(soglie == n)[0], np.nonzero(soglie == n)[0]) for n in fisse]
        for caso, i, j in casi:
            r = {"scenario": scen, "configurazione": nome, "punto di lavoro": caso}
            if len(i):
                i = i[0]; z = bool(c["zero"].values[i])
                r.update({"n [PE]": int(soglie[i]), "efficienza muoni [%]": round(c["eff"].values[i], 1),
                          "falsi [Hz]": ("< %.2g" % tot[i]) if z else "%.3g" % tot[i],
                          "di cui gamma [Hz]": ("< %.2g" % c["rate"].values[i]) if z else "%.3g" % c["rate"].values[i],
                          "di cui buio [Hz]": "%.2g" % fb[i], "tempo morto τ=0.2 ms [%]": "%.2g" % (100 * tot[i] * 0.2e-3)})
            else:
                r["n [PE]"] = "non raggiunto"
            r.update({"n senza buio": int(soglie[j[0]]) if len(j) else "-",
                      "efficienza senza buio [%]": round(c["eff"].values[j[0]], 1) if len(j) else np.nan})
            righe.append(r)
    out = pd.DataFrame(righe)
    return out.set_index(["scenario", "configurazione", "punto di lavoro"])


PL_BUIO = pd.concat([punti_buio(CONF, "A∩B", SOGLIE, "A∩B, MC ideale"),
                     punti_buio(CONF_EPS, "A∩B", SOGLIE[:30], "A∩B, ε = 23%"),
                     punti_buio(CONF, "A+B", SOGLIE_S, "A + B, MC ideale")])
PL_BUIO.to_csv(OUT + "/punti_di_lavoro_con_buio.csv")
PL_BUIO'''))
C.append(md(r'''## 8e. Muoni persi con A∩B ≥ 5 PE: dati per la vista 3D

Utente, 12/12: "per il caso 5PE di soglia crea il 3d dinamico per i muoni che non superano la condizione della soglia".
Muoni AGATA nell'acqua con A < 5 o B < 5 PE (MC ideale, S = 100 fotoni/MeV, le stesse estrazioni delle tabelle), 1 e 2
mm. Per ognuno: entrata e uscita dalla scatola d'acqua (960 × 360 × 100 mm) lungo la retta del muone (vertice e
direzione dell'ntupla Eventi; la corda torna con `TrackL_water_mm` entro il 2% nel 90% dei muoni), PE di A e B,
lunghezza nell'acqua, cos θ, energia all'entrata. Piu' un campione di 1500 muoni che passano, per confronto. Il file
`produzione_bouchet/muoni_persi_5pe_3d/dati.json` lo legge la pagina 3D accanto (`index.html`).'''))
C.append(code(r'''SOGLIA_3D = 5
H_ACQUA = np.array([480.0, 180.0, 50.0])   # semilati dell'acqua (SingleModuleDetector.cc), centrata nell'origine
DIR_3D = OUT + "/muoni_persi_5pe_3d"
os.makedirs(DIR_3D, exist_ok=True)


def entrata_uscita(P, D):
    with np.errstate(divide="ignore", invalid="ignore"):
        ta = (-H_ACQUA - P) / D; tb = (H_ACQUA - P) / D
    t0 = np.nanmax(np.minimum(ta, tb), axis=1); t1 = np.nanmin(np.maximum(ta, tb), axis=1)
    return P + t0[:, None] * D, P + t1[:, None] * D


def faccia(q, entrata):
    # da quale faccia entra (o esce) il muone
    f = np.full(len(q), "testata", dtype=object)
    f[np.abs(np.abs(q[:, 1]) - H_ACQUA[1]) < 0.05] = "fianco"
    f[np.abs(q[:, 2] - (H_ACQUA[2] if entrata else -H_ACQUA[2])) < 0.05] = "coperchio" if entrata else "fondo"
    return f


def pacchetto(k, e, a, b, rng_):
    P = np.c_[e["Vtx_X_mm"][k], e["Vtx_Y_mm"][k], e["Vtx_Z_mm"][k]]
    D = np.c_[e["Dir_X"][k], e["Dir_Y"][k], e["Dir_Z"][k]]
    p0, p1 = entrata_uscita(P, D)
    r1 = lambda x: [round(float(v), 1) for v in x]
    return {"x0": r1(p0[:, 0]), "y0": r1(p0[:, 1]), "z0": r1(p0[:, 2]), "x1": r1(p1[:, 0]), "y1": r1(p1[:, 1]),
            "z1": r1(p1[:, 2]), "A": [int(v) for v in a], "B": [int(v) for v in b],
            "L": r1(e["TrackL_water_mm"][k]), "c": [round(float(-v), 3) for v in D[:, 2]],
            "E": [float("%.3g" % (v / 1e3)) for v in e["E_init_MeV"][k]], "id": [int(v) for v in e["EventID_globale"][k]]}, p0, p1


DATI_3D = {"soglia_pe": SOGLIA_3D, "S": 100, "acqua_semilati_mm": H_ACQUA.tolist(), "x_pmt_mm": 440.0, "spessori": {}}
righe = []
for t in SPESSORI:
    raw = RAW[(t, "muoni")]; a, b = CONF["lastra %d mm, S = 100 /MeV" % t]["mu"]
    e = uproot.open(DIR_UNITI + "/lastra_muoni_%dmm_unito.root" % t)["Eventi"].arrays(
        ["EventID_globale", "Vtx_X_mm", "Vtx_Y_mm", "Vtx_Z_mm", "Dir_X", "Dir_Y", "Dir_Z", "TrackL_water_mm", "E_init_MeV"],
        library="np")
    i = np.searchsorted(e["EventID_globale"], raw["ev"])
    assert np.all(e["EventID_globale"][i] == raw["ev"])
    persi = (a < SOGLIA_3D) | (b < SOGLIA_3D)
    rng3 = np.random.default_rng(SEME + 50 + t)
    camp = rng3.choice(np.nonzero(~persi)[0], 1500, replace=False)
    dp, p0, p1 = pacchetto(i[persi], e, a[persi], b[persi], rng3)
    dc, _, _ = pacchetto(i[camp], e, a[camp], b[camp], rng3)
    # riassunto: persi contro tutti i muoni nell'acqua
    P_all = np.c_[e["Vtx_X_mm"][i], e["Vtx_Y_mm"][i], e["Vtx_Z_mm"][i]]; D_all = np.c_[e["Dir_X"][i], e["Dir_Y"][i], e["Dir_Z"][i]]
    q0, q1 = entrata_uscita(P_all, D_all)
    L_all = e["TrackL_water_mm"][i]
    cat = np.where((a < SOGLIA_3D) & (b < SOGLIA_3D), "tutti e due < 5", np.where(a < SOGLIA_3D, "solo A < 5", "solo B < 5"))
    ria = {"muoni_acqua": int(len(a)), "persi": int(persi.sum()), "persi_pct": round(100 * persi.mean(), 2),
           "categorie": {c: int((cat[persi] == c).sum()) for c in ("tutti e due < 5", "solo A < 5", "solo B < 5")},
           "L_mediana_persi": round(float(np.median(L_all[persi])), 1), "L_mediana_tutti": round(float(np.median(L_all)), 1)}
    fe, fu = faccia(q0, True), faccia(q1, False)
    for nome, sel in (("persi", persi), ("tutti", np.ones(len(a), bool))):
        r = {"lastra": "%d mm" % t, "muoni": nome, "quanti": int(sel.sum()), "% dei muoni": round(100 * sel.mean(), 2),
             "L mediana [mm]": round(float(np.median(L_all[sel])), 1)}
        for lo, hi in ((0, 10), (10, 30), (30, 60), (60, 100), (100, 1e9)):
            r["L %s [%%]" % ("%d-%d mm" % (lo, hi) if hi < 1e8 else "≥ %d mm" % lo)] = round(100 * np.mean((L_all[sel] >= lo) & (L_all[sel] < hi)), 1)
        for f_ in ("coperchio", "fianco", "testata"):
            r["entra: %s [%%]" % f_] = round(100 * np.mean(fe[sel] == f_), 1)
        for f_ in ("fondo", "fianco", "testata"):
            r["esce: %s [%%]" % f_] = round(100 * np.mean(fu[sel] == f_), 1)
        righe.append(r)
    ria["tabella"] = {k: v for k, v in righe[-2].items() if k not in ("lastra", "muoni")}
    ria["tabella_tutti"] = {k: v for k, v in righe[-1].items() if k not in ("lastra", "muoni")}
    DATI_3D["spessori"][str(t)] = {"persi": dp, "passano": dc, "riassunto": ria}
with open(DIR_3D + "/dati.json", "w") as fo:
    json.dump(DATI_3D, fo, separators=(",", ":"))
print("scritto %s (%.1f MB)" % (DIR_3D + "/dati.json", os.path.getsize(DIR_3D + "/dati.json") / 1e6))
PERSI_5 = pd.DataFrame(righe).set_index(["lastra", "muoni"])
PERSI_5.to_csv(OUT + "/muoni_persi_5pe.csv")
PERSI_5.T'''))
C.append(md(r'''## 8f. I muoni persi nelle 4 taniche vicine

Utente, 12/12: "assumendo che la tanica simulata abbia 4 primi vicini identici accoppiati mostrami la lunghezza di traccia
di questi muoni nei primi vicini. Mi basta la distribuzione cumulativa di tutte e 4 le taniche adiacenti senza distinguere
le taniche". Quattro taniche uguali alla nostra, alla stessa quota, accostate alle due testate (lungo x) e ai due fianchi
(lungo y), con **20 mm di plastica fra due acque** (due pareti da 10 mm, come fra le taniche del veto nel CAD). Per ogni
muone perso a A∩B ≥ 5 PE (sezione 8e) si somma la corda della sua retta nelle quattro acque vicine. Le taniche in
diagonale non ci sono. Per confronto, la lunghezza degli stessi muoni nella nostra tanica (Geant4).'''))
C.append(code(r'''GAP_MM = 20.0                                         # plastica fra due acque vicine
PASSO = 2 * H_ACQUA[:2] + GAP_MM                      # distanza fra i centri: 980 mm in x, 380 mm in y
CENTRI_VICINI = np.array([[PASSO[0], 0, 0], [-PASSO[0], 0, 0], [0, PASSO[1], 0], [0, -PASSO[1], 0]])


def corda(P, D, c):
    with np.errstate(divide="ignore", invalid="ignore"):
        ta = (c - H_ACQUA - P) / D; tb = (c + H_ACQUA - P) / D
    t0 = np.nanmax(np.minimum(ta, tb), axis=1); t1 = np.nanmin(np.maximum(ta, tb), axis=1)
    return np.clip(t1 - t0, 0, None)


VICINI = {}
righe = []
for t in SPESSORI:
    raw = RAW[(t, "muoni")]; a, b = CONF["lastra %d mm, S = 100 /MeV" % t]["mu"]
    e = uproot.open(DIR_UNITI + "/lastra_muoni_%dmm_unito.root" % t)["Eventi"].arrays(
        ["EventID_globale", "Vtx_X_mm", "Vtx_Y_mm", "Vtx_Z_mm", "Dir_X", "Dir_Y", "Dir_Z", "TrackL_water_mm"], library="np")
    i = np.searchsorted(e["EventID_globale"], raw["ev"])[(a < SOGLIA_3D) | (b < SOGLIA_3D)]
    P = np.c_[e["Vtx_X_mm"][i], e["Vtx_Y_mm"][i], e["Vtx_Z_mm"][i]]; D = np.c_[e["Dir_X"][i], e["Dir_Y"][i], e["Dir_Z"][i]]
    Lv = sum(corda(P, D, c) for c in CENTRI_VICINI)
    VICINI[t] = (Lv, e["TrackL_water_mm"][i])
    r = {"lastra": "%d mm" % t, "muoni persi": len(Lv), "nessun vicino [%]": round(100 * np.mean(Lv == 0), 1)}
    for s in (10, 30, 60, 100):
        r["vicini ≥ %d mm [%%]" % s] = round(100 * np.mean(Lv >= s), 1)
    r["mediana nei vicini, se > 0 [mm]"] = round(float(np.median(Lv[Lv > 0])), 1)
    r["mediana nella nostra tanica [mm]"] = round(float(np.median(e["TrackL_water_mm"][i])), 1)
    righe.append(r)
VIC = pd.DataFrame(righe).set_index("lastra")
VIC.to_csv(OUT + "/muoni_persi_5pe_nei_vicini.csv")

fig, ax = plt.subplots(figsize=(11, 6.5))
STILE_V = {1: ("#1f77b4", "plate 1 mm"), 2: ("#ff7f0e", "plate 2 mm")}
for t in SPESSORI:
    Lv, Lp = VICINI[t]; col, lab = STILE_V[t]
    x = np.sort(Lv); y = 100 * np.arange(1, len(x) + 1) / len(x)
    ax.step(np.r_[0, x], np.r_[100 * np.mean(Lv == 0), y], where="post", color=col, lw=2.2,
            label="%s: length in the 4 neighbouring tanks (%d lost muons)" % (lab, len(Lv)))
xp = np.sort(VICINI[1][1]); ax.step(np.r_[0, xp], np.r_[0, 100 * np.arange(1, len(xp) + 1) / len(xp)], where="post",
                                     color="#2ca02c", lw=1.6, label="plate 1 mm: length of the same muons in the simulated tank")
for s in (30, 60):
    ax.axvline(s, color="#999999", lw=0.9, ls=":")
ax.set(xlabel="track length in water [mm]", ylabel="cumulative fraction of lost muons [%]", xlim=(0, 210), ylim=(0, 101),
       title="Muons lost at A∩B ≥ 5 PE (ideal MC, S = 100): 4 identical neighbouring tanks, 20 mm of plastic between waters")
ax.grid(alpha=0.3); ax.legend(fontsize=9, loc="lower right")
fig.savefig(OUT + "/muoni_persi_5pe_nei_vicini.png", dpi=110, bbox_inches="tight"); plt.show()
VIC.T'''))
C.append(md(r'''## 8g. Stima del recupero da parte delle taniche vicine

Utente, 12/12: "si fai la stima del recupero". Per ogni muone perso nella nostra tanica (A∩B < 5 PE) e ogni tanica vicina
che attraversa, la probabilita' che la vicina lo veda (A∩B ≥ 5 PE) si prende dalla **nostra tanica**: efficienza contro
lunghezza nell'acqua, in bin di 5 mm, sui muoni della nostra tanica che **entrano o escono dallo stesso tipo di faccia**
(testata per le vicine lungo x, fianco per quelle lungo y), perche' nella vicina il muone passa vicino alla faccia
accostata alla nostra. Con piu' vicine: P = 1 − Π(1 − p_k). Variante: un'unica curva su tutti i muoni. Bin con meno di 20
muoni: la curva unica. E' una stima: le vicine sono uguali e la luce dipende solo da lunghezza e faccia; le taniche in
diagonale non ci sono, quindi il recupero e' per difetto. MC ideale e ε = 23% con la soglia di 5 PE; in piu' ε = 23% con
la soglia di 3 PE (utente, 12/12: "rifai la stima con soglia 3 PE e ε = 23%"), la stessa soglia in tutte le taniche. S = 100.'''))
C.append(code(r'''BORDI_L = np.arange(0, 215, 5.0)


def eff_L(L, ok, sel):
    nt = np.histogram(L[sel], BORDI_L)[0]; no = np.histogram(L[sel & ok], BORDI_L)[0]
    with np.errstate(invalid="ignore", divide="ignore"):
        return no / nt, nt


def p_vista(Lk, curva_, riserva):
    j = np.clip(np.digitize(Lk, BORDI_L) - 1, 0, len(curva_) - 1)
    p = np.where(np.isnan(curva_[j]), riserva[j], curva_[j])
    return np.where(Lk > 0, np.nan_to_num(p, nan=1.0), 0.0)


GEO, righe, CURVE_L = {}, [], {}
for t in SPESSORI:
    raw = RAW[(t, "muoni")]
    e = uproot.open(DIR_UNITI + "/lastra_muoni_%dmm_unito.root" % t)["Eventi"].arrays(
        ["EventID_globale", "Vtx_X_mm", "Vtx_Y_mm", "Vtx_Z_mm", "Dir_X", "Dir_Y", "Dir_Z", "TrackL_water_mm"], library="np")
    i = np.searchsorted(e["EventID_globale"], raw["ev"])
    P = np.c_[e["Vtx_X_mm"][i], e["Vtx_Y_mm"][i], e["Vtx_Z_mm"][i]]; D = np.c_[e["Dir_X"][i], e["Dir_Y"][i], e["Dir_Z"][i]]
    q0, q1 = entrata_uscita(P, D)
    fe, fu = faccia(q0, True), faccia(q1, False)
    GEO[t] = dict(L=e["TrackL_water_mm"][i], testata=(fe == "testata") | (fu == "testata"), fianco=(fe == "fianco") | (fu == "fianco"),
                  Lk=np.column_stack([corda(P, D, c) for c in CENTRI_VICINI]))
for scen, conf, soglia in (("MC ideale", CONF, 5), ("ε = 23%", CONF_EPS, 5), ("ε = 23%", CONF_EPS, 3)):
    for t in SPESSORI:
        g = GEO[t]; a, b = conf["lastra %d mm, S = 100 /MeV" % t]["mu"]
        ok = (a >= soglia) & (b >= soglia); persi = ~ok
        tutti = np.ones(len(ok), bool)
        e_tu, n_tu = eff_L(g["L"], ok, tutti)
        e_te, n_te = eff_L(g["L"], ok, g["testata"]); e_te = np.where(n_te >= 20, e_te, np.nan)
        e_fi, n_fi = eff_L(g["L"], ok, g["fianco"]); e_fi = np.where(n_fi >= 20, e_fi, np.nan)
        CURVE_L[(scen, soglia, t)] = (e_tu, e_te, e_fi)
        Lk = g["Lk"][persi]
        pk = np.column_stack([p_vista(Lk[:, 0], e_te, e_tu), p_vista(Lk[:, 1], e_te, e_tu), p_vista(Lk[:, 2], e_fi, e_tu), p_vista(Lk[:, 3], e_fi, e_tu)])
        rec = 1 - np.prod(1 - pk, axis=1)
        rec_u = 1 - np.prod(1 - np.column_stack([p_vista(Lk[:, k], e_tu, e_tu) for k in range(4)]), axis=1)
        frac_persi = 100 * persi.mean()
        righe.append({"scenario": scen, "soglia A∩B [PE]": soglia, "lastra": "%d mm" % t,
                      "efficienza nella tanica [%]": round(100 * ok.mean(), 2),
                      "persi [%]": round(frac_persi, 2), "persi che entrano in una vicina [%]": round(100 * np.mean(Lk.sum(axis=1) > 0), 1),
                      "recuperati dalle vicine [% dei persi]": round(100 * rec.mean(), 1),
                      "variante, curva unica [% dei persi]": round(100 * rec_u.mean(), 1),
                      "persi anche dalle vicine [%]": round(frac_persi * (1 - rec.mean()), 2),
                      "efficienza con le vicine [%]": round(100 - frac_persi * (1 - rec.mean()), 2)})
REC = pd.DataFrame(righe).set_index(["scenario", "soglia A∩B [PE]", "lastra"])
REC.to_csv(OUT + "/recupero_vicini.csv")

fig, ax = plt.subplots(1, 3, figsize=(20, 5.8), sharey=True, gridspec_kw={"wspace": 0.05})
c_ = 0.5 * (BORDI_L[1:] + BORDI_L[:-1])
for j, (scen, soglia) in enumerate((("MC ideale", 5), ("ε = 23%", 5), ("ε = 23%", 3))):
    e_tu, e_te, e_fi = CURVE_L[(scen, soglia, 1)]
    ax[j].plot(c_, 100 * e_tu, color="black", lw=2.2, marker="o", ms=3, label="all muons in the simulated tank")
    ax[j].plot(c_, 100 * e_te, color="#1f77b4", lw=1.6, marker="s", ms=4, label="muons entering or leaving through an end wall (x)")
    ax[j].plot(c_, 100 * e_fi, color="#ff7f0e", lw=1.6, marker="^", ms=4, label="muons entering or leaving through a long side (y)")
    ax[j].set(xlabel="track length in water [mm]", xlim=(0, 210), ylim=(0, 102),
              title="plate 1 mm, S = 100, A∩B ≥ %d PE, %s" % (soglia, "ideal MC" if j == 0 else "ε = 23% on every PE"))
    ax[j].grid(alpha=0.3); ax[j].legend(fontsize=9, loc="lower right")
ax[0].set_ylabel("muon efficiency [%]")
fig.savefig(OUT + "/efficienza_contro_lunghezza.png", dpi=110, bbox_inches="tight"); plt.show()
REC.T'''))
C.append(md(r'''## 8h. Lastra contro fibre: recupero dalle taniche vicine

Utente, 12/12: "questo esercizio facciamolo anche per il caso con fibre scintillanti e non scintillanti. Prepara le
conclusioni nel notebook e dei grafici ben esplicativi". Lo stesso metodo della sezione 8g (4 taniche uguali accostate,
20 mm di plastica fra le acque, efficienza contro lunghezza presa dalla propria tanica per tipo di faccia) per quattro
readout: lastra 1 e 2 mm (S = 100, PMT H13543) e fibre di oggi (PMT H10721 sul coperchio, fase 0), non scintillanti e
scintillanti (3000 fotoni/MeV). Ogni tanica del veto ha lo stesso readout e la stessa soglia.

**Casi:** MC ideale con A∩B ≥ 5 PE; ε = 23% con A∩B ≥ 3 PE e con A∩B ≥ 5 PE; e per ogni readout il suo **punto di
lavoro**, la soglia piu' bassa con falsi dei gamma a righe sotto 0.1 Hz per tanica (MC ideale e ε = 23%), il confronto
equo fra readout diversi.

**Statistica:** lastra 100 anni di muoni (~325 mila nell'acqua), curve in bin di 5 mm; fibre 361 giorni (3222 muoni
nell'acqua), curve in bin di 10 mm, e solo 72 s di gamma (i loro falsi sotto ~0.02 Hz sono limiti). Barre d'errore: 40
ricampionamenti dei muoni (bootstrap), solo statistica.'''))
C.append(code(r'''# geometria dei muoni delle fibre (fase 0): vertice, direzione, lunghezza nell'acqua, corde nelle 4 vicine
fF = finiti(FILE_FIBRE["muoni"])
ev_, P_, D_, L_ = [], [], [], []
for k, f in enumerate(fF):
    e = uproot.open(f)["Eventi"].arrays(["EventID", "Vtx_X_mm", "Vtx_Y_mm", "Vtx_Z_mm", "Dir_X", "Dir_Y", "Dir_Z", "TrackL_water_mm"], library="np")
    ev_.append(e["EventID"].astype(np.int64) + k * 10**9)
    P_.append(np.c_[e["Vtx_X_mm"], e["Vtx_Y_mm"], e["Vtx_Z_mm"]]); D_.append(np.c_[e["Dir_X"], e["Dir_Y"], e["Dir_Z"]]); L_.append(e["TrackL_water_mm"])
ev_ = np.concatenate(ev_); o = np.argsort(ev_); ev_ = ev_[o]
P_ = np.concatenate(P_)[o]; D_ = np.concatenate(D_)[o]; L_ = np.concatenate(L_)[o]
i = np.searchsorted(ev_, RAW[("fibre", "muoni")]["ev"]); assert np.all(ev_[i] == RAW[("fibre", "muoni")]["ev"])
P, D = P_[i], D_[i]
q0, q1 = entrata_uscita(P, D); fe, fu = faccia(q0, True), faccia(q1, False)
GEO["fibre"] = dict(L=L_[i], testata=(fe == "testata") | (fu == "testata"), fianco=(fe == "fianco") | (fu == "fianco"),
                    Lk=np.column_stack([corda(P, D, c) for c in CENTRI_VICINI]))
print("fibre: %d muoni nell'acqua, %.1f%% passano da una testata, %.1f%% da un fianco" % (
    len(i), 100 * GEO["fibre"]["testata"].mean(), 100 * GEO["fibre"]["fianco"].mean()))

READOUT = {"lastra 1 mm": ("lastra 1 mm, S = 100 /MeV", 1, 5.0), "lastra 2 mm": ("lastra 2 mm, S = 100 /MeV", 2, 5.0),
           "fibre non scintillanti": ("fibre non scintillanti", "fibre", 10.0),
           "fibre scintillanti": ("fibre scintillanti (3000 /MeV)", "fibre", 10.0)}
CASI = [("MC ideale", 5), ("MC ideale", "pl"), ("ε = 23%", 3), ("ε = 23%", "pl"), ("ε = 23%", 5)]


def recupero(g, a, b, soglia, passo, idx=None):
    # efficienza nella tanica, persi, frazione che entra in una vicina, recupero, efficienza con le vicine
    if idx is not None:
        g = {k: v[idx] for k, v in g.items()}; a, b = a[idx], b[idx]
    bordi = np.arange(0, 215, passo)
    ok = (a >= soglia) & (b >= soglia); persi = ~ok

    def curva_l(sel):
        nt = np.histogram(g["L"][sel], bordi)[0]; no = np.histogram(g["L"][sel & ok], bordi)[0]
        with np.errstate(invalid="ignore", divide="ignore"):
            return no / nt, nt
    e_tu, _ = curva_l(np.ones(len(ok), bool))
    e_te, n_te = curva_l(g["testata"]); e_te = np.where(n_te >= 20, e_te, np.nan)
    e_fi, n_fi = curva_l(g["fianco"]); e_fi = np.where(n_fi >= 20, e_fi, np.nan)

    def pv(Lk, c):
        j = np.clip(np.digitize(Lk, bordi) - 1, 0, len(c) - 1)
        p = np.where(np.isnan(c[j]), e_tu[j], c[j])
        return np.where(Lk > 0, np.nan_to_num(p, nan=1.0), 0.0)
    Lk = g["Lk"][persi]
    pk = np.column_stack([pv(Lk[:, 0], e_te), pv(Lk[:, 1], e_te), pv(Lk[:, 2], e_fi), pv(Lk[:, 3], e_fi)])
    rec = (1 - np.prod(1 - pk, axis=1)).mean() if persi.any() else 0.0
    return dict(eff=100 * ok.mean(), persi=100 * persi.mean(), entra=100 * np.mean(Lk.sum(axis=1) > 0) if persi.any() else 0.0,
                rec=100 * rec, eff_vic=100 - 100 * persi.mean() * (1 - rec))


rngb = np.random.default_rng(SEME + 77)
righe, RIS = [], {}
for scen, s in CASI:
    conf = CONF if scen == "MC ideale" else CONF_EPS
    for ro, (chiave, gk, passo) in READOUT.items():
        d = conf[chiave]; a, b = d["mu"]; c = curva(d)
        soglia = s if s != "pl" else int(c["n"].values[np.nonzero(c["rate"].values < 0.1)[0][0]])
        z = bool(c["zero"].values[soglia - 1]); falsi = c["rate"].values[soglia - 1]
        r = recupero(GEO[gk], a, b, soglia, passo)
        boot = [recupero(GEO[gk], a, b, soglia, passo, rngb.integers(0, len(a), len(a))) for _ in range(40)]
        err = {k: np.std([x[k] for x in boot]) for k in ("eff", "rec", "eff_vic")}
        RIS[(scen, s, ro)] = dict(r, soglia=soglia, falsi=falsi, zero=z, err=err)
        righe.append({"caso": "%s, %s" % (scen, "punto di lavoro (falsi < 0.1 Hz)" if s == "pl" else "A∩B ≥ %d PE" % s),
                      "readout": ro, "soglia A∩B [PE]": soglia, "falsi per tanica [Hz]": ("< %.2g" % falsi) if z else "%.3g" % falsi,
                      "efficienza nella tanica [%]": "%.1f ± %.1f" % (r["eff"], err["eff"]), "persi [%]": round(r["persi"], 1),
                      "persi che entrano in una vicina [%]": round(r["entra"], 1),
                      "recuperati [% dei persi]": "%.0f ± %.0f" % (r["rec"], err["rec"]),
                      "efficienza con le vicine [%]": "%.1f ± %.1f" % (r["eff_vic"], err["eff_vic"])})
REC_RO = pd.DataFrame(righe).set_index(["caso", "readout"])
REC_RO.to_csv(OUT + "/recupero_vicini_lastra_e_fibre.csv")
REC_RO'''))
C.append(code(r'''# Figura 1: efficienza nella sola tanica e con le 4 vicine, per readout, nei quattro casi principali
COL_RO = {"lastra 1 mm": "#1f77b4", "lastra 2 mm": "#17becf", "fibre non scintillanti": "#2ca02c", "fibre scintillanti": "#d62728"}
NOMI_RO = {"lastra 1 mm": "plate 1 mm", "lastra 2 mm": "plate 2 mm", "fibre non scintillanti": "non-scint.\nfibres",
           "fibre scintillanti": "scint.\nfibres"}
PANNELLI = [("MC ideale", 5, "ideal MC, A∩B ≥ 5 PE"), ("MC ideale", "pl", "ideal MC, working point (fakes < 0.1 Hz per tank)"),
            ("ε = 23%", 3, "ε = 23%, A∩B ≥ 3 PE"), ("ε = 23%", "pl", "ε = 23%, working point (fakes < 0.1 Hz per tank)")]
fig, ax = plt.subplots(2, 2, figsize=(16, 11), sharey=True, gridspec_kw={"hspace": 0.42, "wspace": 0.05})
for a_, (scen, s, tit) in zip(ax.flat, PANNELLI):
    x = np.arange(len(READOUT)); w = 0.38
    for j, ro in enumerate(READOUT):
        r = RIS[(scen, s, ro)]
        a_.bar(j - w / 2, r["eff"], w, color=COL_RO[ro], alpha=0.35, edgecolor=COL_RO[ro], lw=1.2,
               yerr=r["err"]["eff"], capsize=3, label="this tank only" if j == 0 else None)
        a_.bar(j + w / 2, r["eff_vic"], w, color=COL_RO[ro], edgecolor=COL_RO[ro], lw=1.2,
               yerr=r["err"]["eff_vic"], capsize=3, label="with the 4 neighbouring tanks" if j == 0 else None)
        a_.text(j - w / 2, r["eff"] + 1.5, "%.0f" % r["eff"], ha="center", fontsize=9, color="#333333")
        a_.text(j + w / 2, r["eff_vic"] + 1.5, "%.0f" % r["eff_vic"], ha="center", fontsize=9, color="#333333", fontweight="bold")
    a_.set_xticks(x)
    a_.set_xticklabels(["%s\n≥ %d PE, fakes %s Hz" % (NOMI_RO[ro], RIS[(scen, s, ro)]["soglia"],
                        ("< %.2g" if RIS[(scen, s, ro)]["zero"] else "%.2g") % RIS[(scen, s, ro)]["falsi"]) for ro in READOUT], fontsize=9)
    a_.set(title=tit, ylim=(0, 108)); a_.grid(axis="y", alpha=0.3)
ax[0, 0].set_ylabel("muon efficiency [%]"); ax[1, 0].set_ylabel("muon efficiency [%]")
h = [plt.Rectangle((0, 0), 1, 1, facecolor="#777777", alpha=0.35, edgecolor="#777777"), plt.Rectangle((0, 0), 1, 1, facecolor="#777777")]
fig.legend(h, ["this tank only (light bar)", "with the 4 neighbouring tanks (full bar)"], loc="upper center", ncol=2, fontsize=10,
           frameon=False, bbox_to_anchor=(0.5, 0.995))
fig.savefig(OUT + "/recupero_vicini_lastra_e_fibre.png", dpi=110, bbox_inches="tight"); plt.show()'''))
C.append(code(r'''# Figura 2: perche' -- efficienza contro lunghezza nell'acqua (tutti i muoni della tanica) e lunghezza dei persi nelle vicine
fig, ax = plt.subplots(2, 2, figsize=(16, 11), gridspec_kw={"hspace": 0.3, "wspace": 0.15})
for j, (scen, s, tit) in enumerate((("MC ideale", 5, "ideal MC, A∩B ≥ 5 PE"), ("ε = 23%", 3, "ε = 23%, A∩B ≥ 3 PE"))):
    conf = CONF if scen == "MC ideale" else CONF_EPS
    for ro in ("lastra 1 mm", "fibre non scintillanti", "fibre scintillanti"):
        chiave, gk, passo = READOUT[ro]; g = GEO[gk]; a, b = conf[chiave]["mu"]
        ok = (a >= s) & (b >= s); bordi = np.arange(0, 215, passo); cc = 0.5 * (bordi[1:] + bordi[:-1])
        nt = np.histogram(g["L"], bordi)[0]; no = np.histogram(g["L"][ok], bordi)[0]
        m = nt > 0; e_ = no[m] / nt[m]
        ax[0, j].errorbar(cc[m], 100 * e_, yerr=100 * np.sqrt(np.maximum(e_ * (1 - e_), 1 / nt[m]) / nt[m]), color=COL_RO[ro],
                          marker="o", ms=3.5, lw=1.5, capsize=2, label=NOMI_RO[ro].replace("\n", " "))
        Lv = g["Lk"][~ok].sum(axis=1); xs = np.sort(Lv)
        ax[1, j].step(np.r_[0, xs], np.r_[100 * np.mean(Lv == 0), 100 * np.arange(1, len(xs) + 1) / len(xs)], where="post",
                      color=COL_RO[ro], lw=2, label="%s: %d lost muons (%.0f%%)" % (NOMI_RO[ro].replace("\n", " "), len(Lv), 100 * (~ok).mean()))
    ax[0, j].set(title="Efficiency vs track length in the tank, " + tit, xlabel="track length in water [mm]",
                 ylabel="muon efficiency [%]", xlim=(0, 210), ylim=(0, 102))
    ax[1, j].set(title="Lost muons: track length in the 4 neighbours, " + tit, xlabel="track length in the 4 neighbouring tanks [mm]",
                 ylabel="cumulative fraction of lost muons [%]", xlim=(0, 210), ylim=(0, 101))
    for a_ in ax[:, j]:
        a_.grid(alpha=0.3); a_.legend(fontsize=9, loc="lower right")
fig.savefig(OUT + "/recupero_vicini_perche.png", dpi=110, bbox_inches="tight"); plt.show()'''))
C.append(md(r"""## 9. Conclusioni (11/12/2026)

Statistica, per spessore: 100 anni di muoni AGATA (325390 nell'acqua con 1 mm, 325135 con 2 mm: 8.9 al giorno) e 24 ore
di gamma a righe (1.195·10⁹ generati, 11.8 e 12.4 milioni con almeno un PE). MC ideale: niente buio dei PMT, luce
dell'acqua non scalata, gamma a righe al limite superiore.

1. **La produzione di Bouchet riproduce la notte** (1 mm, sezione 1): S = 100, 45.0 PE per PMT contro 44.6; A∩B ≥ 7 PE
   94.1% dei muoni contro 94.0%; gamma A∩B ≥ 7 0.0975 ± 0.0011 Hz contro 0.092 ± 0.005, ≥ 11 0.0076 ± 0.0003 contro
   0.0072 ± 0.0014. Le conclusioni della notte restano, ora con 100 volte i muoni e 24 volte i gamma. (Il 93.7% scritto per
   la notte diventa 94.0% con un'altra estrazione della QE: e' dentro la statistica di 3265 muoni.)
2. **Luce:** 1 mm 45.0 PE per PMT, 2 mm 38.7 (S = 100); mediana del PMT meno illuminato 40 e 34 PE. Il 2 mm da' ~15% di
   luce in meno. Fibre di oggi 9.3.
3. **Punti di lavoro A∩B, S = 100 fotoni/MeV** (sezione 3):

   | falsi | 1 mm | 2 mm |
   |---|---|---|
   | < 0.1 Hz | n = 7, **94.1%** (0.098 Hz) | n = 8, 92.8% (0.060 Hz) |
   | < 0.01 Hz | n = 11, **91.2%** (0.0076 Hz) | n = 11, 90.4% (0.0075 Hz) |
   | < 0.001 Hz | n = 15, **88.4%** (0.00076 Hz) | n = 14, 88.1% (0.00076 Hz) |

   Senza scintillazione (S = 0) i due spessori sono pari: 94.7 / 93.2 / 91.0% con 1 mm, 94.3 / 92.6 / 91.0% con 2 mm. Con
   S = 100 il 1 mm e' avanti di 0.3-1.3 punti: **il 1 mm resta la scelta migliore**.
4. **La scintillazione pesa di piu' col 2 mm** (il doppio di plastica): a S = 1000 il 1 mm tiene 81.6 / 65.9 / 32.9%, il
   2 mm 78.0 / 52.7 / 26.2% (falsi < 0.1 / 0.01 / 0.001 Hz). Il numero vero della scintillazione dell'EJ-286 resta la cosa
   da sapere, e conta di piu' se si va al 2 mm.
5. **Gamma di cattura delle pareti** (dalla notte, 1 mm, alla stessa soglia, ognuna col flusso di cattura intero): con
   S = 100 fanno 3-6% dei gamma a righe a tutti e tre i punti di lavoro (Fe 0.00063 / 0.00017 / 0.000024 Hz). Con S = 0 al
   punto < 0.001 Hz (n = 11) il ferro fa 0.00016 Hz, il 23% delle righe: li' servirebbe 1 PE in piu'.
6. **Tempo morto:** a tutti i punti di lavoro < 0.002% con τ = 0.2 ms e < 0.01% con τ = 1 ms.
7. **Somma A + B senza condizioni** (sezione 6): con la lastra e' peggio della coincidenza, e il distacco cresce quando i
   falsi scendono. 1 mm, S = 100: 92.3% (n = 23), 86.7% (n = 42), 78.4% (n = 67) contro 94.1 / 91.2 / 88.4% di A∩B.
8. **Con la luce dei dati (ε = 23%)** (sezione 7), 1 mm S = 100: **88.3%** a 3 PE (0.031 Hz), 84.5% a 4 PE (0.0043 Hz),
   79.8% a 5 PE (0.0006 Hz); 2 mm 86.7 / 81.5 / 74.5%. La stima della tabella delle guide (notte riscalata, caramella con
   alluminio 90%: 87.8% e 83.5%) e' confermata entro un punto. Fibre non scintillanti 35% a 2 PE (< 0.016 Hz, solo 72 s
   di gamma). Il buio dei PMT non cambia questi numeri (punto 12).
9. **Contro le fibre di oggi**, a falsi < 0.1 Hz: lastra 1 mm 94.1% (ideale) e 88.3% (ε = 23%); fibre non scintillanti
   84.7% e 35% (limite dei 72 s di gamma); fibre scintillanti 53.9% e 18%.

10. **Sovrapposizioni** (sezione 8): sul singolo PMT e sulla somma, senza coincidenza, i gamma a righe stanno sopra i
   muoni fino a ~105-130 PE (80 Hz ≥ 1 PE su un PMT, 120 Hz sulla somma, contro 1.0·10⁻⁴ Hz di muoni). I gamma che danno
   molta luce a un PMT ne danno poca all'altro: con 1 mm e A ≥ 20 PE, nello stesso evento B ha una mediana di 1-4 PE. E'
   luce locale, e la meta' c'e' gia' senza scintillazione (A ≥ 20 PE: 0.014 Hz con S = 0, 0.036 Hz con S = 100). Per questo
   la coincidenza A∩B separa i muoni gia' da ~20 PE e la somma no. I gamma di cattura del ferro (1 mm) stanno sempre
   sotto i gamma a righe.
11. **Sovrapposizioni con A e B ≥ 5 PE** (sezione 8b): restano il 95.8% dei muoni con luce (1 mm; 95.6% con 2 mm) e
   0.47 Hz di gamma a righe (0.52 Hz con 2 mm), circa un centesimo di quelli con almeno 1 PE su un PMT. Ma sul singolo PMT
   e sulla somma i gamma restano sopra i muoni fino a ~80-105 PE: 0.47 Hz contro 1·10⁻⁴ Hz di muoni, e basta la coda dei
   gamma che danno molta luce a un PMT e poco piu' di 5 PE all'altro. La separazione la fa la soglia sul PMT **meno**
   illuminato: con A∩B ≥ 20 PE in 24 ore non c'e' nessun gamma (< 1.3·10⁻⁵ Hz) e resta l'85.0% dei muoni (83.3% con 2 mm).
12. **Buio dei PMT** (sezione 8c). Modello dei PMT di oggi al LNGS (H14600-103, fotocatodo di 8 mm: ch20 19 Hz, ch21
   17 Hz; ≥ 1 PE 11 e 9 Hz, ≥ 5 PE 0.05 e 0.04 Hz, coda fino a 30 PE) **moltiplicato per 6.4**, il rapporto fra l'area
   della finestra dell'H13543 (18 × 18 mm) e quella dell'H14600 (utente, 12/12: "il PMT quadrato ha una superficie
   maggiore"; area efficace 18 × 18 mm confermata dal datasheet TPMO1083E): 124 e 109 Hz per PMT, ≥ 1 PE 72 e 59 Hz,
   ≥ 5 PE 0.34 e 0.24 Hz. Cancello di 120 ns. I datasheet danno un rapporto 4 (corrente di buio tipica 2 nA contro 0.5 nA
   a guadagno ~10⁶): il 6.4 e' prudente.
   - **Nella coincidenza A∩B resta trascurabile a tutte le soglie:** gamma + buio 6·10⁻⁴ Hz e buio + buio 1·10⁻³ Hz a
     1 PE, 5·10⁻⁶ e 2·10⁻⁸ Hz a 5 PE: al massimo lo 0.005% dei gamma a righe col MC ideale e lo 0.03% con ε = 23%
     (con il buio di oggi 0.0003% e 0.0015%).
   - **Sul singolo PMT (OR) conta:** a ≥ 1 PE il buio e' quasi meta' del totale (72 Hz contro 81 di gamma), a ≥ 2 PE il
     24%, a 5-10 PE il 13-22% (la coda del buio a piu' PE, la parte meno sicura del modello), a ≥ 20 PE il 5%.
   - Con un readout in coincidenza il rumore che conta resta quello dei gamma, non quello dei PMT, anche col PMT grande.
   - Il buio di un PE va come l'area del fotocatodo; la coda a piu' PE (fittata sugli eventi del LNGS con un PMT solo:
     vetro della finestra, o fisica non modellata) non e' detto: scalarla con l'area e' una scelta prudente.
13. **Punti di lavoro col buio** (sezione 8d, buio × 6.4 per le lastre). **In A∩B non cambia niente:** stesse soglie e
   stesse efficienze in tutte le configurazioni, col MC ideale e con ε = 23%; il buio aggiunge al massimo 1.5·10⁻⁶ Hz.
   Sulla somma A + B senza condizioni conta solo al punto < 0.1 Hz: lastra 1 mm con S = 0 da ≥ 16 a ≥ 17 PE (94.5% →
   94.1%), con S = 100 stessa soglia (≥ 23 PE, 92.3%; il buio fa 0.004 Hz su 0.09); fibre non scintillanti (buio di oggi)
   da ≥ 5 a ≥ 6 PE (91.9% → 90.3%). Sotto 0.01 Hz le soglie sulla somma sono gia' sopra la coda del buio.
   A soglia fissa **A∩B ≥ 5 PE**: 1 mm con S = 100 95.6% dei muoni con 0.47 Hz di falsi, di cui buio 5·10⁻⁶ Hz (2 mm
   95.3% con 0.52 Hz); con ε = 23% 79.8% con 0.0006 Hz (2 mm 74.5%). A + B ≥ 5 PE: 98.2% con 11.6 Hz, di cui buio 0.58 Hz.
14. **Chi sono i muoni persi a A∩B ≥ 5 PE** (sezione 8e e pagina 3D `produzione_bouchet/muoni_persi_5pe_3d/`): 4.39% con
   1 mm (14291 in 100 anni), 4.71% con 2 mm. Sono muoni che tagliano uno spigolo dell'acqua: lunghezza mediana 10 mm
   (tutti i muoni 111 mm), il 94% sotto 30 mm e quasi nessuno sopra 60 mm (0.1%); entrano o escono da un fianco o da una
   testata molto piu' spesso dei muoni in generale (esce dal fondo il 41% dei persi contro l'86% di tutti). Nel 59%
   mancano tutti e due i PMT, negli altri casi A e B in parti uguali.
15. **I muoni persi nelle 4 taniche vicine** (sezione 8f; taniche uguali accostate a testate e fianchi, 20 mm di plastica
   fra le acque): l'87% attraversa almeno una vicina, il 76% ci fa almeno 30 mm d'acqua e il 55% almeno 60 mm (mediana
   72 mm per chi ci entra), contro i 10 mm che fa nella nostra tanica. Il 13% non tocca nessuna delle quattro (spigoli verso
   le taniche in diagonale, o passaggi nella plastica fra due acque). 1 e 2 mm uguali: e' geometria.
16. **Stima del recupero** (sezione 8g, efficienza contro lunghezza della nostra tanica per tipo di faccia): col MC ideale
   le vicine recuperano il **79.5%** dei muoni persi con 1 mm (79.0% con 2 mm; con una curva unica 80.1%): l'efficienza
   sui muoni che attraversano la nostra tanica sale da 95.6% a **99.1%** (2 mm: da 95.3% a 99.0%), per difetto perche'
   le taniche in diagonale non ci sono. Con ε = 23% invece il recupero e' piccolo, 19% (13% con 2 mm): li' i muoni si
   perdono per la poca luce anche con tracce lunghe (solo il 60% dei persi entra in una vicina) e nelle vicine servono
   ~75 mm d'acqua per il 50% di efficienza; si passa da 79.8% a 83.7%. A parita' di lunghezza, i muoni che passano da
   una testata si vedono meno di quelli che passano da un fianco (sono vicini a un PMT e lontani dall'altro).
   **Con ε = 23% e soglia 3 PE** (falsi 0.031 Hz con 1 mm, sezione 7): efficienza nella tanica 88.4%, persi 11.7%, il 76%
   dei persi entra in una vicina, le vicine ne recuperano il **44%** (2 mm 38%): con le vicine **93.4%** (2 mm 86.7% →
   91.7%). Nelle vicine il 50% di efficienza arriva a ~50 mm d'acqua.

### Recupero dalle taniche vicine: lastra contro fibre (12/12/2026)

17. **Il confronto** (sezione 8h; figure `produzione_bouchet/recupero_vicini_lastra_e_fibre.png` e
   `recupero_vicini_perche.png`). Efficienza sui muoni che attraversano la tanica, da sola → con le 4 vicine, stessa
   soglia in tutte le taniche, S = 100 per la lastra:

   | caso | lastra 1 mm | lastra 2 mm | fibre non scintillanti | fibre scintillanti |
   |---|---|---|---|---|
   | MC ideale, A∩B ≥ 5 PE | 95.6 → **99.1%** | 95.3 → 99.0% | 70.8 → 73.8% | 71.6 → 74.6% |
   | MC ideale, punto di lavoro (falsi < 0.1 Hz) | ≥ 7 PE: 94.1 → **98.5%** | ≥ 8 PE: 92.8 → 97.7% | ≥ 3 PE: 84.7 → 89.4% | ≥ 7 PE: 53.9 → 55.5% |
   | ε = 23%, A∩B ≥ 3 PE | 88.3 → **93.4%** | 86.7 → 91.7% | 15.7 → 16.0% | 18.2 → 18.5% |
   | ε = 23%, punto di lavoro (falsi < 0.1 Hz) | ≥ 3 PE: 88.3 → **93.4%** | ≥ 3 PE: 86.7 → 91.7% | ≥ 2 PE: 35.0 → 36.4% | ≥ 3 PE: 18.2 → 18.5% |

   Errori statistici (bootstrap) 0.1% o meno per la lastra, 0.6-0.8% per le fibre.
18. **Le vicine recuperano solo i muoni persi per geometria.** Con la lastra quasi tutti i persi tagliano uno spigolo:
   col MC ideale l'87% entra in una vicina e ne viene recuperato il 70-80%; con ε = 23% e 3 PE il 76%, recupero 44%.
   Con le fibre i muoni si perdono per **poca luce**, anche passando nel mezzo della tanica: il 55% dei persi (MC ideale,
   5 PE) e l'81% (ε = 23%, 3 PE) non entra in nessuna vicina, e chi ci entra ha bisogno di ~100 mm d'acqua per il 50% di
   efficienza (la lastra di ~20 mm). Recupero delle fibre: 10% (MC ideale, 5 PE), 31% (non scintillanti al loro punto di
   lavoro, 3 PE), 3% (scintillanti al loro punto di lavoro, 7 PE), 0-2% con ε = 23%.
19. **A parita' di falsi** (< 0.1 Hz per tanica) il veto a taniche con la lastra da 1 mm arriva al 98.5% col MC ideale e al
   **93.4% con ε = 23%**; le fibre non scintillanti all'89.4% e al 36%, le scintillanti al 55.5% e al 18.5%. Le vicine
   allargano il vantaggio della lastra: le sue perdite sono di geometria e il veto le recupera, quelle delle fibre sono di
   luce e restano.
20. **Cautele:** fibre con poca statistica (3222 muoni nell'acqua, 72 s di gamma: i loro falsi sotto ~0.02 Hz sono limiti
   e il loro punto di lavoro potrebbe stare piu' in basso); ε = 23% applicato a tutta la luce, anche alla scintillazione
   delle fibre e della lastra; le vicine sono uguali alla nostra e la loro efficienza dipende solo da lunghezza e faccia;
   le taniche in diagonale non ci sono (recupero per difetto).

**Limiti:** una sola guida (caramella con alluminio 90% e velo d'aria); gamma a righe al limite superiore; catture solo
per 1 mm e solo dalla notte; MC ideale. **Prossimo:** la produzione della pila (commit 72bb53a, `pila_muoni_1mm`,
`pila_gamma_1mm`) con questo stesso notebook, quando arriva."""))
C.append(md(r"""## 10. La pila da 1 mm (produzione su Bouchet, arrivata il 15/12/2026)

Utente, 10/12: "produzione massiva muoni e gamma con l'opzione migliore per la pila ma senza bolla d'aria". Configurazione
(`single_estremita`, commit `72bb53a`, scheda `produzione` nei file): lastra di EJ-286 da 1 mm sul fondo, curva 15 mm,
`guida pila` con `ventaglioPila tutto` (`altezzaSPila 28`), strisce incartate di specchio, **specchio speculare al 98% con
velo d'acqua** (`veloSpecchio acqua`: fra specchio e plastica c'e' acqua, non aria), Teflon, PMT H13543, scintillazione
prodotta a 1000 fotoni/MeV (Origine 5) e riscalata come sopra. Stesse sorgenti, stessi rate e stessa esposizione della
caramella (100 anni di muoni, 24 ore di gamma a righe), semi 44 e 45.

**Il confronto con la caramella da 1 mm non e' solo di guida:** cambia anche lo specchio (caramella: alluminio 90% con velo
d'aria; pila: 98% con velo d'acqua). E' il confronto fra le due opzioni come si costruirebbero, non fra le due guide a
parita' di tutto il resto (quello e' in `bilancio_pila.ipynb`, 10/12). Niente catture per la pila (le catture della notte
sono solo per la caramella).

File: `~/Downloads/lastra_pila_{muoni,gamma}_1mm_unito.root` (originali sul cloud in nmv-data/WC/MC_LNGS/)."""))
C.append(code(r'''FILE_PILA = {src: DIR_UNITI + "/lastra_pila_%s_1mm_unito.root" % src for src in ("muoni", "gamma")}
for src, f in FILE_PILA.items():
    sc = scheda(f)
    RAW[("pila", src)] = conta("bouchet_pila_%s_1mm" % src, [(f, 0, "EventID_globale")], src == "muoni", 5)
    T[("pila", src)] = float(RAW[("pila", src)]["gen"]) / float(sc["rate_Hz"].split()[0])
    print("pila %-5s: %s generati = %s, codice %s, semi %s, %d eventi letti" % (
        src, sc["eventi_totali"], "%.1f anni" % (T[("pila", src)] / 86400 / 365.25) if src == "muoni" else "%.1f ore" % (T[("pila", src)] / 3600),
        sc["codice"].split()[0], sc["semi"], len(RAW[("pila", src)]["ev"])))
print("macro della pila:", sc["macro_extra"].replace(";", "  "))


def fotoni_controllo(f, muoni, tag):
    """fotoni al vetro dei PMT (prima della QE), come docker/controlla_lastre.py: muoni -> fotoni per PMT per muone
    nell'acqua (tutti e senza Origine 5); gamma -> eventi scritti e fotoni per 10^6 gamma generati; frazione di Origine 5"""
    cache = CACHE + "/" + tag + "_fotoni.npz"
    if os.path.exists(cache):
        z = np.load(cache)
        return {k: float(z[k]) for k in z.files}
    u = uproot.open(f)
    gen = float(u["Run"]["N_generated"].array(library="np").sum())
    nfot = nfot5 = nw = nw5 = 0
    if muoni:
        e = u["Eventi"].arrays(["EventID_globale", "TrackL_water_mm"], library="np")
        w = np.unique(e["EventID_globale"][e["TrackL_water_mm"] > 0].astype(np.int64))
    for fo in u["Fotoni"].iterate(["EventID_globale", "Origine"], step_size="400 MB", library="np"):
        o5 = fo["Origine"] == 5
        nfot += len(o5); nfot5 += int(o5.sum())
        if muoni:
            ev = fo["EventID_globale"].astype(np.int64)
            i = np.clip(np.searchsorted(w, ev), 0, len(w) - 1); inw = w[i] == ev
            nw += int(inw.sum()); nw5 += int((inw & o5).sum())
    r = dict(gen=gen, nev=float(u["Eventi"].num_entries), nfot=float(nfot), f5=nfot5 / max(nfot, 1))
    if muoni:
        r.update(acqua=len(w) / gen, per_pmt=nw / (2 * len(w)), per_pmt_no5=(nw - nw5) / (2 * len(w)))
    else:
        r.update(ev_1e6=r["nev"] / gen * 1e6, fot_1e6=nfot / gen * 1e6)
    np.savez(cache, **r)
    return r


# riferimenti del Mac (docker/controlla_lastre.py, stesse macro): caramella 1 mm (5/12) e pila 1 mm (10/12)
RIF_MAC = {("caramella", "muoni"): dict(acqua=0.161, per_pmt=153, per_pmt_no5=127, f5=0.17),
           ("caramella", "gamma"): dict(ev_1e6=14190, fot_1e6=102900, f5=0.50),
           ("pila", "muoni"): dict(acqua=0.162, per_pmt=188, per_pmt_no5=162, f5=0.14),
           ("pila", "gamma"): dict(ev_1e6=14803, fot_1e6=120126, f5=0.47)}
COL_CTRL = {"acqua": "muoni nell'acqua / generati", "per_pmt": "fotoni per PMT per muone nell'acqua",
            "per_pmt_no5": "  senza scintillazione della lastra", "ev_1e6": "gamma con fotoni ai PMT per 10⁶",
            "fot_1e6": "fotoni ai PMT per 10⁶ gamma", "f5": "frazione di fotoni di scintillazione (Origine 5)"}
righe = []
for g, fm in (("caramella", DIR_UNITI + "/lastra_%s_1mm_unito.root"), ("pila", DIR_UNITI + "/lastra_pila_%s_1mm_unito.root")):
    for src in ("muoni", "gamma"):
        r = fotoni_controllo(fm % src, src == "muoni", "bouchet_%s%s_1mm" % ("pila_" if g == "pila" else "", src))
        for k, rif in RIF_MAC[(g, src)].items():
            righe.append({"guida": g, "grandezza": COL_CTRL[k], "Bouchet": round(r[k], 3 if k in ("acqua", "f5") else 0),
                          "Mac": rif, "Bouchet / Mac": round(r[k] / rif, 3)})
CTRL_PILA = pd.DataFrame(righe).set_index(["guida", "grandezza"])
CTRL_PILA'''))
C.append(md(r"""### 10a. Pila contro caramella: luce, efficienza e falsi (A∩B)

Stessi strumenti delle sezioni 2-3 (prima soglia con falsi sotto 0.1 / 0.01 / 0.001 Hz, tempo morto = falsi × τ). Le
fibre non scintillanti di oggi restano come riferimento."""))
C.append(code(r'''rng_p = np.random.default_rng(SEME + 10)


def pe_p(raw, keep):
    N = raw["N"]
    if keep >= 1:
        return N[:, 0] + N[:, 1], N[:, 2] + N[:, 3]
    return N[:, 0] + rng_p.binomial(N[:, 1], keep), N[:, 2] + rng_p.binomial(N[:, 3], keep)


CONF_P = {}
for s in S_LASTRA:
    CONF_P["caramella 1 mm, S = %g /MeV" % s] = CONF["lastra 1 mm, S = %g /MeV" % s]
    CONF_P["pila 1 mm, S = %g /MeV" % s] = dict(mu=pe_p(RAW[("pila", "muoni")], s / SCI_PROD), g=pe_p(RAW[("pila", "gamma")], s / SCI_PROD),
                                               Tmu=T[("pila", "muoni")], Tg=T[("pila", "gamma")], spessore=1, S=s, cat={})
CONF_P["fibre non scintillanti"] = CONF["fibre non scintillanti"]

righe = []
for nome, d in CONF_P.items():
    a, b = d["mu"]; m = np.minimum(a, b); c = curva(d).set_index("n")
    r = {"configurazione": nome, "muoni nell'acqua al giorno": round(len(a) / d["Tmu"] * 86400, 2),
         "PE per PMT": round(0.5 * (a.mean() + b.mean()), 1), "mediana PMT meno illuminato": np.median(m)}
    for n in SOGLIE_TAB:
        r["muoni ≥%d [%%]" % n] = round(c["eff"][n], 1)
    for n in SOGLIE_TAB:
        r["falsi ≥%d [Hz]" % n] = ("< %.2g" % c["rate"][n]) if c["zero"][n] else "%.3g" % c["rate"][n]
    righe.append(r)
TAB_P = pd.DataFrame(righe).set_index("configurazione")
TAB_P.to_csv(OUT + "/pila_efficienza_e_falsi_AeB.csv")
TAB_P.T'''))
C.append(code(r'''PL_P = punti(CONF_P)
PL_P.to_csv(OUT + "/pila_punti_di_lavoro_AeB.csv")
PL_P'''))
C.append(md(r"""### 10b. Efficienza sui muoni contro falsi: pila e caramella, MC ideale e ε = 23%

Sopra il MC ideale, sotto lo scenario con la luce dell'acqua dei dati (ogni PE sopravvive col 23%, sezione 7). Una
colonna per S. Etichette = soglia n per la pila; punto vuoto + freccia = prima soglia senza gamma (limite al 68%)."""))
C.append(code(r'''rng_pe = np.random.default_rng(SEME + 17)
th_p = lambda x: rng_pe.binomial(x, EPS)
CONF_P_EPS = {nome: dict(d, mu=tuple(th_p(x) for x in d["mu"]), g=tuple(th_p(x) for x in d["g"]),
                         cat={k: (tuple(th_p(x) for x in p), Tc) for k, (p, Tc) in d["cat"].items()})
              for nome, d in CONF_P.items()}
STILE_P = {"caramella": ("#1f77b4", "o", "candy strips (Al mirror 90%, air film)"),
           "pila": ("#d62728", "s", "stack (mirror 98%, water film)")}

fig, ax = plt.subplots(2, 3, figsize=(19, 12), sharey=True, gridspec_kw={"wspace": 0.05, "hspace": 0.25})
for i, (conf, soglie, et, scen) in enumerate(((CONF_P, SOGLIE, (1, 3, 5, 7, 10, 15, 20, 30), "ideal MC"),
                                             (CONF_P_EPS, SOGLIE[:30], (1, 2, 3, 4, 5, 6, 8), "ε = 23%"))):
    for j, s in enumerate(S_LASTRA):
        for g, (col, mk, lab) in STILE_P.items():
            traccia(ax[i, j], conf["%s 1 mm, S = %g /MeV" % (g, s)], col, mk, lab, "A∩B", soglie, et if g == "pila" else ())
        traccia(ax[i, j], conf["fibre non scintillanti"], "#7f7f7f", "^", "non-scint. fibres of today (H10721)", "A∩B", soglie, ())
        ax[i, j].set(xscale="log", xlim=(5e-6, 300), ylim=(0, 102), xlabel="fake rate, Hall A gamma lines [Hz]",
                     title="S = %g photons/MeV, %s" % (s, scen))
        ax[i, j].grid(alpha=0.3); ax[i, j].legend(fontsize=8.5, loc="lower right")
        for fh in FALSI_HZ:
            ax[i, j].axvline(fh, color="#999999", lw=0.8)
    ax[i, 0].set_ylabel("muon efficiency, A∩B ≥ n PE [%]")
fig.suptitle("EJ-286 plate 1 mm, H13543: stack vs candy strips, 100 years of muons and 24 h of gammas (Bouchet); "
             "top ideal MC, bottom ε = 23% on every PE", fontsize=12)
fig.savefig(OUT + "/pila_efficienza_contro_falsi.png", dpi=110, bbox_inches="tight"); plt.show()

PL_P_EPS = punti(CONF_P_EPS, "A∩B", SOGLIE[:30])
PL_P_EPS.to_csv(OUT + "/pila_punti_di_lavoro_AeB_eps23.csv")
PL_P_EPS'''))
C.append(md(r"""### 10c. Muoni e gamma sulla stessa scala, in Hz (PMT meno illuminato, S = 100)

Come la sezione 5: sopra la caramella, sotto la pila. Istogrammi separati, non impilati."""))
C.append(code(r'''fig, ax = plt.subplots(2, 1, figsize=(13, 9.5), sharex=True, gridspec_kw={"hspace": 0.12})
for a_, g in zip(ax, ("caramella", "pila")):
    disegna(a_, CONF_P["%s 1 mm, S = 100 /MeV" % g], "#e69f00", "#009e73", {"caramella": "candy strips", "pila": "stack"}[g],
            "A∩B", np.arange(-0.5, 200.5, 1))
    a_.set(yscale="log", ylabel="rate per PE [Hz]", ylim=(1e-10, 1e2), title="EJ-286 plate 1 mm, %s, H13543 (scintillation 100 photons/MeV)" % STILE_P[g][2])
    a_.grid(alpha=0.3); a_.legend(fontsize=8.5, loc="upper right")
ax[1].set(xlabel="PE in the less illuminated PMT", xlim=(-1, 200))
fig.savefig(OUT + "/pila_muoni_e_gamma_in_hz.png", dpi=110, bbox_inches="tight"); plt.show()

PL_P_S = punti(CONF_P, "A+B", SOGLIE_S)
PL_P_S.to_csv(OUT + "/pila_punti_di_lavoro_somma.csv")
print("Somma A + B senza condizioni (sezione 6), punti di lavoro:")
PL_P_S'''))
C.append(md(r"""### 10e. Recupero dalle taniche vicine: pila contro caramella

Utente, 15/12: "rifai il recupero dalle vicine per la pila". Lo stesso metodo delle sezioni 8f-8h: quattro taniche uguali
alla nostra, accostate alle due testate e ai due fianchi, 20 mm di plastica fra due acque; per ogni muone perso nella
nostra tanica la probabilita' che una vicina lo veda si prende dall'efficienza contro lunghezza nell'acqua della **sua
stessa** tanica (della pila per la pila, della caramella per la caramella), per tipo di faccia, in bin di 5 mm; con piu'
vicine P = 1 − Π(1 − p_k). Ogni tanica ha lo stesso readout e la stessa soglia. S = 100 fotoni/MeV.

**Casi:** MC ideale con A∩B ≥ 5 PE e al punto di lavoro (prima soglia con falsi dei gamma a righe sotto 0.1 Hz per
tanica); ε = 23% con A∩B ≥ 3 PE, ≥ 5 PE e al punto di lavoro. Barre d'errore: 40 ricampionamenti dei muoni (bootstrap),
solo statistica. Lo scenario ε = 23% usa le estrazioni della sezione 10b: per la caramella i numeri possono scostarsi di
~0.1 punti da quelli della sezione 8h (altra estrazione degli stessi PE).

**Falsi e tempo morto** (utente, 15/12: "metti la rate e tempo morto all'ultima tabella"): falsi = gamma a righe alla
soglia del caso, per tanica; tempo morto = falsi × τ_veto, con τ = 0.2 e 1 ms. Il buio dei PMT non conta: a queste
soglie e' meno di un millesimo dei gamma (sezioni 8c e 8d, stesso PMT per pila e caramella). I muoni veri (~9 al giorno
per tanica, 10⁻⁴ Hz) sono trascurabili. L'efficienza "con le vicine" vuole che tutte e 5 le taniche (la nostra e le 4
vicine) aprano il veto: accanto ai numeri per tanica ci sono quelli delle 5 taniche, che hanno falsi indipendenti e
quindi 5 volte il rate. Nel veto vero le vicine ci sono comunque: il tempo morto del veto intero e' la somma su tutte le
taniche, qualunque sia il recupero."""))
C.append(code(r'''# geometria dei muoni della pila: vertice, direzione, lunghezza nell'acqua, faccia, corde nelle 4 vicine
e = uproot.open(FILE_PILA["muoni"])["Eventi"].arrays(
    ["EventID_globale", "Vtx_X_mm", "Vtx_Y_mm", "Vtx_Z_mm", "Dir_X", "Dir_Y", "Dir_Z", "TrackL_water_mm"], library="np")
i = np.searchsorted(e["EventID_globale"], RAW[("pila", "muoni")]["ev"])
assert np.all(e["EventID_globale"][i] == RAW[("pila", "muoni")]["ev"])
P = np.c_[e["Vtx_X_mm"][i], e["Vtx_Y_mm"][i], e["Vtx_Z_mm"][i]]; D = np.c_[e["Dir_X"][i], e["Dir_Y"][i], e["Dir_Z"][i]]
q0, q1 = entrata_uscita(P, D); fe, fu = faccia(q0, True), faccia(q1, False)
GEO["pila"] = dict(L=e["TrackL_water_mm"][i], testata=(fe == "testata") | (fu == "testata"), fianco=(fe == "fianco") | (fu == "fianco"),
                   Lk=np.column_stack([corda(P, D, c) for c in CENTRI_VICINI]))
for gk, nome in ((1, "caramella"), ("pila", "pila")):
    print("%-9s: %d muoni nell'acqua, %.1f%% passano da una testata, %.1f%% da un fianco, %.1f%% entrano in una vicina" % (
        nome, len(GEO[gk]["L"]), 100 * GEO[gk]["testata"].mean(), 100 * GEO[gk]["fianco"].mean(), 100 * np.mean(GEO[gk]["Lk"].sum(axis=1) > 0)))

READOUT_P = {"caramella 1 mm": ("caramella 1 mm, S = 100 /MeV", 1), "pila 1 mm": ("pila 1 mm, S = 100 /MeV", "pila")}
CASI_P = [("MC ideale", 5), ("MC ideale", "pl"), ("ε = 23%", 3), ("ε = 23%", 5), ("ε = 23%", "pl")]
rngb_p = np.random.default_rng(SEME + 78)
righe, RIS_P = [], {}
for scen, s in CASI_P:
    conf = CONF_P if scen == "MC ideale" else CONF_P_EPS
    for ro, (chiave, gk) in READOUT_P.items():
        d = conf[chiave]; a, b = d["mu"]; c = curva(d)
        soglia = s if s != "pl" else int(c["n"].values[np.nonzero(c["rate"].values < 0.1)[0][0]])
        z = bool(c["zero"].values[soglia - 1]); falsi = c["rate"].values[soglia - 1]
        r = recupero(GEO[gk], a, b, soglia, 5.0)
        boot = [recupero(GEO[gk], a, b, soglia, 5.0, rngb_p.integers(0, len(a), len(a))) for _ in range(40)]
        err = {k: np.std([x[k] for x in boot]) for k in ("eff", "rec", "eff_vic")}
        RIS_P[(scen, s, ro)] = dict(r, soglia=soglia, falsi=falsi, zero=z, err=err)
        persi = (a < soglia) | (b < soglia); Lv = GEO[gk]["Lk"][persi].sum(axis=1)
        lt = "< " if z else ""   # 0 gamma: limite al 68%
        righe.append({"caso": "%s, %s" % (scen, "punto di lavoro (falsi < 0.1 Hz)" if s == "pl" else "A∩B ≥ %d PE" % s),
                      "readout": ro, "soglia A∩B [PE]": soglia, "falsi per tanica [Hz]": lt + "%.3g" % falsi,
                      "tempo morto per tanica, τ = 0.2 / 1 ms [%]": lt + " / ".join("%.2g" % (100 * falsi * t_) for t_ in TAU_S),
                      "falsi delle 5 taniche [Hz]": lt + "%.3g" % (5 * falsi),
                      "tempo morto delle 5 taniche, τ = 0.2 / 1 ms [%]": lt + " / ".join("%.2g" % (100 * 5 * falsi * t_) for t_ in TAU_S),
                      "efficienza nella tanica [%]": "%.1f ± %.1f" % (r["eff"], err["eff"]), "persi [%]": round(r["persi"], 2),
                      "L mediana dei persi nella tanica [mm]": round(float(np.median(GEO[gk]["L"][persi])), 1),
                      "persi che entrano in una vicina [%]": round(r["entra"], 1),
                      "L mediana nelle vicine, se > 0 [mm]": round(float(np.median(Lv[Lv > 0])), 1) if (Lv > 0).any() else np.nan,
                      "recuperati [% dei persi]": "%.0f ± %.0f" % (r["rec"], err["rec"]),
                      "efficienza con le vicine [%]": "%.1f ± %.1f" % (r["eff_vic"], err["eff_vic"])})
REC_P = pd.DataFrame(righe).set_index(["caso", "readout"])
REC_P.to_csv(OUT + "/pila_recupero_vicini.csv")
REC_P'''))
C.append(code(r'''# Figura 1: efficienza nella sola tanica e con le 4 vicine, caramella e pila, nei quattro casi della sezione 8h
COL_P = {"caramella 1 mm": "#1f77b4", "pila 1 mm": "#d62728"}
NOMI_P = {"caramella 1 mm": "candy strips\n(Al 90%, air film)", "pila 1 mm": "stack\n(mirror 98%, water film)"}
# con ε = 23% il punto di lavoro e' ≥ 3 PE per tutti e due: al suo posto il pannello con ≥ 5 PE
PANNELLI_P = [("MC ideale", 5, "ideal MC, A∩B ≥ 5 PE"), ("MC ideale", "pl", "ideal MC, working point (fakes < 0.1 Hz per tank)"),
              ("ε = 23%", "pl", "ε = 23%, working point (fakes < 0.1 Hz per tank)"), ("ε = 23%", 5, "ε = 23%, A∩B ≥ 5 PE")]
fig, ax = plt.subplots(2, 2, figsize=(14, 11), sharey=True, gridspec_kw={"hspace": 0.42, "wspace": 0.05})
for a_, (scen, s, tit) in zip(ax.flat, PANNELLI_P):
    w = 0.38
    for j, ro in enumerate(READOUT_P):
        r = RIS_P[(scen, s, ro)]
        a_.bar(j - w / 2, r["eff"], w, color=COL_P[ro], alpha=0.35, edgecolor=COL_P[ro], lw=1.2, yerr=r["err"]["eff"], capsize=3)
        a_.bar(j + w / 2, r["eff_vic"], w, color=COL_P[ro], edgecolor=COL_P[ro], lw=1.2, yerr=r["err"]["eff_vic"], capsize=3)
        a_.text(j - w / 2, r["eff"] + 1.5, "%.1f" % r["eff"], ha="center", fontsize=9, color="#333333")
        a_.text(j + w / 2, r["eff_vic"] + 1.5, "%.1f" % r["eff_vic"], ha="center", fontsize=9, color="#333333", fontweight="bold")
    a_.set_xticks(range(len(READOUT_P)))
    a_.set_xticklabels(["%s\n≥ %d PE, fakes %s Hz" % (NOMI_P[ro], RIS_P[(scen, s, ro)]["soglia"],
                        ("< %.2g" if RIS_P[(scen, s, ro)]["zero"] else "%.2g") % RIS_P[(scen, s, ro)]["falsi"]) for ro in READOUT_P], fontsize=9)
    a_.set(title="EJ-286 plate 1 mm, " + tit, ylim=(0, 108)); a_.grid(axis="y", alpha=0.3)
ax[0, 0].set_ylabel("muon efficiency [%]"); ax[1, 0].set_ylabel("muon efficiency [%]")
h = [plt.Rectangle((0, 0), 1, 1, facecolor="#777777", alpha=0.35, edgecolor="#777777"), plt.Rectangle((0, 0), 1, 1, facecolor="#777777")]
fig.legend(h, ["this tank only (light bar)", "with the 4 neighbouring tanks (full bar)"], loc="upper center", ncol=2, fontsize=10,
           frameon=False, bbox_to_anchor=(0.5, 0.995))
fig.savefig(OUT + "/pila_recupero_vicini.png", dpi=110, bbox_inches="tight"); plt.show()'''))
C.append(code(r'''# Figura 2: perche' -- efficienza contro lunghezza nella tanica e lunghezza dei persi nelle 4 vicine
fig, ax = plt.subplots(2, 2, figsize=(16, 11), gridspec_kw={"hspace": 0.3, "wspace": 0.15})
for j, (scen, s, tit) in enumerate((("MC ideale", 5, "ideal MC, A∩B ≥ 5 PE"), ("ε = 23%", 3, "ε = 23%, A∩B ≥ 3 PE"))):
    conf = CONF_P if scen == "MC ideale" else CONF_P_EPS
    for ro, (chiave, gk) in READOUT_P.items():
        g = GEO[gk]; a, b = conf[chiave]["mu"]
        ok = (a >= s) & (b >= s); bordi = np.arange(0, 215, 5.0); cc = 0.5 * (bordi[1:] + bordi[:-1])
        nt = np.histogram(g["L"], bordi)[0]; no = np.histogram(g["L"][ok], bordi)[0]
        m = nt >= 20; e_ = no[m] / nt[m]   # solo i bin con almeno 20 muoni
        ax[0, j].errorbar(cc[m], 100 * e_, yerr=100 * np.sqrt(np.maximum(e_ * (1 - e_), 1 / nt[m]) / nt[m]), color=COL_P[ro],
                          marker="o", ms=3.5, lw=1.5, capsize=2, label=NOMI_P[ro].replace("\n", " "))
        Lv = g["Lk"][~ok].sum(axis=1); xs = np.sort(Lv)
        ax[1, j].step(np.r_[0, xs], np.r_[100 * np.mean(Lv == 0), 100 * np.arange(1, len(xs) + 1) / len(xs)], where="post",
                      color=COL_P[ro], lw=2, label="%s: %d lost muons (%.1f%%)" % (NOMI_P[ro].replace("\n", " "), len(Lv), 100 * (~ok).mean()))
    ax[0, j].set(title="Efficiency vs track length in the tank, " + tit, xlabel="track length in water [mm]",
                 ylabel="muon efficiency [%]", xlim=(0, 210), ylim=(0, 102))
    ax[1, j].set(title="Lost muons: track length in the 4 neighbours, " + tit, xlabel="track length in the 4 neighbouring tanks [mm]",
                 ylabel="cumulative fraction of lost muons [%]", xlim=(0, 210), ylim=(0, 101))
    for a_ in ax[:, j]:
        a_.grid(alpha=0.3); a_.legend(fontsize=9, loc="lower right")
fig.suptitle("EJ-286 plate 1 mm, S = 100: stack vs candy strips", fontsize=12)
fig.savefig(OUT + "/pila_recupero_vicini_perche.png", dpi=110, bbox_inches="tight"); plt.show()'''))
C.append(md(r"""### 10f. Conclusioni sul recupero dalle vicine con la pila (15/12/2026)

27. **Stessa geometria dei muoni:** i due campioni (semi diversi) hanno la stessa distribuzione: l'8.9% dei muoni nell'acqua
   passa da una testata, il 19% da un fianco, il 16.3% entra in una tanica vicina.
28. **Col MC ideale le vicine portano tutte e due al ~99%, e la guida non fa differenza.** A∩B ≥ 5 PE: caramella
   95.6 → 99.1%, pila 96.6 → 99.4% (recuperati il 79% e l'83% dei persi). Al punto di lavoro (falsi < 0.1 Hz per tanica:
   ≥ 7 PE la caramella, ≥ 9 la pila): 94.1 → 98.5% contro 94.3 → **98.6%**. Le perdite sono di geometria (spigoli) e
   le vicine le recuperano per tutte e due.
29. **Con ε = 23% la pila resta avanti anche con le vicine.** Al punto di lavoro, che per tutte e due e' A∩B ≥ 3 PE
   (falsi 0.032 Hz la caramella, 0.059 Hz la pila): caramella 88.4 → 93.5%, pila 91.0 → **96.2%**. Il vantaggio passa da
   2.6 a 2.7 punti e l'inefficienza residua del veto scende dal 6.5% al 3.8%. Il motivo: i muoni che la pila perde sono
   piu' "di geometria" (lunghezza mediana nella tanica 21 mm contro 28; entrano in una vicina l'82% contro il 76%) e le
   vicine ne recuperano di piu' (58% contro 44%). Con A∩B ≥ 5 PE: 79.9 → 83.7% contro 85.6 → 90.4%.
30. **Cautele:** le stesse della sezione 8h (vicine uguali alla nostra, efficienza che dipende solo da lunghezza e faccia,
   niente taniche in diagonale: recupero per difetto) e della 10d (guida e specchio cambiano insieme). La caramella con
   ε = 23% qui e' 88.4 → 93.5% invece di 88.3 → 93.4% della sezione 8h: e' un'altra estrazione degli stessi PE.
31. **Tempo morto** (tabella della 10e): trascurabile in tutti i casi. Ai punti di lavoro per tanica al massimo 0.0019%
   con τ = 0.2 ms e 0.0097% con τ = 1 ms (caramella, MC ideale, 0.098 Hz); con ε = 23% la pila fa 0.059 Hz, cioe'
   0.0012% / 0.0059%. Per le 5 taniche del recupero si moltiplica per 5: al punto di lavoro con ε = 23% la pila fa
   0.29 Hz, cioe' 0.0059% / 0.029%. Il caso peggiore e' la pila col MC ideale e A∩B ≥ 5 PE: 0.96 Hz per tanica, 4.8 Hz
   per le 5 taniche, 0.48% con τ = 1 ms."""))
C.append(md(r"""### 10d. Conclusioni sulla pila (15/12/2026)

21. **La produzione torna col Mac** (tabella in cima alla sezione 10): fotoni per PMT per muone nell'acqua 185 (Mac 188),
   senza la scintillazione della lastra 158 (162); gamma con fotoni ai PMT 14733 per 10⁶ (14803), fotoni 118061 per 10⁶
   (120126). Scarti dell'1-2.5%, compatibili con la statistica dei riferimenti del Mac (485 muoni nell'acqua, 10⁶ gamma).
   La caramella, sulla statistica intera, torna col suo riferimento del Mac entro l'1%.
22. **La pila porta il 24% di luce in piu' ai PMT:** coi muoni nell'acqua 55.7 PE per PMT contro 45.0 (S = 100), mediana
   del PMT meno illuminato 51 contro 40 PE. Ma la luce in piu' arriva anche dai gamma: a parita' di soglia i falsi
   crescono (A∩B ≥ 7 PE: 0.215 Hz contro 0.098 Hz) e il punto di lavoro a falsi < 0.1 Hz sale da ≥ 7 a ≥ 9 PE.
23. **A parita' di falsi, col MC ideale il guadagno e' piccolo.** S = 100: 94.3 / 92.0 / 89.8% contro 94.1 / 91.2 / 88.4%
   a falsi < 0.1 / 0.01 / 0.001 Hz (+0.2 / +0.8 / +1.4 punti); S = 0: +0.6 / +1.0 / +1.4; S = 1000: +0.5 / +1.5 / +2.6.
   Col MC ideale i muoni si perdono soprattutto per geometria (spigoli, sezione 8e) e la luce in piu' non li recupera.
24. **Con la luce dell'acqua dei dati (ε = 23%) il guadagno e' di 2-4 punti.** S = 100: 91.0 / 88.4 / 82.3% contro
   88.4 / 84.6 / 79.9% (+2.6 / +3.8 / +2.4); S = 0: +2.7 / 0.0 / +1.1 (soglie intere piccole: i punti saltano);
   S = 1000: +6.6 / +5.5 / +5.9. Li' i muoni si perdono per poca luce, e il 24% in piu' conta.
25. **Sulla somma A + B senza condizioni la pila e' pari:** S = 100, +1.1 / +0.6 / −1.2 punti. Per la lastra conta la
   coincidenza A∩B.
26. **In sintesi:** la pila, con lo specchio al 98% e il velo d'acqua, e' almeno pari alla caramella e conviene quando la
   luce e' poca, cioe' nello scenario realistico (ε = 23%); col MC ideale la differenza e' di pochi decimi fino a 1.4
   punti. **Cautele:** il confronto mescola guida e specchio (98% contro 90%, velo d'acqua contro velo d'aria): non dice
   quale dei due pesa di piu'; lo specchio speculare al 98% e un velo d'acqua sottile sono ipotesi costruttive da
   verificare; per la pila mancano le catture (per la caramella sono ≤ 10⁻³ Hz); il buio dei PMT nella coincidenza e'
   trascurabile (sezione 8c, stesso PMT). Il recupero dalle taniche vicine e' nella sezione 10e."""))
C.append(md(r'''### 10g. Sovrapposizioni con la pila: singoli PMT e somma

Utente, 16/12: "non mi hai mostrato i plot sovrapposizione con la pila". Le figure delle sezioni 8 e 8b, con la caramella
da 1 mm sopra e la pila da 1 mm sotto, S = 100: spettro in PE del PMT A, del PMT B e della somma A + B, prima senza
condizioni e poi con A ≥ 5 e B ≥ 5 PE. Componenti: muoni AGATA (arancio, tutti quelli che danno almeno un PE), gamma a
righe (verde), buio dei PMT (blu, modello del LNGS × 6.4 per l'area dell'H13543; con la condizione, le coincidenze
casuali gamma + buio), totale (nero). I gamma di cattura del ferro (marrone, non nel totale) ci sono solo per la
caramella: per la pila non sono ancora stati prodotti.'''))
C.append(code(r'''RAW[("pila", "muoni con luce")] = conta("bouchet_pila_muoni_1mm_con_luce", [(FILE_PILA["muoni"], 0, "EventID_globale")], False, 5)
dp = CONF_P["pila 1 mm, S = %g /MeV" % S_SOVR]   # gamma: le stesse estrazioni delle tabelle della sezione 10
SOVR["pila"] = dict(mu=pe_p(RAW[("pila", "muoni con luce")], S_SOVR / SCI_PROD), Tmu=T[("pila", "muoni")], g=dp["g"], Tg=dp["Tg"])
if ("pila", 1) in NEU:
    SOVR["pila"]["neu"] = NEU[("pila", 1)]   # neutroni (sezione 7b)
print("pila: muoni con almeno un PE %d" % len(RAW[("pila", "muoni con luce")]["ev"]))
RIGHE_P = [(1, "candy strips"), ("pila", "stack")]
for soglia, suff in ((None, ""), (5, "_AeB_5pe")):
    cond = "no condition on the other PMT" if soglia is None else "both PMTs ≥ %d PE" % soglia
    fig, ax = plt.subplots(2, 2, figsize=(16, 11), sharex=True, sharey=True, gridspec_kw={"hspace": 0.12, "wspace": 0.04})
    for i, (k, lab) in enumerate(RIGHE_P):
        for j, v in enumerate(("A", "B")):
            pannello(ax[i, j], k, v, soglia)
            ax[i, j].set_title("plate 1 mm, %s, %s, %s" % (lab, NOMI_PMT[v], cond), fontsize=11)
        ax[i, 0].set_ylabel("rate per PE [Hz]")
    for j, v in enumerate(("A", "B")):
        ax[1, j].set_xlabel("PE in %s" % NOMI_PMT[v])
    fig.suptitle("Ideal MC, EJ-286 plate 1 mm on the bottom, H13543, scintillation %g photons/MeV: candy strips (Al mirror 90%%, "
                 "air film) vs stack (mirror 98%%, water film)" % S_SOVR, fontsize=11)
    fig.savefig(OUT + "/pila_sovrapposizione_singoli_pmt%s.png" % suff, dpi=110, bbox_inches="tight"); plt.show()
    fig, ax = plt.subplots(2, 1, figsize=(13, 11), sharex=True, sharey=True, gridspec_kw={"hspace": 0.12})
    for i, (k, lab) in enumerate(RIGHE_P):
        pannello(ax[i], k, "A+B", soglia)
        ax[i].set(title="plate 1 mm, %s, sum A + B, %s" % (lab, "no condition on each PMT" if soglia is None else cond),
                  ylabel="rate per PE [Hz]")
    ax[1].set_xlabel("PE of A + PE of B")
    fig.suptitle("Ideal MC, EJ-286 plate 1 mm, H13543, scintillation %g photons/MeV: candy strips vs stack" % S_SOVR, fontsize=11)
    fig.savefig(OUT + "/pila_sovrapposizione_somma%s.png" % suff, dpi=110, bbox_inches="tight"); plt.show()

# rate sopra alcune soglie e dove i muoni superano i gamma a righe, senza condizioni e con A e B >= 5 PE
righe = []
for k, lab in RIGHE_P:
    d = SOVR[k]
    for soglia in (None, 5):
        sm = np.ones(len(d["mu"][0]), bool) if soglia is None else (d["mu"][0] >= soglia) & (d["mu"][1] >= soglia)
        sg = np.ones(len(d["g"][0]), bool) if soglia is None else (d["g"][0] >= soglia) & (d["g"][1] >= soglia)
        for v, f in VARS.items():
            xm, xg = f(d["mu"])[sm], f(d["g"])[sg]
            rm, rg = spettro(xm, d["Tmu"]), spettro(xg, d["Tg"])
            kk = np.nonzero((rm > rg) & (BORDI[:-1] >= 1))[0]
            r = {"guida": {"candy strips": "caramella", "stack": "pila"}[lab], "condizione": "nessuna" if soglia is None else "A e B ≥ 5 PE",
                 "spettro": v, "gamma ≥ 1 PE [Hz]": "%.3g" % ((xg >= 1).sum() / d["Tg"]),
                 "muoni > gamma da [PE]": "%.0f" % BORDI[kk[0]] if len(kk) else "-"}
            for n in (10, 20, 50):
                kg = int((xg >= n).sum())
                r["gamma ≥%d [Hz]" % n] = "%.3g" % (kg / d["Tg"]) if kg else "< %.2g" % (1.14 / d["Tg"])
                r["muoni ≥%d [Hz]" % n] = "%.2g" % ((xm >= n).sum() / d["Tmu"])
            righe.append(r)
SOV_P = pd.DataFrame(righe).set_index(["condizione", "spettro", "guida"]).sort_index()
SOV_P.to_csv(OUT + "/pila_sovrapposizione_rate_sopra_soglia.csv")
SOV_P'''))
C.append(md(r"""### 10h. Conclusioni sulle sovrapposizioni della pila (16/12/2026)

32. **Stesse forme della caramella, spostate verso l'alto** (sezione 10g; figure `pila_sovrapposizione_singoli_pmt.png`,
   `pila_sovrapposizione_somma.png` e le due `_AeB_5pe`). Muoni: mediana 56 contro 45 PE sul singolo PMT, 113 contro 91 PE
   sulla somma. Gamma a righe: 91.9 contro 80.6 Hz con almeno 1 PE su un PMT, 132 contro 120 Hz sulla somma, e la coda va
   piu' lontano (A ≥ 50 PE: 0.0039 contro 0.0014 Hz; sulla somma i gamma arrivano a ~170 PE contro ~130).
33. **Senza condizioni i gamma coprono i muoni fino a ~130 PE**, sul singolo PMT e sulla somma, come con la caramella; il
   buio dei PMT (× 6.4 per l'area) pesa allo stesso modo sotto ~3 PE.
34. **Con A e B ≥ 5 PE** la pila tiene 8.6 muoni al giorno (caramella 8.5) ma il doppio dei gamma, 0.96 contro 0.47 Hz: la
   luce in piu' accende piu' spesso anche il secondo PMT nei gamma. E' lo stesso motivo per cui il suo punto di lavoro a
   falsi < 0.1 Hz sta a 9 PE invece di 7 (punto 22). Le coincidenze casuali gamma + buio restano trascurabili (9·10⁻⁶ Hz).
   Anche con la pila a separare i muoni e' la soglia sul PMT meno illuminato, non la somma."""))
C.append(md(r'''## 11. Neutroni contro gamma a righe

Rate dei neutroni di Sala A (sezione 7b, somma delle quattro sorgenti) contro i gamma a righe, alle soglie A∩B ≥ n e ai
punti di lavoro a falsi < 0.1 / 0.01 / 0.001 Hz (sezioni 3 e 10a), MC ideale; poi con ε = 23% (ogni PE dei neutroni
sopravvive col 23%, come per i gamma). S = 100.'''))
C.append(code(r'''rng_ne = np.random.default_rng(SEME + 91)
CONFRONTO_N = {("caramella", 1): (CONF["lastra 1 mm, S = 100 /MeV"], CONF_EPS["lastra 1 mm, S = 100 /MeV"], "caramella 1 mm"),
               ("caramella", 2): (CONF["lastra 2 mm, S = 100 /MeV"], CONF_EPS["lastra 2 mm, S = 100 /MeV"], "caramella 2 mm"),
               ("pila", 1): (CONF_P["pila 1 mm, S = 100 /MeV"], CONF_P_EPS["pila 1 mm, S = 100 /MeV"], "pila 1 mm")}
righe = []
for k, (dg, dge, nome) in CONFRONTO_N.items():
    if k not in NEU:
        continue
    nn = NEU[k]; mn = np.minimum(nn["a"], nn["b"])
    ae, be = rng_ne.binomial(nn["a"], EPS), rng_ne.binomial(nn["b"], EPS); mne = np.minimum(ae, be)
    cg, cge = curva(dg), curva(dge)
    n_pl = {fh: int(cg["n"].values[np.nonzero(cg["rate"].values < fh)[0][0]]) for fh in FALSI_HZ}
    n_ple = {fh: int(cge["n"].values[np.nonzero(cge["rate"].values < fh)[0][0]]) for fh in FALSI_HZ[:2]}
    for scen, m_, c_, soglie in (("MC ideale", mn, cg, [1, 3, 5] + [n_pl[fh] for fh in FALSI_HZ]),
                                 ("ε = 23%", mne, cge, [1, 2, 3, 5] + [n_ple[fh] for fh in FALSI_HZ[:2]])):
        for n in dict.fromkeys(soglie):
            rn = nn["w"][m_ >= n].sum(); rg = c_["rate"].values[n - 1]; zg = bool(c_["zero"].values[n - 1])
            pl = [("< %g Hz" % fh) for fh, v in (n_pl if scen == "MC ideale" else n_ple).items() if v == n]
            righe.append({"configurazione": nome, "scenario": scen, "A∩B ≥ n [PE]": n, "punto di lavoro": ", ".join(pl) or "",
                          "neutroni [Hz]": "%.2g" % rn if rn > 0 else "0",
                          "gamma a righe [Hz]": ("< %.2g" % rg) if zg else "%.3g" % rg,
                          "neutroni / gamma [%]": "%.2g" % (100 * rn / rg) if (rn > 0 and not zg) else "-"})
NEU_CONF = pd.DataFrame(righe).set_index(["configurazione", "scenario", "A∩B ≥ n [PE]"])
NEU_CONF.to_csv(OUT + "/neutroni_contro_gamma.csv")
NEU_CONF'''))
C.append(md(r"""### 11a. Conclusioni sui neutroni (17/12/2026)

35. **Quanti sono.** Con la lastra i neutroni di Sala A danno ~44 eventi al giorno con almeno un PE (caramella 1 mm 43.7,
   pila 45.8, caramella 2 mm 42.9; il WC di oggi con le fibre ne dava ~41): 7 dai termici, 24 dagli epitermici, 13 dai
   veloci, 0.01 dai neutroni dei muoni. Quasi tutti sono catture: tutti gli eventi dei termici e il 99.7% di quelli degli
   epitermici arrivano decine o centinaia di µs dopo l'ingresso del neutrone (veloci: due terzi ritardati, il resto subito).
36. **Contro i gamma a righe sono trascurabili ovunque.** Sul singolo PMT 4·10⁻⁴ Hz contro 81-92 Hz di gamma (sei ordini
   di grandezza sotto il totale nelle sovrapposizioni); in coincidenza A∩B ≥ 1 PE 3·10⁻⁴ Hz contro 42-52 Hz. Ai punti di
   lavoro restano sotto lo 0.01% dei falsi: caramella 1 mm 1.8·10⁻⁶ Hz a ≥ 7 PE (0.002% di 0.098 Hz), pila 1.7·10⁻⁶ Hz a
   ≥ 9 PE; con ε = 23% a ≥ 3 PE 5.5·10⁻⁷ Hz (caramella) e 1.2·10⁻⁶ Hz (pila). Punti di lavoro ed efficienze non cambiano.
37. **Limiti:** il flusso e' quello di Belli 1989 (veloci con spettro piatto: ipotesi), la scatola delle sorgenti e' quella
   della sala con i pannelli ma senza pannelli (WC da solo, come le produzioni di Bouchet); un anno per sorgente: le code
   oltre ~10 PE in coincidenza hanno pochi eventi, ma stanno comunque 4-5 ordini di grandezza sotto i gamma."""))
C.append(md(r'''## 12. Neutroni con la lastra e i pannelli di Yale (come al LNGS)

Utente, 17/12: "perche' non inserisci sia WC che i pannelli anche nei neutroni, la fisica a LNGS e' la stessa per entrambe
le tecnologie". Geometria nuova `single_estremita_pan3` (`sim.cc`: la stessa classe di `single_pan3` con la lastra al posto
delle fibre, cioe' `SingleModuleDetector(true, true)`): WC con la lastra sopra i tre pannelli di Yale nella posizione
misurata al LNGS. Pannelli senza ottica, come nel passo B dei neutroni: solo energia depositata, elettrone-equivalente
(Birks sui rinculi). Stesse sorgenti e stessa statistica della sezione 7b, caramella 1 mm e pila 1 mm
(`mc_neutroni_lastra.sh 8 "caramella_1mm_pan3 pila_1mm_pan3"`); eventi divisi nel tempo (gruppi separati da piu' di 2 µs).

- **WC:** A∩B ≥ n PE come prima (S = 100, MC ideale), da confrontare col WC da solo (sezione 7b).
- **Pannelli:** energia per pannello; soglia del trigger ~1.8 MeV (soglie dei SiPM al LNGS 1.75-1.85 MeV); finestra
  dell'eccesso 4.5-7.5 MeV con un pannello solo sopra soglia, come nel passo B (1.4 / 1.6 / 1.4 al giorno per pannello,
  col WC a fibre).
- **Coincidenze WC + pannelli** nello stesso gruppo: il fondo del veto integrato dovuto ai neutroni.'''))
C.append(code(r'''SOGLIA_PAN_MEV = 1.8
FIN_ECC_MEV = (4.5, 7.5)
PAN_NOMI = ("top", "mid", "bot")
rng_np = np.random.default_rng(SEME + 95)
NEUP = {}
for conf in ("caramella_1mm_pan3", "pila_1mm_pan3"):
    blocchi = []
    for src, rate in RATE_NEU_HZ.items():
        fs = sorted(glob.glob(DIR_NEU + "/%s_%s_divisi/pezzo_*.root" % (conf, src)))
        if not fs:
            continue
        raw = conta("neu_%s_%s" % (conf, src), [(f, k * 10**9, "EventID") for k, f in enumerate(fs)], False, 5)
        ev, E, gen = [], [], 0
        for k, f in enumerate(fs):
            u = uproot.open(f)
            gen += int(u["Run"]["N_generated"].array(library="np").sum())
            e = u["Eventi"].arrays(["EventID"] + ["Edep_panel_%s_MeV" % q for q in PAN_NOMI], library="np")
            ev.append(e["EventID"].astype(np.int64) + k * 10**9)
            E.append(np.column_stack([e["Edep_panel_%s_MeV" % q] for q in PAN_NOMI]))
        ev = np.concatenate(ev); E = np.concatenate(E)
        Tn = gen / NSUB_NEU / rate
        N = np.zeros((len(ev), 4), np.int64)
        i = np.searchsorted(raw["ev"], ev); ok = (i < len(raw["ev"])) & (raw["ev"][np.minimum(i, len(raw["ev"]) - 1)] == ev)
        N[ok] = raw["N"][i[ok]]
        a = N[:, 0] + rng_np.binomial(N[:, 1], 0.1); b = N[:, 2] + rng_np.binomial(N[:, 3], 0.1)
        blocchi.append(dict(src=src, a=a, b=b, E=E, w=np.full(len(ev), 1 / Tn), T=Tn, wc_tutti=int(ok.sum()), wc_raw=len(raw["ev"])))
    NEUP[conf] = blocchi
    print("%s: %s" % (conf, ", ".join("%s %.2f anni, %d gruppi (WC con PE trovati %d su %d)" % (
        b_["src"], b_["T"] / 86400 / 365.25, len(b_["a"]), b_["wc_tutti"], b_["wc_raw"]) for b_ in blocchi)))

GIORNO = 86400.0
righe = []
for conf, blocchi in NEUP.items():
    a = np.concatenate([q["a"] for q in blocchi]); b = np.concatenate([q["b"] for q in blocchi])
    E = np.concatenate([q["E"] for q in blocchi]); w = np.concatenate([q["w"] for q in blocchi]) * GIORNO
    m = np.minimum(a, b); sopra = E >= SOGLIA_PAN_MEV; npan = sopra.sum(axis=1)
    guida, tt = ("caramella", 1) if conf.startswith("caramella") else ("pila", 1)
    r = {"configurazione": conf.replace("_pan3", " + pannelli")}
    for n in (1, 3, 5):
        r["WC A∩B ≥ %d PE [/giorno]" % n] = round(w[m >= n].sum(), 3)
        nn = NEU[(guida, tt)]
        r["WC da solo (sez. 7b) A∩B ≥ %d PE [/giorno]" % n] = round(nn["w"][np.minimum(nn["a"], nn["b"]) >= n].sum() * GIORNO, 3)
    for j, q in enumerate(PAN_NOMI):
        r["pannello %s ≥ %.1f MeV [/giorno]" % (q, SOGLIA_PAN_MEV)] = round(w[sopra[:, j]].sum(), 2)
    for j, q in enumerate(PAN_NOMI):
        sel = (E[:, j] >= FIN_ECC_MEV[0]) & (E[:, j] < FIN_ECC_MEV[1]) & (npan == 1)
        r["%s in %.1f-%.1f MeV, solo [/giorno]" % (q, *FIN_ECC_MEV)] = round(w[sel].sum(), 2)
    r["tre pannelli ≥ soglia [/giorno]"] = round(w[npan == 3].sum(), 4)
    for n in (1, 3, 5):
        r["WC A∩B ≥ %d e un pannello ≥ soglia [/giorno]" % n] = round(w[(m >= n) & (npan >= 1)].sum(), 4)
    r["WC A∩B ≥ 3 e tre pannelli [/giorno]"] = round(w[(m >= 3) & (npan == 3)].sum(), 5)
    r["pannelli ≥ soglia con WC ≥ 1 PE in A o B [%]"] = round(100 * w[(npan >= 1) & ((a + b) >= 1)].sum() / w[npan >= 1].sum(), 2)
    righe.append(r)
NEUP_TAB = pd.DataFrame(righe).set_index("configurazione")
NEUP_TAB.to_csv(OUT + "/neutroni_lastra_e_pannelli.csv")

# spettri dei pannelli (energia elettrone-equivalente), caramella; in coincidenza col WC (A∩B >= 1 PE)
eb_ = np.arange(0, 12.01, 0.25); ec_ = 0.5 * (eb_[1:] + eb_[:-1])
fig, ax = plt.subplots(1, 3, figsize=(19, 5.8), sharey=True, gridspec_kw={"wspace": 0.05})
for conf, col in (("caramella_1mm_pan3", "#1f77b4"), ("pila_1mm_pan3", "#d62728")):
    blocchi = NEUP[conf]
    a = np.concatenate([q["a"] for q in blocchi]); b = np.concatenate([q["b"] for q in blocchi])
    E = np.concatenate([q["E"] for q in blocchi]); w = np.concatenate([q["w"] for q in blocchi]) * GIORNO
    m = np.minimum(a, b)
    for j, q in enumerate(PAN_NOMI):
        h = np.histogram(E[:, j], eb_, weights=w)[0] / np.diff(eb_)
        hc = np.histogram(E[:, j][m >= 1], eb_, weights=w[m >= 1])[0] / np.diff(eb_)
        lab = {"caramella_1mm_pan3": "candy strips", "pila_1mm_pan3": "stack"}[conf]
        ax[j].stairs(np.where(h > 0, h, np.nan), eb_, color=col, lw=1.8, label="%s: all neutron events" % lab)
        ax[j].stairs(np.where(hc > 0, hc, np.nan), eb_, color=col, lw=1.2, alpha=0.6,
                     label="%s: with WC A∩B ≥ 1 PE" % lab)
for j, q in enumerate(PAN_NOMI):
    ax[j].axvline(SOGLIA_PAN_MEV, color="#555555", lw=1, ls=":")
    ax[j].axvspan(*FIN_ECC_MEV, color="#fff3c4", lw=0, zorder=0)
    ax[j].set(yscale="log", xlabel="energy in the %s panel [MeV, electron equivalent]" % q, title="%s panel" % q, xlim=(0, 12))
    ax[j].grid(alpha=0.3); ax[j].legend(fontsize=8.5, loc="upper right")
ax[0].set_ylabel("events per day per MeV")
fig.suptitle("Hall A neutrons, WC with EJ-286 plate 1 mm above the three Yale panels (LNGS mounting), panel optics off; "
             "dotted: trigger threshold ~1.8 MeV, yellow: excess window 4.5-7.5 MeV", fontsize=11)
fig.savefig(OUT + "/neutroni_lastra_e_pannelli_spettri.png", dpi=110, bbox_inches="tight"); plt.show()
NEUP_TAB.T'''))
C.append(md(r'''### 12b. Sovrapposizioni coi neutroni simulati con i pannelli

Utente, 17/12: "mostrami le sovrapposizioni con i neutroni e i pannelli". Le figure della sezione 10g (caramella 1 mm
sopra, pila 1 mm sotto; S = 100, MC ideale), con la componente dei neutroni presa dalla simulazione col WC sopra i tre
pannelli di Yale (sezione 12) al posto di quella col WC da solo. Muoni, gamma a righe e buio restano quelli del WC da
solo: per le lastre non ci sono produzioni di muoni e gamma con i pannelli.'''))
C.append(code(r'''def neutroni_pan3(conf):
    bl = NEUP[conf]
    return dict(a=np.concatenate([q["a"] for q in bl]), b=np.concatenate([q["b"] for q in bl]),
                w=np.concatenate([q["w"] for q in bl]))


SOVR["caramella_pan3"] = dict(SOVR[1], neu=neutroni_pan3("caramella_1mm_pan3"), nome_neu="Hall A neutrons, WC above the 3 panels")
SOVR["pila_pan3"] = dict(SOVR["pila"], neu=neutroni_pan3("pila_1mm_pan3"), nome_neu="Hall A neutrons, WC above the 3 panels")
RIGHE_P3 = [("caramella_pan3", "candy strips"), ("pila_pan3", "stack")]
for soglia, suff in ((None, ""), (5, "_AeB_5pe")):
    cond = "no condition on the other PMT" if soglia is None else "both PMTs ≥ %d PE" % soglia
    fig, ax = plt.subplots(2, 2, figsize=(16, 11), sharex=True, sharey=True, gridspec_kw={"hspace": 0.12, "wspace": 0.04})
    for i, (k, lab) in enumerate(RIGHE_P3):
        for j, v in enumerate(("A", "B")):
            pannello(ax[i, j], k, v, soglia)
            ax[i, j].set_title("plate 1 mm, %s, %s, %s" % (lab, NOMI_PMT[v], cond), fontsize=11)
        ax[i, 0].set_ylabel("rate per PE [Hz]")
    for j, v in enumerate(("A", "B")):
        ax[1, j].set_xlabel("PE in %s" % NOMI_PMT[v])
    fig.suptitle("Ideal MC, EJ-286 plate 1 mm, H13543, S = %g photons/MeV; neutrons simulated with the WC above the three "
                 "Yale panels (LNGS mounting)" % S_SOVR, fontsize=11)
    fig.savefig(OUT + "/neutroni_pannelli_sovrapposizione_singoli_pmt%s.png" % suff, dpi=110, bbox_inches="tight"); plt.show()
    fig, ax = plt.subplots(2, 1, figsize=(13, 11), sharex=True, sharey=True, gridspec_kw={"hspace": 0.12})
    for i, (k, lab) in enumerate(RIGHE_P3):
        pannello(ax[i], k, "A+B", soglia)
        ax[i].set(title="plate 1 mm, %s, sum A + B, %s" % (lab, "no condition on each PMT" if soglia is None else cond),
                  ylabel="rate per PE [Hz]")
    ax[1].set_xlabel("PE of A + PE of B")
    fig.suptitle("Ideal MC, EJ-286 plate 1 mm, H13543, S = %g photons/MeV; neutrons with the three Yale panels" % S_SOVR, fontsize=11)
    fig.savefig(OUT + "/neutroni_pannelli_sovrapposizione_somma%s.png" % suff, dpi=110, bbox_inches="tight"); plt.show()'''))
C.append(md(r'''### 12c. Sovrapposizioni dei pannelli col MC del LNGS

Utente, 17/12: "si, fai le sovrapposizioni dei pannelli col MC del LNGS". Spettro dell'energia in ogni pannello (top,
mid, bot), solo MC, con le componenti del fondo dei pannelli:
- **gamma della sala** (MC del LNGS `gamma_6h_s7000`, 6 ore, × 1.9 come nelle analisi dei pannelli del 03/12);
- **muoni** AGATA (MC del LNGS `muoni_agata_1anno`, 1 anno);
- **gamma di cattura delle pareti** (passo A: calcestruzzo del LNGS, lamiere d'acciaio, banco d'alluminio; normalizzazione
  assoluta dal flusso termico della sala, come nel passo B);
- **neutroni** nell'apparato, dalla simulazione della sezione 12 (WC con la caramella da 1 mm sopra i pannelli; energia
  equivalente agli elettroni).
Il MC del LNGS ha il WC a fibre: per i pannelli il readout del WC non conta (sezione 12, punto 38). Risposta dei pannelli
come nel passo B: ogni deposito sopra 0.5 MeV diventa una gaussiana in p.e. (scala 42.6 / 52.1 / 52.7 p.e./MeV,
σ² = 0.10 μ + (r μ)², r = 0.115 / 0.099 / 0.096), riportata in MeV. Sopra tutti gli eventi; sotto un pannello solo sopra
la sua soglia (gli altri due sotto), come per l'eccesso. Riga punteggiata: soglia del trigger; fascia gialla: finestra
dell'eccesso 4.5-7.5 MeV. Niente dati.'''))
C.append(code(r'''from scipy.special import ndtr
PROD_LNGS = QUI.replace("Analysis_lastra", "data/produzione_hallA")
DEV_LNGS = QUI.replace("Analysis_lastra", "Analysis_LNGS_dev")
GAMMA_LNGS, T_GAMMA_LNGS, FLUSSO_GAMMA = PROD_LNGS + "/gamma_6h_s7000", 6 * 3600.0, 1.9
MUONI_LNGS, RATE_MU_LNGS = PROD_LNGS + "/muoni_agata_1anno/muoni_1anno_s7000", 0.001379
K_PAN, F_PAN, R_PAN = (42.6, 52.1, 52.7), 0.10, (0.115, 0.099, 0.096)          # passo B
SOGLIA_PAN = (813 / 10.62 / 42.6, 1082 / 11.84 / 52.1, 1082 / 11.10 / 52.7)    # soglie dei SiPM in MeV (passo B)
EBP = np.arange(0.0, 15.01, 0.2)


def verita_pan(cartella, tag):
    # energia per pannello (top, mid, bot) di ogni evento e numero di generati; cache in CACHE
    cache = CACHE + "/lngs_" + tag + ".npz"
    if os.path.exists(cache):
        z = np.load(cache); return z["E"], int(z["n"])
    E, n = [], 0
    for f in sorted(glob.glob(cartella + "/pezzo_*.root")):
        u = uproot.open(f)
        e = u["Eventi"].arrays(["Edep_panel_%s_MeV" % q for q in PAN_NOMI], library="np")
        E.append(np.column_stack([e["Edep_panel_%s_MeV" % q] for q in PAN_NOMI]))
        n += int(u["Run"]["N_generated"].array(library="np").sum())
    E = np.concatenate(E); np.savez(cache, E=E, n=n)
    return E, n


def risposta_pan(x, j, w):
    # spettro atteso (Hz per MeV, bin EBP) dei depositi x [MeV] del pannello j con pesi w [Hz]
    m = x > 0.5; x, w = x[m], np.broadcast_to(w, m.shape)[m]
    mu = K_PAN[j] * x; sg = np.sqrt(F_PAN * mu + (R_PAN[j] * mu) ** 2)
    out = np.zeros(len(EBP) - 1)
    for i0 in range(0, len(mu), 100000):
        P = ndtr((K_PAN[j] * EBP[None, :] - mu[i0:i0 + 100000, None]) / sg[i0:i0 + 100000, None])
        out += ((P[:, 1:] - P[:, :-1]) * w[i0:i0 + 100000, None]).sum(0)
    return out / np.diff(EBP)


def solo_pan(E, j):
    return np.all([E[:, d] < SOGLIA_PAN[d] for d in range(3) if d != j], axis=0)


EG_, NG_ = verita_pan(GAMMA_LNGS, "gamma_6h"); EM_, NM_ = verita_pan(MUONI_LNGS, "muoni_1anno")
INFO_CAP = json.load(open(DEV_LNGS + "/neutroni/catture_capgam.json"))
PARETI = {"concrete": ("catture_calcestruzzo_lngs", INFO_CAP["calcestruzzo_lngs"]["J_su_phi_sopra_1MeV"]["parete"]),
          "steel": ("catture_acciaio", INFO_CAP["acciaio"]["J_su_phi_sopra_1MeV"]["0.5 cm"]),
          "Al bench": ("catture_inox", INFO_CAP["alluminio"]["J_su_phi_sopra_1MeV"]["0.8 cm"] * 0.15
                       * INFO_CAP["alluminio"]["frazione_J_sopra_4MeV"] / INFO_CAP["inox"]["frazione_J_sopra_4MeV"])}
EP_ = {k: verita_pan(PROD_LNGS + "/" + c, "pareti_" + c) + (J * 1.08e-6 * 73600.0,) for k, (c, J) in PARETI.items()}
bln = NEUP["caramella_1mm_pan3"]
EN_ = np.concatenate([q["E"] for q in bln]); WN_ = np.concatenate([q["w"] for q in bln])
print("gamma della sala %.0f h (x %.1f), muoni %.0f giorni, pareti %s, neutroni %d gruppi" % (
    T_GAMMA_LNGS / 3600, FLUSSO_GAMMA, NM_ / RATE_MU_LNGS / 86400, ", ".join("%s %d" % (k, v[1]) for k, v in EP_.items()), len(EN_)))

COMP = {}   # (pannello, solo?) -> componenti in Hz/MeV
for j in range(3):
    for so in (False, True):
        sg_ = solo_pan(EG_, j) if so else slice(None); sm_ = solo_pan(EM_, j) if so else slice(None)
        sn_ = solo_pan(EN_, j) if so else slice(None)
        c = {"γ": risposta_pan(EG_[sg_, j], j, FLUSSO_GAMMA / T_GAMMA_LNGS),
             "μ": risposta_pan(EM_[sm_, j], j, RATE_MU_LNGS / NM_),
             "n": risposta_pan(EN_[sn_, j], j, WN_[sn_]),
             "pareti": sum(risposta_pan(E[solo_pan(E, j) if so else slice(None), j], j, R / n) for E, n, R in EP_.values())}
        COMP[(j, so)] = c

ce = 0.5 * (EBP[1:] + EBP[:-1])
fig, ax = plt.subplots(2, 3, figsize=(20, 11), sharex=True, sharey="row", gridspec_kw={"hspace": 0.15, "wspace": 0.04})
STILI_P = {"γ": ("#2ca02c", True, "Hall A gammas (LNGS MC, × 1.9)"), "μ": ("#ff7f0e", True, "AGATA muons (LNGS MC)"),
           "pareti": ("#8c564b", False, "wall capture gammas (step A)"), "n": ("#e377c2", False, "neutrons in the setup (WC with plate)")}
for i, so in enumerate((False, True)):
    for j, q in enumerate(PAN_NOMI):
        a_ = ax[i, j]; c = COMP[(j, so)]; tot = sum(c.values())
        a_.stairs(np.where(tot > 0, tot, np.nan), EBP, color="black", lw=2.6, label="total MC", zorder=1)
        for k, (col, riempi, lab) in STILI_P.items():
            r = c[k]
            a_.stairs(np.where(r > 0, r, np.nan), EBP, color=col, lw=1.8 if riempi else 2.0,
                      label="%s: %.2g /day above threshold" % (lab, (r * np.diff(EBP))[EBP[:-1] >= SOGLIA_PAN[j]].sum() * 86400), zorder=3)
            if riempi:
                a_.fill_between(EBP, np.append(np.where(r > 0, r, 1e-30), 1e-30), step="post", color=col, alpha=0.3, lw=0, zorder=2)
        a_.axvline(SOGLIA_PAN[j], color="#555555", lw=1, ls=":")
        a_.axvspan(*FIN_ECC_MEV, color="#fff3c4", lw=0, zorder=0)
        a_.set(yscale="log", ylim=(1e-8, 1e2), xlim=(0, 15),
               title="%s panel, %s" % (q, "all events" if not so else "only this panel above threshold"))
        a_.grid(alpha=0.3); a_.legend(fontsize=7.8, loc="upper right")
    ax[i, 0].set_ylabel("rate per MeV [Hz]")
for j, q in enumerate(PAN_NOMI):
    ax[1, j].set_xlabel("energy in the %s panel [MeV], with the panel response" % q)
fig.suptitle("Yale panels at LNGS, MC only: Hall A gammas and muons from the LNGS MC, wall captures (step A), neutrons "
             "simulated with the WC and the 1 mm plate", fontsize=11)
fig.savefig(OUT + "/pannelli_sovrapposizione_mc_lngs.png", dpi=110, bbox_inches="tight"); plt.show()

righe = []
for j, q in enumerate(PAN_NOMI):
    for so in (False, True):
        c = COMP[(j, so)]; bw = np.diff(EBP)
        r = {"pannello": q, "eventi": "un pannello solo" if so else "tutti"}
        for k in ("γ", "μ", "pareti", "n"):
            r["%s ≥ soglia [/giorno]" % k] = round((c[k] * bw)[EBP[:-1] >= SOGLIA_PAN[j]].sum() * 86400, 1)
        fin = (EBP[:-1] >= FIN_ECC_MEV[0] - 1e-9) & (EBP[1:] <= FIN_ECC_MEV[1] + 1e-9)
        for k in ("γ", "μ", "pareti", "n"):
            r["%s in 4.5-7.5 MeV [/giorno]" % k] = round((c[k] * bw)[fin].sum() * 86400, 2)
        righe.append(r)
PAN_SOVR = pd.DataFrame(righe).set_index(["pannello", "eventi"])
PAN_SOVR.to_csv(OUT + "/pannelli_sovrapposizione_mc_lngs.csv")
PAN_SOVR'''))
C.append(md(r"""### 12a. Conclusioni sui neutroni con la lastra e i pannelli (17/12/2026)

38. **Nei pannelli i neutroni sono quelli del passo B.** Con la lastra al posto delle fibre: 21-23 eventi al giorno per
   pannello sopra 1.8 MeV, e nella finestra dell'eccesso (4.5-7.5 MeV, un pannello solo) 1.5 / 1.8 / 1.6 al giorno con la
   caramella e 1.6 / 1.7 / 1.4 con la pila, contro 1.4 / 1.6 / 1.4 del passo B col WC a fibre. Il readout del WC non
   cambia il fondo dei pannelli: l'eccesso misurato (16.6-18.0 al giorno) resta 2.4-2.7 volte sopra, come prima.
39. **Nel WC i pannelli sotto aggiungono un po' di neutroni con tanta luce:** A∩B ≥ 1 PE 26.7 al giorno contro 26.0 senza
   pannelli (caramella), ≥ 5 PE 1.3 contro 0.5 al giorno (pila 2.1 contro 1.0): gamma di cattura nei pannelli (cloro del
   neoprene, alluminio) che arrivano nell'acqua. Resta trascurabile: ai punti di lavoro i gamma a righe fanno ~8400 (≥ 7
   PE, caramella) e 2650 al giorno (≥ 3 PE con ε = 23%).
40. **Coincidenze WC + pannelli dai neutroni:** WC A∩B ≥ 3 PE con un pannello sopra soglia 0.23-0.24 al giorno, ≥ 5 PE
   0.11; con tutti e tre i pannelli sopra soglia 0.006-0.009 al giorno senza condizioni sul WC e 2·10⁻⁴ al giorno con
   A∩B ≥ 3 PE. Solo l'1.7-1.9% degli eventi dei pannelli sopra soglia accende anche il WC. Nel veto integrato i neutroni
   non fanno coincidenze che sembrino muoni.
41. **Sovrapposizioni dei pannelli col MC del LNGS** (sezione 12c, figura `pannelli_sovrapposizione_mc_lngs.png`, solo
   MC). Sopra la soglia del trigger dominano i gamma della sala: 9-13 Hz per pannello (8-11·10⁵ al giorno), contro 11
   muoni, 17-18 gamma di cattura delle pareti e 13-22 neutroni al giorno. Nella finestra dell'eccesso (4.5-7.5 MeV) i gamma
   della sala non arrivano: pareti 5.4-5.8, neutroni 1.4-1.7, muoni 0.4-0.5 al giorno per pannello, ~7.4-8 in tutto contro
   i 16.6-18.0 misurati: lo stesso fattore ~2.3 del passo B. Sopra ~8 MeV restano solo i muoni."""))
nb = nbf.v4.new_notebook(); nb.cells = C
nb.metadata["kernelspec"] = {"name": "jupyter-global", "display_name": "jupyter-global", "language": "python"}
nbf.write(nb, QUI + "/produzione_bouchet.ipynb")
print("scritto produzione_bouchet.ipynb")
