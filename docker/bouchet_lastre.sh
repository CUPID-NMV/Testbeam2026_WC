#!/bin/bash
# =======================================================
# bouchet_lastre.sh — produzioni su Bouchet del WC da solo con le lastre WLS
# senza fibre (geometria single_estremita), per scegliere lo spessore della
# lastra: 1 mm e 2 mm. Per ogni spessore:
#   - 100 anni di muoni di Hall A (angoli di AGATA, gun_muons_hallA.mac) sul
#     piano del WC da solo (z = 200 mm, 1920 x 1300 mm, 55.35 al giorno):
#     2.02e6 muoni, 203 pezzi da 10000;
#   - 24 ore di gamma a righe di Hall A (gun_gammas_background_righe.mac,
#     scatola del WC, 13832 Hz): 1.195e9 gamma, 299 pezzi da 4e6.
# Configurazione della lastra = quella della produzione della notte 4-5/12 sul
# Mac (Analysis_lastra/produzione_notte.ipynb): EJ-286 sul fondo, curva 15 mm,
# fettine "a caramella" da 4.5 mm (raggi 10 mm) fino al PMT H13543 18 x 18 mm,
# bordi a specchio, Teflon; scintillazione della lastra prodotta a 1000
# fotoni/MeV con l'origine dei fotoni (si riscala in analisi a 0-1000).
#
# Ogni produzione la sottomette bouchet_produci.sh (stessa cartella), con
# GEOMETRIA=single_estremita, MAC_EXTRA (la lastra), MAC_DOPO (il piano dei
# muoni) e RATE. Istruzioni: docker/produzione_lastre_bouchet.md.
#
# Dal 10/12 anche la guida "a pila" (utente: "Preparara una produzione massiva
# muoni e gamma con l'opzione migliore per la pila ma senza bolla d'aria"):
# nomi pila_muoni_1mm e pila_gamma_1mm, stessa statistica; lastra da 1 mm con
# la pila col ventaglio su tutta l'altezza (/wc/lastra/guida pila,
# ventaglioPila tutto), specchio R 98% con un velo d'ACQUA al posto dell'aria
# (veloSpecchio acqua, anche sui bordi della lastra). Istruzioni:
# docker/produzione_pila_bouchet.md.
#
# Dal 15/12 al 17/12 c'erano anche i gamma di cattura di neutroni termici
# (ferro e silicio delle pareti, WC da solo, nomi *catture_*): tolti il 17/12,
# prima di lanciarli. Li sostituisce la produzione del setup completo del LNGS
# col WC a pila, con tutte le sorgenti e i pannelli: bouchet_lngs_pila.sh.
#
# Uso, sul nodo di login, con bash (NON con sbatch):
#   SIF=<immagine .sif> BASE_OUT=<cartella> bash bouchet_lastre.sh prova [nomi...]
#   SIF=<immagine .sif> BASE_OUT=<cartella> bash bouchet_lastre.sh produzione [nomi...]
#     nomi: muoni_1mm muoni_2mm gamma_1mm gamma_2mm (di serie questi quattro),
#           pila_muoni_1mm pila_gamma_1mm (la pila: solo se nominati)
#   prova: per ogni nome 2 pezzi piccoli (muoni 10 giorni = 553, gamma 0.004 h
#          = 199181) in BASE_OUT/prova_<nome>; poi
#          docker/controlla_lastre.py
#   Rilanciando lo stesso comando si rifanno solo i pezzi senza .ok.
# Variabili facoltative: MAXPAR (pezzi in esecuzione insieme PER produzione,
# di serie 100), SBATCH_EXTRA (passata a bouchet_produci.sh).
# Se l'immagine e' la 577dff2 col codice compilato da bouchet_compila.sh,
# APPTAINER_BIND deve essere esportata PRIMA (lo dice bouchet_compila.sh).
# =======================================================
set -eu
MODO=${1:?prova o produzione}; shift || true
: "${SIF:?manca SIF=<immagine .sif>}" "${BASE_OUT:?manca BASE_OUT=<cartella d uscita>}"
QUI=$(cd "$(dirname "$0")" && pwd)
PRODUCI=$QUI/bouchet_produci.sh
[ -f "$PRODUCI" ] || { echo "non trovo $PRODUCI"; exit 1; }
NOMI=${*:-muoni_1mm muoni_2mm gamma_1mm gamma_2mm}

# Rate dei muoni sul piano del WC da solo: quello di gun_muons_hallA.mac
# (0.000322 m^-2 s^-1 di MACRO x <cos theta> 0.797) per 1.920 x 1.300 m^2
RATE_MUONI=6.4057e-4
RATE_GAMMA=13832          # J x A = 0.28 cm^-2 s^-1 x 49400 cm^2 (scatola del WC)
PIANO_WC=$'/gps/pos/centre 0 0 200 mm\n/gps/pos/halfx 960 mm\n/gps/pos/halfy 650 mm'

lastra() {   # righe di macro prima di /run/initialize per lo spessore $1 (mm)
  printf '%s\n' \
    "/wc/ottica/riflettore teflon" \
    "/wc/lastra/spessore $1" \
    "/wc/lastra/posizione fondo" \
    "/wc/lastra/riflettente true" \
    "/wc/lastra/materiale ej286" \
    "/wc/lastra/strisce 0" \
    "/wc/lastra/guida fettine" \
    "/wc/lastra/larghezzaFettina 4.5" \
    "/wc/lastra/raggioCurva 15" \
    "/wc/lastra/altezzaRastrematura 0" \
    "/wc/lastra/raggioFettine 10" \
    "/wc/lastra/scintillazione 1000" \
    "/wc/output/photonOrigin true"
}

lastra_pila() {   # la pila (10/12): righe di macro prima di /run/initialize per lo spessore $1 (mm)
  printf '%s\n' \
    "/wc/ottica/riflettore teflon" \
    "/wc/lastra/spessore $1" \
    "/wc/lastra/posizione fondo" \
    "/wc/lastra/riflettente true" \
    "/wc/lastra/riflettivita 0.98" \
    "/wc/lastra/veloSpecchio acqua" \
    "/wc/lastra/incartoStrisce specchio" \
    "/wc/lastra/materiale ej286" \
    "/wc/lastra/strisce 0" \
    "/wc/lastra/guida pila" \
    "/wc/lastra/ventaglioPila tutto" \
    "/wc/lastra/altezzaSPila 28" \
    "/wc/lastra/raggioCurva 15" \
    "/wc/lastra/altezzaRastrematura 0" \
    "/wc/lastra/scintillazione 1000" \
    "/wc/output/photonOrigin true"
}

for nome in $NOMI; do
  CONF=lastra
  case "$nome" in
    muoni_1mm) SORG=muoni; T=1; SEMI=40 ;;
    muoni_2mm) SORG=muoni; T=2; SEMI=41 ;;
    gamma_1mm) SORG=gamma; T=1; SEMI=42 ;;
    gamma_2mm) SORG=gamma; T=2; SEMI=43 ;;
    pila_muoni_1mm) SORG=muoni; T=1; SEMI=44; CONF=lastra_pila ;;
    pila_gamma_1mm) SORG=gamma; T=1; SEMI=45; CONF=lastra_pila ;;
    *) echo "nome sconosciuto: $nome (muoni_1mm muoni_2mm gamma_1mm gamma_2mm pila_muoni_1mm pila_gamma_1mm)"
       echo "  (le catture del WC da solo sono state tolte il 17/12: vedi bouchet_lngs_pila.sh)"; exit 1 ;;
  esac
  if [ "$SORG" = "muoni" ]; then
    RATE=$RATE_MUONI; MAC_DOPO=$PIANO_WC; MACRO_GAMMA=""
    if [ "$MODO" = "prova" ]; then ORE=240; PEZZO=300; else ORE=876600; PEZZO=10000; fi
  else
    RATE=$RATE_GAMMA; MAC_DOPO=""; MACRO_GAMMA=gun_gammas_background_righe.mac
    if [ "$MODO" = "prova" ]; then ORE=0.004; PEZZO=100000; else ORE=24; PEZZO=4000000; fi
  fi
  case "$MODO" in
    prova) OUT=$BASE_OUT/prova_lastra_$nome ;;
    produzione) OUT=$BASE_OUT/lastra_$nome ;;
    *) echo "modo sconosciuto: $MODO (prova o produzione)"; exit 1 ;;
  esac
  echo "== $nome: $SORG, $CONF $T mm, $ORE ore, pezzi da $PEZZO, semi $SEMI -> $OUT"
  SIF=$SIF OUT=$OUT GEOMETRIA=single_estremita SEMI=$SEMI RATE=$RATE \
    MAC_EXTRA="$($CONF $T)" MAC_DOPO="$MAC_DOPO" MACRO_GAMMA="$MACRO_GAMMA" \
    MAXPAR=${MAXPAR:-100} SBATCH_EXTRA="${SBATCH_EXTRA:-}" \
    bash "$PRODUCI" "$SORG" "$ORE" "$PEZZO"
done
