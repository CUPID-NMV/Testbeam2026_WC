"""Genera verifica_geometria_tracce.ipynb: controllo di geometria_tracce.py (punti d'ingresso e d'uscita del primario
nell'acqua del WC e nei tre scintillatori dei pannelli, dalla retta vertice + direzione) contro le lunghezze di traccia
vere del MC (TrackL_water_mm, TrackL_panel_{top,mid,bot}_mm), sui muoni AGATA di single_pan3.

    ~/venvs/jupyter-global/bin/python crea_nb_verifica_geometria_tracce.py
    ~/venvs/jupyter-global/bin/jupyter nbconvert --to notebook --execute --inplace verifica_geometria_tracce.ipynb
"""
import os

import nbformat as nbf

QUI = os.path.dirname(os.path.abspath(__file__))
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []
C.append(md(r"""# Punti d'ingresso e d'uscita nel WC e nei pannelli: verifica col MC

Utente, 16/12/2026: "vanno messi i punti di ingresso e uscita nei pannelli come fatto per WC", in analisi e non
nell'ntupla del MC. Per il WC si fa gia' cosi' in `Analysis_lastra/produzione_bouchet.ipynb` (sezione 8e): retta dal
vertice lungo la direzione del primario e intersezione con la scatola dell'acqua. `geometria_tracce.py` (in questa
cartella) fa la stessa cosa per l'acqua e per i tre scintillatori di `single_pan3` (1250 x 550 x 50 mm, posizioni dal
codice del MC: `SingleModuleDetector.cc` e `ScintPanel.cc`).

**Verifica:** la corda geometrica deve coincidere con la lunghezza della traccia del primario che il MC misura passo per
passo nello stesso volume (`TrackL_water_mm`, `TrackL_panel_*_mm`). Campione: un anno di muoni AGATA di Hall A su
`single_pan3` (Bouchet, commit 577dff2, 43488 muoni; tutti i muoni hanno la loro riga in `Eventi`)."""))
C.append(code(r'''import glob, sys
import numpy as np, pandas as pd, uproot
import matplotlib.pyplot as plt

RADICE = "/Users/benussi/Testbeam2026_WC_pannelli"
sys.path.insert(0, RADICE + "/produzione_hallA")
import geometria_tracce as gt

CARTELLA = RADICE + "/data/produzione_hallA/muoni_agata_1anno/muoni_1anno_s7000"   # pezzo_*.root, single_pan3
OUT = RADICE + "/produzione_hallA/verifica_geometria_tracce"
TOLL_MM = 1.0                      # accordo richiesto fra corda geometrica e traccia del MC
RATE_MUONI = 0.001379              # Hz, muoni generati sul piano di gun_muons_hallA.mac (produzione.txt)
VOLUMI = ("water", "top", "mid", "bot")
NOMI = {"water": "WC water", "top": "top panel", "mid": "middle panel", "bot": "bottom panel"}
COL = {"water": "#1f77b4", "top": "#ff7f0e", "mid": "#2ca02c", "bot": "#d62728"}
import os; os.makedirs(OUT, exist_ok=True)

cols = ["Vtx_X_mm", "Vtx_Y_mm", "Vtx_Z_mm", "Dir_X", "Dir_Y", "Dir_Z", "E_gen_MeV", "TrackL_water_mm",
        "TrackL_panel_top_mm", "TrackL_panel_mid_mm", "TrackL_panel_bot_mm"]
parti, gen = [], 0
for f in sorted(glob.glob(CARTELLA + "/pezzo_*.root")):
    u = uproot.open(f)
    gen += int(u["Run"].arrays(library="np")["N_generated"].sum())
    parti.append(u["Eventi"].arrays(cols, library="pd"))
E = pd.concat(parti, ignore_index=True)
T_S = gen / RATE_MUONI             # secondi simulati
P = E[["Vtx_X_mm", "Vtx_Y_mm", "Vtx_Z_mm"]].to_numpy(); D = E[["Dir_X", "Dir_Y", "Dir_Z"]].to_numpy()
G = pd.DataFrame(gt.colonne(P, D))
MC = {"water": E["TrackL_water_mm"].to_numpy(), **{k: E["TrackL_panel_%s_mm" % k].to_numpy() for k in ("top", "mid", "bot")}}
print("%d pezzi, %d muoni generati (%.1f giorni), %d righe in Eventi" % (len(parti), gen, T_S / 86400, len(E)))
for n, s in gt.PANNELLI.items():
    print("scintillatore %s: centro (%.3f, %.3f, %.4f) mm, z da %.4f a %.4f mm" % ((n, *s["centro"]) + (s["centro"][2] - 25, s["centro"][2] + 25)))'''))
C.append(md(r"""## 1. Corda geometrica contro traccia del MC

Per ogni volume: muoni con traccia nel MC, con corda geometrica, con tutte e due, e accordo entro 1 mm. Le differenze
attese sono piccole: diffusione multipla e perdita d'energia per muoni di centinaia di GeV in 10-50 cm di materiale."""))
C.append(code(r'''righe = []
for v in VOLUMI:
    lg, lm = G["Lgeo_%s_mm" % v].to_numpy(), MC[v]
    mg, mm_ = lg > 0, lm > 0; ent = mg & mm_; d = (lg - lm)[ent]
    righe.append({"volume": NOMI[v], "MC > 0": int(mm_.sum()), "geometria > 0": int(mg.sum()), "tutte e due": int(ent.sum()),
                  "solo MC": int((mm_ & ~mg).sum()), "solo geometria": int((mg & ~mm_).sum()),
                  "|Δ| < %g mm [%%]" % TOLL_MM: round(100 * np.mean(np.abs(d) < TOLL_MM), 2),
                  "|Δ| < 0.1 mm [%]": round(100 * np.mean(np.abs(d) < 0.1), 2),
                  "Δ mediana [mm]": round(float(np.median(d)), 4), "|Δ| 99.9% [mm]": round(float(np.quantile(np.abs(d), 0.999)), 3),
                  "|Δ| max [mm]": round(float(np.abs(d).max()), 2), "L mediana MC [mm]": round(float(np.median(lm[mm_])), 1)})
VER = pd.DataFrame(righe).set_index("volume")
VER.to_csv(OUT + "/verifica_corde.csv")
VER'''))
C.append(code(r'''# distribuzione di Δ = corda geometrica - traccia del MC, muoni con tutte e due > 0
fig, ax = plt.subplots(1, 2, figsize=(14, 5), gridspec_kw={"wspace": 0.2})
for v in VOLUMI:
    lg, lm = G["Lgeo_%s_mm" % v].to_numpy(), MC[v]; ent = (lg > 0) & (lm > 0); d = (lg - lm)[ent]
    ax[0].hist(np.clip(d, -5, 5), bins=np.linspace(-5, 5, 101), histtype="step", lw=1.8, color=COL[v], label="%s (%d muons)" % (NOMI[v], ent.sum()))
    ax[1].hist(np.clip(np.abs(d), 1e-4, 100), bins=np.logspace(-4, 2, 61), histtype="step", lw=1.8, color=COL[v], label=NOMI[v])
ax[0].set(xlabel="geometric chord - MC track length [mm] (clipped at ±5)", ylabel="muons per 0.1 mm", yscale="log",
          title="Straight line from the vertex vs Geant4 track")
ax[1].set(xlabel="|geometric chord - MC track length| [mm]", ylabel="muons per bin", xscale="log", yscale="log",
          title="Same, absolute difference on a log scale")
ax[1].axvline(TOLL_MM, color="black", lw=1, ls=":"); ax[1].text(TOLL_MM * 1.15, ax[1].get_ylim()[1] * 0.3, "1 mm", fontsize=9)
for a in ax:
    a.grid(alpha=0.3); a.legend(fontsize=9)
fig.savefig(OUT + "/differenze_corde.png", dpi=110, bbox_inches="tight"); plt.show()'''))
C.append(code(r'''# i casi in disaccordo: energia e lunghezza (muoni lenti? tracce che sfiorano uno spigolo?)
righe = []
for v in VOLUMI:
    lg, lm = G["Lgeo_%s_mm" % v].to_numpy(), MC[v]
    bad = ((lg > 0) | (lm > 0)) & (np.abs(lg - lm) >= TOLL_MM)
    for i in np.nonzero(bad)[0][:8]:
        righe.append({"volume": NOMI[v], "riga": i, "E_gen [GeV]": round(E["E_gen_MeV"][i] / 1e3, 2),
                      "corda [mm]": round(lg[i], 2), "MC [mm]": round(lm[i], 2), "Δ [mm]": round(lg[i] - lm[i], 2),
                      "ingresso": G["Faccia_ingresso_%s" % v][i], "uscita": G["Faccia_uscita_%s" % v][i]})
    print("%-13s: %d muoni con |Δ| >= %g mm, energia mediana %.0f GeV (tutti: %.0f GeV)" % (
        NOMI[v], bad.sum(), TOLL_MM, np.median(E["E_gen_MeV"][bad]) / 1e3 if bad.any() else np.nan, np.median(E["E_gen_MeV"]) / 1e3))
pd.DataFrame(righe)'''))
C.append(md(r"""### 1b. Perche' a volte la corda e' piu' lunga della traccia del MC

Il MC conta il percorso del primario solo nel volume stesso (`Pan_ScintPhys`, `WaterPhys`), non nei volumi figli che ci
stanno dentro: nei pannelli i groove (2 mm x 5 mm dalla faccia superiore, con colla e fibre), nell'acqua fibre, pettini
e fasci. La corda geometrica della scatola li comprende. Se e' cosi', i disaccordi del pannello alto cadono sulle y dei
groove (8 tratti dritti, 4 fibre a U) e quelli del WC sul pettine di HDPE (|x| ~ 380 mm nel piano delle fibre)."""))
C.append(code(r'''fig, ax = plt.subplots(1, 2, figsize=(15, 4.8), gridspec_kw={"wspace": 0.18})
# pannello alto: y dove la retta e' a meta' profondita' dei groove (2.5 mm sotto la faccia superiore)
s = gt.PANNELLI["top"]; zg = s["centro"][2] + s["semilati"][2] - 2.5
t = (zg - P[:, 2]) / D[:, 2]; yg = P[:, 1] + t * D[:, 1] - s["centro"][1]
lg, lm = G["Lgeo_top_mm"].to_numpy(), MC["top"]; att = lg > 0; dis = att & (np.abs(lg - lm) >= TOLL_MM)
b = np.arange(-280, 281, 5)
ax[0].hist(yg[att], b, histtype="step", lw=1.8, color="#7f7f7f", label="all muons through the top panel (%d)" % att.sum())
ax[0].hist(yg[dis], b, histtype="step", lw=1.8, color=COL["top"], label="|chord - MC| ≥ %g mm (%d)" % (TOLL_MM, dis.sum()))
ax[0].set(xlabel="y at half groove depth, from the panel centre [mm]", ylabel="muons per 5 mm", yscale="log",
          title="Top panel: mismatches sit on the grooves")
# WC: |x| dove la retta attraversa il piano delle fibre (z = 0)
t = -P[:, 2] / D[:, 2]; xw = np.abs(P[:, 0] + t * D[:, 0])
lg, lm = G["Lgeo_water_mm"].to_numpy(), MC["water"]; att = lg > 0; dis = att & (np.abs(lg - lm) >= TOLL_MM)
b = np.arange(0, 485, 5)
ax[1].hist(xw[att], b, histtype="step", lw=1.8, color="#7f7f7f", label="all muons through the water (%d)" % att.sum())
ax[1].hist(xw[dis], b, histtype="step", lw=1.8, color=COL["water"], label="|chord - MC| ≥ %g mm (%d)" % (TOLL_MM, dis.sum()))
ax[1].set(xlabel="|x| where the line crosses the fibre plane z = 0 [mm]", ylabel="muons per 5 mm", yscale="log",
          title="WC water: mismatches sit on the fibres and the HDPE comb")
for a in ax:
    a.grid(alpha=0.3); a.legend(fontsize=9, loc="lower center")
fig.savefig(OUT + "/disaccordi_dove.png", dpi=110, bbox_inches="tight"); plt.show()
GROOVE_Y = np.array([-210, -150, -90, -30, 30, 90, 150, 210])   # y dei tratti dritti dei groove, a occhio dalla figura
lt, mt = G["Lgeo_top_mm"].to_numpy(), MC["top"]; dt = (lt > 0) & (np.abs(lt - mt) >= TOLL_MM)
vicino = np.min(np.abs(yg[dt][:, None] - GROOVE_Y[None, :]), axis=1) < 4
print("pannello alto, disaccordi con y a meno di 4 mm da un groove (±30, ±90, ±150, ±210): %.0f%%" % (100 * vicino.mean()))
print("WC, disaccordi > 5 mm con |x| fra 360 e 400 mm nel piano delle fibre: %.0f%%" % (
    100 * np.mean((xw[dis & (lg - lm > 5)] > 360) & (xw[dis & (lg - lm > 5)] < 400))))'''))
C.append(md(r"""## 2. Da dove entrano e da dove escono

Facce del WC: coperchio, fondo, testata (x), fianco (y). Facce dei pannelli: sopra, sotto, fianco (y), lato SiPM (-x,
dove escono le fibre), lato opposto (+x). Percentuali sui muoni che attraversano il volume (corda geometrica > 0)."""))
C.append(code(r'''righe = []
for v in VOLUMI:
    m = G["Lgeo_%s_mm" % v].to_numpy() > 0
    coppie = pd.Series(G["Faccia_ingresso_%s" % v][m] + " -> " + G["Faccia_uscita_%s" % v][m]).value_counts()
    for k, n in coppie.items():
        righe.append({"volume": NOMI[v], "ingresso -> uscita": k, "muoni": int(n), "% del volume": round(100 * n / m.sum(), 2),
                      "al giorno": round(n / T_S * 86400, 3)})
FACCE = pd.DataFrame(righe).set_index(["volume", "ingresso -> uscita"])
FACCE.to_csv(OUT + "/facce_ingresso_uscita.csv")
FACCE'''))
C.append(code(r'''# quanti volumi attraversa ogni muone
att = np.column_stack([G["Lgeo_%s_mm" % v].to_numpy() > 0 for v in VOLUMI])
comb = pd.Series(["+".join(np.array(VOLUMI)[r]) if r.any() else "nessuno" for r in att]).value_counts()
pd.DataFrame({"muoni": comb, "al giorno": (comb / T_S * 86400).round(3)})'''))
C.append(code(r'''# punti d'ingresso sui tre pannelli, visti dall'alto (SiPM a -x); il rettangolo nero e' l'acqua del WC
fig, ax = plt.subplots(1, 3, figsize=(18, 5.2), sharey=True, gridspec_kw={"wspace": 0.05})
VMAX = 12   # stessa scala per i tre pannelli
for a, v in zip(ax, ("top", "mid", "bot")):
    s = gt.PANNELLI[v]; c, h = s["centro"], s["semilati"]
    m = G["Lgeo_%s_mm" % v].to_numpy() > 0
    hh = a.hist2d(G["Ingresso_%s_X_mm" % v][m], G["Ingresso_%s_Y_mm" % v][m], bins=[np.linspace(c[0] - h[0] - 20, c[0] + h[0] + 20, 66),
                  np.linspace(c[1] - h[1] - 20, c[1] + h[1] + 20, 30)], cmap="Blues", cmin=1, vmin=1, vmax=VMAX)
    a.add_patch(plt.Rectangle((c[0] - h[0], c[1] - h[1]), 2 * h[0], 2 * h[1], fill=False, ec=COL[v], lw=1.5))
    a.add_patch(plt.Rectangle((-480, -180), 960, 360, fill=False, ec="black", lw=1.2, ls="-"))
    a.text(c[0] - h[0] + 15, c[1] + h[1] - 40, "SiPM side", fontsize=9)
    a.set(title="%s: entry points (%d muons)" % (NOMI[v], m.sum()), xlabel="x [mm]", aspect="equal")
ax[0].set_ylabel("y [mm]")
fig.colorbar(hh[3], ax=ax.ravel().tolist(), fraction=0.012, pad=0.01, label="muons per 20 x 20 mm bin")
fig.savefig(OUT + "/ingressi_pannelli.png", dpi=110, bbox_inches="tight"); plt.show()'''))
C.append(md(r"""## 3. Conclusioni (16/12/2026)

1. **La geometria dei pannelli in `geometria_tracce.py` e' giusta.** Su un anno di muoni AGATA (43488) i muoni che la
   retta fa passare da un pannello sono esattamente quelli che ci passano nel MC (5684 / 5683 / 5718 dall'alto in
   basso, nessun caso solo da una parte), e lo stesso per l'acqua del WC (3170).
2. **Corda e traccia del MC coincidono** (mediana di Δ ~0.0001 mm; 92-95% entro 1 mm, 85-92% entro 0.1 mm). Quando no,
   la corda e' piu' lunga perche' il MC conta il percorso solo nello scintillatore o nell'acqua e non nei volumi che ci
   stanno dentro: nei pannelli i groove con colla e fibre (84% dei disaccordi del pannello alto entro 4 mm da un groove;
   Δ 2-6 mm, la profondita' del groove), nel WC le fibre (picco a Δ ~1 mm, il diametro di una fibra) e il pettine di
   HDPE (99% dei disaccordi oltre 5 mm a |x| 360-400 mm). Non e' la diffusione dei muoni.
3. **Ingresso e uscita:** il 89-90% dei muoni di un pannello entra sopra ed esce sotto; ~7% passa da un fianco, ~2-3% da
   un lato corto (lato SiPM o lato opposto). Nel WC il 71% entra dal coperchio ed esce dal fondo, il 20% passa da un
   fianco, l'8% da una testata.
4. **Uso:** `import geometria_tracce as gt` (cartella `produzione_hallA`), poi `gt.colonne(P, D)` con vertice e direzione
   del primario dall'ntupla `Eventi`: Ingresso / Uscita X, Y, Z, corda e facce per `water`, `top`, `mid`, `bot`. Vale per
   tutte le produzioni gia' fatte di `single_pan3` (e `pan1` / `pan3`, stessi pannelli); per il WC da solo
   (`single_estremita`) solo `water`. Per i gamma la retta e' la direzione di partenza, non la traccia."""))

nb = nbf.v4.new_notebook(); nb.cells = C
nb.metadata["kernelspec"] = {"name": "python3", "display_name": "Python 3", "language": "python"}
nbf.write(nb, QUI + "/verifica_geometria_tracce.ipynb")
print("scritto verifica_geometria_tracce.ipynb")
