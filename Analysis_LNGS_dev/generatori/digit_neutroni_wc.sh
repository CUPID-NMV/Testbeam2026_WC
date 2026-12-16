#!/bin/bash
# Digitalizzazione dei neutroni con l'ottica del WC accesa (mc_neutroni_wc.sh), 2026-12-16. Prima ogni evento di Geant4
# si divide in sotto-eventi separati nel tempo (dividi_eventi_tempo.py: la cattura arriva ~200 us dopo, nei pannelli
# l'energia elettrone-equivalente con Birks sui nuclei), poi la stessa catena dei gamma di cattura col WC
# (digit_catture_wc.sh): pannelli dalla mappa uniforme x 1.305/1.588/1.637, fibre S = 0.25, acqua 0.23, risposta al
# singolo PE dei dati, soglie e istanti del trigger a offset 30. Rate = 16 x rate della sorgente (NSUB del divisore:
# EventID = EventID_g4 x 16 + gruppo). Poi cariche v2 e Gatti.
set -u
PY=~/venvs/jupyter-global/bin/python
R=/Users/benussi/Testbeam2026_WC_pannelli
cd $R/produzione_hallA
D=../data/produzione_hallA
GEN=$R/Analysis_LNGS_dev/generatori
TAG=S025P15t70_luceUnif1202_eff1119_f1124_spe1125_acq023
P=$D/parametri_off30/daq_gamma_6h_s7000_flusso2p2_${TAG}_tx2
NSUB=16
for spec in termici:0.019872 epitermici:0.033856 veloci:0.015824 muoni:1.3432e-05; do
  src=${spec%%:*}; rate=$(python3 -c "print(${spec##*:} * $NSUB)")
  IN=$D/neutroni_wc_$src; DIV=$D/neutroni_wc_${src}_divisi
  OUT=daq_neutroni_wc_${src}_${TAG}_off30
  if [ -f "$D/$OUT/cache_fatte" ]; then echo "$OUT gia' fatto"; continue; fi
  if [ ! -f "$DIV/diviso.txt" ]; then
    echo "$(date '+%m-%d %H:%M:%S') divido $IN"
    $PY -I $GEN/dividi_eventi_tempo.py $IN $DIV --nsub $NSUB > $DIV.log 2>&1 || { echo "  FALLITO, vedi $DIV.log"; exit 1; }
  fi
  if [ ! -f "$D/$OUT/fatto" ]; then
    echo "$(date '+%m-%d %H:%M:%S') $OUT (rate $rate Hz)"
    $PY -I digit_daq.py campione $D/$OUT $DIV --parametri $P --rate $rate --luce mappa --processi 8 \
        --mappa $D/mappa_luce_uniforme.npz --scala-luce-sipm 1.305,1.588,1.637 --prefisso MC_neutroni_wc_${src}_${TAG}_off30__54-0V_ \
        --tx-pmt-molteplicita > $D/$OUT.log 2>&1 || { echo "  FALLITO, vedi $D/$OUT.log"; exit 1; }
    touch $D/$OUT/fatto
  fi
  echo "$(date '+%m-%d %H:%M:%S') cariche v2 e Gatti"
  $PY $GEN/cache_mc_campione.py "$D/$OUT" || { echo "  cache FALLITE"; exit 1; }
  touch $D/$OUT/cache_fatte
done
echo "TUTTO FATTO"
