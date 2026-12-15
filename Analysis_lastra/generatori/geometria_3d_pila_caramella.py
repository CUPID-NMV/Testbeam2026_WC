"""Geometria 3D delle due guide (pila e caramella) per la pagina interattiva (2026-12-10; utente: "mi fai un 3d
orientabile di questa idea? a me sembra che le fettine alla fine debbano sempre subire una torsione").

- caramella: ricostruita come nel MC (SingleModuleDetectorEstremita.cc, guida "fettine": lastra 1 mm sul fondo, curva
  15 mm, fettine da 4.5 mm in 4 colonne, raggi 10 mm, altezza 0 = la massima): stesse stazioni del solido tessellato;
- pila: la proposta (disegna_pila.py), NON e' nel MC: 18 strisce da 18 mm, S nello spessore poi ventaglio nel piano.
Per ogni striscia: i 4 vertici della sezione a ogni stazione, il centro e la normale alla faccia larga (per le frecce).

    ~/venvs/jupyter-global/bin/python geometria_3d_pila_caramella.py <cartella di uscita>   ->   geometria.json
"""
import json
import math
import sys

import numpy as np

OUT = sys.argv[1] if len(sys.argv) > 1 else "."
T = 1.0
YMEZ = 179.0
XP = 440.0
Z0, ZTOP = -33.0, 50.0
EX, EY, EZ = np.array([1., 0, 0]), np.array([0, 1., 0]), np.array([0, 0, 1.])


def unit(v):
    return v / np.linalg.norm(v)


def sezione(c, w, n, a, b):
    return [c - a * w - b * n, c + a * w - b * n, c + a * w + b * n, c - a * w + b * n]


def striscia(stazioni, a, b, passo_frecce):
    v, cc, nn = [], [], []
    for k, (c, w, n) in enumerate(stazioni):
        v += [list(np.round(p, 2)) for p in sezione(c, w, n, a, b)]
        if k % passo_frecce == 0 or k == len(stazioni) - 1:
            cc.append(list(np.round(c + b * n, 2)))
            nn.append(list(np.round(n, 3)))
    return {"v": [x for p in v for x in p], "c": cc, "n": nn, "y0": round(float(stazioni[0][0][1]), 1)}


# ------------------------------------------------------------------ caramella (come nel MC)
def caramella():
    aFin, larg, rFet = 18.0, 4.5, 10.0
    nCol = max(1, round(aFin / larg)); wF = aFin / nCol
    nPerCol = max(1, int(math.floor(aFin / T + 1e-6))); nFet = nCol * nPerCol
    ts, xPl, z0, zTop = T - 0.02, XP, Z0, ZTOP
    rMin = R1n = rFet
    yFet = [-YMEZ + (i + 0.5) * 2 * YMEZ / nFet for i in range(nFet)]
    yFin = [((i // nCol) - 0.5 * (nPerCol - 1)) * T for i in range(nFet)]
    xCol = [XP + ((i % nCol) - 0.5 * (nCol - 1)) * wF for i in range(nFet)]
    yFmax = 0.5 * (nPerCol - 1) * T
    yc = yFmax + rMin
    zsMin = zTop
    for i in range(nFet):
        if yFet[i] <= 1e-6: continue
        R1 = min(R1n, yFet[i] - yc)
        if R1 >= max(4.0, 1.5 * T): zsMin = min(zsMin, zTop - (yc - abs(yFin[i])) - R1)
    ltS = zsMin - z0

    def percorso(i):
        p = []
        yi, yf = abs(yFet[i]), abs(yFin[i])

        def arco(cy, cz, r, a0, a1, verso):
            n = max(4, int(math.ceil(abs(a1 - a0) / math.radians(7.5))))
            for k in range(1, n + 1):
                a = a0 + (a1 - a0) * k / n
                p.append((cy + r * math.cos(a), cz + r * math.sin(a), -verso * math.sin(a), verso * math.cos(a)))
        if yi < 1e-6:
            return ltS, [(0., zTop, 0., 1.)]
        R1 = min(R1n, yi - yc)
        if R1 >= max(4.0, 1.5 * T):
            r = yc - yf; zh = zTop - r; zs = zh - R1
            lt = zs - z0
            arco(yi - R1, zs, R1, 0., math.pi / 2, +1)
            if yi - R1 - yc > 1e-3: p.append((yc, zh, -1., 0.))
            arco(yc, zTop, r, -math.pi / 2, -math.pi, -1)
            return lt, p
        d = yi - yf; Rs = max(R1n, d / 2 + 1e-3)
        al = math.acos(1 - d / (2 * Rs))
        lt = ltS; za = z0 + lt
        arco(yi - Rs, za, Rs, 0., al, +1)
        py, pz = yi - Rs + Rs * math.cos(al), za + Rs * math.sin(al)
        qy, qz = py + Rs * math.cos(al), pz + Rs * math.sin(al)
        n = max(4, int(math.ceil(al / math.radians(7.5))))
        for k in range(1, n + 1):
            b = al * (1. - k / n)
            p.append((qy - Rs * math.cos(b), qz - Rs * math.sin(b), -math.sin(b), math.cos(b)))
        if pz + Rs * math.sin(al) < zTop - 1e-3: p.append((yf, zTop, 0., 1.))
        return lt, p

    out = []
    for i in range(nFet):
        lt, p = percorso(i)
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
        out.append(striscia(st, wF / 2 - 0.01, ts / 2, 3))
    return out, {"pezzi": nFet, "larghezza": wF, "torsione": "90 gradi in %.0f-%.0f mm" % (ltS, ZTOP - Z0)}


# ------------------------------------------------------------------ pila (proposta, come disegna_pila.py)
def pila():
    W, HA = 18.0, 28.0
    N = int(round(W / T)); Z1 = Z0 + HA
    YI = -YMEZ + (np.arange(N) + 0.5) * 2 * YMEZ / N
    XI = XP + (np.arange(N) - 0.5 * (N - 1)) * T

    def s(u):
        u = np.clip(u, 0, 1); return 3 * u**2 - 2 * u**3
    z = np.linspace(Z0, ZTOP, 61)
    out = []
    for i in range(N):
        x = XP + (XI[i] - XP) * s((z - Z0) / HA)
        y = YI[i] * (1 - s((z - Z1) / (ZTOP - Z1)))
        dx, dy = np.gradient(x, z), np.gradient(y, z)
        st = []
        for k in range(len(z)):
            Tv = unit(np.array([dx[k], dy[k], 1.]))
            n = unit(np.cross(EY, Tv))                  # larghezza sempre lungo y: la faccia guarda lungo x
            st.append((np.array([x[k], y[k], z[k]]), EY, n))
        out.append(striscia(st, W / 2, T / 2, 3))
    return out, {"pezzi": N, "larghezza": W, "torsione": "nessuna"}


car, icar = caramella()
pil, ipil = pila()
# contesto: lastra orizzontale e curva (superficie di mezzo), blocchetto e PMT
th = np.linspace(0, np.pi / 2, 16)
xc, zc, R = XP - T / 2 - 15.0, Z0, 15.0 + T / 2
curva = [[round(xc + R * math.cos(a), 2), round(zc - R * math.sin(a), 2)] for a in th]
dati = {"pila": {"strisce": pil, **ipil}, "caramella": {"strisce": car, **icar},
        "contesto": {"curva_xz": curva, "lastra_x0": 330.0, "ymez": YMEZ, "z_lastra": Z0 - R,
                     "blocchetto": [XP - 9, XP + 9, -9, 9, ZTOP, 59.0], "pmt": [XP - 9, XP + 9, -9, 9, 59.0, 60.0]}}
with open(OUT + "/geometria.json", "w") as f:
    json.dump(dati, f, separators=(",", ":"))
print("pila: %d strisce, caramella: %d fettine; %s" % (len(pil), len(car), OUT + "/geometria.json"))
