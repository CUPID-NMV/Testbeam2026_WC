"""Muoni e gamma di Hall A: fibre di oggi contro la lastra di EJ-286 sul fondo con le fettine a caramella (2026-12-04,
utente: "lancia i gamma e mostrami i risultati con la nuova configurazione con curva pannello piu' corta").

Campioni (MC ideale: luce dell'acqua non scalata, niente buio dei PMT, PE = fotoni x QE):
  - fibre di oggi, fase 0 (mc_fase0.sh, etichetta f0c): geometria single col PMT sul coperchio, Teflon; scintillazione
    delle fibre prodotta a 7000 fotoni/MeV e riscalata qui a 3000 (fibre di oggi) o a 0 (fibre non scintillanti);
  - lastra F (mc_fase1.sh, etichette prova11 + f1): single_estremita, lastra di EJ-286 sul fondo da 1 o 2 mm, curva della
    lastra 15 mm, fettine da 4.5 mm a caramella che partono subito dopo la curva, raggi 10 mm, PMT H13543 18 x 18 mm sul
    coperchio, specchio su bordi e fettine.
QE: H10721-210 per le fibre, H13543-200 per la lastra (stesso fotocatodo ultra bialkali: la stessa curva).

    python crea_nb_gamma_fettine.py [conclusioni.md]   ->   gamma_fettine.ipynb
"""
import sys
import nbformat as nbf

QUI = "/Users/benussi/Testbeam2026_WC_pannelli/Analysis_lastra"
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []
C.append(md(r"""# Muoni e gamma di Hall A: fibre di oggi contro lastra di EJ-286 con le fettine a caramella (2026-12-04)

**Configurazioni** (tutte nella tanica del WC di oggi, PMT sul coperchio a X = ±440 mm, fodera in Teflon):

| | readout | PMT |
|---|---|---|
| fibre scintillanti | 37 fibre BCF-9995XL di oggi, scintillazione del nucleo 3000 fotoni/MeV | H10721-210 (Ø 8 mm) |
| fibre non scintillanti | le stesse, scintillazione 0 | H10721-210 |
| lastra 1 mm / 2 mm | lastra di EJ-286 sul fondo, curva 15 mm, 72 / 36 fettine da 4.5 mm a caramella, raggi 10 mm | H13543-200 (18 × 18 mm) |

**MC ideale:** luce dell'acqua non scalata, niente buio, PE = fotoni × QE. Nei dati le fibre danno 3-5 volte meno luce
del MC, e lo stesso fattore vale per il Cherenkov dei Compton: i numeri assoluti di PE e i rate a una data soglia non
sono quelli dei dati. Il confronto fra le configurazioni a pari soglia vale piu' dei numeri assoluti.

**Esposizione:** gamma a righe di Hall A, 13832 Hz sulla scatola di generazione (49400 cm²); muoni di Hall A (angoli
AGATA) su un piano di 2.5 m², 55.4 generati al giorno. Coincidenza A∩B ≥ n PE: tutti e due i PMT con almeno n PE."""))
C.append(code(r'''# ===================== CONFIGURAZIONE =====================
import glob, os
import numpy as np
import pandas as pd
import uproot
%matplotlib inline
import matplotlib.pyplot as plt
from scipy.stats import beta, poisson

QUI = "/Users/benussi/Testbeam2026_WC_pannelli/Analysis_lastra"
OUT = QUI + "/gamma_fettine"
os.makedirs(OUT, exist_ok=True)
RATE_GAMMA_HZ = 13832.0          # gamma generati al secondo sulla scatola di gun_gammas_background_righe.mac
MUONI_AL_GIORNO = 55.4           # muoni generati al giorno sul piano di mc_fase0.sh / mc_fase1.sh
SCINT_PROD, SCINT_OGGI = 7000.0, 3000.0   # fotoni/MeV prodotti e da usare per le fibre di oggi
SEME = 20261204
SOGLIE = np.arange(1, 31)        # n PE per A∩B >= n
_WL = [230, 250, 275, 300, 350, 400, 450, 475, 500, 520, 550, 600, 650, 700]
_S  = [1.6, 17, 43.5, 83, 121, 130, 125, 106, 97.7, 90, 58, 30.6, 9.5, 1.12]   # mA/W, H10721-210 (= H13543-200)
QE = (np.array(_WL), np.array([s * 1e-3 * 1239.84 / w for s, w in zip(_S, _WL)]))
F1 = "fondo_rifl_ej286_fettine_w4p5_rb15_h0_rf10"
CAMPIONI = {   # nome: (file dei muoni, file dei gamma, frazione di scintillazione delle fibre tenuta)
    "fibre scintillanti":     (QUI + "/mc_fase0/muoni_f0c_*.root", QUI + "/mc_fase0/gamma_f0c_*.root", SCINT_OGGI / SCINT_PROD),
    "fibre non scintillanti": (QUI + "/mc_fase0/muoni_f0c_*.root", QUI + "/mc_fase0/gamma_f0c_*.root", 0.0),
    # solo i campioni del 4/12 sera (prova11 + f1): con "_*" si prenderebbero anche quelli con la scintillazione (sc...)
    "lastra EJ-286 1 mm":     ([QUI + "/mc_fase1/muoni_s1mm_%s_%s_*.root" % (F1, e) for e in ("prova11", "f1")], QUI + "/mc_fase1/gamma_s1mm_%s_f1_*.root" % F1, 0.0),
    "lastra EJ-286 2 mm":     ([QUI + "/mc_fase1/muoni_s2mm_%s_%s_*.root" % (F1, e) for e in ("prova11", "f1")], QUI + "/mc_fase1/gamma_s2mm_%s_f1_*.root" % F1, 0.0),
}
STILE = {"fibre scintillanti": ("#0072b2", "o"), "fibre non scintillanti": ("#009e73", "s"),
         "lastra EJ-286 1 mm": ("#d55e00", "D"), "lastra EJ-286 2 mm": ("#cc79a7", "^")}
plt.rcParams.update({"font.size": 11})


def cp(k, n, cl=0.6827):
    a = (1 - cl) / 2
    return (beta.ppf(a, k, n - k + 1) if k > 0 else 0.0), (beta.ppf(1 - a, k + 1, n - k) if k < n else 1.0)


def carica(schema, s_scint, muoni, rng):
    """PE per PMT per evento. Muoni: solo quelli con traccia nell'acqua. Restituisce (A, B, generati, origini dei PE)."""
    file = sorted(sum((glob.glob(x) for x in (schema if isinstance(schema, list) else [schema])), []))
    A, B, ORG, KEY, gen = [], [], [], [], 0
    for k, f in enumerate(file):
        u = uproot.open(f)
        gen += int(u["Run"].arrays(library="pd").N_generated.sum())
        fo = u["Fotoni"].arrays(["EventID", "E_Hit_eV", "PMT_ID", "Origine"], library="pd")
        tieni = (rng.random(len(fo)) < np.interp(1239.84 / fo.E_Hit_eV.values, *QE, left=0, right=0))
        tieni &= (fo.Origine.values != 1) | (rng.random(len(fo)) < s_scint)
        fo = fo[tieni]
        n = fo.groupby(["EventID", "PMT_ID"]).size().unstack(fill_value=0).reindex(columns=[0, 1], fill_value=0)
        if muoni:
            ev = u["Eventi"].arrays(["EventID", "TrackL_water_mm"], library="pd")
            ev = ev[ev.TrackL_water_mm > 0].EventID.values
        else:
            ev = n.index.values
        A.append(n[0].reindex(ev, fill_value=0).values); B.append(n[1].reindex(ev, fill_value=0).values)
        KEY.append(np.asarray(ev, dtype=np.int64) + k * 10**8)
        o = fo.groupby(["EventID", "Origine"]).size().unstack(fill_value=0)
        o.index = o.index + k * 10**8
        ORG.append(o)
    return np.concatenate(A), np.concatenate(B), gen, file, pd.concat(ORG).fillna(0), np.concatenate(KEY)


rng = np.random.default_rng(SEME)
D = {}
for nome, (fm, fg, s) in CAMPIONI.items():
    am, bm, gm, filem, _, _ = carica(fm, s, True, rng)
    ag, bg, gg, fileg, org, kg = carica(fg, s, False, rng)
    D[nome] = dict(am=am, bm=bm, giorni=gm / MUONI_AL_GIORNO, ag=ag, bg=bg, T=gg / RATE_GAMMA_HZ, nfm=len(filem), nfg=len(fileg),
                   org=org, kg=kg)
    print("%-24s muoni: %d file, %d generati (%.0f giorni), %d nell'acqua | gamma: %d file, %d generati = %.1f s di Hall A" % (
        nome, len(filem), gm, gm / MUONI_AL_GIORNO, len(am), len(fileg), gg, gg / RATE_GAMMA_HZ))'''))
C.append(md(r"""## 1. Tabella: luce dei muoni, efficienza e rate dei gamma

Efficienza sui muoni che attraversano l'acqua (errori di Clopper-Pearson al 68%); rate dei gamma in Hz (errore di
Poisson; con 0 eventi il limite al 68%, 1.14 / T)."""))
C.append(code(r'''righe = []
for nome, d in D.items():
    a, b, ag, bg, T = d["am"], d["bm"], d["ag"], d["bg"], d["T"]
    r = {"configurazione": nome, "muoni nell'acqua": len(a), "PE per PMT (media)": 0.5 * (a.mean() + b.mean()),
         "PMT meno illuminato (mediana)": np.median(np.minimum(a, b))}
    for n in (1, 2, 3, 5, 10):
        r["eff. A∩B≥%d [%%]" % n] = 100 * ((a >= n) & (b >= n)).mean()
    r["gamma A∪B≥1 [Hz]"] = ((ag >= 1) | (bg >= 1)).sum() / T
    for n in (1, 2, 3, 5, 10):
        k = int(((ag >= n) & (bg >= n)).sum())
        r["gamma A∩B≥%d [Hz]" % n] = "%.3g (%d)" % (k / T, k) if k else "< %.2g (0)" % (1.14 / T)
    righe.append(r)
TAB = pd.DataFrame(righe).set_index("configurazione")
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 30); pd.set_option("display.float_format", lambda v: "%.3g" % v)
TAB.T'''))
C.append(md(r"""## 2. Efficienza sui muoni contro rate dei gamma

Ogni punto e' una soglia A∩B ≥ n PE (n = 1 a sinistra in alto, n crescente verso sinistra). A parita' di rate dei
gamma, piu' in alto e' meglio."""))
C.append(code(r'''fig, ax = plt.subplots(1, 2, figsize=(15, 6), gridspec_kw={"wspace": 0.25})
for nome, d in D.items():
    col, mk = STILE[nome]
    a, b, ag, bg, T = d["am"], d["bm"], d["ag"], d["bg"], d["T"]
    eff, el, eh, rt, rl, rh, lim = [], [], [], [], [], [], []
    for n in SOGLIE:
        k = int(((a >= n) & (b >= n)).sum()); lo, hi = cp(k, len(a))
        kg = int(((ag >= n) & (bg >= n)).sum())
        eff.append(100 * k / len(a)); el.append(100 * (k / len(a) - lo)); eh.append(100 * (hi - k / len(a)))
        if kg > 0:
            rt.append(kg / T); rl.append((kg - poisson.ppf(0.1587, kg)) / T); rh.append((poisson.ppf(0.8413, kg) + 1 - kg) / T); lim.append(False)
        else:
            rt.append(1.14 / T); rl.append(0); rh.append(0); lim.append(True)
    rt, eff = np.array(rt), np.array(eff); lim = np.array(lim)
    ok = ~lim
    ax[0].errorbar(rt[ok], eff[ok], xerr=[np.array(rl)[ok], np.array(rh)[ok]], yerr=[np.array(el)[ok], np.array(eh)[ok]],
                   fmt=mk, ms=7, color=col, elinewidth=0.8, capsize=0, label=nome, lw=1.2, ls="-")
    if lim.any():   # solo la prima soglia senza gamma: limite superiore al 68% sul rate
        i0 = np.argmax(lim)
        ax[0].errorbar([rt[i0]], [eff[i0]], xerr=[[0.4 * rt[i0]], [0]], xuplims=True, fmt=mk, ms=8, mfc="white", color=col,
                       elinewidth=1.0, capsize=3)
        ax[0].plot([], [], mk, ms=8, mfc="white", color=col, label="%s: 0 gammas from n = %d" % (nome, i0 + 1))
    for n in (1, 2, 3, 5, 10):
        i = n - 1
        if ok[i] and eff[i] > 50:
            ax[0].annotate("%d" % n, (rt[i], eff[i]), textcoords="offset points", xytext=(5, 4), fontsize=8, color="#333333")
    ax[1].errorbar(SOGLIE, eff, yerr=[el, eh], fmt=mk, ms=6, color=col, elinewidth=0.8, lw=1.2, ls="-", label=nome)
ax[0].set(xscale="log", xlabel="gamma rate, A∩B ≥ n PE [Hz]",
          ylabel="muon efficiency, A∩B ≥ n PE [%]", title="Ideal MC; labels = n; open marker: first n with 0 gammas in 72 s (68% limit)", ylim=(0, 102))
ax[1].set(xlabel="threshold n [PE in each PMT]", ylabel="muon efficiency, A∩B ≥ n PE [%]", title="Muon efficiency vs threshold",
          ylim=(0, 102), xlim=(0, SOGLIE[-1] + 1))
for a_ in ax:
    a_.grid(alpha=0.3); a_.legend(fontsize=9, loc="lower left" if a_ is ax[1] else "lower right")
fig.savefig(OUT + "/efficienza_contro_rate.png", dpi=110, bbox_inches="tight"); plt.show()'''))
C.append(md(r"""## 3. Distribuzioni del PMT meno illuminato

Numero di PE del PMT meno illuminato, min(A, B): per i muoni nell'acqua (in alto) e per i gamma con almeno 1 PE in
tutti e due i PMT (in basso, in Hz per bin). Istogrammi separati, non impilati."""))
C.append(code(r'''fig, ax = plt.subplots(2, 1, figsize=(13, 10), gridspec_kw={"hspace": 0.3})
bins = np.arange(-0.5, 120.5, 1)
for nome, d in D.items():
    col, mk = STILE[nome]
    m = np.minimum(d["am"], d["bm"]); g = np.minimum(d["ag"], d["bg"]); g = g[g >= 1]
    h, _ = np.histogram(m, bins); c = 0.5 * (bins[1:] + bins[:-1])
    ax[0].step(c, h / len(m), where="mid", color=col, lw=1.6, label="%s (%d muons, median %.0f PE)" % (nome, len(m), np.median(m)))
    ax[0].fill_between(c, h / len(m), step="mid", color=col, alpha=0.12)
    hg, _ = np.histogram(g, bins)
    ax[1].step(c, hg / d["T"], where="mid", color=col, lw=1.6, label="%s (%d events)" % (nome, len(g)))
ax[0].set(xlabel="PE in the less illuminated PMT", ylabel="fraction of muons per PE", title="Hall A muons through the water", xlim=(-1, 120))
ax[1].set(xlabel="PE in the less illuminated PMT", ylabel="rate per PE [Hz]", title="Hall A gamma lines, both PMTs ≥ 1 PE", yscale="log", xlim=(0, 20))
for a_ in ax:
    a_.grid(alpha=0.3); a_.legend(fontsize=9)
fig.savefig(OUT + "/distribuzioni_pmt_meno_illuminato.png", dpi=110, bbox_inches="tight"); plt.show()'''))
C.append(md(r"""## 3b. Muoni e gamma sulla stessa scala, in Hz (utente, 5/12: "sopra solo lastra e sotto solo fibre. Scala
verticale in Hz")

PE del PMT meno illuminato, rate per PE in Hz: muoni nell'acqua (rate = conteggi / esposizione dei muoni) e gamma a righe
con almeno 1 PE in tutti e due i PMT. Sopra le due lastre, sotto le fibre. Istogrammi separati, non impilati."""))
C.append(code(r'''COLORI = {("lastra EJ-286 1 mm", "mu"): "#e69f00", ("lastra EJ-286 1 mm", "g"): "#009e73",
          ("lastra EJ-286 2 mm", "mu"): "#d55e00", ("lastra EJ-286 2 mm", "g"): "#0072b2",
          ("fibre non scintillanti", "mu"): "#e69f00", ("fibre non scintillanti", "g"): "#009e73",
          ("fibre scintillanti", "mu"): "#d55e00", ("fibre scintillanti", "g"): "#0072b2"}
fig, ax = plt.subplots(2, 1, figsize=(13, 11), sharex=True, gridspec_kw={"hspace": 0.12})
bins = np.arange(-0.5, 150.5, 1); c = 0.5 * (bins[1:] + bins[:-1])
for a_, nomi, titolo in ((ax[0], ("lastra EJ-286 1 mm", "lastra EJ-286 2 mm"), "EJ-286 plate on the bottom, candy strips, H13543"),
                         (ax[1], ("fibre non scintillanti", "fibre scintillanti"), "Fibres of today, H10721")):
    for nome in nomi:
        d = D[nome]
        m = np.minimum(d["am"], d["bm"])
        h, _ = np.histogram(m, bins); rm = h / (d["giorni"] * 86400.)
        col = COLORI[(nome, "mu")]
        a_.step(c, np.where(h > 0, rm, np.nan), where="mid", color=col, lw=1.8,
                label="%s: muons (%.1f per day in the water, median %.0f PE)" % (nome, len(m) / d["giorni"], np.median(m)))
        a_.fill_between(c, np.where(h > 0, rm, 0), step="mid", color=col, alpha=0.12)
        g = np.minimum(d["ag"], d["bg"]); g = g[g >= 1]
        hg, _ = np.histogram(g, bins); rg = hg / d["T"]
        colg = COLORI[(nome, "g")]
        a_.step(c, np.where(hg > 0, rg, np.nan), where="mid", color=colg, lw=1.8,
                label="%s: gamma lines, both PMTs ≥ 1 PE (%.1f Hz)" % (nome, len(g) / d["T"]))
        a_.fill_between(c, np.where(hg > 0, rg, 0), step="mid", color=colg, alpha=0.12)
    a_.set(yscale="log", ylabel="rate per PE [Hz]", title=titolo, ylim=(1e-7, 1e2))
    a_.grid(alpha=0.3); a_.legend(fontsize=9, loc="upper right")
ax[1].set(xlabel="PE in the less illuminated PMT", xlim=(-1, 150))
fig.savefig(OUT + "/muoni_e_gamma_in_hz.png", dpi=110, bbox_inches="tight"); plt.show()'''))
C.append(md(r"""## 4. Da dove viene la luce dei gamma che passano A∩B ≥ 2 PE

Frazione dei PE degli eventi di gamma con A∩B ≥ 2 PE, per origine (etichetta del MC): 0 Cherenkov nell'acqua, 1 scintillazione del nucleo delle fibre, 2 Cherenkov nel
nucleo delle fibre, 3 altro, 4 Cherenkov nell'acrilico/PVT di lastre e fettine."""))
C.append(code(r'''righe = []
NOMI_ORG = {0: "Cherenkov acqua", 1: "scint. fibre", 2: "Cherenkov fibre", 3: "altro", 4: "Cherenkov lastra"}
for nome, d in D.items():
    sel = (d["ag"] >= 2) & (d["bg"] >= 2)
    tot = d["org"].reindex(d["kg"][sel]).fillna(0).sum()
    righe.append({"configurazione": nome, "eventi A∩B≥2": int(sel.sum()),
                  **{NOMI_ORG.get(int(k), str(k)) + " [%]": 100 * tot.get(k, 0) / max(tot.sum(), 1) for k in sorted(tot.index)}})
pd.DataFrame(righe).set_index("configurazione").fillna(0)'''))
C.append(md(r"""## 5. Punto di lavoro, nel MC ideale e con la luce dell'acqua dei dati

Per ogni configurazione: la prima soglia A∩B ≥ n senza gamma in 72 s (rate < 0.016 Hz al 68%) e la sua efficienza sui
muoni; la soglia piu' bassa con rate ≤ 0.1 Hz. **Scenario ε = 0.23:** ogni PE del MC sopravvive con probabilita' 0.23
(la luce dell'acqua che riproduce i muoni del WC al LNGS col prototipo di oggi, MC "acq023"); applicata a tutte le
configurazioni, anche alla lastra, e' un'ipotesi: il fattore MC/dati non e' spiegato e per la lastra potrebbe essere
diverso."""))
C.append(code(r'''EPS = 0.23
rng2 = np.random.default_rng(SEME + 1)
righe = []
for scen, eps in (("MC ideale", 1.0), ("ε = 0.23", EPS)):
    for nome, d in D.items():
        th = (lambda x: x) if eps == 1.0 else (lambda x: rng2.binomial(x.astype(np.int64), eps))
        a, b, ag, bg, T = th(d["am"]), th(d["bm"]), th(d["ag"]), th(d["bg"]), d["T"]
        r = {"scenario": scen, "configurazione": nome, "PE per PMT": 0.5 * (a.mean() + b.mean())}
        n0 = next((n for n in SOGLIE if ((ag >= n) & (bg >= n)).sum() == 0), None)
        n1 = next((n for n in SOGLIE if ((ag >= n) & (bg >= n)).sum() / T <= 0.1), None)
        for etich, n in (("0 gamma", n0), ("≤ 0.1 Hz", n1)):
            r["n (%s)" % etich] = n
            r["eff. muoni (%s) [%%]" % etich] = 100 * ((a >= n) & (b >= n)).mean() if n else np.nan
            r["rate gamma (%s) [Hz]" % etich] = ((ag >= n) & (bg >= n)).sum() / T if n else np.nan
        for n in (1, 2, 3):
            r["eff. A∩B≥%d [%%]" % n] = 100 * ((a >= n) & (b >= n)).mean()
            r["gamma A∩B≥%d [Hz]" % n] = ((ag >= n) & (bg >= n)).sum() / T
        righe.append(r)
PL = pd.DataFrame(righe).set_index(["scenario", "configurazione"])
PL.T'''))
if len(sys.argv) > 1:
    C.append(md(open(sys.argv[1]).read()))
nb = nbf.v4.new_notebook(); nb.cells = C
nb.metadata["kernelspec"] = {"name": "jupyter-global", "display_name": "jupyter-global", "language": "python"}
nbf.write(nb, QUI + "/gamma_fettine.ipynb")
print("scritto")
