"""Punti d'ingresso e d'uscita del primario nell'acqua del WC e negli scintillatori dei tre pannelli del LNGS.

Utente, 16/12/2026: "vanno messi i punti di ingresso e uscita nei pannelli come fatto per WC", in analisi (non
nell'ntupla del MC). Il WC e' gia' fatto cosi' in Analysis_lastra/produzione_bouchet.ipynb (sezione 8e): retta dal
vertice (Vtx_X/Y/Z_mm) lungo la direzione del primario (Dir_X/Y/Z) e intersezione con la scatola. Qui la stessa cosa,
anche per i tre scintillatori di single_pan3 (e pan1/pan3, stessa posizione).

Per i muoni di Hall A (centinaia di GeV) la retta e' la traccia vera entro ~1 mm: si controlla con TrackL_water_mm e
TrackL_panel_{top,mid,bot}_mm del MC (verifica_geometria_tracce.ipynb). Per i gamma la retta e' solo la direzione di
partenza: il gamma si ferma o devia alla prima interazione.

Geometria dal codice del MC (ramo pannelli):
- acqua del WC (SingleModuleDetector.cc): scatola 960 x 360 x 100 mm centrata nell'origine; serbatoio esterno
  980 x 380 x 120 mm;
- pannelli (SingleModuleDetector.cc, "PANNELLI SCINTILLATORI SOTTO IL SERBATOIO", e ScintPanel.cc): scintillatore
  EJ-200 1250 x 550 x 50 mm; l'housing (quote CAD kHousingLo/Hi, riferite al centro dello scintillatore) ha il lato
  corto senza SiPM 130 mm oltre il serbatoio a +x, il bordo destro 100 mm oltre il serbatoio a -y, l'alluminio del
  pannello alto 10 mm sotto il fondo del serbatoio; housing impilati a contatto, passo 63.5 mm. I SiPM (uscita delle
  fibre) sono tutti a -x. Centri degli scintillatori: (-31.925, 15.69, -104.3725 / -167.8725 / -231.3725) mm.

Uso:
    import geometria_tracce as gt
    P = np.c_[e["Vtx_X_mm"], e["Vtx_Y_mm"], e["Vtx_Z_mm"]]; D = np.c_[e["Dir_X"], e["Dir_Y"], e["Dir_Z"]]
    wc = gt.punti_wc(P, D)            # dict: ingresso, uscita (N x 3, NaN se non attraversa), L, faccia_ingresso, ...
    pan = gt.punti_pannelli(P, D)     # {"top": {...}, "mid": {...}, "bot": {...}}
    col = gt.colonne(P, D)            # colonne piatte (Ingresso_top_X_mm, ..., Lgeo_top_mm) per tabelle e cache
"""
import numpy as np

# --- acqua del WC ---------------------------------------------------------------------------------------------------
ACQUA = dict(centro=np.zeros(3), semilati=np.array([480.0, 180.0, 50.0]))
SERBATOIO_SEMILATI = np.array([490.0, 190.0, 60.0])   # tankX, tankY, tankZ di SingleModuleDetector.cc
FACCE_WC = {("x", -1): "testata", ("x", 1): "testata", ("y", -1): "fianco", ("y", 1): "fianco",
            ("z", -1): "fondo", ("z", 1): "coperchio"}

# --- pannelli (ScintPanel.cc) ---------------------------------------------------------------------------------------
_K_WRAP = 3 * 0.1905 + 0.381                                       # Tyvek 3 x 0.1905 mm + HDPE 0.381 mm
_CAD_ORIGINE = np.array([567.23, 352.131, 261.449 + _K_WRAP])     # centro dello scintillatore nel CAD
HOUSING_LO = np.array([-424.03, 46.441, 233.274]) - _CAD_ORIGINE  # spigoli dell'housing, dal centro dello scintillatore
HOUSING_HI = np.array([1219.155, 655.891, 296.774]) - _CAD_ORIGINE
_XC = SERBATOIO_SEMILATI[0] + 130.0 - HOUSING_HI[0]
_YC = -SERBATOIO_SEMILATI[1] - 100.0 - HOUSING_LO[1]
_ZC = -SERBATOIO_SEMILATI[2] - 10.0 - HOUSING_HI[2]
PASSO_PANNELLI = HOUSING_HI[2] - HOUSING_LO[2]                    # 63.5 mm
SCINT_SEMILATI = np.array([625.0, 275.0, 25.0])
NOMI_PANNELLI = ("top", "mid", "bot")                             # come le colonne dell'ntupla (0 = il piu' alto)
PANNELLI = {n: dict(centro=np.array([_XC, _YC, _ZC - k * PASSO_PANNELLI]), semilati=SCINT_SEMILATI)
            for k, n in enumerate(NOMI_PANNELLI)}
FACCE_PANNELLO = {("x", -1): "lato SiPM", ("x", 1): "lato opposto ai SiPM", ("y", -1): "fianco", ("y", 1): "fianco",
                  ("z", -1): "sotto", ("z", 1): "sopra"}


def entrata_uscita(P, D, centro, semilati):
    """Retta P + t D, t >= 0 (dal vertice in avanti), contro la scatola: punti d'ingresso e d'uscita, corda in mm.
    Righe senza attraversamento: punti NaN e corda 0. Un vertice dentro la scatola ha l'ingresso nel vertice."""
    P = np.atleast_2d(np.asarray(P, float)); D = np.atleast_2d(np.asarray(D, float))
    Q = P - centro
    with np.errstate(divide="ignore", invalid="ignore"):
        ta = (-semilati - Q) / D; tb = (semilati - Q) / D
        t0 = np.nanmax(np.minimum(ta, tb), axis=1); t1 = np.nanmin(np.maximum(ta, tb), axis=1)
    t0 = np.maximum(t0, 0.0)
    ok = np.isfinite(t0) & np.isfinite(t1) & (t1 > t0)
    t0 = np.where(ok, t0, np.nan); t1 = np.where(ok, t1, np.nan)
    q0 = P + t0[:, None] * D; q1 = P + t1[:, None] * D
    L = np.where(ok, (t1 - t0) * np.linalg.norm(D, axis=1), 0.0)
    return q0, q1, L, ok


def faccia(q, centro, semilati, nomi):
    """Faccia della scatola su cui sta il punto q (la piu' vicina, in unita' del semilato); '' se q e' NaN."""
    r = (np.asarray(q, float) - centro) / semilati
    out = np.full(len(r), "", dtype=object)
    ok = np.all(np.isfinite(r), axis=1)
    asse = np.argmax(np.abs(r[ok]), axis=1); segno = np.sign(r[ok][np.arange(ok.sum()), asse]).astype(int)
    out[ok] = [nomi[("xyz"[a], s)] for a, s in zip(asse, segno)]
    return out


def _punti(P, D, scatola, nomi):
    q0, q1, L, ok = entrata_uscita(P, D, scatola["centro"], scatola["semilati"])
    return dict(ingresso=q0, uscita=q1, L=L, attraversa=ok,
                faccia_ingresso=faccia(q0, scatola["centro"], scatola["semilati"], nomi),
                faccia_uscita=faccia(q1, scatola["centro"], scatola["semilati"], nomi))


def punti_wc(P, D):
    """Ingresso e uscita nell'acqua del WC (facce: testata, fianco, coperchio, fondo)."""
    return _punti(P, D, ACQUA, FACCE_WC)


def punti_pannelli(P, D):
    """Ingresso e uscita in ciascuno dei tre scintillatori (facce: sopra, sotto, fianco, lato SiPM, lato opposto)."""
    return {n: _punti(P, D, s, FACCE_PANNELLO) for n, s in PANNELLI.items()}


def colonne(P, D, wc=True, pannelli=True):
    """Colonne piatte: Ingresso_<v>_{X,Y,Z}_mm, Uscita_<v>_{X,Y,Z}_mm, Lgeo_<v>_mm, Faccia_ingresso_<v>,
    Faccia_uscita_<v>, con <v> = water, top, mid, bot."""
    vol = {}
    if wc:
        vol["water"] = punti_wc(P, D)
    if pannelli:
        vol.update(punti_pannelli(P, D))
    out = {}
    for v, d in vol.items():
        for i, a in enumerate("XYZ"):
            out["Ingresso_%s_%s_mm" % (v, a)] = d["ingresso"][:, i]
        for i, a in enumerate("XYZ"):
            out["Uscita_%s_%s_mm" % (v, a)] = d["uscita"][:, i]
        out["Lgeo_%s_mm" % v] = d["L"]
        out["Faccia_ingresso_%s" % v] = d["faccia_ingresso"]
        out["Faccia_uscita_%s" % v] = d["faccia_uscita"]
    return out
