"""Bilancio della guida di luce lastra -> curva -> fettine -> PMT (2026-12-10), dai mini-MC di bilancio_guida.sh.

    python crea_nb_bilancio_guida.py   ->   ../bilancio_guida.ipynb
    ~/venvs/jupyter-global/bin/jupyter nbconvert --to notebook --execute --inplace bilancio_guida.ipynb
"""
import nbformat as nbf

QUI = "/Users/benussi/Testbeam2026_WC_pannelli/Analysis_lastra"
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []
C.append(md(r"""# Bilancio della guida di luce: lastra → curva → fettine → PMT (10/12/2026)

**Domanda:** dove si perde la luce riemessa dalla lastra prima di arrivare al PMT, e quanto il risultato dipende
dalla qualita' delle superfici (la domanda sul cladding) e dall'avvolgimento delle fettine.

**Configurazione di partenza** = quella delle produzioni (notte del 5/12 e Bouchet), `single_estremita`:
- lastra di EJ-286 (1 o 2 mm) sul fondo, curva da 15 mm alle estremita';
- fettine a caramella da 4.5 mm (72 per lato con 1 mm, 36 con 2 mm), raggi 10 mm, avvolte nello specchio
  (R 0.90, velo d'aria);
- PMT H13543 sul coperchio, fodera di Teflon. Scintillazione della lastra spenta.

**Strumenti nuovi del MC** (10/12, tutti spenti di serie; regressione: con le opzioni spente le ntuple sono identiche
bit per bit a prima):
- ntupla `Destino` (`/wc/output/destinoFotoni true`): per ogni fotone nato nella plastica, dove nasce, come e dove
  finisce, i tratti attraversati, la prima fettina in cui entra, la prima uscita nell'acqua;
- `gun_fotoni_lastra.mac` / `gun_fotoni_curva.mac`: fotoni con lo spettro d'emissione dell'EJ-286, isotropi, nati
  uniformi nella lastra piana o nella curva (il trasporto da solo);
- `gun_muons_verticali_wc.mac`: muoni da 10 GeV verticali, uniformi sull'acqua (catena completa);
- `/wc/lastra/rugosita` σα (facce nude verso l'acqua: lastra e curva), `/wc/lastra/perditaRiflessione` p (perdita a
  ogni urto sulle stesse facce), `/wc/lastra/veloSpecchio acqua` (avvolgimento bagnato), `/wc/lastra/rugositaFettine`
  (ATTENZIONE: in Geant4 rende lambertiano anche lo specchio delle fettine: caso pessimistico).

**Tratti:** lastra piana, curva della lastra, fettine (torsione = la salita diritta ruotando; curve e corsie =
|y| > yc; convergenza finale = |y| ≤ yc sopra la torsione), blocchetto nel coperchio, PMT.

**MC ideale:** facce perfette (salvo le varianti), luce dell'acqua non scalata, PE = fotoni × QE dell'H13543-200."""))
C.append(code(r'''# ===================== CONFIGURAZIONE =====================
import os
import numpy as np
import pandas as pd
import uproot
%matplotlib inline
import matplotlib.pyplot as plt
from scipy.stats import beta

QUI = "/Users/benussi/Testbeam2026_WC_pannelli/Analysis_lastra"
MC = QUI + "/bilancio_guida/mc"
OUT = QUI + "/bilancio_guida"
SPESSORI = [1, 2]
TRATTI = {0: "acqua", 1: "lastra piana", 2: "curva della lastra", 3: "tratto verticale", 4: "fettine: torsione",
          5: "fettine: curve e corsie", 6: "fettine: convergenza", 7: "blocchetto", 8: "PMT", 9: "altro"}
MECC = ["uscito nell'acqua", "assorbito sullo specchio", "assorbito nella plastica", "riassorbito dal WLS", "altro"]
# QE dell'H13543-200 = H10721-210 (stesso ultra bialkali), come in produzione_notte
_WL = [230, 250, 275, 300, 350, 400, 450, 475, 500, 520, 550, 600, 650, 700]
_S = [1.6, 17, 43.5, 83, 121, 130, 125, 106, 97.7, 90, 58, 30.6, 9.5, 1.12]   # mA/W
QE_WL, QE_V = np.array(_WL), np.array([s * 1e-3 * 1239.84 / w for s, w in zip(_S, _WL)])
COL = {1: "tab:blue", 2: "tab:orange"}
MRK = {1: "o", 2: "s"}
plt.rcParams.update({"font.size": 11})


def cp(k, n, cl=0.6827):
    """Intervallo di Clopper-Pearson di k su n."""
    a = (1 - cl) / 2
    return (beta.ppf(a, k, n - k + 1) if k > 0 else 0.0), (beta.ppf(1 - a, k + 1, n - k) if k < n else 1.0)


def carica(nome):
    f = uproot.open(f"{MC}/{nome}.root")
    d = pd.DataFrame(f["Destino"].arrays(library="np"))
    fo = pd.DataFrame(f["Fotoni"].arrays(["EventID", "E_Hit_eV", "PMT_ID"], library="np"))
    gen = int(f["Run"].arrays(library="np")["N_generated"].sum())
    return d, fo, gen


def classifica(d):
    """Per ogni fotone: il meccanismo e il tratto dove esce dalla guida (per quelli che non arrivano al PMT)."""
    usc = d["Tratto_uscita"].values >= 0
    es = d["Esito"].values
    mecc = np.where(es == 0, "al PMT", np.where(usc, MECC[0], np.where(es == 3, MECC[1], np.where(es == 1, MECC[2],
                    np.where(es == 2, MECC[3], MECC[4])))))
    luogo = np.where(es == 0, 8, np.where(usc, d["Tratto_uscita"].values, d["Tratto_fine"].values))
    return mecc, luogo


def bilancio(d):
    """Tabella per 100 fotoni: tratto dove escono dalla guida x meccanismo, e la riga 'al PMT'."""
    mecc, luogo = classifica(d)
    t = pd.crosstab(pd.Series([TRATTI[k] for k in luogo], name="tratto"), pd.Series(mecc, name="meccanismo"))
    t = 100 * t / len(d)
    ordine = [TRATTI[k] for k in (1, 2, 3, 4, 5, 6, 7, 8, 9, 0) if TRATTI[k] in t.index]
    t = t.reindex(ordine).fillna(0.0)
    t["totale"] = t.sum(axis=1)
    return t.round(2)


def imbuto(d):
    """Quanti (per 100) arrivano a ogni tappa."""
    m = d["Tratti_visitati"].values
    return pd.Series({"nati": 100.0,
                      "arrivati alla curva": 100 * np.mean((m & (1 << 2)) > 0),
                      "entrati nelle fettine": 100 * np.mean(d["Fettina"].values >= 0),
                      "arrivati alla convergenza": 100 * np.mean((m & (1 << 6)) > 0),
                      "al PMT": 100 * np.mean(d["Esito"].values == 0)}).round(2)


def pe(fo):
    """PE (fotoni x QE) per riga di Fotoni."""
    return np.interp(1239.84 / fo["E_Hit_eV"].values, QE_WL, QE_V, left=0, right=0)
'''))

# ---------------------------------------------------------------- 1. bilancio della configurazione attuale
C.append(md(r"""## 1. Bilancio della configurazione attuale: fotoni nati nella lastra piana

10⁵ fotoni per spessore, con lo spettro d'emissione dell'EJ-286, isotropi, uniformi nella lastra piana (come i riemessi
dal colorante). Si contano i fotoni primari (quelli riassorbiti dal colorante, ~1%, sono "riassorbito dal WLS").

Prima l'imbuto (quanti arrivano a ogni tappa), poi la tabella: per 100 fotoni nati, **dove** escono dalla guida
(il tratto) e **come** (uscito nell'acqua dalle facce nude; assorbito sullo specchio di bordi e fettine; assorbito
nella plastica)."""))
C.append(code(r'''BASE = {}
for t in SPESSORI:
    d, fo, gen = carica(f"fotoni_lastra_s{t}mm_base")
    BASE[t] = d[d["Nascita"] == 0]
    print(f"--- {t} mm: {gen} fotoni generati, {len(BASE[t])} primari nella ntupla")
imb = pd.DataFrame({f"{t} mm": imbuto(BASE[t]) for t in SPESSORI})
display(imb)
for t in SPESSORI:
    print(f"\n=== Bilancio, lastra da {t} mm (per 100 fotoni nati nella lastra piana) ===")
    display(bilancio(BASE[t]))
'''))
C.append(md(r"""### 1b. Le fettine da sole: trasmissione di chi ci entra, fettina per fettina

Per i fotoni entrati in una fettina, la frazione che arriva al PMT, in funzione della posizione della fettina sul bordo
della lastra (y della base). Lato +X e lato −X hanno gli stessi indici (lo specchio (x, y) → (−x, −y))."""))
C.append(code(r'''fig, ax = plt.subplots(figsize=(9, 4.8))
for t in SPESSORI:
    d = BASE[t]
    e = d[d["Fettina"] >= 0]
    nf = int(e["Fettina"].max()) + 1
    yb = -179 + (np.arange(nf) + 0.5) * 358 / nf
    k = e.groupby("Fettina")["Esito"].apply(lambda s: int((s == 0).sum())).reindex(range(nf), fill_value=0).values
    n = e.groupby("Fettina").size().reindex(range(nf), fill_value=0).values
    f = k / np.maximum(n, 1)
    lo, hi = np.array([cp(a, b) for a, b in zip(k, n)]).T
    ax.errorbar(yb, f, yerr=[f - lo, hi - f], fmt=MRK[t], ms=4, color=COL[t], lw=1,
                label=f"{t} mm ({nf} fettine per lato): media {k.sum() / n.sum():.3f}")
ax.set_xlabel("y della base della fettina sul bordo della lastra [mm]")
ax.set_ylabel("frazione al PMT di chi entra nella fettina")
ax.set_ylim(0, None); ax.grid(alpha=0.3); ax.legend()
ax.set_title("Trasmissione delle fettine (fotoni nati nella lastra piana)")
fig.tight_layout(); fig.savefig(OUT + "/trasmissione_per_fettina.png", dpi=150); plt.show()
'''))
C.append(md(r"""### 1c. Dove muoiono i fotoni dentro le fettine

Posizione (y, z) del punto in cui i fotoni entrati nelle fettine vengono persi (assorbiti sullo specchio o nella
plastica), lato +X; il lato −X e' riportato con y → −y. La torsione parte da z = −33 mm (fine della curva da 15 mm);
il pelo dell'acqua e' a z = +50 mm."""))
C.append(code(r'''fig, axs = plt.subplots(1, 2, figsize=(13, 4.6), sharey=True)
for ax, t in zip(axs, SPESSORI):
    d = BASE[t]
    mecc, luogo = classifica(d)
    p = (d["Fettina"].values >= 0) & np.isin(luogo, [4, 5, 6]) & (d["Esito"].values != 0)
    y = np.where(d["Xf_mm"].values > 0, d["Yf_mm"].values, -d["Yf_mm"].values)[p]
    z = d["Zf_mm"].values[p]
    h = ax.hist2d(y, z, bins=[np.linspace(-180, 180, 73), np.linspace(-35, 52, 59)], cmap="viridis", cmin=1)
    fig.colorbar(h[3], ax=ax, label="fotoni persi per cella")
    ax.set_xlabel("y [mm]"); ax.set_title(f"{t} mm: {p.sum()} fotoni persi nelle fettine")
axs[0].set_ylabel("z [mm]")
fig.tight_layout(); fig.savefig(OUT + "/perdite_nelle_fettine_yz.png", dpi=150); plt.show()

fig, ax = plt.subplots(figsize=(8, 4.2))
for t in SPESSORI:
    d = BASE[t]
    mecc, luogo = classifica(d)
    p = (d["Fettina"].values >= 0) & np.isin(luogo, [4, 5, 6]) & (d["Esito"].values != 0)
    n_in = np.sum(d["Fettina"].values >= 0)
    c, b = np.histogram(d["Zf_mm"].values[p], bins=np.arange(-34, 52, 2))
    ax.step(b[:-1], 100 * c / n_in, where="post", color=COL[t], lw=1.8, label=f"{t} mm")
ax.set_xlabel("z del punto di perdita [mm]"); ax.set_ylabel("persi per 2 mm, per 100 entrati nelle fettine")
ax.grid(alpha=0.3); ax.legend(); ax.set_title("Perdite nelle fettine lungo la quota")
fig.tight_layout(); fig.savefig(OUT + "/perdite_nelle_fettine_z.png", dpi=150); plt.show()
'''))
C.append(md(r"""### 1d. Fotoni nati nella curva (controllo)

Stessa cosa con i fotoni nati nella curva del lato +X, subito sotto le fettine: senza il trasporto lungo la lastra."""))
C.append(code(r'''for t in SPESSORI:
    d, fo, gen = carica(f"fotoni_curva_s{t}mm_base")
    d = d[d["Nascita"] == 0]
    e = d[d["Fettina"] >= 0]
    print(f"{t} mm: al PMT {100 * np.mean(d['Esito'] == 0):.2f}% dei nati; entrati nelle fettine "
          f"{100 * len(e) / len(d):.1f}%, di questi al PMT {100 * np.mean(e['Esito'] == 0):.1f}%")
    display(bilancio(d))
'''))

# ---------------------------------------------------------------- 2. sensibilita'
C.append(md(r"""## 2. Sensibilita' alla qualita' delle superfici e all'avvolgimento (fotoni nella lastra)

Stessa sorgente, 10⁵ fotoni per configurazione. Per ognuna: frazione al PMT, frazione che entra nelle fettine,
trasmissione delle fettine (al PMT / entrati). Varianti:
- **rugosita'** σα delle facce della lastra e della curva verso l'acqua (0.5, 1, 2, 3 gradi);
- **perdita a ogni urto** sulle stesse facce (0.05%, 0.1%, 0.2%, 0.5%);
- **velo d'acqua** sotto lo specchio di bordi e fettine (avvolgimento bagnato);
- **senza specchio** (bordi e fettine nudi nell'acqua);
- **fettine ruvide** (1 e 3 gradi; in Geant4 anche lo specchio diventa lambertiano: pessimistico);
- **specchio R 0.98** invece di 0.90 (es. un film dielettrico tipo ESR al posto dell'alluminio)."""))
C.append(code(r'''VARIANTI = [("base", "di partenza"), ("rug0p5", "rugosita' 0.5°"), ("rug1", "rugosita' 1°"), ("rug2", "rugosita' 2°"),
            ("rug3", "rugosita' 3°"), ("perd0p0005", "perdita 0.05%/urto"), ("perd0p001", "perdita 0.1%/urto"),
            ("perd0p002", "perdita 0.2%/urto"), ("perd0p005", "perdita 0.5%/urto"), ("veloacqua", "velo d'acqua"),
            ("nude", "senza specchio"), ("rugfet1", "fettine ruvide 1°"), ("rugfet3", "fettine ruvide 3°"),
            ("rifl0p98", "specchio R 0.98")]
righe = []
for t in SPESSORI:
    for v, nome in VARIANTI:
        d, fo, gen = carica(f"fotoni_lastra_s{t}mm_{v}")
        d = d[d["Nascita"] == 0]
        n = len(d); k = int((d["Esito"] == 0).sum())
        e = d[d["Fettina"] >= 0]; ke = int((e["Esito"] == 0).sum())
        righe.append({"spessore": t, "variante": v, "descrizione": nome, "al PMT %": 100 * k / n,
                      "err %": 100 * (cp(k, n)[1] - cp(k, n)[0]) / 2, "entrati fettine %": 100 * len(e) / n,
                      "trasmissione fettine %": 100 * ke / max(len(e), 1),
                      "uscito dalla lastra %": 100 * np.mean(d["Tratto_uscita"] == 1),
                      "persi su superfici della lastra %": 100 * np.mean((d["Esito"] == 3) & (d["Tratto_fine"] == 1))})
SENS = pd.DataFrame(righe)
for t in SPESSORI:
    s = SENS[SENS["spessore"] == t].copy()
    s["rispetto alla base"] = s["al PMT %"] / float(s.loc[s["variante"] == "base", "al PMT %"].iloc[0])
    print(f"=== {t} mm ===")
    display(s.drop(columns=["spessore", "variante"]).set_index("descrizione").round(3))
SENS.to_csv(OUT + "/sensibilita_fotoni_lastra.csv", index=False)
'''))
C.append(code(r'''fig, axs = plt.subplots(1, 2, figsize=(12, 4.4), sharey=True)
for t in SPESSORI:
    s = SENS[SENS["spessore"] == t].set_index("variante")
    b = s.loc["base", "al PMT %"]
    x = [0, 0.5, 1, 2, 3]; v = ["base", "rug0p5", "rug1", "rug2", "rug3"]
    axs[0].errorbar(x, s.loc[v, "al PMT %"] / b, yerr=s.loc[v, "err %"] / b, fmt=MRK[t] + "-", color=COL[t], label=f"{t} mm")
    x = [0, 0.05, 0.1, 0.2, 0.5]; v = ["base", "perd0p0005", "perd0p001", "perd0p002", "perd0p005"]
    axs[1].errorbar(x, s.loc[v, "al PMT %"] / b, yerr=s.loc[v, "err %"] / b, fmt=MRK[t] + "-", color=COL[t], label=f"{t} mm")
axs[0].set_xlabel("rugosita' delle facce della lastra, σα [gradi]")
axs[1].set_xlabel("perdita a ogni urto sulle facce della lastra [%]")
axs[0].set_ylabel("luce al PMT / facce perfette")
for ax in axs:
    ax.set_ylim(0, 1.05); ax.grid(alpha=0.3); ax.legend()
fig.suptitle("Qualita' delle facce della lastra (fotoni nati nella lastra piana)")
fig.tight_layout(); fig.savefig(OUT + "/sensibilita_facce.png", dpi=150); plt.show()

fig, ax = plt.subplots(figsize=(10, 4.8))
V = ["base", "veloacqua", "nude", "rugfet1", "rugfet3", "rifl0p98"]
for i, t in enumerate(SPESSORI):
    s = SENS[SENS["spessore"] == t].set_index("variante")
    b = s.loc["base", "al PMT %"]
    xx = np.arange(len(V)) + (i - 0.5) * 0.22
    ax.axhline(b, color=COL[t], lw=0.8, alpha=0.6)
    ax.errorbar(xx, s.loc[V, "al PMT %"], yerr=s.loc[V, "err %"], fmt=MRK[t], ms=7, color=COL[t],
                label=f"{t} mm (riga: configurazione di partenza, {b:.1f}%)")
    for x_, v in zip(xx, V):
        if v != "base":
            ax.text(x_, s.loc[v, "al PMT %"] + 0.5, "x%.2f" % (s.loc[v, "al PMT %"] / b), ha="center", fontsize=8.5,
                    color=COL[t])
ax.set_xticks(range(len(V)))
ax.set_xticklabels([dict(VARIANTI)[v] for v in V], rotation=20, ha="right")
ax.set_ylabel("fotoni al PMT per 100 nati nella lastra")
ax.set_ylim(0, 21); ax.grid(alpha=0.3); ax.legend(loc="upper left", fontsize=9)
ax.set_title("Avvolgimento e specchio delle fettine (fotoni nati nella lastra piana; accanto: rispetto alla partenza)")
fig.tight_layout(); fig.savefig(OUT + "/sensibilita_avvolgimento.png", dpi=150); plt.show()
'''))

# ---------------------------------------------------------------- 3. muoni
C.append(md(r"""## 3. Muoni verticali: la catena completa

Muoni da 10 GeV verticali, uniformi sull'acqua (500 per spessore nella configurazione di partenza, 300 per le
varianti). Per 100 fotoni Cherenkov nati nell'acqua: quanti assorbe il colorante della lastra (cattura), e dei
riemessi quanti arrivano al PMT (dall'ntupla `Destino`, nati dal WLS). PE per PMT = fotoni al vetro × QE."""))
C.append(code(r'''righe, BIL_MU = [], {}
for t in SPESSORI:
    for v in ["base", "veloacqua", "rug1", "perd0p001"]:
        nome = f"muoni_s{t}mm_{v}"
        d, fo, gen = carica(nome)
        c = pd.read_csv(f"{MC}/{nome}.catena.csv")
        w = d[d["Nascita"] == 1]
        if v == "base": BIL_MU[t] = w
        q = pe(fo)
        pe_ev = np.zeros((gen, 2))
        np.add.at(pe_ev, (fo["EventID"].values, np.clip(fo["PMT_ID"].values, 0, 1)), q)
        righe.append({"spessore": t, "variante": v, "muoni": gen,
                      "Cherenkov per muone": c["cer_nati"].sum() / gen,
                      "cattura nella lastra %": 100 * c["cer_wls_lastra"].sum() / c["cer_nati"].sum(),
                      "riemessi al PMT %": 100 * np.mean(w["Esito"] == 0),
                      "PE per PMT (media)": pe_ev.mean(), "errore": pe_ev.std() / np.sqrt(pe_ev.size),
                      "PE per PMT (mediana)": np.median(pe_ev)})
MU = pd.DataFrame(righe)
for t in SPESSORI:
    b = float(MU.loc[(MU["spessore"] == t) & (MU["variante"] == "base"), "PE per PMT (media)"].iloc[0])
    MU.loc[MU["spessore"] == t, "rispetto alla base"] = MU.loc[MU["spessore"] == t, "PE per PMT (media)"] / b
display(MU.round(3))
MU.to_csv(OUT + "/muoni_verticali.csv", index=False)
for t in SPESSORI:
    print(f"\n=== Muoni, {t} mm: bilancio dei riemessi dal WLS (per 100) ===")
    display(imbuto(BIL_MU[t]).to_frame(f"{t} mm").T)
    display(bilancio(BIL_MU[t]))
'''))
C.append(md(r"""## 4. Conclusioni (10/12/2026)

1. **Bilancio, lastra da 1 mm** (per 100 fotoni nati nella lastra piana): **47 escono subito dalle facce** nell'acqua
   (il cono di fuga: con le facce nude e' il prezzo per raccogliere il Cherenkov, ed e' fisica, non geometria); **18 si
   perdono nella lastra** (11 assorbiti dalla plastica, 6 sugli specchi dei fianchi, 1 riassorbiti dal colorante);
   **4 nella curva**; **16 nelle fettine** (12 nella torsione, quasi tutti sullo specchio); **15 arrivano al PMT**.
   Con 2 mm: 47 / 25 / 8 / 8 / 12.
2. **Le fettine** trasmettono il **29%** di chi ci entra, con 1 e con 2 mm. Con 1 mm il 30% muore dentro (soprattutto
   sullo specchio all'inizio della torsione, z da -33 a -20 mm) e il **41% torna indietro** nella lastra prima della
   convergenza (respinto da torsione e curve), dove poi si perde quasi sempre. Il passaggio blocchetto -> grasso -> PMT
   va bene: il 97% di chi arriva al blocchetto entra nel PMT. Le fettine di bordo trasmettono 21-25%, le centrali ~38%.
3. **2 mm contro 1 mm**: con le facce perfette il 2 mm da' meno luce (fotoni 11.8 contro 15.2%; muoni 34.4 contro 41.3
   PE per PMT, x0.83) perche' le sue 36 fettine coprono solo il 45% del bordo: ne entra meno (40 contro 52%) e il resto
   rimbalza nella lastra e si assorbe. La trasmissione delle fettine e' la stessa.
4. **Qualita' delle facce della lastra: l'incognita piu' pesante.** Rugosita' σα 0.5° → x0.81 (2 mm x0.86), 1° → x0.70
   (x0.74), 3° → x0.40 (x0.48); perdita a ogni urto 0.1% → x0.87 (x0.89), 0.5% → x0.58 (x0.65). I muoni confermano
   (1°: x0.73 / x0.80; 0.1%: x0.87 / x0.92). Il 2 mm soffre meno (meta' dei rimbalzi): gia' con σα ~ 1-2° il vantaggio
   del 1 mm si riduce (muoni a 1°: 30.4 contro 27.5 PE). Serve sapere la qualita' vera delle facce dei fogli di EJ-286.
5. **Avvolgimento delle fettine: devono stare all'asciutto.** Velo d'acqua sotto lo specchio x0.44 (2 mm x0.51; muoni
   x0.44 / x0.50); fettine nude in acqua x0.38 / x0.28; fettine ruvide (caso pessimistico, specchio lambertiano) 1° x0.74,
   3° x0.48.
6. **Specchio R 0.98 invece di 0.90: x1.18 (2 mm x1.20).** E' il guadagno piu' facile: un film riflettente speculare
   ad alta riflettivita' sulle fettine al posto dell'alluminio.
7. **Muoni verticali** (10 GeV, MC ideale): la lastra cattura il 37-38% del Cherenkov; dei riemessi arriva al PMT il
   15.1% (1 mm) e il 12.0% (2 mm), come con la sorgente di fotoni: la sorgente di fotoni basta per confrontare le guide.

**Dove intervenire, in ordine:** fettine all'asciutto (x2); specchio ad alta riflettivita' (+18%); facce della lastra
(fino a x0.4-0.7: da misurare); la torsione, che respinge il 41% della luce che entra nelle fettine (da provare la pila
o una torsione piu' dolce); con 2 mm, fettine che coprano tutto il bordo.

**Limiti:** lunghezza d'attenuazione dell'EJ-286 supposta (3.5 m, come il BC-484: non e' nel datasheet), e da sola
vale 11 fotoni su 100 nella lastra; MC ideale; le fettine sono un modello."""))

nb = nbf.v4.new_notebook(); nb.cells = C
nb.metadata["kernelspec"] = {"name": "jupyter-global", "display_name": "jupyter-global", "language": "python"}
nbf.write(nb, QUI + "/bilancio_guida.ipynb")
print("scritto bilancio_guida.ipynb")
