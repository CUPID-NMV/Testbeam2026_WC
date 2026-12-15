"""Efficienza sui muoni e rate dei falsi per le guide e gli incarti del 10/12 (caramella, pila, pila alta; alluminio,
specchio 98%, bagnato), stimati dalla produzione della notte 4-5/12 (caramella 1 mm) riscalando i fotoni al PMT col
rapporto di trasmissione dei mini-MC (bilancio_pila.ipynb). Utente, 10/12: "possiamo fare la classica tabella delle
efficienza per i muoni e relativa rate di fake per le diverse opzioni e le soglie classiche che abbiamo usato?"

    python crea_nb_tabella_guide.py   ->   ../tabella_guide.ipynb
    ~/venvs/jupyter-global/bin/jupyter nbconvert --to notebook --execute --inplace tabella_guide.ipynb
"""
import nbformat as nbf

QUI = "/Users/benussi/Testbeam2026_WC_pannelli/Analysis_lastra"
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []
C.append(md(r"""# Muoni e falsi per le guide e gli incarti del 10/12: la tabella classica (stima)

**Domanda:** con le soglie classiche (A∩B ≥ n PE), quanta efficienza sui muoni e quanti falsi danno la caramella, la
pila e la pila alta, con l'incarto d'alluminio (R 90%), con uno specchio R 98%, e bagnati?

**Metodo (stima, non una produzione nuova).** Si parte dalla produzione della notte 4-5/12 (`produzione_notte.ipynb`):
lastra di EJ-286 da 1 mm, caramella, alluminio R 90%, scintillazione della lastra S = 100 fotoni/MeV; 1 anno di muoni
AGATA, 1 ora di gamma a righe di Hall A, catture Fe e Si. Per ogni opzione i fotoni arrivati al PMT si riscalano, evento
per evento, del fattore r = (fotoni al PMT con l'opzione) / (con la caramella d'alluminio), misurato coi mini-MC del
bilancio (sorgente di fotoni nella lastra, `bilancio_pila/sensibilita_fotoni_lastra.csv`):
- r < 1: ogni fotone si tiene con probabilita' r (esatto, se la guida cambia solo la probabilita' di trasporto);
- r > 1: PE + Poisson((r − 1) · PE) (approssimato: varianza un po' piu' larga del vero, del fattore 1 + (r−1)²/r).

**Cosa la stima non vede:** la diversa dipendenza dalla posizione (le strisce di bordo della pila trasmettono meno di
quelle centrali); con i muoni verticali il rapporto della pila e' 3-4% piu' alto che con la sorgente di fotoni (stima
leggermente pessimistica per la pila). Fibre di oggi (fase 0) come riferimento, MC vero.

**Rate dei falsi** = gamma a righe + la cattura piu' alta fra Fe e Si (come nella tabella della notte). Con 0 eventi il
limite al 68% (1.14 / T). MC ideale; in fondo lo scenario con la luce dei dati, ε = 23%."""))

C.append(code(r'''# ===================== CONFIGURAZIONE =====================
import glob, os
import numpy as np
import pandas as pd
import uproot
%matplotlib inline
import matplotlib.pyplot as plt

QUI = "/Users/benussi/Testbeam2026_WC_pannelli/Analysis_lastra"
OUT = QUI + "/tabella_guide"
os.makedirs(OUT, exist_ok=True)
SCI_PROD, S_LASTRA = 1000, 100.0   # scintillazione prodotta e quella da mostrare (fotoni/MeV)
RATE_RIGHE_HZ, RATE_CATTURE_HZ, MUONI_AL_GIORNO = 13832.0, 0.0247, 55.4
EPS = 0.23
SEME = 20261210
SOGLIE = np.arange(1, 41)
SOGLIE_TAB = (1, 2, 3, 4, 5, 6, 8, 10, 12, 15, 20)
TAU_S = 0.2e-3
_WL = [230, 250, 275, 300, 350, 400, 450, 475, 500, 520, 550, 600, 650, 700]
_S = [1.6, 17, 43.5, 83, 121, 130, 125, 106, 97.7, 90, 58, 30.6, 9.5, 1.12]   # mA/W, H10721-210 = H13543-200
QE = (np.array(_WL), np.array([s * 1e-3 * 1239.84 / w for s, w in zip(_S, _WL)]))
CFG = "s1mm_fondo_rifl_ej286_fettine_w4p5_rb15_h0_rf10_sc%d" % SCI_PROD
FILE_LASTRA = {"muoni": QUI + "/mc_fase1/muoni_%s_notte_*.root" % CFG, "righe": QUI + "/mc_fase1/gamma_%s_notte_*.root" % CFG,
               "catture Fe": QUI + "/mc_fase1/cattfe_%s_notte_*.root" % CFG, "catture Si": QUI + "/mc_fase1/cattsi_%s_notte_*.root" % CFG}
FILE_FIBRE = {"muoni": QUI + "/mc_fase0/muoni_f0c_*.root", "righe": QUI + "/mc_fase0/gamma_f0c_*.root"}
# opzioni: nome -> (guida, variante del bilancio), 1 mm
OPZIONI = {"caramella, alluminio 90%": ("caramella", "base"),
           "pila, alluminio 90%": ("pila", "base"),
           "pila alta, alluminio 90%": ("pila alta", "base"),
           "caramella, specchio 98%": ("caramella", "rifl0p98"),
           "pila alta, specchio 98%": ("pila alta", "rifl0p98"),
           "caramella, alluminio bagnato": ("caramella", "veloacqua"),
           "pila alta, alluminio bagnato": ("pila alta", "veloacqua"),
           "caramella, specchio 98% bagnato": ("caramella", "rifl0p98velo"),
           "pila alta, specchio 98% bagnato": ("pila alta", "rifl0p98velo")}
STILE = {"caramella, alluminio 90%": ("tab:blue", "o"), "pila, alluminio 90%": ("tab:red", "s"),
         "pila alta, alluminio 90%": ("tab:orange", "D"), "caramella, specchio 98%": ("tab:purple", "^"),
         "pila alta, specchio 98%": ("tab:green", "v"), "caramella, alluminio bagnato": ("tab:gray", "P"),
         "pila alta, alluminio bagnato": ("tab:brown", "X"), "caramella, specchio 98% bagnato": ("tab:cyan", "<"),
         "pila alta, specchio 98% bagnato": ("tab:red", ">"), "fibre non scintillanti": ("tab:pink", "h"),
         "fibre di oggi (scintillanti)": ("tab:olive", "*")}
SENS = pd.read_csv(QUI + "/bilancio_pila/sensibilita_fotoni_lastra.csv")
SENS = SENS[SENS["spessore"] == 1].set_index(["guida", "variante"])["al PMT %"]
R = {k: SENS[g, v] / SENS["caramella", "base"] for k, (g, v) in OPZIONI.items()}
print("fattori r (fotoni al PMT rispetto alla caramella d'alluminio, sorgente di fotoni nella lastra, 1 mm):")
for k, r in R.items():
    print(f"  {k:32s} {SENS[OPZIONI[k]]:5.2f}%  r = {r:.3f}")
plt.rcParams.update({"font.size": 11})


def leggi(schema, muoni):
    """Fotoni arrivati ai PMT (con la QE gia' tirata), come in produzione_notte; v = numero casuale per il riscalamento"""
    F, EV, gen = [], [], 0
    rng = np.random.default_rng(SEME)
    for k, f in enumerate(x for x in sorted(glob.glob(schema)) if os.path.exists(x[:-5] + ".ok")):
        u = uproot.open(f)
        gen += int(u["Run"].arrays(library="pd").N_generated.sum())
        fo = u["Fotoni"].arrays(["EventID", "E_Hit_eV", "PMT_ID", "Origine"], library="pd")
        fo = fo[rng.random(len(fo)) < np.interp(1239.84 / fo.E_Hit_eV.values, *QE, left=0, right=0)]
        fo["ev"] = fo.EventID.values.astype(np.int64) + k * 10**9
        fo["u"] = rng.random(len(fo)); fo["v"] = rng.random(len(fo))
        F.append(fo[["ev", "PMT_ID", "Origine", "u", "v"]])
        if muoni:
            e = u["Eventi"].arrays(["EventID", "TrackL_water_mm"], library="pd")
            EV.append(e[e.TrackL_water_mm > 0].EventID.values.astype(np.int64) + k * 10**9)
    return pd.concat(F, ignore_index=True), (np.concatenate(EV) if muoni else None), gen


def conta(fo, eventi, scint_org, s_keep, r=1.0, seme=0):
    """PE per PMT per evento; scintillazione tenuta con probabilita' s_keep; trasporto riscalato di r"""
    tieni = (fo.Origine.values != scint_org) | (fo.u.values < s_keep)
    if r < 1:
        tieni &= fo.v.values < r
    n = fo[tieni].groupby(["ev", "PMT_ID"]).size().unstack(fill_value=0).reindex(columns=[0, 1], fill_value=0)
    if eventi is None:
        eventi = n.index.values
    a, b = n[0].reindex(eventi, fill_value=0).values, n[1].reindex(eventi, fill_value=0).values
    if r > 1:
        rng = np.random.default_rng(SEME + seme)
        a, b = a + rng.poisson((r - 1) * a), b + rng.poisson((r - 1) * b)
    return a, b


LASTRA = {k: leggi(f, k == "muoni") for k, f in FILE_LASTRA.items()}
FIBRE = {k: leggi(f, k == "muoni") for k, f in FILE_FIBRE.items()}
ESPO = {"righe": LASTRA["righe"][2] / RATE_RIGHE_HZ, "catture Fe": LASTRA["catture Fe"][2] / RATE_CATTURE_HZ,
        "catture Si": LASTRA["catture Si"][2] / RATE_CATTURE_HZ}
print("lastra: %d muoni nell'acqua (%.0f giorni); gamma a righe %.0f s; catture %.0f e %.0f giorni" % (
    len(LASTRA["muoni"][1]), LASTRA["muoni"][2] / MUONI_AL_GIORNO, ESPO["righe"], ESPO["catture Fe"] / 86400, ESPO["catture Si"] / 86400))


def configurazioni(eps=1.0):
    """Per ogni opzione: PE dei muoni e dei gamma, con il trasporto riscalato di r * eps"""
    conf = {}
    for i, (nome, r) in enumerate(R.items()):
        f = r * eps
        mu = conta(LASTRA["muoni"][0], LASTRA["muoni"][1], 5, S_LASTRA / SCI_PROD, f, 10 * i)
        g = {k: conta(LASTRA[k][0], None, 5, S_LASTRA / SCI_PROD, f, 10 * i + j + 1)
             for j, k in enumerate(("righe", "catture Fe", "catture Si"))}
        conf[nome] = dict(mu=mu, g=g, T=dict(ESPO))
    for nome, keep in (("fibre non scintillanti", 0.0), ("fibre di oggi (scintillanti)", 3000 / 7000)):
        mu = conta(FIBRE["muoni"][0], FIBRE["muoni"][1], 1, keep, eps, 90)
        conf[nome] = dict(mu=mu, g={"righe": conta(FIBRE["righe"][0], None, 1, keep, eps, 91)},
                          T={"righe": FIBRE["righe"][2] / RATE_RIGHE_HZ})
    return conf


def rate(d, n):
    """Falsi con A∩B >= n: righe + la cattura piu' alta; e se le righe sono 0 (limite)"""
    kk = int(((d["g"]["righe"][0] >= n) & (d["g"]["righe"][1] >= n)).sum())
    cat = [int(((d["g"][k][0] >= n) & (d["g"][k][1] >= n)).sum()) / d["T"][k] for k in d["g"] if k.startswith("catture")]
    return kk / d["T"]["righe"] + (max(cat) if cat else 0.0), kk == 0


def tabelle(conf, soglie=SOGLIE_TAB):
    E, F = {}, {}
    for nome, d in conf.items():
        a, b = d["mu"]
        E[nome] = {"PE per PMT": 0.5 * (a.mean() + b.mean()), **{f"≥{n}": 100 * ((a >= n) & (b >= n)).mean() for n in soglie}}
        F[nome] = {}
        for n in soglie:
            x, zero = rate(d, n)
            F[nome][f"≥{n}"] = -(x + 1.14 / d["T"]["righe"]) if zero else x
    return pd.DataFrame(E).T, pd.DataFrame(F).T


def punti_di_lavoro(conf):
    righe = []
    for nome, d in conf.items():
        a, b = d["mu"]
        for lim in (0.1, 0.01):
            r = {"opzione": nome, "falsi <": f"{lim:g} Hz"}
            for n in SOGLIE:
                x, zero = rate(d, n)
                xx = x + (1.14 / d["T"]["righe"] if zero else 0.0)
                if xx < lim:
                    r.update({"n [PE]": n, "efficienza muoni [%]": round(100 * ((a >= n) & (b >= n)).mean(), 1),
                              "falsi [Hz]": ("< %.2g" % xx) if zero else "%.3g" % x,
                              "tempo morto τ=0.2 ms [%]": "%.2g" % (100 * xx * TAU_S)})
                    break
            else:
                r["n [PE]"] = "non raggiunto"
            righe.append(r)
    return pd.DataFrame(righe).set_index(["opzione", "falsi <"])


fmt_eff = lambda v: "%.1f" % v
fmt_hz = lambda v: ("< %.2g" % -v) if v < 0 else "%.3g" % v
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
'''))

C.append(md(r"""## 1. MC ideale: efficienza sui muoni e falsi contro la soglia A∩B ≥ n PE

Prima tabella: efficienza sui muoni che attraversano l'acqua [%] (e PE medi per PMT). Seconda: rate dei falsi [Hz]
(righe + cattura piu' alta; "< x" = nessun gamma a righe, limite al 68% piu' le catture).

**Attenzione alle colonne ≥1 e ≥2 per le opzioni con r > 1** (pila alta, specchio 98%): col riscalamento approssimato un
PMT con 0 PE resta a 0, quindi li' efficienza e falsi sono sottostimati. Dalla soglia 3 in su l'effetto e' trascurabile;
i punti di lavoro (n ≥ 4 nel MC ideale) non ne risentono, e con ε = 23% il riscalamento e' esatto."""))
C.append(code(r'''CONF = configurazioni(1.0)
EFF, FALSI = tabelle(CONF)
display(EFF.style.format({c: fmt_eff for c in EFF.columns}).set_caption("Efficienza sui muoni [%], MC ideale, S = 100 fotoni/MeV"))
display(FALSI.style.format(fmt_hz).set_caption("Rate dei falsi [Hz], MC ideale"))
EFF.to_csv(OUT + "/efficienza_muoni.csv"); FALSI.to_csv(OUT + "/falsi_hz.csv")
'''))
C.append(md(r"""## 2. Punti di lavoro: prima soglia con falsi < 0.1 Hz e < 0.01 Hz"""))
C.append(code(r'''PL = punti_di_lavoro(CONF)
display(PL)
PL.to_csv(OUT + "/punti_di_lavoro.csv")
'''))
C.append(md(r"""## 3. Efficienza sui muoni contro falsi

Ogni punto e' una soglia A∩B ≥ n PE (etichette: n). A sinistra le guide con l'alluminio e le fibre; a destra specchio
98% e incarti bagnati, con la caramella d'alluminio come riferimento."""))
C.append(code(r'''def disegna(conf, ylim, etichette, titolo, nome_file):
    fig, axs = plt.subplots(1, 2, figsize=(16, 6.5), sharey=True)
    for ax, gruppo in zip(axs, GRUPPI):
        for nome in gruppo:
            d = conf[nome]; a, b = d["mu"]; col, mk = STILE[nome]
            xs, ys = [], []
            for n in SOGLIE:
                x, zero = rate(d, n)
                if zero: break
                xs.append(x); ys.append(100 * ((a >= n) & (b >= n)).mean())
            ax.plot(xs, ys, marker=mk, ms=6, color=col, lw=1.3, label=nome)
            for n in etichette:
                if n - 1 < len(xs) and ys[n - 1] > ylim[0]:
                    ax.annotate(str(n), (xs[n - 1], ys[n - 1]), textcoords="offset points", xytext=(5, 4), fontsize=8, color=col)
        ax.set(xscale="log", xlabel="falsi (gamma a righe + catture) [Hz]", xlim=(3e-4, 100)); ax.grid(alpha=0.3)
        ax.axvline(0.1, color="0.5", lw=0.8); ax.axvline(0.01, color="0.5", lw=0.8); ax.legend(fontsize=9, loc="lower right")
    axs[0].set(ylabel="efficienza sui muoni, A∩B ≥ n PE [%]", ylim=ylim)
    axs[0].set_title("Guide con l'alluminio (90%), e le fibre"); axs[1].set_title("Specchio 98% e incarti bagnati")
    fig.suptitle(titolo)
    fig.tight_layout(); fig.savefig(OUT + "/" + nome_file, dpi=130); plt.show()


GRUPPI = [["caramella, alluminio 90%", "pila, alluminio 90%", "pila alta, alluminio 90%", "fibre non scintillanti"],
          ["caramella, alluminio 90%", "pila alta, specchio 98%", "caramella, alluminio bagnato",
           "caramella, specchio 98% bagnato", "pila alta, specchio 98% bagnato"]]
disegna(CONF, (60, 101), (3, 5, 8, 12), "MC ideale, lastra 1 mm, scintillazione 100 fotoni/MeV (stima riscalando la produzione della notte)",
        "efficienza_contro_falsi.png")
'''))
C.append(md(r"""## 4. Con la luce dei dati (ε = 23%)

Ogni PE sopravvive con probabilita' 23% (come in `produzione_notte.ipynb`, sezione 5): qui il riscalamento e' sempre
esatto, perche' r · ε < 1."""))
C.append(code(r'''CONF_EPS = configurazioni(EPS)
EFF_E, FALSI_E = tabelle(CONF_EPS, soglie=(1, 2, 3, 4, 5, 6, 8))
display(EFF_E.style.format({c: fmt_eff for c in EFF_E.columns}).set_caption("Efficienza sui muoni [%], ε = 23%"))
display(FALSI_E.style.format(fmt_hz).set_caption("Rate dei falsi [Hz], ε = 23%"))
PL_E = punti_di_lavoro(CONF_EPS)
display(PL_E)
PL_E.to_csv(OUT + "/punti_di_lavoro_eps23.csv")
disegna(CONF_EPS, (0, 101), (1, 2, 3, 4, 5), "Luce dei dati, ε = 23% (stima riscalando la produzione della notte)",
        "efficienza_contro_falsi_eps23.png")
'''))
C.append(md(r"""## 5. Conclusioni (10/12/2026, stima)

Controllo: la caramella d'alluminio rifatta qui (r = 1) ridà la tabella della notte entro 0.2 punti (93.8% a n = 7,
90.5% a n = 11; la notte 93.7% e 90.7%: cambia solo il seme della QE).

1. **MC ideale: a falsi fissati le opzioni asciutte sono tutte uguali entro ~1 punto.** Con falsi < 0.1 Hz: caramella
   93.8%, pila 93.0%, pila alta 93.1%, caramella con specchio 98% 92.9%, pila alta con specchio 98% 92.7%; con falsi
   < 0.01 Hz tutte fra 89.9% e 90.5%. Piu' luce alza insieme muoni e gamma (stessa guida per tutti e due): la soglia
   sale (da 7 a 10 PE a 0.1 Hz) e l'efficienza resta quella. Il limite a ~93% sono i muoni che fanno poca strada
   nell'acqua, non la luce.
2. **MC ideale, bagnato:** la caramella scende a 91.7% (0.1 Hz) e 88.1% (0.01 Hz); la pila alta bagnata resta a 93.4%
   e 89.3%, come asciutta.
3. **Con la luce dei dati (ε = 23%) la luce conta.** Falsi < 0.1 Hz / < 0.01 Hz:

   | opzione | < 0.1 Hz | < 0.01 Hz |
   |---|---|---|
   | caramella, alluminio 90% | 87.8% (n = 3) | 83.5% (n = 4) |
   | pila, alluminio 90% | 85.8% (3) | 80.8% (4) |
   | pila alta, alluminio 90% | 88.5% (3) | 84.6% (4) |
   | caramella, specchio 98% | 89.8% (3) | 83.5% (5) |
   | **pila alta, specchio 98%** | **90.7% (3)** | **85.2% (5)** |
   | caramella, alluminio bagnato | 76.7% (2) | 60.6% (3) |
   | pila alta, alluminio bagnato | 84.2% (3) | 78.4% (4) |
   | caramella, specchio 98% bagnato | 83.0% (3) | 77.0% (4) |
   | **pila alta, specchio 98% bagnato** (la produzione su Bouchet) | **90.1% (3)** | **84.1% (5)** |
   | fibre non scintillanti | 36.6% (2) | - |

   La pila alta con lo specchio 98% guadagna ~3 punti sulla caramella d'alluminio a 0.1 Hz e ~2 a 0.01 Hz; bagnata la
   caramella crolla (−11 e −23 punti), la pila alta perde 3-5 punti; con lo specchio 98% la pila alta bagnata
   (90.1% e 84.1%) resta praticamente dove sta asciutta (90.7% e 85.2%).
4. **Tempo morto:** a tutti questi punti di lavoro < 0.002% a τ = 0.2 ms.

**Limiti:** e' una stima: la produzione della notte (caramella) riscalata col rapporto di trasmissione dei mini-MC,
uguale per tutti gli eventi; il riscalamento verso l'alto (r > 1) e' approssimato. Con ε = 23% le soglie sono di 2-5 PE:
li' il buio dei PMT nella coincidenza non e' piu' trascurabile e non e' incluso. Una tabella vera per un'opzione vuole
la sua produzione (muoni AGATA 1 anno e gamma a righe)."""))

nb = nbf.v4.new_notebook(); nb.cells = C
nb.metadata["kernelspec"] = {"name": "jupyter-global", "display_name": "jupyter-global", "language": "python"}
nbf.write(nb, QUI + "/tabella_guide.ipynb")
print("scritto tabella_guide.ipynb")
