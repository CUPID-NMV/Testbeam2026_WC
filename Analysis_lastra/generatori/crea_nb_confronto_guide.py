"""Confronto fra la guida a caramella del MC e la guida a pila proposta (2026-12-10). Utente: "voglio confrontare la
geometria usata in questa mini produzione MC (fettine caramella) con quella che abbiamo appena sviluppato".

La caramella e' ricostruita dal codice del MC (src/SingleModuleDetectorEstremita.cc, guida "fettine") con i parametri
di bilancio_guida.sh; la pila e' quella di disegna_pila.py / geometria_3d_pila_caramella.py, NON e' nel MC.

    python crea_nb_confronto_guide.py   ->   ../confronto_guide.ipynb
    ~/venvs/jupyter-global/bin/jupyter nbconvert --to notebook --execute --inplace confronto_guide.ipynb
"""
import nbformat as nbf

QUI = "/Users/benussi/Testbeam2026_WC_pannelli/Analysis_lastra"
md, code = nbf.v4.new_markdown_cell, nbf.v4.new_code_cell
C = []
C.append(md(r"""# Guida a caramella (MC) e guida a pila (proposta): confronto delle geometrie (10/12/2026)

**Domanda:** in cosa differiscono la guida a fettine "a caramella" usata nel mini-MC del bilancio
(`bilancio_guida.ipynb`) e la guida "a pila" disegnata oggi, e che cosa se ne puo' dire sulla luce prima di metterla
nel MC.

**Le due guide**, per ogni estremita' della lastra, dalla fine della curva da 15 mm (z = −34 mm + spessore) al pelo
dell'acqua (z = +50 mm), dove c'e' il blocchetto 18 × 18 mm sotto il PMT H13543 (asse a x = 440 mm):
- **caramella** (nel MC; `/wc/lastra/guida fettine`, `larghezzaFettina 4.5`, `raggioFettine 10`): fettine da 4.5 mm
  × spessore, ognuna sale ruotando di 90° sul proprio asse, poi curva di piatto verso il centro (corsia orizzontale e
  risalita, o una S per le fettine vicine al centro); in cima 4 colonne × 18 file (1 mm) o 4 × 9 (2 mm);
- **pila** (proposta, non nel MC): strisce larghe 18 mm, una S nello spessore nei primi 28 mm (ogni striscia va al suo
  strato), poi un ventaglio nel loro piano, che e' un profilo tagliato e non una piega; in cima 18 strati (1 mm) o 9
  (2 mm). Nessuna torsione.

**Cosa si confronta:** le viste nelle stesse scale, i numeri geometrici, e la luce che passa il ventaglio della pila
(biliardo 2D con pareti perfette, che si confronta col limite dato dall'étendue) accanto alla trasmissione delle
fettine a caramella misurata nel mini-MC (Geant4, con tutte le perdite). I due numeri non sono la stessa cosa: quello
della pila e' un **limite superiore**, quello della caramella e' il risultato completo."""))

C.append(code(r'''# ===================== CONFIGURAZIONE =====================
import math
import numpy as np
import pandas as pd
import uproot
%matplotlib inline
import matplotlib.pyplot as plt
from matplotlib.collections import PolyCollection
from matplotlib.patches import Rectangle
from scipy.spatial import ConvexHull
from scipy.stats import beta

QUI = "/Users/benussi/Testbeam2026_WC_pannelli/Analysis_lastra"
MC = QUI + "/bilancio_guida/mc"          # mini-MC del bilancio (fotoni nati nella lastra piana)
OUT = QUI + "/confronto_guide"
SPESSORI = [1, 2]
YMEZ = 179.0                             # mezza larghezza della lastra (acqua 360 mm, 1 mm di gioco)
XP = 440.0                               # asse del PMT
ZTOP = 50.0                              # pelo dell'acqua
def Z0(t): return -34.0 + t              # fine della curva da 15 mm (fondo a -49, spessore t, raggio 15)
AFIN = 18.0                              # lato della finestra del PMT H13543
# caramella: parametri di bilancio_guida.sh
LARG_FET, R_FET = 4.5, 10.0
# pila: parametri di disegna_pila.py
W_PILA, HA_PILA = 18.0, 28.0
# biliardo 2D del ventaglio
N_RAGGI, PASSO_MM = 20000, 0.05
COLORI = {"caramella": "tab:blue", "pila": "tab:red", "pila_alta": "tab:orange"}
CM = plt.get_cmap("viridis")
plt.rcParams.update({"font.size": 11})
import os; os.makedirs(OUT, exist_ok=True)
EX, EY, EZ = np.array([1., 0, 0]), np.array([0, 1., 0]), np.array([0, 0, 1.])
'''))

C.append(md(r"""## 1. Le due geometrie

`caramella(t)` riproduce passo per passo il codice del MC (stesse stazioni del solido tessellato); `pila(t)` e' la
proposta. Per ogni striscia: le stazioni (centro, direzione della larghezza, normale alla faccia larga), le mezze
dimensioni della sezione e qualche numero (percorso, tratto orizzontale, raggi)."""))
C.append(code(r'''def unit(v):
    return v / np.linalg.norm(v)


def caramella(t, larg=LARG_FET, rFet=R_FET):
    """Come SingleModuleDetectorEstremita.cc (guida fettine), lato +X."""
    nCol = max(1, round(AFIN / larg)); wF = AFIN / nCol
    nPerCol = max(1, int(math.floor(AFIN / t + 1e-6))); nFet = nCol * nPerCol
    z0, zTop, xPl = Z0(t), ZTOP, XP
    rMin = R1n = rFet
    yFet = [-YMEZ + (i + 0.5) * 2 * YMEZ / nFet for i in range(nFet)]
    yFin = [((i // nCol) - 0.5 * (nPerCol - 1)) * t for i in range(nFet)]
    xCol = [XP + ((i % nCol) - 0.5 * (nCol - 1)) * wF for i in range(nFet)]
    yc = 0.5 * (nPerCol - 1) * t + rMin
    zsMin = zTop
    for i in range(nFet):
        if yFet[i] <= 1e-6: continue
        R1 = min(R1n, yFet[i] - yc)
        if R1 >= max(4.0, 1.5 * t): zsMin = min(zsMin, zTop - (yc - abs(yFin[i])) - R1)
    ltS = zsMin - z0

    def percorso(i):
        p, info = [], {}
        yi, yf = abs(yFet[i]), abs(yFin[i])

        def arco(cy, cz, r, a0, a1, verso):
            n = max(4, int(math.ceil(abs(a1 - a0) / math.radians(7.5))))
            for k in range(1, n + 1):
                a = a0 + (a1 - a0) * k / n
                p.append((cy + r * math.cos(a), cz + r * math.sin(a), -verso * math.sin(a), verso * math.cos(a)))
        if yi < 1e-6:
            return ltS, [(0., zTop, 0., 1.)], {"tipo": "centrale", "raggi": [], "orizz": 0.0}
        R1 = min(R1n, yi - yc)
        if R1 >= max(4.0, 1.5 * t):
            r = yc - yf; zh = zTop - r; zs = zh - R1
            arco(yi - R1, zs, R1, 0., math.pi / 2, +1)
            orizz = max(0.0, yi - R1 - yc)
            if orizz > 1e-3: p.append((yc, zh, -1., 0.))
            arco(yc, zTop, r, -math.pi / 2, -math.pi, -1)
            return zs - z0, p, {"tipo": "corsia", "raggi": [R1, r], "orizz": orizz}
        d = yi - yf; Rs = max(R1n, d / 2 + 1e-3)
        al = math.acos(1 - d / (2 * Rs))
        za = z0 + ltS
        arco(yi - Rs, za, Rs, 0., al, +1)
        py, pz = yi - Rs + Rs * math.cos(al), za + Rs * math.sin(al)
        qy, qz = py + Rs * math.cos(al), pz + Rs * math.sin(al)
        n = max(4, int(math.ceil(al / math.radians(7.5))))
        for k in range(1, n + 1):
            b = al * (1. - k / n)
            p.append((qy - Rs * math.cos(b), qz - Rs * math.sin(b), -math.sin(b), math.cos(b)))
        if pz + Rs * math.sin(al) < zTop - 1e-3: p.append((yf, zTop, 0., 1.))
        return ltS, p, {"tipo": "S", "raggi": [Rs, Rs], "orizz": 0.0}

    out = []
    for i in range(nFet):
        lt, p, info = percorso(i)
        sgn = -1. if yFet[i] < 0 else 1.
        st = []
        nt = max(8, int(math.ceil(lt / 1.5)))
        for k in range(nt + 1):
            f = k / nt; ph = math.pi / 2 * f
            w = math.cos(ph) * EY + math.sin(ph) * EX
            c = np.array([xPl + (xCol[i] - xPl) * f * f * (3 - 2 * f), yFet[i], z0 + lt * f])
            st.append((c, w, np.cross(EZ, w)))
        for (qy, qz, ty, tz) in p:
            Tv = np.array([0., sgn * ty, tz])
            st.append((np.array([xCol[i], sgn * qy, qz]), EX, np.cross(Tv, EX)))
        cc = np.array([s[0] for s in st])
        out.append({"st": st, "a": wF / 2 - 0.01, "b": (t - 0.02) / 2, "y0": yFet[i], "lt": lt,
                    "percorso": float(np.sum(np.linalg.norm(np.diff(cc, axis=0), axis=1))),
                    "fine": (xCol[i], yFin[i]), "fine_dim": (wF, t), **info})
    return out


def s3(u):
    u = np.clip(u, 0, 1); return 3 * u**2 - 2 * u**3


def ds3(u):
    return np.where((u > 0) & (u < 1), 6 * u * (1 - u), 0.0)


def pila(t, W=W_PILA, HA=HA_PILA, ventaglio_da_z0=False):
    """Proposta: S nello spessore da z0 a z0+HA, ventaglio nel piano da z1 al pelo dell'acqua (z1 = z0+HA, oppure z0
    se ventaglio_da_z0: il ventaglio occupa tutta l'altezza, sovrapposto alla S)."""
    N = int(round(AFIN / t)); z0 = Z0(t); z1 = z0 if ventaglio_da_z0 else z0 + HA
    YI = -YMEZ + (np.arange(N) + 0.5) * 2 * YMEZ / N
    XI = XP + (np.arange(N) - 0.5 * (N - 1)) * t
    z = np.linspace(z0, ZTOP, 241)
    out = []
    for i in range(N):
        x = XP + (XI[i] - XP) * s3((z - z0) / HA)
        y = YI[i] * (1 - s3((z - z1) / (ZTOP - z1)))
        dx, dy = np.gradient(x, z), np.gradient(y, z)
        st = []
        for k in range(len(z)):
            Tv = unit(np.array([dx[k], dy[k], 1.]))
            st.append((np.array([x[k], y[k], z[k]]), EY, unit(np.cross(EY, Tv))))
        ddx = np.gradient(dx, z); ddy = np.gradient(dy, z)
        out.append({"st": st, "a": W / 2, "b": t / 2, "y0": YI[i], "z1": z1,
                    "percorso": float(np.trapezoid(np.sqrt(1 + dx**2 + dy**2), z)),
                    "pend_max": float(np.max(np.abs(dy))),
                    # raggio della S nello spessore (di piatto) e dei bordi tagliati del ventaglio (nel piano)
                    "R_S": float(1 / max(np.max(np.abs(ddx) / (1 + dx**2) ** 1.5), 1e-9)),
                    "R_bordo": float(1 / max(np.max(np.abs(ddy) / (1 + dy**2) ** 1.5), 1e-9)),
                    "fine": (XI[i], 0.0), "fine_dim": (t, W)})
    return out


GEO = {t: {"caramella": caramella(t), "pila": pila(t)} for t in SPESSORI}
for t in SPESSORI:
    print(f"{t} mm: caramella {len(GEO[t]['caramella'])} fettine per estremita', pila {len(GEO[t]['pila'])} strisce")
'''))

C.append(md(r"""### 1a. Le viste, nella stessa scala

Di fronte (dal centro della tanica, piano yz), di lato (piano xz) e la sezione al pelo dell'acqua, dove le strisce
entrano nel blocchetto del PMT. Colore = posizione della striscia sul bordo della lastra (da y = −179 a +179 mm)."""))
C.append(code(r'''def proietta(strisce, assi):
    """Poligoni (inviluppo convesso di due stazioni consecutive) proiettati sugli assi dati, e il colore."""
    poli, col = [], []
    for s in strisce:
        a, b = s["a"], s["b"]
        V = [np.array([c - a * w - b * n, c + a * w - b * n, c + a * w + b * n, c - a * w + b * n]) for c, w, n in s["st"]]
        cl = CM((s["y0"] + YMEZ) / (2 * YMEZ))
        for j in range(len(V) - 1):
            P = np.vstack([V[j], V[j + 1]])[:, assi]
            try:
                h = ConvexHull(P); poli.append(P[h.vertices]); col.append(cl)
            except Exception:
                pass
    return poli, col


def disegna_viste(t):
    fig, axs = plt.subplots(2, 3, figsize=(17, 9.4), gridspec_kw={"width_ratios": [3.4, 1.0, 1.0]})
    for r, nome in enumerate(["caramella", "pila"]):
        strisce = GEO[t][nome]
        # di fronte
        ax = axs[r, 0]
        p, c = proietta(strisce, [1, 2])
        ax.add_collection(PolyCollection(p, facecolors=c, edgecolors="none", alpha=0.55))
        ax.add_patch(Rectangle((-AFIN / 2, ZTOP), AFIN, 3, fc="0.25"))
        ax.axhline(Z0(t), color="0.5", lw=0.8)
        ax.text(-YMEZ + 2, Z0(t) - 4, "fine della curva della lastra", fontsize=9, color="0.3")
        ax.set_xlim(-185, 185); ax.set_ylim(Z0(t) - 8, ZTOP + 6); ax.set_aspect("equal")
        ax.set_xlabel("y [mm]"); ax.set_ylabel("z [mm]")
        ax.set_title(f"{nome}, {t} mm: di fronte ({len(strisce)} pezzi per estremita')")
        # di lato
        ax = axs[r, 1]
        p, c = proietta(strisce, [0, 2])
        ax.add_collection(PolyCollection(p, facecolors=c, edgecolors="none", alpha=0.35))
        ax.add_patch(Rectangle((XP - AFIN / 2, ZTOP), AFIN, 3, fc="0.25"))
        ax.axhline(Z0(t), color="0.5", lw=0.8)
        ax.set_xlim(XP - 14, XP + 14); ax.set_ylim(Z0(t) - 8, ZTOP + 6); ax.set_aspect("equal")
        ax.set_xlabel("x [mm]"); ax.set_title("di lato")
        # sezione al pelo dell'acqua
        ax = axs[r, 2]
        for s in strisce:
            (xf, yf), (dx, dy) = s["fine"], s["fine_dim"]
            ax.add_patch(Rectangle((xf - dx / 2, yf - dy / 2), dx, dy,
                                   fc=CM((s["y0"] + YMEZ) / (2 * YMEZ)), ec="k", lw=0.4))
        ax.add_patch(Rectangle((XP - AFIN / 2, -AFIN / 2), AFIN, AFIN, fc="none", ec="0.25", lw=1.2))
        ax.set_xlim(XP - 11, XP + 11); ax.set_ylim(-11, 11); ax.set_aspect("equal")
        ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]"); ax.set_title("al pelo dell'acqua (PMT 18 x 18)")
    fig.tight_layout()
    fig.savefig(f"{OUT}/viste_{t}mm.png", dpi=150); plt.show()


for t in SPESSORI:
    disegna_viste(t)
'''))

C.append(md(r"""### 1b. I numeri geometrici

Per estremita'. Raggi "di piatto" = curve nello spessore (attorno a un asse lungo la larghezza), che con R/t ≳ 10
perdono poco; "nel piano" = la curvatura dei bordi tagliati del ventaglio della pila. Larghezza perpendicolare minima
= larghezza vera della striscia della pila dove il ventaglio e' piu' inclinato (18 mm / √(1 + pendenza²))."""))
C.append(code(r'''def numeri(t):
    car, pil = GEO[t]["caramella"], GEO[t]["pila"]
    n_car, n_pil = len(car), len(pil)
    lt = [s["lt"] for s in car]
    rag = [r for s in car for r in s["raggi"]]
    pend = max(s["pend_max"] for s in pil)
    righe = {
        "pezzi per estremita'": (f"{n_car}", f"{n_pil}"),
        "sezione di un pezzo [mm]": (f"{car[0]['a'] * 2 + 0.02:.1f} x {t}", f"{W_PILA:.0f} x {t}"),
        "passo sul bordo [mm]": (f"{2 * YMEZ / n_car:.2f}", f"{2 * YMEZ / n_pil:.2f}"),
        "bordo coperto": (f"{100 * n_car * (car[0]['a'] * 2 + 0.02) / (2 * YMEZ):.1f}%",
                          f"{100 * n_pil * W_PILA / (2 * YMEZ):.1f}%"),
        "sul PMT": (f"{round(AFIN / LARG_FET)} colonne x {int(AFIN / t)} file, larghezza lungo x",
                    f"{n_pil} strati, larghezza lungo y"),
        "torsione": (f"90 gradi in {min(lt):.0f}-{max(lt):.0f} mm", "nessuna"),
        "curve di piatto: raggio minimo [mm]": (f"{min(rag):.1f} (R/t = {min(rag) / t:.0f}); 2 curve da 90 gradi",
                                               f"{min(s['R_S'] for s in pil):.1f} (R/t = {min(s['R_S'] for s in pil) / t:.0f}); una S"),
        "tratto orizzontale massimo [mm]": (f"{max(s['orizz'] for s in car):.0f}", "nessuno"),
        "ventaglio nel piano: inclinazione massima": ("nessuno (sezione costante)", f"{np.degrees(np.arctan(pend)):.0f} gradi"),
        "larghezza perpendicolare minima [mm]": (f"{car[0]['a'] * 2 + 0.02:.1f} (costante)", f"{W_PILA / np.sqrt(1 + pend**2):.1f}"),
        "raggio minimo dei bordi tagliati [mm]": ("-", f"{min(s['R_bordo'] for s in pil):.1f}"),
        "percorso: centro - bordo [mm]": (f"{min(s['percorso'] for s in car):.0f} - {max(s['percorso'] for s in car):.0f}",
                                          f"{min(s['percorso'] for s in pil):.0f} - {max(s['percorso'] for s in pil):.0f}"),
        "altezza disponibile [mm]": (f"{ZTOP - Z0(t):.0f}", f"{ZTOP - Z0(t):.0f}"),
    }
    return pd.DataFrame(righe, index=["caramella (MC)", "pila (proposta)"]).T


for t in SPESSORI:
    print(f"=== {t} mm ===")
    display(numeri(t))
'''))

C.append(md(r"""## 2. Quanta luce lascia passare il ventaglio della pila

Sopra la S ogni striscia della pila e' una lastrina piana (x costante): le facce larghe non cambiano, e il moto dei
fotoni nel piano della striscia e' un **biliardo 2D** fra i due bordi tagliati, indipendente da quello nello spessore.
Si lanciano fotoni alla base del ventaglio, uniformi sulla larghezza, con direzioni nel piano lambertiane (la luce che
arriva al bordo della lastra da una lastra isotropa nel suo piano), pareti speculari perfette, e si conta chi arriva in
cima e chi torna indietro.

**Il limite dell'étendue.** Dove il ventaglio e' inclinato di θ la striscia e' larga davvero 18 cos θ mm: la frazione
che passa non puo' superare cos θ_max (Liouville, con lo spazio delle fasi pieno all'ingresso). Il biliardo serve a
verificare che il ventaglio arrivi a quel limite, non lo superi.

Due varianti: il ventaglio di oggi (sopra la S, 55 mm di altezza) e il ventaglio su tutta l'altezza (sovrapposto alla
S, 83 mm; li' il biliardo 2D e' approssimato perche' nella S le facce non sono piane)."""))
C.append(code(r'''def biliardo(Y, za, zb, W=W_PILA, n=N_RAGGI, passo=PASSO_MM, seme=1, maxpassi=400000):
    """Canale y in [g(z) - W/2, g(z) + W/2], g = Y (1 - s3((z - za)/(zb - za))), pareti speculari perfette.
    Ritorna: passati, tornati indietro, ancora in volo, rimbalzi sui bordi dei passati."""
    rng = np.random.default_rng(seme)
    L = zb - za
    g = lambda z: Y * (1 - s3((z - za) / L))
    gp = lambda z: -Y * ds3((z - za) / L) / L
    y = Y + (rng.random(n) - 0.5) * W; z = np.full(n, za + 1e-6)
    sp = rng.uniform(-1, 1, n); dy, dz = sp, np.sqrt(1 - sp**2)
    stato = np.zeros(n, int); rimb = np.zeros(n, int)
    for _ in range(maxpassi):
        idx = np.where(stato == 0)[0]
        if idx.size == 0: break
        yn = y[idx] + passo * dy[idx]; zn = z[idx] + passo * dz[idx]
        fuori = np.abs(yn - g(zn)) > W / 2
        fi = idx[fuori]
        if fi.size:
            ny, nz = np.ones(fi.size), -gp(z[fi]); nn = np.hypot(ny, nz); ny /= nn; nz /= nn
            dd = dy[fi] * ny + dz[fi] * nz
            dy[fi] -= 2 * dd * ny; dz[fi] -= 2 * dd * nz; rimb[fi] += 1
        ok = idx[~fuori]
        y[ok] = yn[~fuori]; z[ok] = zn[~fuori]
        stato[ok[z[ok] >= zb]] = 1; stato[ok[z[ok] <= za]] = -1
    return np.mean(stato == 1), np.mean(stato == -1), np.mean(stato == 0), rimb[stato == 1].mean()


# verifica: canale diritto (deve passare tutto)
print("canale diritto: passati %.1f%%" % (100 * biliardo(0.0, 0.0, 50.0, n=5000)[0]))
VENT = []
for t in SPESSORI:
    for alta in (False, True):
        strisce = pila(t, ventaglio_da_z0=alta)
        cache = {}
        for s in strisce:
            Y = abs(round(s["y0"], 3))
            if Y not in cache:
                cache[Y] = biliardo(Y, s["z1"], ZTOP)
            T, R, S, nr = cache[Y]
            VENT.append({"spessore": t, "variante": "su tutta l'altezza" if alta else "di oggi (sopra la S)",
                         "y0": s["y0"], "pendenza max": s["pend_max"], "passati": T, "tornati": R, "in volo": S,
                         "limite etendue": 1 / np.sqrt(1 + s["pend_max"]**2), "rimbalzi sui bordi": nr})
VENT = pd.DataFrame(VENT)
VENT.to_csv(OUT + "/tetto_ventaglio.csv", index=False)   # per bilancio_pila.ipynb
PERC = {"passati": "passati %", "tornati": "tornati %", "in volo": "in volo %", "limite etendue": "limite etendue %"}
_v = VENT.copy(); _v[list(PERC)] *= 100
display(_v[_v["y0"] > 0].rename(columns=PERC).round(1))
riass = _v.groupby(["spessore", "variante"])[["passati", "limite etendue"]].mean().rename(columns=PERC).round(1)
print("Media sulle strisce (ognuna raccoglie lo stesso tratto di bordo):"); display(riass)
'''))

C.append(md(r"""## 3. Fianco a fianco, striscia per striscia

- **Percorso** dal bordo della lastra al PMT, per posizione sul bordo.
- **Trasmissione**: per la caramella, dal mini-MC del bilancio (fotoni nati nella lastra piana: frazione di chi entra in
  una fettina che arriva a un PMT, Geant4 con tutte le perdite: torsione, curve, specchio R 90%, assorbimento); per la
  pila, la frazione che passa il ventaglio con pareti perfette (sezione 2), cioe' un tetto: la pila vera sta sotto la
  sua curva."""))
C.append(code(r'''def cp(k, n, cl=0.6827):
    a = (1 - cl) / 2
    return (beta.ppf(a, k, n - k + 1) if k > 0 else 0.0), (beta.ppf(1 - a, k + 1, n - k) if k < n else 1.0)


TRAS_CAR = {}
for t in SPESSORI:
    d = uproot.open(f"{MC}/fotoni_lastra_s{t}mm_base.root")["Destino"].arrays(["Nascita", "Fettina", "Esito"], library="pd")
    e = d[(d["Nascita"] == 0) & (d["Fettina"] >= 0)]
    nf = len(GEO[t]["caramella"])
    k = e.groupby("Fettina")["Esito"].apply(lambda s: int((s == 0).sum())).reindex(range(nf), fill_value=0).values
    n = e.groupby("Fettina").size().reindex(range(nf), fill_value=0).values
    lo, hi = np.array([cp(a, b) for a, b in zip(k, n)]).T
    TRAS_CAR[t] = pd.DataFrame({"y0": [s["y0"] for s in GEO[t]["caramella"]], "k": k, "n": n, "f": k / np.maximum(n, 1),
                                "lo": lo, "hi": hi})
    print(f"{t} mm, caramella (MC): trasmissione media {100 * k.sum() / n.sum():.1f}% su {n.sum()} fotoni entrati")

fig, axs = plt.subplots(1, 3, figsize=(17, 4.9))
ax = axs[0]
for t, mf in ((1, None), (2, "none")):
    for nome, mk in (("caramella", "o"), ("pila", "s")):
        g = GEO[t][nome]
        ax.plot([s["y0"] for s in g], [s["percorso"] for s in g], mk, ms=4 if nome == "caramella" else 6,
                color=COLORI[nome], mfc=mf if mf else COLORI[nome], label=f"{nome}, {t} mm")
ax.set_xlabel("y della striscia sul bordo della lastra [mm]"); ax.set_ylabel("percorso fino al PMT [mm]")
ax.set_ylim(0, None); ax.grid(alpha=0.3); ax.legend(fontsize=9); ax.set_title("Percorso")
for ax, t in zip(axs[1:], SPESSORI):
    c = TRAS_CAR[t]
    ax.errorbar(c["y0"], 100 * c["f"], yerr=[100 * (c["f"] - c["lo"]), 100 * (c["hi"] - c["f"])], fmt="o", ms=3.5, lw=1,
                color=COLORI["caramella"], label=f"caramella, MC con tutte le perdite: media {100 * c['k'].sum() / c['n'].sum():.0f}%")
    for var, col, mk, nome in (("di oggi (sopra la S)", COLORI["pila"], "s", "ventaglio di oggi (55 mm)"),
                               ("su tutta l'altezza", COLORI["pila_alta"], "D", "ventaglio su tutta l'altezza")):
        v = VENT[(VENT["spessore"] == t) & (VENT["variante"] == var)].sort_values("y0")
        ax.plot(v["y0"], 100 * v["passati"], mk + "-", ms=5, lw=1.4, color=col,
                label=f"pila, tetto del {nome}: media {100 * v['passati'].mean():.0f}%")
    ax.set_xlabel("y della striscia sul bordo della lastra [mm]"); ax.set_ylabel("trasmessa [%]")
    ax.set_ylim(0, 132); ax.set_yticks(np.arange(0, 101, 20)); ax.grid(alpha=0.3)
    ax.legend(fontsize=8.5, loc="upper center")
    ax.set_title(f"Trasmissione, {t} mm")
fig.tight_layout(); fig.savefig(OUT + "/confronto_per_striscia.png", dpi=150); plt.show()
'''))

C.append(md(r"""## 4. Conclusioni

1. **Stessa copertura del bordo, per forza.** Tutte e due mettono sul PMT 18 × 18 = 324 mm² di sezione, quindi coprono
   la stessa frazione del bordo della lastra: **90.5% con 1 mm, 45% con 2 mm**. Non dipende dalla forma della guida:
   con 2 mm si perde meta' bordo in tutte e due.
2. **Lo stesso problema, risolto in due modi.** Bisogna portare la luce da 179 mm di lato al quadrato di 18 mm in
   83 mm d'altezza.
   - La **caramella** lo fa in orizzontale (corsie fino a 148 mm). Una striscia si curva bene solo di piatto, quindi
     prima deve **ruotare di 90°** (in 56-63 mm). Sezione costante 4.5 × t, curve di piatto da 10 mm (qualcuna meno:
     8.8 mm con 1 mm, 6.9 mm con 2 mm, R/t = 3: il codice scende fino a max(4 mm, 1.5 t) per le fettine vicine alla
     risalita).
   - La **pila** non ruota: fa una S nello spessore (R 16-17 mm) e un **ventaglio inclinato nel piano**. Le strisce
     di bordo si inclinano fino a 78°, e li' sono larghe davvero **3.8 mm su 18**. I percorsi sono un po' piu' corti
     (fino a 211 contro 243 mm).
3. **Il ventaglio della pila ha un tetto geometrico.** Con pareti perfette passa al massimo cos θ_max di ogni
   striscia (Liouville), e il biliardo arriva esattamente a quel tetto: **47% in media**, 21% per le strisce di
   bordo, 97% per le centrali. Il resto torna indietro nella lastra, dove la luce respinta si perde quasi sempre (come
   il 41% respinto dalla torsione della caramella, `bilancio_guida.ipynb`). Spalmando il ventaglio su tutta l'altezza
   (sovrapposto alla S) il tetto sale a **58-59%**. Uguale con 1 e con 2 mm.
4. **Il confronto con la caramella del MC (29% in media, con tutte le perdite)**:
   - **strisce di bordo**: il tetto della pila (21-24%) e' gia' pari a quello che la caramella fa nel MC. Li' la
     pila **non puo' fare meglio**, e fara' peggio appena ci si mettono le perdite;
   - **strisce centrali**: la pila puo' fare molto meglio (tetto 60-97% contro 30-38%);
   - **in media** la pila ha margine (tetto 47-59% contro 29%). Quanto ne resta lo dice solo il MC: mancano la
     S, l'assorbimento, lo specchio, e soprattutto i **bordi tagliati**, su cui la luce delle strisce di bordo rimbalza
     ~25 volte nel ventaglio (le centrali ~3). La pila funziona solo se quei bordi sono lucidi.
5. **Costruzione.** Con 1 mm la caramella vuole 72 fettine per estremita', ognuna ruotata di 90° e curvata due volte
   a caldo. La pila ne vuole 18, tagliate piatte (il ventaglio e' nel profilo) con una sola piega a S, ma sono pezzi
   separati da incollare al bordo della lastra.

**Cosa ne segue:** la pila non e' una vittoria sicura. Il guadagno possibile e' al massimo ~×1.6-2 sulla trasmissione
delle fettine (47-59% contro 29%, senza perdite) e viene tutto dalle strisce centrali. Vale la pena metterla nel MC
(modifica al codice: serve l'ok), **con il ventaglio su tutta l'altezza**, e con le facce tagliate perfette e ruvide.

**Limiti:** il tetto della pila vale per un ventaglio a smoothstep con 18 strisce da 18 mm. L'ingresso e' supposto
lambertiano nel piano (la luce che arriva dalla lastra); per il ventaglio su tutta l'altezza il biliardo 2D e'
approssimato. La caramella e' il MC ideale del bilancio."""))

nb = nbf.v4.new_notebook(); nb.cells = C
nb.metadata["kernelspec"] = {"name": "jupyter-global", "display_name": "jupyter-global", "language": "python"}
nbf.write(nb, QUI + "/confronto_guide.ipynb")
print("scritto confronto_guide.ipynb")
