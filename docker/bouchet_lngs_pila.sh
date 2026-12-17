#!/bin/bash
# =======================================================
# bouchet_lngs_pila.sh — produzione su Bouchet del setup completo del LNGS con il
# WC a pila: tutte le sorgenti di fondo e i muoni che conosciamo, con la stessa
# geometria e la stessa fisica (2026-12-17, piano approvato dall'utente:
# "approvo. procedi").
#
# Geometria single_estremita_pan3: il WC con la lastra di EJ-286 da 1 mm sul
# fondo letta dalla guida "a pila" (scelta dell'utente del 17/12: 1 mm e pila),
# sopra i tre pannelli di Yale nella posizione misurata al LNGS (come
# single_pan3). Pannelli senza ottica: energia depositata e posizione per
# pannello, la mappa della luce si applica in analisi.
# Fisica per tutte le sorgenti: elettromagnetica + extra, ottica del WC
# (Cherenkov, WLS e scintillazione della lastra prodotta a 1000 fotoni/MeV con
# l'origine dei fotoni), fisica adronica QGSP_BIC_HP con i neutroni termici
# (/wc/physics/neutroni true: serve G4NDL nell'immagine, vedi
# docker/bouchet_g4ndl.sh). Uscita dei neutroni (ntuple Depositi e Catture,
# per dividere gli eventi nel tempo) per tutte le sorgenti tranne i gamma a
# righe, che non hanno catture ritardate e scriverebbero ~30 GB di depositi.
#
# Sorgenti (tutte dalla scatola della sala di single_pan3, 73600 cm^2, o dal
# piano dei muoni di single_pan3):
#   muoni                 muoni di Sala A con gli angoli di AGATA, 100 anni
#   gamma                 gamma a righe di Sala A (U, Th, K, e il radon: le righe
#                         di Pb-214 e Bi-214 al livello di Haffke), 24 ore
#   catture_calcestruzzo  gamma di cattura nel calcestruzzo del LNGS, 10 anni
#   catture_acciaio       gamma di cattura nelle lamiere d'acciaio, 10 anni
#   catture_banco         gamma di cattura nel banco, 10 anni
#   neutroni_termici, neutroni_epitermici, neutroni_veloci   neutroni di Sala A
#                         (Belli 1989), 10 anni ciascuno; le catture
#                         nell'apparato le fa Geant4
#   neutroni_muoni        neutroni dei muoni nella roccia (Mei & Hime), 1000 anni
#   radon_beta            elettroni del Bi-214 depositato sulle superfici esterne
#                         di serbatoio e pannelli: 4e6, per Bq/m^2
#   pmt_k40, pmt_th232, pmt_u238   gamma della radioattivita' dei PMT (volume
#                         sopra ciascun PMT): 1e7 ciascuna, per Bq per PMT
# Rate delle catture: J/phi della tabella CapGam (catture_capgam.json, 3/12) x
# flusso termico della sala 1.08e-6 n/cm^2/s x 73600 cm^2, come la sezione 12c
# di Analysis_lastra/produzione_bouchet.ipynb (il banco con lo spettro dell'inox
# scalato all'alluminio da 8 mm sopra 4 MeV).
#
# Ogni produzione la sottomette bouchet_produci.sh (stessa cartella), con
# GEOMETRIA=single_estremita_pan3, MAC_EXTRA (lastra, fisica, uscite),
# MACRO_GAMMA o MACRO_MUONI e RATE. Istruzioni: docker/produzione_lngs_pila_bouchet.md.
#
# Uso, sul nodo di login, con bash (NON con sbatch):
#   SIF=<immagine .sif> BASE_OUT=<cartella> bash bouchet_lngs_pila.sh prova [nomi...]
#   SIF=<immagine .sif> BASE_OUT=<cartella> bash bouchet_lngs_pila.sh produzione [nomi...]
#     nomi: quelli qui sopra; di serie tutti e 13
#   prova: per ogni nome 2 pezzi piccoli in BASE_OUT/prova_lngs_pila_<nome>; poi
#          docker/controlla_lngs_pila.py
#   Rilanciando lo stesso comando si rifanno solo i pezzi senza .ok.
# Variabili facoltative: MAXPAR (pezzi in esecuzione insieme PER produzione,
# di serie 100), SBATCH_EXTRA (passata a bouchet_produci.sh).
# APPTAINER_BIND deve montare il codice compilato (bouchet_compila.sh) e G4NDL
# (bouchet_g4ndl.sh) PRIMA di lanciare: lo script lo controlla.
# =======================================================
set -eu
MODO=${1:?prova o produzione}; shift || true
: "${SIF:?manca SIF=<immagine .sif>}" "${BASE_OUT:?manca BASE_OUT=<cartella d uscita>}"
QUI=$(cd "$(dirname "$0")" && pwd)
PRODUCI=$QUI/bouchet_produci.sh
[ -f "$PRODUCI" ] || { echo "non trovo $PRODUCI"; exit 1; }
TUTTI="muoni gamma catture_calcestruzzo catture_acciaio catture_banco neutroni_termici neutroni_epitermici
neutroni_veloci neutroni_muoni radon_beta pmt_k40 pmt_th232 pmt_u238"
NOMI=${*:-$TUTTI}
case "$MODO" in prova|produzione) ;; *) echo "modo sconosciuto: $MODO (prova o produzione)"; exit 1 ;; esac

# Controlli sull'immagine: codice con la geometria e la fisica adronica, G4NDL montato
apptainer exec "$SIF" grep -q 'arg == "single_estremita_pan3"' /opt/wcsim/sim.cc || {
  echo "il codice nell'immagine non ha single_estremita_pan3: serve il commit indicato, compilato con"
  echo "bouchet_compila.sh e montato con APPTAINER_BIND (vedi produzione_lngs_pila_bouchet.md)"; exit 1; }
apptainer exec "$SIF" grep -q 'AttivaNeutroni' /opt/wcsim/src/PhysicsList.cc || {
  echo "il codice nell'immagine non ha la fisica adronica (/wc/physics/neutroni)"; exit 1; }
NDL=$(apptainer exec "$SIF" bash -c 'for v in $(geant4-config --datasets | awk "{print \$2\"=\"\$3}"); do export "$v"; done; ls -A "$G4NEUTRONHPDATA" 2>/dev/null | head -1')
[ -n "$NDL" ] || {
  echo "G4NDL non c'e' nell'immagine (cartella vuota): lancia prima docker/bouchet_g4ndl.sh e aggiungi a"
  echo "APPTAINER_BIND la riga che stampa"; exit 1; }

# La lastra a pila da 1 mm (righe di lastra_pila in bouchet_lastre.sh), la fisica e le uscite
PILA=$(printf '%s\n' \
  "/wc/ottica/riflettore teflon" \
  "/wc/lastra/spessore 1" \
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
  "/wc/output/photonOrigin true" \
  "/wc/physics/neutroni true")
USCITA_NEUTRONI="/wc/output/neutroni true"

ANNO=8766          # ore
for nome in $NOMI; do
  # SORG (muoni/gamma per bouchet_produci.sh), MACRO, RATE [Hz], ORE (produzione), PEZZO, ORE_P/PEZZO_P (prova), SEMI
  # N: numero di eventi al posto delle ore (sorgenti per Bq): ORE = N / RATE / 3600
  SORG=gamma; DEP=$USCITA_NEUTRONI; N=""; NP=""
  case "$nome" in
    muoni)                MACRO=gun_muons_hallA.mac; SORG=muoni; RATE=0.001379
                          ORE=$((100 * ANNO)); PEZZO=50000;     ORE_P=2160; PEZZO_P=6000;   SEMI=60 ;;
    gamma)                MACRO=gun_gammas_background_righe_pannelli.mac; RATE=20608; DEP=""
                          ORE=24;           PEZZO=10000000;     ORE_P=0.02; PEZZO_P=750000; SEMI=61 ;;
    catture_calcestruzzo) MACRO=gun_gammas_cattura_calcestruzzo_lngs.mac; RATE=4.3171e-3
                          ORE=$((10 * ANNO)); PEZZO=200000;     ORE_P=2400; PEZZO_P=19000;  SEMI=62 ;;
    catture_acciaio)      MACRO=gun_gammas_cattura_acciaio.mac; RATE=5.2164e-3
                          ORE=$((10 * ANNO)); PEZZO=200000;     ORE_P=2400; PEZZO_P=23000;  SEMI=63 ;;
    catture_banco)        MACRO=gun_gammas_cattura_inox.mac; RATE=7.1843e-5
                          ORE=$((10 * ANNO)); PEZZO=100000;     ORE_P=2400; PEZZO_P=320;    SEMI=64 ;;
    neutroni_termici)     MACRO=gun_neutroni_termici.mac; RATE=0.01987
                          ORE=$((10 * ANNO)); PEZZO=1000000;    ORE_P=720;  PEZZO_P=26000;  SEMI=65 ;;
    neutroni_epitermici)  MACRO=gun_neutroni_epitermici.mac; RATE=0.03386
                          ORE=$((10 * ANNO)); PEZZO=1000000;    ORE_P=720;  PEZZO_P=44000;  SEMI=66 ;;
    neutroni_veloci)      MACRO=gun_neutroni_veloci.mac; RATE=0.01582
                          ORE=$((10 * ANNO)); PEZZO=1000000;    ORE_P=720;  PEZZO_P=21000;  SEMI=67 ;;
    neutroni_muoni)       MACRO=gun_neutroni_muoni.mac; RATE=1.343e-5
                          ORE=$((1000 * ANNO)); PEZZO=50000;    ORE_P=$((30 * ANNO)); PEZZO_P=6400; SEMI=68 ;;
    radon_beta)           MACRO=gun_elettroni_radon_superfici.mac; RATE=0.87215      # per 1 Bq/m^2
                          N=4000000;  PEZZO=1000000;            NP=400000;  PEZZO_P=200000; SEMI=69 ;;
    pmt_k40)              MACRO=gun_gammas_pmt_K40.mac;   RATE=0.214                    # 2 PMT x 0.107, per Bq per PMT
                          N=10000000; PEZZO=1000000;            NP=400000;  PEZZO_P=200000; SEMI=70 ;;
    pmt_th232)            MACRO=gun_gammas_pmt_Th232.mac; RATE=4.582                    # 2 PMT x 2.291
                          N=10000000; PEZZO=1000000;            NP=400000;  PEZZO_P=200000; SEMI=71 ;;
    pmt_u238)             MACRO=gun_gammas_pmt_U238.mac;  RATE=3.674                    # 2 PMT x 1.837
                          N=10000000; PEZZO=1000000;            NP=400000;  PEZZO_P=200000; SEMI=72 ;;
    *) echo "nome sconosciuto: $nome"; echo "  nomi: $(echo $TUTTI)"; exit 1 ;;
  esac
  if [ -n "$N" ]; then
    ORE=$(python3 -c "print($N / ($RATE * 3600.0))"); ORE_P=$(python3 -c "print($NP / ($RATE * 3600.0))")
  fi
  if [ "$MODO" = "prova" ]; then ORE=$ORE_P; PEZZO=$PEZZO_P; OUT=$BASE_OUT/prova_lngs_pila_$nome
  else OUT=$BASE_OUT/lngs_pila_$nome; fi
  EXTRA=$PILA; [ -n "$DEP" ] && EXTRA=$(printf '%s\n%s' "$PILA" "$DEP")
  echo "== $nome: $MACRO, $RATE Hz, $ORE ore, pezzi da $PEZZO, semi $SEMI -> $OUT"
  if [ "$SORG" = muoni ]; then
    SIF=$SIF OUT=$OUT GEOMETRIA=single_estremita_pan3 SEMI=$SEMI RATE=$RATE MAC_EXTRA="$EXTRA" MAC_DOPO="" \
      MACRO_MUONI=$MACRO MAXPAR=${MAXPAR:-100} SBATCH_EXTRA="${SBATCH_EXTRA:-}" bash "$PRODUCI" muoni "$ORE" "$PEZZO"
  else
    SIF=$SIF OUT=$OUT GEOMETRIA=single_estremita_pan3 SEMI=$SEMI RATE=$RATE MAC_EXTRA="$EXTRA" MAC_DOPO="" \
      MACRO_GAMMA=$MACRO MAXPAR=${MAXPAR:-100} SBATCH_EXTRA="${SBATCH_EXTRA:-}" bash "$PRODUCI" gamma "$ORE" "$PEZZO"
  fi
done
