"""Disegno della guida "a pila" (fishtail impilato) per la lastra da 1 mm, con le misure di oggi (2026-12-10).

Utente: "non riesco a visualizzarla. fammi dei plot". E' la geometria della prova8 del 4/12 (PIANO_LASTRA_SCINTILLATORE.md,
"Fettine costruite davvero"), qui disegnata con le quote attuali: fine della curva della lastra (R 15 mm) a z = -33 mm,
pelo dell'acqua a z = +50 mm, PMT H13543 (18 x 18 mm) sul coperchio a x = 440 mm. Solo un disegno: non e' il MC.

Ogni striscia (18 mm di larghezza, spessa quanto la lastra):
 A. sale dal bordo della lastra e con una S fuori dal piano (nello spessore, lungo x) si sposta nel suo strato della pila;
 B. poi converge a ventaglio verso il centro NEL SUO PIANO (lungo y): e' un profilo tagliato, non una piega;
 in cima le 18 strisce sono impilate nello spessore: 18 strati da 1 mm x 18 mm = il quadrato del PMT.

    ~/venvs/jupyter-global/bin/python disegna_pila.py      ->  Analysis_lastra/figure/pila_*.png
"""
import numpy as np
import matplotlib.pyplot as plt
from matplotlib.patches import Polygon, Rectangle

OUT = "/Users/benussi/Testbeam2026_WC_pannelli/Analysis_lastra/figure"
T = 1.0                    # spessore della lastra e delle strisce [mm]
W = 18.0                   # larghezza delle strisce = lato della finestra del PMT [mm]
N = int(round(W / T))      # strisce per estremita' (18 con 1 mm, 9 con 2 mm)
YMEZ = 179.0               # mezza larghezza della lastra [mm]
XP = 440.0                 # asse del PMT [mm]
Z0, ZTOP = -33.0, 50.0     # fine della curva della lastra, pelo dell'acqua [mm]
HA = 28.0                  # altezza del tratto A (S nello spessore) [mm]
Z1 = Z0 + HA
PASSO = 2 * YMEZ / N
YI = -YMEZ + (np.arange(N) + 0.5) * PASSO          # centro di ogni striscia sul bordo della lastra
XI = XP + (np.arange(N) - 0.5 * (N - 1)) * T       # strato di ogni striscia nella pila
CM = plt.get_cmap("viridis")
COL = [CM(i / (N - 1)) for i in range(N)]


def s(u):
    u = np.clip(u, 0, 1)
    return 3 * u**2 - 2 * u**3


def percorso(i, z):
    """Centro (x, y) della striscia i alla quota z."""
    x = XP + (XI[i] - XP) * s((z - Z0) / HA)
    y = YI[i] * (1 - s((z - Z1) / (ZTOP - Z1)))
    return x, y


z = np.linspace(Z0, ZTOP, 200)

# ------------------------------------------------------------------ 1. vista 3D
fig = plt.figure(figsize=(13, 8))
ax = fig.add_subplot(111, projection="3d")
# contesto: lastra orizzontale e curva da 15 mm (grigio)
th = np.linspace(0, np.pi / 2, 20)
yy = np.array([-YMEZ, YMEZ])
xc, zc = XP - T / 2 - 15.0, Z0
Xc = xc + (15.0 + T / 2) * np.cos(th); Zc = zc - (15.0 + T / 2) * np.sin(th)
ax.plot_surface(np.tile(Xc, (2, 1)), np.tile(yy[:, None], (1, 20)), np.tile(Zc, (2, 1)), color="0.6", alpha=0.35, lw=0)
ax.plot_surface(np.array([[340, xc], [340, xc]]), np.array([[-YMEZ, -YMEZ], [YMEZ, YMEZ]]),
                np.full((2, 2), Z0 - 15.0 - T / 2), color="0.6", alpha=0.35, lw=0)
for i in range(N):
    x, y = percorso(i, z)
    u = np.array([-W / 2, W / 2])
    ax.plot_surface(np.tile(x, (2, 1)), y[None, :] + u[:, None], np.tile(z, (2, 1)), color=COL[i], alpha=0.85, lw=0)
# PMT
ax.bar3d(XP - W / 2, -W / 2, ZTOP, W, W, 2, color="tab:blue", alpha=0.9)
ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]"); ax.set_zlabel("z [mm]")
ax.set_xlim(340, 460); ax.set_ylim(-185, 185); ax.set_zlim(-52, 55)
ax.set_box_aspect((120, 370, 107))
ax.view_init(elev=22, azim=-128)
ax.set_title("Guida a pila, lastra da 1 mm: %d strisce da %g mm per estremita' (colore = posizione sul bordo)" % (N, W))
fig.tight_layout(); fig.savefig(OUT + "/pila_3d.png", dpi=150); plt.close(fig)

# ------------------------------------------------------------------ 2. viste di fronte, di lato, dall'alto
fig, axs = plt.subplots(1, 3, figsize=(17, 5.6), gridspec_kw={"width_ratios": [3.2, 1.1, 1.3]})
ax = axs[0]
for i in range(N):
    x, y = percorso(i, z)
    poly = np.r_[np.c_[y - W / 2, z], np.c_[y[::-1] + W / 2, z[::-1]]]
    ax.add_patch(Polygon(poly, closed=True, fc=COL[i], ec=COL[i], alpha=0.25, lw=1.2))
ax.add_patch(Rectangle((-YMEZ, Z0 - 6), 2 * YMEZ, 6, fc="0.6", alpha=0.5))
ax.add_patch(Rectangle((-W / 2, ZTOP), W, 2, fc="tab:blue"))
ax.axhline(Z1, color="0.4", lw=0.8)
ax.text(-YMEZ + 2, Z1 + 1.5, "fine della S nello spessore (tratto A)", fontsize=9, color="0.3")
ax.text(W / 2 + 4, ZTOP + 1, "PMT 18 x 18 mm", fontsize=9, ha="left", color="tab:blue")
ax.text(0, Z0 - 4.5, "bordo della lastra (fine della curva)", fontsize=9, ha="center")
ax.set_xlim(-185, 185); ax.set_ylim(-42, 60); ax.set_aspect("equal")
ax.set_xlabel("y [mm]"); ax.set_ylabel("z [mm]")
ax.set_title("Di fronte (dal centro della tanica): il ventaglio, tratto B")

ax = axs[1]
for i in range(N):
    x, y = percorso(i, z)
    ax.plot(x, z, color=COL[i], lw=1.6)
ax.add_patch(Rectangle((XP - W / 2, ZTOP), W, 2, fc="tab:blue"))
ax.axhline(Z1, color="0.4", lw=0.8)
ax.set_xlim(425, 455); ax.set_ylim(-42, 58); ax.set_aspect("equal")
ax.set_xlabel("x [mm]"); ax.set_title("Di lato: la S nello spessore\n(ogni striscia va al suo strato)")

ax = axs[2]
for i in range(N):
    ax.add_patch(Rectangle((XI[i] - T / 2, -W / 2), T * 0.97, W, fc=COL[i], ec="k", lw=0.3))
ax.set_xlim(XP - 12, XP + 12); ax.set_ylim(-12, 12); ax.set_aspect("equal")
ax.set_xlabel("x [mm]"); ax.set_ylabel("y [mm]")
ax.set_title("Dall'alto, al pelo dell'acqua:\n%d strati da %g mm = 18 x 18 mm" % (N, T))
fig.tight_layout(); fig.savefig(OUT + "/pila_viste.png", dpi=150); plt.close(fig)

# ------------------------------------------------------------------ 3. le sagome da tagliare
fig, ax = plt.subplots(figsize=(13, 4.8))
esempi = [(0, "tab:red", "striscia di bordo (n. 1)"), (4, "tab:green", "n. 5"), (8, "tab:purple", "vicina al centro (n. 9)")]
dx = 0
for i, c, nome in esempi:
    x, y = percorso(i, z)
    yr = y - YI[i]                                    # sagoma con la base centrata
    poly = np.r_[np.c_[yr - W / 2, z], np.c_[yr[::-1] + W / 2, z[::-1]]]
    sh = dx - yr.min() + W / 2
    ax.add_patch(Polygon(poly + [sh, 0], closed=True, fc=c, ec=c, alpha=0.35, lw=1.5))
    m = np.max(np.abs(np.gradient(y, z)))                 # pendenza massima dy/dz del ventaglio
    ax.text(sh, Z0 - 7, nome, ha="left", fontsize=10, color=c)
    ax.text(sh + yr[-1], ZTOP + 2, "%.0f mm di lato" % abs(YI[i]), ha="center", fontsize=9, color=c)
    xt = sh + 0.5 * yr[-1] + 12 if abs(YI[i]) > 30 else sh + yr.max() + W / 2 + 4
    ax.text(xt, 5, "inclinata fino a %.0f°:\nlarga %.1f mm\nperpendicolarmente" % (
        np.degrees(np.arctan(m)), W / np.sqrt(1 + m * m)), fontsize=9, color=c, va="top")
    dx = sh + yr.max() + W / 2 + (25 if abs(YI[i]) > 30 else 60)
ax.set_xlim(-10, dx); ax.set_ylim(Z0 - 12, ZTOP + 8); ax.set_aspect("equal")
ax.set_xlabel("[mm]"); ax.set_ylabel("z [mm]")
ax.set_title("Sagome da tagliare piatte (laser): il ventaglio e' nel taglio; poi una sola piega a S nello spessore in basso")
fig.tight_layout(); fig.savefig(OUT + "/pila_sagome.png", dpi=150); plt.close(fig)
print("scritte pila_3d.png, pila_viste.png, pila_sagome.png in", OUT)
