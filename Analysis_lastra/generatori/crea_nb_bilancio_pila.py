"""Bilancio della guida a pila contro la caramella (2026-12-10 pomeriggio), dai mini-MC di bilancio_pila.sh (pila) e
bilancio_guida.sh (caramella, stamattina). Utente: "mettila nel MC e fai i test che abbiamo fatto questa mattina anche
per la pila e confrontiamo i risultati".

    python crea_nb_bilancio_pila.py   ->   ../bilancio_pila.ipynb
    ~/venvs/jupyter-global/bin/jupyter nbconvert --to notebook --execute --inplace bilancio_pila.ipynb
"""
import nbformat as nbf

QUI = "/Users/benussi/Testbeam2026_WC_pannelli/Analysis_lastra"
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []
C.append(md(r"""# Guida a pila contro caramella: gli stessi mini-MC (10/12/2026, pomeriggio)

**Domanda:** la guida a pila, senza torsione, porta al PMT piu' luce delle fettine a caramella? E reagisce allo stesso
modo a facce della lastra, avvolgimento e specchio?

**Le tre guide** (tutto il resto uguale: lastra di EJ-286 sul fondo, curva da 15 mm, specchio R 90% con velo d'aria
su bordi e strisce, PMT H13543 sul coperchio, Teflon, scintillazione della lastra spenta):
- **caramella**: le fettine da 4.5 mm di stamattina (`bilancio_guida.ipynb`), 72 per lato con 1 mm, 36 con 2 mm;
- **pila** (`/wc/lastra/guida pila`, nel MC da oggi): 18 strisce da 18 mm per lato con 1 mm (9 con 2 mm), S nello
  spessore in 28 mm, poi ventaglio nel piano fino al PMT, impilate in 18 × 18 mm. Niente torsione;
- **pila alta** (`/wc/lastra/ventaglioPila tutto`): ventaglio su tutta l'altezza, sovrapposto alla S, con gli strati
  alternati (prima le strisce pari, poi le dispari: due strisce vicine sul bordo devono stare lontane nella pila,
  se no si compenetrano prima che la S le separi). Controllo delle sovrapposizioni di Geant4 pulito per tutte.

**I test**, gli stessi di stamattina (`generatori/bilancio_pila.sh`): 10⁵ fotoni con lo spettro dell'EJ-286 nati nella
lastra piana (e nella curva), le varianti delle superfici, e i muoni verticali da 10 GeV (500, varianti 300). Per la
pila alta solo le varianti della guida.

**Il tetto del ventaglio** viene da `confronto_guide.ipynb` (biliardo 2D con pareti perfette = limite dell'étendue):
e' il massimo che il ventaglio da solo lascia passare.

**Codice:** la regressione della caramella e' identica bit per bit ai file di stamattina (Destino e Fotoni dei primi
3000 eventi): l'aggiunta della pila non ha cambiato nient'altro."""))

C.append(code(r'''# ===================== CONFIGURAZIONE =====================
import numpy as np
import pandas as pd
import uproot
%matplotlib inline
import matplotlib.pyplot as plt
from scipy.stats import beta

QUI = "/Users/benussi/Testbeam2026_WC_pannelli/Analysis_lastra"
OUT = QUI + "/bilancio_pila"
SPESSORI = [1, 2]
# guida -> (cartella dei mini-MC, prefisso dei file)
GUIDE = {"caramella": (QUI + "/bilancio_guida/mc", ""),
         "pila": (QUI + "/bilancio_pila/mc", "pila_"),
         "pila alta": (QUI + "/bilancio_pila/mc", "pilaalta_")}
TETTO = pd.read_csv(QUI + "/confronto_guide/tetto_ventaglio.csv")   # biliardo 2D del ventaglio, pareti perfette
COL = {"caramella": "tab:blue", "pila": "tab:red", "pila alta": "tab:orange"}
MRK = {"caramella": "o", "pila": "s", "pila alta": "D"}
TRATTI = {0: "acqua", 1: "lastra piana", 2: "curva della lastra", 3: "tratto verticale",
          4: "strisce: 1° tratto (torsione | S)", 5: "strisce: curve e corsie | ventaglio (|y| > 9)",
          6: "strisce: convergenza | sopra il PMT (|y| ≤ 9)", 7: "blocchetto", 8: "PMT", 9: "altro"}
MECC = ["uscito nell'acqua", "assorbito sullo specchio", "assorbito nella plastica", "riassorbito dal WLS", "altro"]
# QE dell'H13543-200 = H10721-210 (stesso ultra bialkali), come stamattina
_WL = [230, 250, 275, 300, 350, 400, 450, 475, 500, 520, 550, 600, 650, 700]
_S = [1.6, 17, 43.5, 83, 121, 130, 125, 106, 97.7, 90, 58, 30.6, 9.5, 1.12]   # mA/W
QE_WL, QE_V = np.array(_WL), np.array([s * 1e-3 * 1239.84 / w for s, w in zip(_S, _WL)])
plt.rcParams.update({"font.size": 11})
import os; os.makedirs(OUT, exist_ok=True)


def cp(k, n, cl=0.6827):
    a = (1 - cl) / 2
    return (beta.ppf(a, k, n - k + 1) if k > 0 else 0.0), (beta.ppf(1 - a, k + 1, n - k) if k < n else 1.0)


def file(g, nome):
    cartella, pref = GUIDE[g]
    f = f"{cartella}/{pref}{nome}.root"
    if not os.path.exists(f):   # varianti col Teflon della caramella: con le altre in bilancio_pila/mc
        f = f"{QUI}/bilancio_pila/mc/{pref or 'caramella_'}{nome}.root"
    return f


def carica(g, nome):
    f = uproot.open(file(g, nome))
    d = pd.DataFrame(f["Destino"].arrays(library="np"))
    fo = pd.DataFrame(f["Fotoni"].arrays(["EventID", "E_Hit_eV", "PMT_ID"], library="np"))
    gen = int(f["Run"].arrays(library="np")["N_generated"].sum())
    return d, fo, gen


def luogo_meccanismo(d):
    usc = d["Tratto_uscita"].values >= 0
    es = d["Esito"].values
    mecc = np.where(es == 0, "al PMT", np.where(usc, MECC[0], np.where(es == 3, MECC[1], np.where(es == 1, MECC[2],
                    np.where(es == 2, MECC[3], MECC[4])))))
    luogo = np.where(es == 0, 8, np.where(usc, d["Tratto_uscita"].values, d["Tratto_fine"].values))
    return mecc, luogo


def bilancio(d):
    mecc, luogo = luogo_meccanismo(d)
    t = pd.crosstab(pd.Series([TRATTI[k] for k in luogo], name="tratto"), pd.Series(mecc, name="meccanismo"))
    t = 100 * t / len(d)
    ordine = [TRATTI[k] for k in (1, 2, 3, 4, 5, 6, 7, 8, 9, 0) if TRATTI[k] in t.index]
    t = t.reindex(ordine).fillna(0.0)
    t["totale"] = t.sum(axis=1)
    return t.round(2)


def destino_entrati(d):
    """Per i fotoni entrati in una striscia: al PMT, persi nelle strisce, nel blocchetto, tornati indietro e persi altrove."""
    e = d[d["Fettina"] >= 0]
    mecc, luogo = luogo_meccanismo(e)
    es = e["Esito"].values
    return {"entrati": len(e),
            "trasmissione delle strisce %": 100 * np.mean(es == 0),
            "persi nelle strisce %": 100 * np.mean((es != 0) & np.isin(luogo, [4, 5, 6])),
            "di cui sullo specchio %": 100 * np.mean((es != 0) & np.isin(luogo, [4, 5, 6]) & (mecc == MECC[1])),
            "persi nel blocchetto %": 100 * np.mean((es != 0) & (luogo == 7)),
            "tornati indietro, persi altrove %": 100 * np.mean((es != 0) & ~np.isin(luogo, [4, 5, 6, 7]))}


def pe(fo):
    return np.interp(1239.84 / fo["E_Hit_eV"].values, QE_WL, QE_V, left=0, right=0)
'''))

# ---------------------------------------------------------------- 1. base
C.append(md(r"""## 1. Configurazione di partenza: fotoni nati nella lastra piana

Per 100 fotoni nati: quanti arrivano al PMT e quanti entrano nelle strisce; poi, per 100 fotoni entrati nelle
strisce: quanti arrivano al PMT (la trasmissione delle strisce), quanti si perdono dentro (e quanti di questi sullo
specchio), nel blocchetto, e quanti tornano indietro nella lastra e si perdono altrove."""))
C.append(code(r'''BASE, righe = {}, []
for g in GUIDE:
    for t in SPESSORI:
        d, fo, gen = carica(g, f"fotoni_lastra_s{t}mm_base")
        d = d[d["Nascita"] == 0]; BASE[g, t] = d
        k, n = int((d["Esito"] == 0).sum()), len(d)
        lo, hi = cp(k, n)
        righe.append({"guida": g, "spessore": t, "al PMT % dei nati": 100 * k / n, "err %": 50 * (hi - lo),
                      "entrati nelle strisce % dei nati": 100 * np.mean(d["Fettina"] >= 0), **destino_entrati(d)})
RIASS = pd.DataFrame(righe).set_index(["spessore", "guida"]).sort_index()
for t in SPESSORI:
    b = RIASS.loc[(t, "caramella"), "al PMT % dei nati"]
    RIASS.loc[t, "rispetto alla caramella"] = (RIASS.loc[t, "al PMT % dei nati"] / b).values
display(RIASS.round(2))
RIASS.to_csv(OUT + "/riassunto_fotoni_lastra.csv")
'''))
C.append(md(r"""### 1a. Dove escono dalla guida, per tratto (per 100 nati)

Stessi tratti di stamattina; nelle strisce il primo tratto e' la torsione (caramella) o la S (pila), il secondo le
curve e corsie o il ventaglio fuori da |y| ≤ 9 mm, l'ultimo la convergenza o la parte sopra il PMT. Sotto, il
bilancio completo (tratto × meccanismo) della pila."""))
C.append(code(r'''tab = {}
for g in GUIDE:
    for t in SPESSORI:
        tab[f"{g}, {t} mm"] = bilancio(BASE[g, t])["totale"]
TRATTI_TAB = pd.DataFrame(tab).fillna(0.0)
display(TRATTI_TAB.round(2))
for g in ["pila", "pila alta"]:
    for t in SPESSORI:
        print(f"\n=== {g}, {t} mm: bilancio per 100 fotoni nati nella lastra piana ===")
        display(bilancio(BASE[g, t]))
'''))

C.append(md(r"""### 1b. Striscia per striscia

Per i fotoni entrati in una striscia, la frazione che arriva a un PMT, secondo la posizione della striscia sul bordo
della lastra; la linea sottile e' il tetto del ventaglio (pareti perfette, solo il ventaglio)."""))
C.append(code(r'''PER_STR = {}
fig, axs = plt.subplots(1, 2, figsize=(15, 5.2), sharey=True)
for ax, t in zip(axs, SPESSORI):
    for g in GUIDE:
        e = BASE[g, t][BASE[g, t]["Fettina"] >= 0]
        nf = int(e["Fettina"].max()) + 1
        yb = -179 + (np.arange(nf) + 0.5) * 358 / nf
        k = e.groupby("Fettina")["Esito"].apply(lambda s: int((s == 0).sum())).reindex(range(nf), fill_value=0).values
        n = e.groupby("Fettina").size().reindex(range(nf), fill_value=0).values
        f = 100 * k / np.maximum(n, 1)
        lo, hi = 100 * np.array([cp(a, b) for a, b in zip(k, n)]).T
        PER_STR[g, t] = pd.DataFrame({"y": yb, "k": k, "n": n, "al PMT %": f})
        ax.errorbar(yb, f, yerr=[f - lo, hi - f], fmt=MRK[g], ms=4 if g == "caramella" else 6, lw=1, color=COL[g],
                    label=f"{g}: media {100 * k.sum() / n.sum():.1f}%")
    for var, g in (("di oggi (sopra la S)", "pila"), ("su tutta l'altezza", "pila alta")):
        v = TETTO[(TETTO["spessore"] == t) & (TETTO["variante"] == var)].sort_values("y0")
        ax.plot(v["y0"], 100 * v["passati"], "-", lw=1.0, color=COL[g], alpha=0.7,
                label=f"tetto del ventaglio, {g}: media {100 * v['passati'].mean():.0f}%")
    ax.set_xlabel("y della striscia sul bordo della lastra [mm]"); ax.set_title(f"{t} mm")
    ax.set_ylim(0, 132); ax.set_yticks(np.arange(0, 101, 20)); ax.grid(alpha=0.3); ax.legend(fontsize=9, loc="upper center", ncol=2)
axs[0].set_ylabel("al PMT, % di chi entra nella striscia")
fig.suptitle("Trasmissione delle strisce (fotoni nati nella lastra piana)")
fig.tight_layout(); fig.savefig(OUT + "/trasmissione_per_striscia.png", dpi=150); plt.show()
'''))

C.append(md(r"""### 1c. Dove muoiono i fotoni dentro le strisce

Quota del punto di perdita (assorbiti sullo specchio o nella plastica, o usciti) dei fotoni entrati nelle strisce, per
100 entrati; e la mappa (y, z) per la pila da 1 mm (lato −X riportato con y → −y)."""))
C.append(code(r'''fig, axs = plt.subplots(1, 2, figsize=(14, 4.4), sharey=True)
for ax, t in zip(axs, SPESSORI):
    for g in GUIDE:
        d = BASE[g, t]
        mecc, luogo = luogo_meccanismo(d)
        p = (d["Fettina"].values >= 0) & np.isin(luogo, [4, 5, 6]) & (d["Esito"].values != 0)
        n_in = np.sum(d["Fettina"].values >= 0)
        c, b = np.histogram(d["Zf_mm"].values[p], bins=np.arange(-34, 52, 2))
        ax.step(b[:-1], 100 * c / n_in, where="post", color=COL[g], lw=1.8, label=f"{g}: {100 * p.sum() / n_in:.1f} su 100")
    ax.set_xlabel("z del punto di perdita [mm]"); ax.set_title(f"{t} mm"); ax.grid(alpha=0.3); ax.legend()
axs[0].set_ylabel("persi per 2 mm, per 100 entrati")
fig.suptitle("Perdite dentro le strisce lungo la quota (la S della pila finisce a z = -5 mm con 1 mm)")
fig.tight_layout(); fig.savefig(OUT + "/perdite_nelle_strisce_z.png", dpi=150); plt.show()

fig, axs = plt.subplots(1, 2, figsize=(14, 4.6), sharey=True)
for ax, g in zip(axs, ["pila", "pila alta"]):
    d = BASE[g, 1]
    mecc, luogo = luogo_meccanismo(d)
    p = (d["Fettina"].values >= 0) & np.isin(luogo, [4, 5, 6]) & (d["Esito"].values != 0)
    y = np.where(d["Xf_mm"].values > 0, d["Yf_mm"].values, -d["Yf_mm"].values)[p]
    h = ax.hist2d(y, d["Zf_mm"].values[p], bins=[np.linspace(-180, 180, 73), np.linspace(-35, 52, 59)], cmap="viridis", cmin=1)
    fig.colorbar(h[3], ax=ax, label="fotoni persi per cella")
    ax.set_xlabel("y [mm]"); ax.set_title(f"{g}, 1 mm: {p.sum()} fotoni persi nelle strisce")
axs[0].set_ylabel("z [mm]")
fig.tight_layout(); fig.savefig(OUT + "/perdite_nella_pila_yz.png", dpi=150); plt.show()
'''))

C.append(md(r"""### 1d. Fotoni nati nella curva (controllo)

Fotoni nati nella curva del lato +X, subito sotto le strisce: la guida senza il trasporto lungo la lastra."""))
C.append(code(r'''righe = []
for g in GUIDE:
    for t in SPESSORI:
        d, fo, gen = carica(g, f"fotoni_curva_s{t}mm_base")
        d = d[d["Nascita"] == 0]
        righe.append({"guida": g, "spessore": t, "al PMT % dei nati": 100 * np.mean(d["Esito"] == 0),
                      "entrati nelle strisce % dei nati": 100 * np.mean(d["Fettina"] >= 0), **destino_entrati(d)})
display(pd.DataFrame(righe).set_index(["spessore", "guida"]).sort_index().round(2))
'''))

# ---------------------------------------------------------------- 2. sensibilita'
C.append(md(r"""## 2. Sensibilita' alle superfici e all'avvolgimento (fotoni nella lastra)

Le stesse varianti di stamattina: rugosita' e perdita a ogni urto sulle facce della lastra; velo d'acqua sotto lo
specchio; senza specchio; strisce ruvide (in Geant4 anche lo specchio diventa lambertiano: pessimistico); specchio
R 98%. Per la pila alta solo le varianti della guida."""))
C.append(code(r'''VARIANTI = [("base", "di partenza"), ("rug0p5", "rugosita' 0.5°"), ("rug1", "rugosita' 1°"), ("rug2", "rugosita' 2°"),
            ("rug3", "rugosita' 3°"), ("perd0p0005", "perdita 0.05%/urto"), ("perd0p001", "perdita 0.1%/urto"),
            ("perd0p002", "perdita 0.2%/urto"), ("perd0p005", "perdita 0.5%/urto"), ("veloacqua", "velo d'acqua"),
            ("nude", "senza specchio"), ("rugfet1", "strisce ruvide 1°"), ("rugfet3", "strisce ruvide 3°"),
            ("rifl0p98", "specchio R 98%"), ("teflon95", "Teflon R 95%"), ("teflon98", "Teflon R 98%"),
            ("teflon98velo", "Teflon R 98%, bagnato"), ("rifl0p98velo", "specchio R 98%, bagnato")]
righe = []
for g in GUIDE:
    for t in SPESSORI:
        for v, nome in VARIANTI:
            if not os.path.exists(file(g, f"fotoni_lastra_s{t}mm_{v}")): continue
            d, fo, gen = carica(g, f"fotoni_lastra_s{t}mm_{v}")
            d = d[d["Nascita"] == 0]
            n = len(d); k = int((d["Esito"] == 0).sum()); lo, hi = cp(k, n)
            e = d[d["Fettina"] >= 0]
            righe.append({"guida": g, "spessore": t, "variante": v, "descrizione": nome, "al PMT %": 100 * k / n,
                          "err %": 50 * (hi - lo), "entrati nelle strisce %": 100 * len(e) / n,
                          "trasmissione strisce %": 100 * np.mean(e["Esito"] == 0)})
SENS = pd.DataFrame(righe)
_b = SENS[SENS["variante"] == "base"].set_index(["guida", "spessore"])["al PMT %"]
SENS["rispetto alla base"] = SENS["al PMT %"].values / np.array([_b[(g, t)] for g, t in zip(SENS["guida"], SENS["spessore"])])
SENS.to_csv(OUT + "/sensibilita_fotoni_lastra.csv", index=False)
for t in SPESSORI:
    p = SENS[SENS["spessore"] == t].pivot_table(index="descrizione", columns="guida", values=["al PMT %", "rispetto alla base"],
                                                sort=False)
    print(f"=== {t} mm ==="); display(p.round(3))
'''))
C.append(code(r'''fig, axs = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
for g in ["caramella", "pila"]:
    for t, mf in ((1, None), (2, "none")):
        s = SENS[(SENS["guida"] == g) & (SENS["spessore"] == t)].set_index("variante")
        b = s.loc["base", "al PMT %"]
        for ax, x, v in ((axs[0], [0, 0.5, 1, 2, 3], ["base", "rug0p5", "rug1", "rug2", "rug3"]),
                         (axs[1], [0, 0.05, 0.1, 0.2, 0.5], ["base", "perd0p0005", "perd0p001", "perd0p002", "perd0p005"])):
            ax.errorbar(x, s.loc[v, "al PMT %"] / b, yerr=s.loc[v, "err %"] / b, fmt=MRK[g] + "-", ms=6, color=COL[g],
                        mfc=mf if mf else COL[g], label=f"{g}, {t} mm")
axs[0].set_xlabel("rugosita' delle facce della lastra, σα [gradi]")
axs[1].set_xlabel("perdita a ogni urto sulle facce della lastra [%]")
axs[0].set_ylabel("luce al PMT / facce perfette")
for ax in axs:
    ax.set_ylim(0, 1.05); ax.grid(alpha=0.3); ax.legend(fontsize=9)
fig.suptitle("Qualita' delle facce della lastra: caramella e pila")
fig.tight_layout(); fig.savefig(OUT + "/sensibilita_facce.png", dpi=150); plt.show()

V = ["base", "veloacqua", "nude", "rugfet1", "rugfet3", "rifl0p98"]
fig, axs = plt.subplots(1, 2, figsize=(16, 5.2), sharey=True)
for ax, t in zip(axs, SPESSORI):
    for i, g in enumerate(GUIDE):
        s = SENS[(SENS["guida"] == g) & (SENS["spessore"] == t)].set_index("variante")
        b = s.loc["base", "al PMT %"]
        xx = np.arange(len(V)) + (i - 1) * 0.25
        ax.errorbar(xx, s.loc[V, "al PMT %"], yerr=s.loc[V, "err %"], fmt=MRK[g], ms=7, color=COL[g],
                    label=f"{g} (partenza {b:.1f}%)")
        for x_, v in zip(xx, V):
            if v != "base":
                ax.text(x_, s.loc[v, "al PMT %"] + 0.6, "x%.2f" % (s.loc[v, "al PMT %"] / b), ha="center", fontsize=8,
                        color=COL[g], rotation=90, va="bottom")
    ax.set_xticks(range(len(V))); ax.set_xticklabels([dict(VARIANTI)[v] for v in V], rotation=20, ha="right")
    ax.set_title(f"{t} mm"); ax.set_ylim(0, 30); ax.grid(alpha=0.3); ax.legend(loc="upper left", fontsize=9)
axs[0].set_ylabel("fotoni al PMT per 100 nati nella lastra")
fig.suptitle("Avvolgimento e specchio delle strisce (accanto ai punti: rispetto alla partenza della stessa guida)")
fig.tight_layout(); fig.savefig(OUT + "/sensibilita_avvolgimento.png", dpi=150); plt.show()
'''))

# ---------------------------------------------------------------- 3. muoni
C.append(md(r"""### 2b. Incarto delle strisce: specchio o Teflon

Utente: "procedi con il teflon". `/wc/lastra/incartoStrisce teflon`: fra plastica e incarto resta il velo (aria, o
acqua se bagnato), quindi la riflessione totale sulle facce lisce non cambia; la luce che la supera trova un
diffusore lambertiano (il Teflon) invece dello specchio speculare. Dall'acqua l'incarto e' bianco, lambertiano con la
stessa riflettivita'. Bordi e curva della lastra restano con lo specchio R 90%. Teflon R 95% (nastro, pochi strati)
e 98% (Teflon spesso); per confronto lo specchio R 90% (alluminio, la partenza) e R 98% (film speculare tipo ESR),
asciutti e bagnati."""))
C.append(code(r'''VI = [("base", "specchio 90%"), ("rifl0p98", "specchio 98%"), ("teflon95", "Teflon 95%"), ("teflon98", "Teflon 98%"),
      ("veloacqua", "specchio 90%,\nbagnato"), ("rifl0p98velo", "specchio 98%,\nbagnato"), ("teflon98velo", "Teflon 98%,\nbagnato")]
fig, axs = plt.subplots(1, 2, figsize=(16, 5.4), sharey=True)
for ax, t in zip(axs, SPESSORI):
    for i, g in enumerate(GUIDE):
        s = SENS[(SENS["guida"] == g) & (SENS["spessore"] == t)].set_index("variante")
        b = s.loc["base", "al PMT %"]
        v = [x for x, _ in VI if x in s.index]
        xx = np.array([[x for x, _ in VI].index(x) for x in v]) + (i - 1) * 0.25
        ax.errorbar(xx, s.loc[v, "al PMT %"], yerr=s.loc[v, "err %"], fmt=MRK[g], ms=7, color=COL[g], label=g)
        for x_, vv in zip(xx, v):
            ax.text(x_, s.loc[vv, "al PMT %"] + 0.5, "%.1f%%" % s.loc[vv, "al PMT %"], ha="center", fontsize=8,
                    color=COL[g], rotation=90, va="bottom")
    ax.set_xticks(range(len(VI))); ax.set_xticklabels([n for _, n in VI])
    ax.set_title(f"{t} mm"); ax.set_ylim(0, 27); ax.grid(alpha=0.3); ax.legend(loc="upper right", fontsize=9)
axs[0].set_ylabel("fotoni al PMT per 100 nati nella lastra [%]")
fig.suptitle("Incarto delle strisce: specchio o Teflon, asciutto o bagnato")
fig.tight_layout(); fig.savefig(OUT + "/incarto_strisce.png", dpi=150); plt.show()
tab = SENS[SENS["variante"].isin([x for x, _ in VI])].pivot_table(index=["spessore", "descrizione"], columns="guida",
                                                                    values="al PMT %", sort=False)
display(tab.round(2))
'''))

C.append(md(r"""## 3. Muoni verticali: la catena completa

Muoni da 10 GeV verticali, uniformi sull'acqua (500 nella configurazione di partenza, 300 per le varianti). Per 100
fotoni Cherenkov nati nell'acqua: quanti ne assorbe il colorante della lastra (cattura), e dei riemessi quanti
arrivano al PMT. PE per PMT = fotoni al vetro × QE (MC ideale)."""))
C.append(code(r'''righe = []
for g in GUIDE:
    for t in SPESSORI:
        for v in ["base", "veloacqua", "rug1", "perd0p001"]:
            nome = f"muoni_s{t}mm_{v}"
            if not os.path.exists(file(g, nome)): continue
            d, fo, gen = carica(g, nome)
            cartella, pref = GUIDE[g]
            c = pd.read_csv(f"{cartella}/{pref}{nome}.catena.csv")
            w = d[d["Nascita"] == 1]
            pe_ev = np.zeros((gen, 2))
            np.add.at(pe_ev, (fo["EventID"].values, np.clip(fo["PMT_ID"].values, 0, 1)), pe(fo))
            righe.append({"guida": g, "spessore": t, "variante": v, "muoni": gen,
                          "cattura nella lastra %": 100 * c["cer_wls_lastra"].sum() / c["cer_nati"].sum(),
                          "riemessi al PMT %": 100 * np.mean(w["Esito"] == 0),
                          "PE per PMT (media)": pe_ev.mean(), "errore": pe_ev.std() / np.sqrt(pe_ev.size),
                          "PE per PMT (mediana)": np.median(pe_ev)})
MU = pd.DataFrame(righe)
MU["rispetto alla caramella"] = MU.apply(lambda r: r["PE per PMT (media)"] / MU.loc[
    (MU["guida"] == "caramella") & (MU["spessore"] == r["spessore"]) & (MU["variante"] == r["variante"]),
    "PE per PMT (media)"].iloc[0], axis=1)
display(MU.set_index(["spessore", "variante", "guida"]).sort_index().round(3))
MU.to_csv(OUT + "/muoni_verticali.csv", index=False)

fig, ax = plt.subplots(figsize=(8.5, 4.6))
VM = ["base", "veloacqua", "rug1", "perd0p001"]
NOMI = {"base": "di partenza", "veloacqua": "velo d'acqua", "rug1": "rugosita' 1°", "perd0p001": "perdita 0.1%/urto"}
for i, g in enumerate(GUIDE):
    for t, mf in ((1, None), (2, "none")):
        m = MU[(MU["guida"] == g) & (MU["spessore"] == t)].set_index("variante").reindex(VM)
        xx = np.arange(len(VM)) + (i - 1) * 0.22 + (t - 1.5) * 0.08
        ax.errorbar(xx, m["PE per PMT (media)"], yerr=m["errore"], fmt=MRK[g], ms=7, color=COL[g],
                    mfc=mf if mf else COL[g], label=f"{g}, {t} mm")
ax.set_xticks(range(len(VM))); ax.set_xticklabels([NOMI[v] for v in VM])
ax.set_ylabel("PE per PMT per muone (media)"); ax.set_ylim(0, None); ax.grid(alpha=0.3); ax.legend(fontsize=9, ncol=3)
ax.set_title("Muoni verticali da 10 GeV, MC ideale")
fig.tight_layout(); fig.savefig(OUT + "/muoni_verticali.png", dpi=150); plt.show()
'''))

C.append(md(r"""## 4. Conclusioni (10/12/2026)

1. **Configurazione di partenza** (asciutta, specchio R 90%). Fotoni al PMT per 100 nati nella lastra, e PE per PMT
   per muone verticale:

   | | caramella | pila | pila alta |
   |---|---|---|---|
   | 1 mm, fotoni | 15.1% | 13.5% (x0.89) | **16.0% (x1.06)** |
   | 1 mm, muoni | 41.3 PE | 38.2 PE (x0.92) | **45.6 PE (x1.10)** |
   | 2 mm, fotoni | 11.8% | 8.5% (x0.71) | 10.1% (x0.85) |
   | 2 mm, muoni | 34.4 PE | 24.9 PE (x0.72) | 30.5 PE (x0.89) |

   La pila disegnata e' un po' peggio della caramella con 1 mm e molto peggio con 2 mm; la pila alta e' la migliore
   con 1 mm, ma non con 2 mm.
2. **La pila resta lontana dal suo tetto.** Le strisce trasmettono il 26% (pila) e il 33% (pila alta) di chi ci
   entra, contro un tetto del ventaglio del 47% e del 59%; la caramella il 29%. Le strisce centrali arrivano al 45-50%
   (tetto 97%); quelle di bordo al 14-19%, **meno della caramella** (21-25%). Torna indietro nella lastra il 49%
   (pila) e il 47% (pila alta) di chi entra, contro il 41% della caramella; dentro le strisce se ne perde meno (25% e
   20% contro 30%), quasi tutto sullo specchio. La pila perde dove il ventaglio e' piu' ripido (z da 0 a 20 mm, sopra
   la S); la caramella all'inizio della torsione e nelle risalite.
3. **Il vantaggio vero della pila: l'avvolgimento bagnato.** Con l'acqua sotto lo specchio la caramella perde x0.44,
   la pila x0.73 e la pila alta x0.77 (1 mm). Bagnate: caramella 6.7%, pila 9.8%, **pila alta 12.4%** dei fotoni
   (x1.85 sulla caramella); muoni 18.1 contro 28.0 PE per PMT (pila). Spiegazione probabile: la pila si piega solo
   attorno a y e le sue facce larghe restano parallele a quelle della lastra, quindi la luce che la lastra nuda
   intrappola contro l'acqua resta intrappolata anche nelle strisce; la torsione della caramella mescola le direzioni
   e manda luce sulle facce fuori dal cono che l'acqua trattiene. Anche le strisce ruvide pesano meno (1°: x0.83 e
   x0.89 contro x0.74).
4. **Lo svantaggio: la qualita' delle facce della lastra pesa di piu'.** Rugosita' 1°: x0.60 contro x0.70 (1 mm),
   x0.65 contro x0.74 (2 mm); perdita 0.1% a urto: x0.82 contro x0.87. Muoni a 1°: 23.3 contro 30.4 PE. Probabilmente
   perche' la pila rimanda piu' luce nella lastra (49% contro 41%), e quella luce ha una seconda occasione solo se la
   lastra e' buona.
5. **Specchio R 98%:** la pila ci guadagna di piu' (x1.31 e x1.24 contro x1.18): 1 mm caramella 17.9%, pila 17.7%,
   pila alta 19.9%.
6. **2 mm:** la pila e' sempre peggio (x0.71-0.85). Con 9 strisce da 2 mm la S ha R/t ~ 9 invece di 16 e le strisce
   tornano indietro ancora di piu' (59% contro 50%).

7. **Teflon al posto dello specchio** (sezione 2b, utente: "procedi con il teflon"). Asciutto, il Teflon R 95-98%
   (diffuso) vale quanto lo specchio d'alluminio R 90% (speculare): 1 mm caramella 14.4-14.9% contro 15.1%, pila
   12.9-13.8% contro 13.5%, pila alta 16.3-16.7% contro 16.0%. Lo specchio speculare R 98% e' meglio di tutti (17.9%,
   17.7%, 19.9%). **Bagnato il Teflon e' peggio dello specchio**: pila alta 9.8% contro 12.4%, pila 5.8% contro 9.8%,
   caramella 5.8% contro 6.7%. La riflessione diffusa rimanda la luce in tutte le direzioni, anche indietro e fuori
   dal cono che l'acqua trattiene, mentre lo specchio conserva gli angoli: per la pila, che vive di quel cono, e' il
   vantaggio che conta. In piu' il Teflon spesso non sta nella pila (18 strisce da 1 mm in 18 mm).
8. **Specchio 98% bagnato** (la configurazione della produzione su Bouchet, `docker/produzione_pila_bouchet.md`):
   pila alta 18.65% (asciutta 19.86%: l'acqua costa solo x0.94), caramella 11.8% (asciutta 17.9%: x0.66).

**In sintesi:** con 1 mm la pila alta da' un po' piu' luce della caramella all'asciutto (+6% fotoni, +10% muoni), e
quasi il doppio se l'avvolgimento si bagna; e' piu' semplice da costruire (18 pezzi per lato, nessuna torsione), ma
vuole gli strati alternati nella pila, i bordi tagliati lucidi e facce della lastra buone. Con 2 mm resta meglio la
caramella. Per l'incarto: uno specchio speculare sottile (alluminio, o meglio un film tipo ESR), non il Teflon.

**Limiti:** MC ideale (facce perfette salvo le varianti, specchio speculare); bordi tagliati della pila perfetti;
spessore degli incarti trascurato (0.02 mm fra le strisce); le strisce della pila alta sono incastrate con strati
alternati, da verificare meccanicamente."""))

nb = nbf.v4.new_notebook(); nb.cells = C
nb.metadata["kernelspec"] = {"name": "jupyter-global", "display_name": "jupyter-global", "language": "python"}
nbf.write(nb, QUI + "/bilancio_pila.ipynb")
print("scritto bilancio_pila.ipynb")
