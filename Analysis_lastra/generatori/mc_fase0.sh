#!/bin/bash
# Fase 0 del piano della lastra (PIANO_LASTRA_SCINTILLATORE.md; utente 2026-12-04: "lancia la fase 0"): il prototipo di
# oggi con la fodera nuova in Teflon, SENZA toccare il codice del MC (solo macro), come riferimento per le varianti.
#   geometria single (prototipo LNGS = BTF, pettini a 380 mm), /wc/ottica/riflettore teflon (lambertiano, R 0.97),
#   geometria del WC come nel MC del testbeam (utente, 4/12 sera: "e' uguale a quello del MC del testbeam [...] WC non e'
#   piu' cambiato dal testbeam"): fascio di fibre nel foro del coperchio, PMT a filo della parete esterna (z = 59.5 mm),
#   /wc/ottica/raccordo false. La prima fase 0 (17:35) aveva /wc/ottica/raccordo true, tubo di PMMA di 10 cm SOPRA il
#   coperchio e PMT a z ~ 151 mm: sbagliato, uscite in mc_fase0/col_raccordo_10cm/. Variabile RACC=true per rifarla.
#   scintillazione del nucleo delle fibre a 7000 fotoni/MeV con l'etichetta d'origine (in analisi si riscala a ~3000,
#   il valore del fit, o a 0 = fibre non scintillanti EJ-286), contabilita' della catena ottica per evento (CSV),
#   QE del PMT (H14603 / H10721) solo in analisi. Luce dell'acqua NON scalata (eps = 1): il fattore si applica dopo.
# Sorgenti:
#   muoni  gun_muons_hallA.mac (Mei & Hime, angoli AGATA fino a 60 gradi) con il piano rifatto per il WC da solo:
#          z = 200 mm (sopra i PMT; scelto quando col raccordo stavano a z ~ 151 mm), centrato sulla tanica, 1920 x 1300 mm:
#          a 60 gradi un muone che entra dallo spigolo basso (z = -60) passa per z = 200 a 450 mm di distanza, e il
#          margine e' 960 - 500 = 460 mm in x, 650 - 190 = 460 mm in y. Rate sul piano: 0.000322 m^-2 s^-1 (MACRO)
#          x <cos theta> 0.797 x 2.496 m^2 = 6.41e-4 Hz = 55.4 muoni generati al giorno.
#   gamma  gun_gammas_background_righe.mac (righe di Hall A, scatola 1300 x 1300 x 300 mm, 49400 cm^2):
#          rate J x A = 0.28 x 49400 = 13832 Hz di gamma generati.
#
#   bash mc_fase0.sh <muoni|gamma> <eventi per processo> <processi> <etichetta> [primo indice]
set +u
export CONDA_PREFIX=/opt/homebrew/Caskroom/miniforge/base/envs/geant4_env; export PATH=$CONDA_PREFIX/bin:$PATH
for f in $CONDA_PREFIX/etc/conda/activate.d/activate-geant4-data-*.sh; do . $f; done
RACC=${RACC:-false}
SORG=${1:?muoni o gamma}; N=${2:?eventi per processo}; NP=${3:-1}; TAG=${4:?etichetta}; K0=${5:-0}
R=/Users/benussi/Testbeam2026_WC_pannelli
D=$R/Analysis_lastra/mc_fase0; mkdir -p $D
cd ${B:-$R/build-arm64-lastra}   # lo stesso binario delle prove E2 (mc_fase1.sh)
for k in $(seq $K0 $((K0 + NP - 1))); do
  P=$(printf "%s_%s_%03d" $SORG $TAG $k)
  [ -f $D/$P.ok ] && { echo "$P gia' fatto"; continue; }
  if [ "$SORG" = "muoni" ]; then
    SEME1=$((4120001 + 1000 * k)); SORGENTE="/control/execute $R/gun_muons_hallA.mac
/gps/pos/centre 0 0 200 mm
/gps/pos/halfx 960 mm
/gps/pos/halfy 650 mm"
  else
    SEME1=$((5120003 + 1000 * k)); SORGENTE="/control/execute $R/gun_gammas_background_righe.mac"
  fi
  cat > $D/$P.mac <<MAC
/random/setSeeds $SEME1 $((204791 + 17 * k))
/control/verbose 0
/run/verbose 0
/wc/ottica/riflettore teflon
/wc/ottica/raccordo $RACC
/wc/output/onlyActive true
/wc/fiber/scintYield 7000
/wc/output/photonOrigin true
/wc/output/catenaFile $D/$P.catena.csv
/analysis/setFileName $D/$P
/run/initialize
$SORGENTE
/run/beamOn $N
MAC
  ( /usr/bin/time -p ./WCtestbeamSim single $D/$P.mac > $D/$P.log 2>&1 && touch $D/$P.ok
    echo "$(date '+%H:%M:%S') $P finito" >> $D/stato.txt ) &
done
wait
echo "$(date '+%H:%M:%S') tutto finito: $SORG $TAG" >> $D/stato.txt
grep -l Event0302 $D/*.log && echo "ATTENZIONE: istogramma GPS tagliato" >> $D/stato.txt
