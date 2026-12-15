"""Produzione della notte 4-5 dicembre 2026 (produzione_notte_20261205.sh): lastra di EJ-286 da 1 mm sul fondo con le
fettine a caramella, PMT H13543. Muoni AGATA di Hall A (1 anno), gamma a righe di Hall A (1 ora, limite superiore) e gamma
di cattura delle pareti (Fe e Si); scintillazione della lastra prodotta a 1000 fotoni/MeV con l'etichetta d'origine 5 e
riscalata qui (100 fotoni/MeV = 100 volte meno di un PVT normale, come chiesto dall'utente). Confronto con le fibre di
oggi della fase 0 (f0c).

    python crea_nb_produzione_notte.py   ->   produzione_notte.ipynb
    (ETICHETTA=provasc SCI_PROD=10000 python crea_nb_produzione_notte.py: prova sui campioni brevi)
"""
import os
import nbformat as nbf

QUI = "/Users/benussi/Testbeam2026_WC_pannelli/Analysis_lastra"
ETICHETTA = os.environ.get("ETICHETTA", "notte")
SCI_PROD = float(os.environ.get("SCI_PROD", "1000"))
NOME_NB = "produzione_notte.ipynb" if ETICHETTA == "notte" else "produzione_%s.ipynb" % ETICHETTA
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []
C.append(md(r"""# Lastra di EJ-286 da 1 mm con le fettine a caramella: muoni AGATA, gamma a righe e gamma di cattura (notte 4-5/12/2026)

**Configurazione** (`single_estremita`): lastra di EJ-286 da 1 mm sul fondo della tanica, curva 15 mm alle estremita',
72 fettine da 4.5 mm per lato a caramella (raggi 10 mm) fino al PMT H13543 (18 × 18 mm) sul coperchio, specchio su bordi
e fettine, fodera in Teflon. **Scintillazione della lastra e delle fettine** prodotta a %g fotoni/MeV con l'etichetta
d'origine 5; qui si tiene ogni fotone di scintillazione con probabilita' S / %g. **S = 100 fotoni/MeV** e' il caso
chiesto (100 volte meno di un PVT normale, ~10000 fotoni/MeV; Eljen: soppressa di piu' di 100 volte); si mostrano anche
S = 0 e S = 1000 (pessimistico).

**Sorgenti:**
- muoni AGATA di Hall A sul piano di 2.5 m² (55.4 generati al giorno);
- gamma a righe di Hall A, limite superiore (caso pessimistico), 13832 Hz sulla scatola del WC;
- gamma di cattura delle pareti, ferro (7.6 MeV) e silicio. Ognuno e' preso come se tutto il flusso di cattura fosse
  suo, 0.0247 Hz sulla scatola: il flusso viene dal fit dell'eccesso dei pannelli, ~5·10⁻⁷ γ/cm²/s, con incertezza grande.

**Riferimento:** le fibre di oggi della fase 0 (PMT H10721 sul coperchio, 361 giorni di muoni, 72 s di gamma a righe),
scintillanti (3000 fotoni/MeV) e non scintillanti; per le fibre le catture non sono state simulate.

**MC ideale:** luce dell'acqua non scalata, niente buio, PE = fotoni × QE. In fondo lo scenario ε = 0.23.""" % (SCI_PROD, SCI_PROD)))
C.append(code(r'''# ===================== CONFIGURAZIONE =====================
import glob, os
import numpy as np
import pandas as pd
import uproot
%%matplotlib inline
import matplotlib.pyplot as plt
from scipy.stats import beta, poisson

QUI = "%s"
ETICHETTA = "%s"
OUT = QUI + "/produzione_" + ETICHETTA
os.makedirs(OUT, exist_ok=True)
SCI_PROD = %g                    # fotoni/MeV della scintillazione della lastra nella produzione
S_LASTRA = [0.0, 100.0, 1000.0]   # fotoni/MeV da mostrare (100 = il caso chiesto)
RATE_RIGHE_HZ = 13832.0          # gamma a righe generati al secondo sulla scatola del WC
RATE_CATTURE_HZ = 0.0247         # gamma di cattura generati al secondo sulla scatola (flusso del fit dei pannelli)
MUONI_AL_GIORNO = 55.4
EPS = 0.23
SEME = 20261205
SOGLIE = np.arange(1, 41)
TAU_S = [0.2e-3, 1e-3]           # tempo di veto per il tempo morto
_WL = [230, 250, 275, 300, 350, 400, 450, 475, 500, 520, 550, 600, 650, 700]
_S  = [1.6, 17, 43.5, 83, 121, 130, 125, 106, 97.7, 90, 58, 30.6, 9.5, 1.12]   # mA/W, H10721-210 = H13543-200
QE = (np.array(_WL), np.array([s * 1e-3 * 1239.84 / w for s, w in zip(_S, _WL)]))
CFG = "s1mm_fondo_rifl_ej286_fettine_w4p5_rb15_h0_rf10_sc%%d" %% int(SCI_PROD)
FILE_LASTRA = {"muoni": QUI + "/mc_fase1/muoni_%%s_%%s_*.root" %% (CFG, ETICHETTA),
               "righe": QUI + "/mc_fase1/gamma_%%s_%%s_*.root" %% (CFG, ETICHETTA),
               "catture Fe": QUI + "/mc_fase1/cattfe_%%s_%%s_*.root" %% (CFG, ETICHETTA),
               "catture Si": QUI + "/mc_fase1/cattsi_%%s_%%s_*.root" %% (CFG, ETICHETTA)}
FILE_FIBRE = {"muoni": QUI + "/mc_fase0/muoni_f0c_*.root", "righe": QUI + "/mc_fase0/gamma_f0c_*.root"}
plt.rcParams.update({"font.size": 11})


def cp(k, n, cl=0.6827):
    a = (1 - cl) / 2
    return (beta.ppf(a, k, n - k + 1) if k > 0 else 0.0), (beta.ppf(1 - a, k + 1, n - k) if k < n else 1.0)


def leggi(schema, muoni):
    """Fotoni arrivati ai PMT (con QE gia' tirata) e chiavi degli eventi; muoni: solo quelli con traccia nell'acqua"""
    F, EV, gen = [], [], 0
    rng = np.random.default_rng(SEME)
    # solo i processi finiti (marcatore .ok di mc_fase1.sh): un processo fermato lascia un ROOT senza chiavi
    for k, f in enumerate(x for x in sorted(glob.glob(schema)) if os.path.exists(x[:-5] + ".ok")):
        u = uproot.open(f)
        gen += int(u["Run"].arrays(library="pd").N_generated.sum())
        fo = u["Fotoni"].arrays(["EventID", "E_Hit_eV", "PMT_ID", "Origine"], library="pd")
        fo = fo[rng.random(len(fo)) < np.interp(1239.84 / fo.E_Hit_eV.values, *QE, left=0, right=0)]
        fo["ev"] = fo.EventID.values.astype(np.int64) + k * 10**9
        fo["u"] = rng.random(len(fo))            # per il riscalamento della scintillazione
        F.append(fo[["ev", "PMT_ID", "Origine", "u"]])
        if muoni:
            e = u["Eventi"].arrays(["EventID", "TrackL_water_mm"], library="pd")
            EV.append(e[e.TrackL_water_mm > 0].EventID.values.astype(np.int64) + k * 10**9)
    return pd.concat(F, ignore_index=True), (np.concatenate(EV) if muoni else None), gen


def conta(fo, eventi, scint_org, s_keep):
    """PE per PMT per evento: i fotoni con Origine == scint_org sono tenuti con probabilita' s_keep"""
    tieni = (fo.Origine.values != scint_org) | (fo.u.values < s_keep)
    n = fo[tieni].groupby(["ev", "PMT_ID"]).size().unstack(fill_value=0).reindex(columns=[0, 1], fill_value=0)
    if eventi is None:
        eventi = n.index.values
    return n[0].reindex(eventi, fill_value=0).values, n[1].reindex(eventi, fill_value=0).values


LASTRA = {k: leggi(f, k == "muoni") for k, f in FILE_LASTRA.items()}
FIBRE = {k: leggi(f, k == "muoni") for k, f in FILE_FIBRE.items()}
ESPO = {"muoni": LASTRA["muoni"][2] / MUONI_AL_GIORNO, "righe": LASTRA["righe"][2] / RATE_RIGHE_HZ,
        "catture Fe": LASTRA["catture Fe"][2] / RATE_CATTURE_HZ, "catture Si": LASTRA["catture Si"][2] / RATE_CATTURE_HZ}
print("lastra: muoni %%d generati = %%.0f giorni, %%d nell'acqua; righe %%d generati = %%.0f s; catture Fe %%d = %%.1f giorni; catture Si %%d = %%.1f giorni" %% (
    LASTRA["muoni"][2], ESPO["muoni"], len(LASTRA["muoni"][1]), LASTRA["righe"][2], ESPO["righe"],
    LASTRA["catture Fe"][2], ESPO["catture Fe"] / 86400, LASTRA["catture Si"][2], ESPO["catture Si"] / 86400))
print("fibre: muoni %%d nell'acqua; righe %%d generati = %%.1f s" %% (len(FIBRE["muoni"][1]), FIBRE["righe"][2], FIBRE["righe"][2] / RATE_RIGHE_HZ))''' % (QUI, ETICHETTA, SCI_PROD)))
C.append(md(r"""## 1. Efficienza sui muoni e rate dei gamma contro la soglia A∩B ≥ n PE

Rate in Hz; con 0 eventi il limite al 68% (1.14 / T). Per le catture, ognuna come se tutto il flusso di cattura fosse
suo (0.0247 Hz)."""))
C.append(code(r'''CONF = {}
for s in S_LASTRA:
    keep = s / SCI_PROD
    am, bm = conta(LASTRA["muoni"][0], LASTRA["muoni"][1], 5, keep)
    g = {k: conta(LASTRA[k][0], None, 5, keep) for k in ("righe", "catture Fe", "catture Si")}
    CONF["lastra 1 mm, scint. %g /MeV" % s] = dict(mu=(am, bm), g=g, T={k: ESPO[k] for k in g})
for nome, keep in (("fibre scintillanti (3000 /MeV)", 3000 / 7000), ("fibre non scintillanti", 0.0)):
    am, bm = conta(FIBRE["muoni"][0], FIBRE["muoni"][1], 1, keep)
    CONF[nome] = dict(mu=(am, bm), g={"righe": conta(FIBRE["righe"][0], None, 1, keep)}, T={"righe": FIBRE["righe"][2] / RATE_RIGHE_HZ})


def tabella(conf, soglie=(1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20)):
    righe = []
    for nome, d in conf.items():
        a, b = d["mu"]
        r = {"configurazione": nome, "PE per PMT": 0.5 * (a.mean() + b.mean()), "muoni": len(a)}
        for n in soglie:
            r["mu ≥%d [%%]" % n] = 100 * ((a >= n) & (b >= n)).mean()
            for k, (ga, gb) in d["g"].items():
                kk = int(((ga >= n) & (gb >= n)).sum())
                r["%s ≥%d [Hz]" % (k, n)] = kk / d["T"][k] if kk else -1.14 / d["T"][k]
        righe.append(r)
    return pd.DataFrame(righe).set_index("configurazione")


pd.set_option("display.width", 250); pd.set_option("display.max_rows", 400); pd.set_option("display.max_columns", 40)
pd.set_option("display.float_format", lambda v: ("< %.2g" % -v) if v < 0 else "%.3g" % v)
TAB = tabella(CONF)
TAB.T'''))
C.append(md(r"""## 2. Punto di lavoro e tempo morto

Per ogni configurazione e soglia: efficienza sui muoni e rate totale dei falsi = righe + catture (pessimistico: si
prende la cattura piu' alta fra Fe e Si). Tempo morto = rate × τ_veto (falsi piu' muoni veri, 8.9 muoni nell'acqua al
giorno: trascurabili). Prima soglia con rate dei falsi < 0.1 Hz e < 0.01 Hz."""))
C.append(code(r'''def punti(d):
    a, b = d["mu"]
    out = []
    for n in SOGLIE:
        eff = ((a >= n) & (b >= n)).mean()
        rate, lim = 0.0, True
        for k, (ga, gb) in d["g"].items():
            kk = int(((ga >= n) & (gb >= n)).sum())
            if k.startswith("catture"):
                continue
            rate += kk / d["T"][k]; lim &= (kk == 0)
        cat = [int(((d["g"][k][0] >= n) & (d["g"][k][1] >= n)).sum()) / d["T"][k] for k in d["g"] if k.startswith("catture")]
        rate += max(cat) if cat else 0.0
        out.append((n, eff, rate, lim))
    return out


righe = []
for nome, d in CONF.items():
    P = punti(d)
    for soglia_hz in (0.1, 0.01):
        p = next((x for x in P if x[2] < soglia_hz and not (x[3] and 1.14 / d["T"]["righe"] > soglia_hz)), None)
        r = {"configurazione": nome, "rate falsi <": "%g Hz" % soglia_hz}
        if p:
            r.update({"n": p[0], "eff. muoni [%]": 100 * p[1], "rate falsi [Hz]": p[2] if p[2] > 0 else -1.14 / d["T"]["righe"],
                      **{"tempo morto τ=%g ms [%%]" % (t * 1e3): 100 * (p[2] if p[2] > 0 else -1.14 / d["T"]["righe"]) * t for t in TAU_S}})
        else:
            r.update({"n": "non raggiunto (statistica dei gamma)"})
        righe.append(r)
PL = pd.DataFrame(righe).set_index(["configurazione", "rate falsi <"])
PL'''))
C.append(md(r"""## 3. Efficienza sui muoni contro rate dei falsi

Ogni punto e' una soglia A∩B ≥ n PE; rate = righe + la cattura piu' alta. Le fibre hanno solo 72 s di gamma: sotto
~0.02 Hz non si vede piu' niente."""))
C.append(code(r'''STILE = {"lastra 1 mm, scint. 0 /MeV": ("#d55e00", "D"), "lastra 1 mm, scint. 100 /MeV": ("#cc79a7", "^"),
         "lastra 1 mm, scint. 1000 /MeV": ("#e69f00", "v"), "fibre scintillanti (3000 /MeV)": ("#0072b2", "o"),
         "fibre non scintillanti": ("#009e73", "s")}
fig, ax = plt.subplots(figsize=(10, 7))
for nome, d in CONF.items():
    col, mk = STILE[nome]
    P = punti(d)
    x = np.array([p[2] for p in P]); y = np.array([100 * p[1] for p in P]); z = np.array([p[3] for p in P])   # z: 0 gamma a righe
    i0 = np.argmax(z) if z.any() else len(z)
    ax.plot(x[:i0], y[:i0], marker=mk, ms=7, color=col, lw=1.2, label=nome)
    if i0 < len(z):   # prima soglia senza gamma a righe: limite al 68% delle righe + catture
        lim = 1.14 / d["T"]["righe"] + x[i0]
        ax.errorbar([lim], [y[i0]], xerr=[[0.4 * lim], [0]], xuplims=True, fmt=mk, ms=8, mfc="white", color=col, capsize=3)
        z = np.zeros_like(z); z[i0:] = True
    for n in (1, 3, 5, 10, 20):
        if n - 1 < i0 and y[n - 1] > 40:
            ax.annotate(str(n), (x[n - 1], y[n - 1]), textcoords="offset points", xytext=(5, 4), fontsize=8, color="#333333")
ax.set(xscale="log", xlabel="fake rate (Hall A gamma lines + capture gammas) [Hz]", ylabel="muon efficiency, A∩B ≥ n PE [%]",
       title="Ideal MC; labels = n; open marker: first n with 0 line gammas (68% limit + captures)", ylim=(0, 102))
ax.grid(alpha=0.3); ax.legend(fontsize=9, loc="lower right")
fig.savefig(OUT + "/efficienza_contro_falsi.png", dpi=110, bbox_inches="tight"); plt.show()'''))
C.append(md(r"""## 4. Distribuzioni del PMT meno illuminato

Muoni nell'acqua (frazione per PE) e gamma (rate per PE, eventi con almeno 1 PE in tutti e due i PMT), per la lastra con
S = 100 fotoni/MeV e per le fibre non scintillanti. Istogrammi separati, non impilati."""))
C.append(code(r'''fig, ax = plt.subplots(2, 1, figsize=(13, 10), gridspec_kw={"hspace": 0.3})
bins = np.arange(-0.5, 150.5, 1); c = 0.5 * (bins[1:] + bins[:-1])
for nome in ("lastra 1 mm, scint. 100 /MeV", "fibre non scintillanti"):
    d = CONF[nome]; col, mk = STILE[nome]
    m = np.minimum(*d["mu"])
    h, _ = np.histogram(m, bins)
    ax[0].step(c, h / len(m), where="mid", color=col, lw=1.6, label="%s, muons (median %.0f PE)" % (nome, np.median(m)))
    ax[0].fill_between(c, h / len(m), step="mid", color=col, alpha=0.12)
COLG = {"righe": "#0072b2", "catture Fe": "#d55e00", "catture Si": "#009e73"}
d = CONF["lastra 1 mm, scint. 100 /MeV"]
for k, (ga, gb) in d["g"].items():
    g = np.minimum(ga, gb); g = g[g >= 1]
    hg, _ = np.histogram(g, bins)
    ax[1].step(c, hg / d["T"][k], where="mid", color=COLG[k], lw=1.6, label="plate, %s (%d events)" % ({"righe": "gamma lines", "catture Fe": "Fe capture", "catture Si": "Si capture"}[k], len(g)))
dF = CONF["fibre non scintillanti"]; g = np.minimum(*dF["g"]["righe"]); g = g[g >= 1]
hg, _ = np.histogram(g, bins)
ax[1].step(c, hg / dF["T"]["righe"], where="mid", color="#7f7f7f", lw=1.6, label="non-scintillating fibres, gamma lines (%d events)" % len(g))
ax[0].set(xlabel="PE in the less illuminated PMT", ylabel="fraction of muons per PE", title="Hall A muons (AGATA) through the water", xlim=(-1, 150))
ax[1].set(xlabel="PE in the less illuminated PMT", ylabel="rate per PE [Hz]", title="Gammas, both PMTs ≥ 1 PE", yscale="log", xlim=(0, 60))
for a_ in ax:
    a_.grid(alpha=0.3); a_.legend(fontsize=9)
fig.savefig(OUT + "/distribuzioni.png", dpi=110, bbox_inches="tight"); plt.show()'''))
C.append(md(r"""## 4b. Muoni e gamma sulla stessa scala, in Hz (utente, 5/12: "sopra solo lastra e sotto solo fibre. Scala verticale
in Hz")

PE del PMT meno illuminato, rate per PE in Hz: muoni nell'acqua (conteggi / esposizione dei muoni), gamma a righe e gamma
di cattura con almeno 1 PE in tutti e due i PMT. Sopra la lastra (S = 100 fotoni/MeV), sotto le fibre di oggi (catture
non simulate). Istogrammi separati, non impilati."""))
C.append(code(r'''fig, ax = plt.subplots(2, 1, figsize=(13, 11), sharex=True, gridspec_kw={"hspace": 0.12})
bins = np.arange(-0.5, 150.5, 1); c = 0.5 * (bins[1:] + bins[:-1])
GIORNI = {"lastra 1 mm, scint. 100 /MeV": ESPO["muoni"], "fibre non scintillanti": FIBRE["muoni"][2] / MUONI_AL_GIORNO,
          "fibre scintillanti (3000 /MeV)": FIBRE["muoni"][2] / MUONI_AL_GIORNO}


def disegna(a_, nome, col_mu, col_g, etichetta, catture=True):
    d = CONF[nome]
    m = np.minimum(*d["mu"]); h, _ = np.histogram(m, bins); r = h / (GIORNI[nome] * 86400.)
    a_.step(c, np.where(h > 0, r, np.nan), where="mid", color=col_mu, lw=1.8,
            label="%s: muons (%.1f per day in the water, median %.0f PE)" % (etichetta, len(m) / GIORNI[nome], np.median(m)))
    a_.fill_between(c, np.where(h > 0, r, 0), step="mid", color=col_mu, alpha=0.12)
    for k, col in (("righe", col_g),) + ((("catture Fe", "#56b4e9"), ("catture Si", "#cc79a7")) if catture else ()):
        ga, gb = d["g"][k]; g = np.minimum(ga, gb); g = g[g >= 1]
        hg, _ = np.histogram(g, bins); rg = hg / d["T"][k]
        lab = {"righe": "gamma lines", "catture Fe": "Fe capture gammas", "catture Si": "Si capture gammas"}[k]
        a_.step(c, np.where(hg > 0, rg, np.nan), where="mid", color=col, lw=1.8,
                label="%s: %s, both PMTs ≥ 1 PE (%.3g Hz)" % (etichetta, lab, len(g) / d["T"][k]))


disegna(ax[0], "lastra 1 mm, scint. 100 /MeV", "#e69f00", "#009e73", "plate")
ax[0].set_title("EJ-286 plate 1 mm on the bottom, candy strips, H13543 (scintillation 100 photons/MeV)")
disegna(ax[1], "fibre non scintillanti", "#e69f00", "#009e73", "non-scint. fibres", catture=False)
disegna(ax[1], "fibre scintillanti (3000 /MeV)", "#d55e00", "#0072b2", "scint. fibres", catture=False)
ax[1].set_title("Fibres of today, H10721 (capture gammas not simulated)")
for a_ in ax:
    a_.set(yscale="log", ylabel="rate per PE [Hz]", ylim=(1e-8, 1e2)); a_.grid(alpha=0.3); a_.legend(fontsize=8.5, loc="upper right")
ax[1].set(xlabel="PE in the less illuminated PMT", xlim=(-1, 150))
fig.savefig(OUT + "/muoni_e_gamma_in_hz.png", dpi=110, bbox_inches="tight"); plt.show()'''))
C.append(md(r"""## 4c. Somma delle cariche A + B, senza condizioni (utente, 8/12: "fai gli stessi plot facendo il classico plot somma
delle cariche A e B senza condizioni")

Variabile: PE di A + PE di B, nessuna richiesta su ciascun PMT. Prima la stessa figura della 4b (rate per PE in Hz, sopra
la lastra con S = 100 fotoni/MeV, sotto le fibre di oggi), poi efficienza contro falsi e punti di lavoro con la soglia
A + B ≥ n PE. I gamma che non danno nessun fotoelettrone non sono nei file: le distribuzioni dei gamma partono da 1 PE."""))
C.append(code(r'''SOMMA_MAX = 300
bins_s = np.arange(-0.5, SOMMA_MAX + 0.5, 1); c_s = 0.5 * (bins_s[1:] + bins_s[:-1])


def disegna_somma(a_, nome, col_mu, col_g, etichetta, catture=True):
    d = CONF[nome]
    m = d["mu"][0] + d["mu"][1]; h, _ = np.histogram(m, bins_s); r = h / (GIORNI[nome] * 86400.)
    a_.step(c_s, np.where(h > 0, r, np.nan), where="mid", color=col_mu, lw=1.8,
            label="%s: muons (%.1f per day in the water, median %.0f PE)" % (etichetta, len(m) / GIORNI[nome], np.median(m)))
    a_.fill_between(c_s, np.where(h > 0, r, 0), step="mid", color=col_mu, alpha=0.12)
    for k, col in (("righe", col_g),) + ((("catture Fe", "#56b4e9"), ("catture Si", "#cc79a7")) if catture else ()):
        ga, gb = d["g"][k]; g = ga + gb; g = g[g >= 1]
        hg, _ = np.histogram(g, bins_s); rg = hg / d["T"][k]
        lab = {"righe": "gamma lines", "catture Fe": "Fe capture gammas", "catture Si": "Si capture gammas"}[k]
        a_.step(c_s, np.where(hg > 0, rg, np.nan), where="mid", color=col, lw=1.8,
                label="%s: %s, A+B ≥ 1 PE (%.3g Hz)" % (etichetta, lab, len(g) / d["T"][k]))


fig, ax = plt.subplots(2, 1, figsize=(13, 11), sharex=True, gridspec_kw={"hspace": 0.12})
disegna_somma(ax[0], "lastra 1 mm, scint. 100 /MeV", "#e69f00", "#009e73", "plate")
ax[0].set_title("EJ-286 plate 1 mm on the bottom, candy strips, H13543 (scintillation 100 photons/MeV)")
disegna_somma(ax[1], "fibre non scintillanti", "#e69f00", "#009e73", "non-scint. fibres", catture=False)
disegna_somma(ax[1], "fibre scintillanti (3000 /MeV)", "#d55e00", "#0072b2", "scint. fibres", catture=False)
ax[1].set_title("Fibres of today, H10721 (capture gammas not simulated)")
for a_ in ax:
    a_.set(yscale="log", ylabel="rate per PE [Hz]", ylim=(1e-8, 1e2)); a_.grid(alpha=0.3); a_.legend(fontsize=8.5, loc="upper right")
ax[1].set(xlabel="PE of A + PE of B (no condition on each PMT)", xlim=(-1, SOMMA_MAX))
fig.savefig(OUT + "/muoni_e_gamma_in_hz_somma.png", dpi=110, bbox_inches="tight"); plt.show()'''))
C.append(code(r'''SOGLIE_S = np.arange(1, 121)


def punti_somma(d):
    s = d["mu"][0] + d["mu"][1]
    out = []
    for n in SOGLIE_S:
        rate, lim = 0.0, True
        kk = int(((d["g"]["righe"][0] + d["g"]["righe"][1]) >= n).sum()); rate += kk / d["T"]["righe"]; lim = kk == 0
        cat = [int(((d["g"][k][0] + d["g"][k][1]) >= n).sum()) / d["T"][k] for k in d["g"] if k.startswith("catture")]
        rate += max(cat) if cat else 0.0
        out.append((n, (s >= n).mean(), rate, lim))
    return out


fig, ax = plt.subplots(figsize=(10, 7))
for nome, d in CONF.items():
    col, mk = STILE[nome]
    P = punti_somma(d)
    x = np.array([p[2] for p in P]); y = np.array([100 * p[1] for p in P]); z = np.array([p[3] for p in P])
    i0 = np.argmax(z) if z.any() else len(z)
    ax.plot(x[:i0], y[:i0], marker=mk, ms=5, color=col, lw=1.2, label=nome)
    if i0 < len(z):
        lim = 1.14 / d["T"]["righe"] + x[i0]
        ax.errorbar([lim], [y[i0]], xerr=[[0.4 * lim], [0]], xuplims=True, fmt=mk, ms=8, mfc="white", color=col, capsize=3)
    for n in (2, 5, 10, 20, 40, 80):
        if n - 1 < i0 and y[n - 1] > 40:
            ax.annotate(str(n), (x[n - 1], y[n - 1]), textcoords="offset points", xytext=(5, 4), fontsize=8, color="#333333")
ax.set(xscale="log", xlabel="fake rate (Hall A gamma lines + capture gammas) [Hz]", ylabel="muon efficiency, A + B ≥ n PE [%]",
       title="Ideal MC, threshold on the sum A + B; labels = n; open marker: first n with 0 line gammas", ylim=(0, 102))
ax.grid(alpha=0.3); ax.legend(fontsize=9, loc="lower right")
fig.savefig(OUT + "/efficienza_contro_falsi_somma.png", dpi=110, bbox_inches="tight"); plt.show()

righe = []
for nome, d in CONF.items():
    P = punti_somma(d); Pab = punti(d)
    for soglia_hz in (0.1, 0.01):
        r = {"configurazione": nome, "rate falsi <": "%g Hz" % soglia_hz}
        for tag, PP in (("A+B", P), ("A∩B", Pab)):
            p = next((x for x in PP if x[2] < soglia_hz and not (x[3] and 1.14 / d["T"]["righe"] > soglia_hz)), None)
            if p:
                r.update({"n %s" % tag: p[0], "eff. %s [%%]" % tag: round(100 * p[1], 1),
                          "falsi %s [Hz]" % tag: p[2] if p[2] > 0 else -1.14 / d["T"]["righe"]})
            else:
                r.update({"n %s" % tag: "non raggiunto"})
        righe.append(r)
PL_S = pd.DataFrame(righe).set_index(["configurazione", "rate falsi <"])
PL_S'''))
C.append(md(r"""## 5. Scenario con la luce dell'acqua dei dati (ε = 0.23)

Ogni PE sopravvive con probabilita' 0.23 (muoni del WC al LNGS col prototipo di oggi, MC "acq023"); applicata a tutto,
anche alla lastra e alla sua scintillazione: e' un'ipotesi."""))
C.append(code(r'''rng2 = np.random.default_rng(SEME + 7)
th = lambda x: rng2.binomial(x.astype(np.int64), EPS)
CONF_EPS = {nome: dict(mu=tuple(th(x) for x in d["mu"]), g={k: tuple(th(x) for x in v) for k, v in d["g"].items()}, T=d["T"])
            for nome, d in CONF.items()}
tabella(CONF_EPS, soglie=(1, 2, 3, 4, 5, 6, 8)).T'''))
if ETICHETTA == "notte":
    C.append(md(r"""## 6. Conclusioni (8/12/2026, statistica completa)

Statistica: muoni AGATA 365 giorni (3265 nell'acqua) per la lastra, 361 giorni (3222) per le fibre; gamma a righe 3611 s
per la lastra, solo 72 s per le fibre; catture 94 giorni per Fe e per Si. I 3 pezzi falliti la notte (WSL01) sono stati
rilanciati l'8/12 col binario corretto e sono dentro. MC ideale (niente buio dei PMT, luce dell'acqua non scalata).

1. **Luce:** la lastra da 1 mm da' 44.6 PE per PMT sui muoni (S = 100), le fibre di oggi 9.7: **4.6 volte**. A∩B ≥ 1 PE:
   99.0% contro 94.4%.
2. **Punto di lavoro, S = 100 fotoni/MeV:** A∩B ≥ 7 PE → **93.7%** dei muoni con 0.090 Hz di falsi; A∩B ≥ 11 PE →
   **90.7%** con 0.007 Hz. Senza scintillazione (S = 0): 94.5% a 0.056 Hz (n = 6), 92.9% a 0.006 Hz (n = 8). Il costo di
   S = 100 e' ~1 PE di soglia e 1-2% di efficienza.
3. **Fibre di oggi:** non scintillanti 85.4% a n = 3 con < 0.016 Hz (limite dato dai 72 s di gamma); scintillanti
   (3000/MeV) 53.8% a 0.07 Hz. A falsi confrontabili la lastra guadagna **5-8 punti** sulle fibre non scintillanti e
   ~40 su quelle di oggi.
4. **La scintillazione deve essere davvero soppressa:** a S = 1000 (10 volte meno di un PVT) servono 28 PE per stare a
   0.09 Hz (80.5%) e 40 PE per 0.01 Hz (65%). Il numero vero dell'EJ-286 (Eljen) decide se la lastra regge.
5. **Gamma di cattura delle pareti:** ≤ 0.0013 Hz a 1 PE e ≤ 0.0005 Hz sopra 8 PE, con il flusso del fit dei pannelli
   (gia' per eccesso): trascurabili rispetto ai gamma a righe.
6. **Tempo morto:** a tutti i punti di lavoro sopra, falsi + muoni veri danno < 0.002% a τ = 0.2 ms e < 0.01% a 1 ms.
7. **Con la luce dei dati (ε = 0.23):** lastra S = 100 a 3 PE → 87.8% dei muoni con 0.029 Hz (a 2 PE: 91.4% con 0.30 Hz);
   fibre non scintillanti 67.7% a 1 PE (0.37 Hz) e 35.7% a 2 PE. Qui il guadagno della lastra e' il piu' grande. Con
   soglie di 2-3 PE il buio dei PMT nella coincidenza A∩B non e' piu' trascurabile: va aggiunto prima di fissare la soglia.
8. **Somma A + B senza condizioni** (sezione 4c, 8/12): muoni lastra mediana 91 PE, fibre 18. Gamma a righe con A + B ≥ 1:
   119 Hz con la lastra, 42 con le fibre; i gamma della lastra arrivano fino a ~60-70 PE. Punti di lavoro (lastra S = 100):
   A + B ≥ 23 → 91.9% a 0.087 Hz, ≥ 41 → 85.8% a 0.010 Hz, cioe' **peggio della coincidenza A∩B** (93.7% e 90.7%): per la
   lastra la coincidenza conta. Fibre non scintillanti: A + B ≥ 5 → 91.7% a 0.069 Hz (meglio della loro A∩B, 85.4%), ma
   sono 5 gamma in 72 s: incertezza grande; sotto 0.016 Hz le fibre non si vedono. Sulla somma, a ~0.1 Hz, lastra e fibre
   non scintillanti sono pari; la lastra resta avanti solo sotto ~0.02 Hz, dove le fibre non hanno statistica.

**Limiti:** una sola configurazione (1 mm, EJ-286, fettine da 4.5 mm), geometria delle fettine da verificare con chi le
deve costruire; statistica dei gamma delle fibre scarsa (72 s); la piattaforma a bassa carica dei muoni della lastra
(0-20 PE, ~1e-6 Hz/PE) non e' stata ancora guardata evento per evento.

**Prossimo passo, se l'utente lo decide:** grande statistica sul cluster di Yale (serve commit + push e una nuova immagine
del container)."""))
nb = nbf.v4.new_notebook(); nb.cells = C
nb.metadata["kernelspec"] = {"name": "jupyter-global", "display_name": "jupyter-global", "language": "python"}
nbf.write(nb, QUI + "/" + NOME_NB)
print("scritto", NOME_NB)
