#!/bin/bash
# Fase 1 del piano della lastra (utente 2026-12-04: "io farei oltre la fase 0 solo la fase 1 con opzione E2 ovviamente con
# il nuovo PMT e il teflon. La geometria resta esattamente la stessa quindi i PMT restano dove sono. [...] modifica il MC
# prevedendo spessore piastre 1 2 3 e 5"). Geometria single_estremita (src/SingleModuleDetectorEstremita.cc): niente
# fibre, lastre di acrilico WLS (bis-MSB) sulle pareti corte rastremate su un cilindro da 8 mm, bacchetta di PMMA di
# 100 mm nel foro del coperchio, grasso, PMT r 4 mm (H10721: QE in analisi). Rivestimento teflon. Sorgenti e piano dei
# muoni come la fase 0 (mc_fase0.sh): muoni di Hall A su z = 200 mm, 1920 x 1300 mm (55.4 al giorno); gamma a righe
# (13832 Hz). Cherenkov nell'acrilico etichettato a parte (Origine 4), catena ottica per evento.
#
# Specchio su bordi e rastrematura dalla variabile RIFL (true/false, di serie false; nel nome del file "_rifl").
# Posizione della lastra dalla variabile POS (di serie foro: centrata sull'asse del foro, rastrematura dritta; parete:
# la prima versione, usata dalle prove prova e prova2, che non scrivevano /wc/lastra/posizione).
#
#   [POS=foro|parete] bash mc_fase1.sh <muoni|gamma> <spessore mm> <eventi per processo> <processi> <etichetta> [primo indice] [cartella build]
set +u
export CONDA_PREFIX=/opt/homebrew/Caskroom/miniforge/base/envs/geant4_env; export PATH=$CONDA_PREFIX/bin:$PATH
for f in $CONDA_PREFIX/etc/conda/activate.d/activate-geant4-data-*.sh; do . $f; done
SORG=${1:?muoni o gamma}; T=${2:?spessore}; N=${3:?eventi per processo}; NP=${4:-1}; TAG=${5:?etichetta}; K0=${6:-0}
R=/Users/benussi/Testbeam2026_WC_pannelli
B=${7:-$R/build-arm64-lastra}
POS=${POS:-foro}
RIFL=${RIFL:-false}                  # true: bordi e rastrematura a specchio (/wc/lastra/riflettente)
MAT=${MAT:-acrilico}                 # materiale WLS della lastra (/wc/lastra/materiale): acrilico, bc480, bc484, ej286
STR=${STR:-0}                        # fascia ideale: larghezza coperta in mm (/wc/lastra/strisce), 0 = niente
GUIDA=${GUIDA:-rastrematura}         # /wc/lastra/guida: rastrematura, fascia, fettine (costruite, PMT 18x18)
LARG=${LARG:-18}                     # /wc/lastra/larghezzaFettina in mm (18 = una colonna, 9 = due)
RB=${RB:-40}                         # /wc/lastra/raggioCurva (curva della lastra sul fondo), mm
HR=${HR:-50}                         # /wc/lastra/altezzaRastrematura, mm (0 = la massima)
RF=${RF:-0}                          # /wc/lastra/raggioFettine, mm (0 = max(10, 3t))
SCI=${SCI:-0}                        # /wc/lastra/scintillazione, fotoni/MeV (0 = spenta)
CATENA=${CATENA:-1}                  # 0: niente CSV della catena ottica (produzioni grandi di gamma)
[ "$RIFL" = "true" ] && POSN=${POS}_rifl || POSN=$POS
[ "$MAT" != "acrilico" ] && POSN=${POSN}_$MAT
[ "$STR" != "0" ] && POSN=${POSN}_fette$STR
[ "$GUIDA" = "fettine" ] && POSN=${POSN}_fettine
[ "$GUIDA" = "fettine" ] && [ "$LARG" != "18" ] && POSN=${POSN}_w${LARG/./p}   # niente "." nel nome: Geant4 lo prende per estensione
[ "$RB" != "40" ] && POSN=${POSN}_rb$RB
[ "$HR" != "50" ] && POSN=${POSN}_h$HR
[ "$RF" != "0" ] && POSN=${POSN}_rf$RF
[ "$SCI" != "0" ] && POSN=${POSN}_sc$SCI
D=$R/Analysis_lastra/mc_fase1; mkdir -p $D
cd $B
for k in $(seq $K0 $((K0 + NP - 1))); do
  P=$(printf "%s_s%smm_%s_%s_%03d" $SORG $T $POSN $TAG $k)
  [ -f $D/$P.ok ] && { echo "$P gia' fatto"; continue; }
  if [ "$SORG" = "cattsi" ] || [ "$SORG" = "cattfe" ]; then
    SEME1=$((8120007 + 1000 * k + 37 * T + (${#SORG} * 101))); SORGENTE="/control/execute $R/gun_gammas_cattura_pareti_${SORG#catt}_wc.mac"
  elif [ "$SORG" = "muoni" ]; then
    SEME1=$((6120001 + 1000 * k + 37 * T)); SORGENTE="/control/execute $R/gun_muons_hallA.mac
/gps/pos/centre 0 0 200 mm
/gps/pos/halfx 960 mm
/gps/pos/halfy 650 mm"
  else
    SEME1=$((7120003 + 1000 * k + 37 * T)); SORGENTE="/control/execute $R/gun_gammas_background_righe.mac"
  fi
  cat > $D/$P.mac <<MAC
/random/setSeeds $SEME1 $((304793 + 17 * k))
/control/verbose 0
/run/verbose 0
/wc/ottica/riflettore teflon
/wc/lastra/spessore $T
/wc/lastra/posizione $POS
/wc/lastra/riflettente $RIFL
/wc/lastra/materiale $MAT
/wc/lastra/strisce $STR
/wc/lastra/guida $GUIDA
/wc/lastra/larghezzaFettina $LARG
/wc/lastra/raggioCurva $RB
/wc/lastra/altezzaRastrematura $HR
/wc/lastra/raggioFettine $RF
/wc/lastra/scintillazione $SCI
/wc/output/onlyActive true
/wc/output/photonOrigin true
$( [ "$CATENA" = "1" ] && echo "/wc/output/catenaFile $D/$P.catena.csv" )
/analysis/setFileName $D/$P
/run/initialize
$SORGENTE
/run/beamOn $N
MAC
  ( /usr/bin/time -p ./WCtestbeamSim single_estremita $D/$P.mac > $D/$P.log 2>&1 && touch $D/$P.ok
    echo "$(date '+%H:%M:%S') $P finito" >> $D/stato.txt ) &
done
wait
echo "$(date '+%H:%M:%S') tutto finito: $SORG $T mm $POS $TAG" >> $D/stato.txt
